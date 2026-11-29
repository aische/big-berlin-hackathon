"""Guarded Distil submission and artifact collection; never scores final-test data."""
import argparse
import collections
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
CLI = REPO / '.tools/distil'
RUN = ROOT / 'training'
OUT = RUN / 'output'
MODEL = 'Qwen3-4B-Instruct-2507'
PRIOR = 0.42337
CAP = 200.0
LABELS = {'normal', 'material_starvation', 'transfer_jam', 'cap_feed_interruption',
          'inspection_sync_fault', 'insufficient_evidence'}


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    with temp.open('w') as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli(*args, timeout=240):
    result = subprocess.run([str(CLI), *args, '--output', 'json'],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    data = json.loads(result.stdout)
    if isinstance(data, dict) and data.get('error'):
        raise RuntimeError(data['error'])
    return data


def event(message):
    stamp = dt.datetime.now(dt.timezone.utc).isoformat()
    with (ROOT / 'RUN_LOG.md').open('a') as handle:
        handle.write(f'\n- {stamp}: {message}\n')
    print(message, flush=True)


def account_spending():
    charges = [{'kind': 'previous industrial-instruction', 'price_usd': PRIOR}]
    for project in sorted(ROOT.parent.glob('factory-diagnostics*')):
        if not project.is_dir():
            continue
        for intent in sorted(project.rglob('submission-intent.json')):
            data = read(intent)
            if 'price_usd' in data:
                charges.append({'kind': str(intent.parent.relative_to(ROOT.parent)), 'price_usd': data['price_usd']})
    total = sum(item['price_usd'] for item in charges)
    save(RUN / 'spending.json', {'budget_usd': 200, 'spent_usd': total, 'charges': charges,
                                'note': 'Conservative reserved charges; actual balance reconciled separately.'})
    return total


def paid_job(run, command, input_hashes):
    """One paid operation; unknown submission outcomes can never auto-retry."""
    run.mkdir(parents=True, exist_ok=True)
    with (ROOT.parent / '.factory-budget.lock').open('w') as budget_lock:
        fcntl.flock(budget_lock, fcntl.LOCK_EX)
        if (run / 'submission.json').exists():
            return read(run / 'submission.json')
        if (run / 'submission-intent.json').exists():
            raise RuntimeError(f'Unresolved paid intent: {run}')
        quote = cli(*command, '--dry-run')
        save(run / 'price.json', quote)
        cost = quote['price']['usd']
        if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
            raise ValueError('Invalid quote')
        if quote['sufficient_balance'] is not True or account_spending() + cost > 200:
            raise ValueError('Account budget/balance check failed')
        event(f'{run.relative_to(ROOT)} quoted ${cost:.7f}; command {command[0]} {command[1]}.')
        save(run / 'submission-intent.json', {'price_usd': cost, 'command': list(command),
             'input_hashes': input_hashes, 'timestamp': dt.datetime.now(dt.timezone.utc).isoformat()})
        account_spending()
        result = cli(*command)
        save(run / 'submission.json', result)
        save(run / 'balance-after.json', cli('billing', 'balance'))
        event(f'{run.relative_to(ROOT)} submitted once: {result["id"]}.')
        return result


def public_status(status, phase, **extra):
    old = read(RUN / 'status.json') if (RUN / 'status.json').exists() else {}
    price = read(RUN / 'price.json')['price']['usd'] if (RUN / 'price.json').exists() else 0
    submission = read(RUN / 'submission.json') if (RUN / 'submission.json').exists() else {}
    intent = (RUN / 'submission-intent.json').exists()
    spending = read(RUN / 'spending.json') if (RUN / 'spending.json').exists() else {}
    result = {**old, 'status': status, 'phase': phase, 'model_name': old.get('model_name', MODEL),
              'estimated_cost_usd': price, 'spent_usd': spending.get('spent_usd', PRIOR + (price if intent else 0)),
              'prior_spent_usd': PRIOR, 'budget_usd': spending.get('budget_usd', CAP),
              'dashboard_url': f'https://app.distillabs.ai/slms/{submission["id"]}' if submission else None,
              'slm_id': submission.get('id'), 'updated_at': dt.datetime.now(dt.timezone.utc).isoformat(),
              'evaluation_scope': 'development only; final test evaluated locally', **extra}
    save(RUN / 'status.json', result)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def validate_data():
    """Check input identity, family separation, and upload split membership independently."""
    episodes = read(ROOT / 'data/episodes.json')['episodes']
    by_input = {}
    families = collections.defaultdict(set)
    for episode in episodes:
        if episode['input'] in by_input:
            raise ValueError('Duplicate episode input')
        by_input[episode['input']] = episode
        families[episode['split']].add(episode['family_id'])
        if episode['condition'] not in LABELS:
            raise ValueError('Unknown oracle label')
        if any(note['t'] > episode['cutoff_s'] for note in episode['notes']):
            raise ValueError('Future note in observation')
        visible_ids = set(re.findall(r'^(e\d+) ', episode['input'], flags=re.MULTILINE))
        if any(e['t'] > episode['cutoff_s'] for e in episode['events'] if e['id'] in visible_ids):
            raise ValueError('Future event in observation')
        if not visible_ids or not visible_ids.issubset({e['id'] for e in episode['events']}):
            raise ValueError('Unknown or missing visible event identifiers')
    for a, b in [('train', 'dev'), ('train', 'test'), ('dev', 'test')]:
        if families[a] & families[b]:
            raise ValueError(f'Family leakage: {a}/{b}')
    counts = {}
    for filename, split, expected in [('train.jsonl', 'train', 720), ('test.jsonl', 'dev', 120)]:
        data = rows(ROOT / 'dataset' / filename)
        if len(data) != expected:
            raise ValueError(f'{filename}: expected {expected} rows, got {len(data)}')
        seen = set()
        histogram = collections.Counter()
        lengths = []
        for row in data:
            messages = row['messages']
            if len(messages) != 2 or [m['role'] for m in messages] != ['user', 'assistant']:
                raise ValueError('Question-answering rows need exactly user and assistant messages')
            prompt, answer = messages[0]['content'], messages[1]['content']
            episode = by_input.get(prompt)
            if not episode or episode['split'] != split:
                raise ValueError(f'Unexpected input or split in {filename}')
            if prompt in seen or answer != episode['condition'] or answer not in LABELS:
                raise ValueError('Duplicate row or mismatched simulator supervision')
            seen.add(prompt)
            histogram[answer] += 1
            lengths.append(len(prompt))
        if set(histogram) != LABELS or len(set(histogram.values())) != 1:
            raise ValueError(f'Unbalanced label coverage: {histogram}')
        counts[filename] = {'rows': len(data), 'labels': dict(histogram),
                            'max_input_characters': max(lengths)}
    counts['families'] = {k: len(v) for k, v in families.items()}
    if counts['families'] != {'train': 600, 'dev': 60, 'test': 240}:
        raise ValueError(f'Unexpected family counts: {counts["families"]}')
    return counts


def freeze():
    counts = validate_data()
    paths = [ROOT / 'dataset/train.jsonl', ROOT / 'dataset/test.jsonl',
             RUN / 'job_description.json', RUN / 'config.yaml', ROOT / 'data/episodes.json']
    paths += sorted((ROOT / 'data').glob('*manifest*.json'))
    manifest = {'sha256': {str(p.relative_to(ROOT)): sha(p) for p in paths}, 'counts': counts}
    path = RUN / 'frozen-inputs.json'
    if path.exists() and read(path) != manifest:
        if (RUN / 'data-approval.json').exists() or (RUN / 'submission-intent.json').exists():
            raise ValueError('Approved inputs changed; use a new explicitly reviewed run directory')
        event('Refreshing unapproved draft input hashes after parent-requested data revision; no job submitted.')
    save(path, manifest)
    public_status('ready', 'awaiting_data_approval')
    event(f'Frozen inputs validated: {counts}')


def verify(approval=False):
    manifest = read(RUN / 'frozen-inputs.json')
    for name, digest in manifest['sha256'].items():
        if sha(ROOT / name) != digest:
            raise ValueError(f'Frozen input changed: {name}')
    if approval:
        approved = read(RUN / 'data-approval.json')
        if approved['manifest_sha256'] != sha(RUN / 'frozen-inputs.json'):
            raise ValueError('Approval does not match frozen inputs')
    return manifest


def approve():
    verify()
    save(RUN / 'data-approval.json', {'manifest_sha256': sha(RUN / 'frozen-inputs.json'),
         'approval': 'Parent explicitly sent data approved after integrity review',
         'timestamp': dt.datetime.now(dt.timezone.utc).isoformat()})
    event('Parent data integrity approval bound to frozen input hashes.')


def upload():
    verify(approval=True)
    if (RUN / 'upload.json').exists():
        return read(RUN / 'upload.json')
    result = cli('dataset', 'create', '--config', str(RUN / 'config.yaml'),
                 '--job-description', str(RUN / 'job_description.json'),
                 '--train', str(ROOT / 'dataset/train.jsonl'), '--test', str(ROOT / 'dataset/test.jsonl'))
    save(RUN / 'upload.json', result)
    event(f'Dataset uploaded free: https://app.distillabs.ai/datasets/{result["id"]}')
    cli('dataset', 'download', '--destination', str(RUN / 'upload-check'), result['id'])
    for name in ['train.jsonl', 'test.jsonl']:
        if rows(RUN / 'upload-check' / name) != rows(ROOT / 'dataset' / name):
            raise ValueError(f'Uploaded dataset differs in {name}')
    save(RUN / 'upload-verified.json', {'id': result['id'], 'verified': True})
    return result


def submit():
    verify(approval=True)
    if (RUN / 'submission.json').exists():
        event('Existing paid submission found; no duplicate submitted.')
        return
    if (RUN / 'submission-intent.json').exists():
        raise RuntimeError('Unresolved paid submission intent; reconcile platform before retrying')
    dataset = upload()
    if not (RUN / 'upload-verified.json').exists():
        raise ValueError('Upload round-trip not verified')
    quote = cli('slm', 'create-from-dataset', '--dry-run', dataset['id'])
    save(RUN / 'price.json', quote)
    cost = quote['price']['usd']
    if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
        raise ValueError('Invalid training price')
    if quote['sufficient_balance'] is not True or cost + PRIOR > CAP:
        raise ValueError(f'Budget/balance guard rejected ${cost}; available budget ${CAP - PRIOR}')
    event(f'Exact full-training dry-run quote ${cost:.5f}; cumulative reserved ${cost + PRIOR:.5f} / ${CAP:.2f}.')
    save(RUN / 'submission-intent.json', {'dataset_id': dataset['id'], 'price_usd': cost,
         'manifest_sha256': sha(RUN / 'frozen-inputs.json'),
         'timestamp': dt.datetime.now(dt.timezone.utc).isoformat()})
    public_status('submitting', 'training_submission')
    result = cli('slm', 'create-from-dataset', dataset['id'])
    save(RUN / 'submission.json', result)
    public_status('queued', 'training')
    event(f'Training submitted once: https://app.distillabs.ai/slms/{result["id"]}')


def extract_artifacts():
    tar_path = OUT / 'artifacts/model.tar'
    target = ROOT / 'deployment/model'
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path) as archive:
        for member in archive.getmembers():
            destination = (target / member.name).resolve()
            if not destination.is_relative_to(target.resolve()) or member.issym() or member.islnk():
                raise ValueError('Unsafe path or link in model archive')
            if not (member.isfile() or member.isdir()):
                raise ValueError('Unsupported archive entry type')
        archive.extractall(target)
    adapters = list(target.rglob('adapter_config.json'))
    if len(adapters) != 1:
        raise ValueError('Expected exactly one adapter config')
    save(ROOT / 'deployment/artifacts.json', {'adapter_directory': str(adapters[0].parent),
         'adapter_config': read(adapters[0]), 'tar_sha256': sha(tar_path),
         'slm_id': read(RUN / 'submission.json')['id']})
    event(f'Adapter extracted and path-checked: {adapters[0].parent}')


def audit_development_predictions():
    expected = {r['messages'][0]['content']: r['messages'][1]['content']
                for r in rows(ROOT / 'dataset/test.jsonl')}
    predictions = rows(OUT / 'dev-predictions.jsonl')
    if len(predictions) != len(expected):
        raise ValueError('Development export row count mismatch')
    scored, seen = [], set()
    for item in predictions:
        prompt = item['prompt']
        if isinstance(prompt, dict):
            prompt = prompt.get('messages')
        if isinstance(prompt, list):
            user_messages = [m['content'] for m in prompt if m.get('role') == 'user']
            if len(user_messages) != 1:
                raise ValueError('Unexpected exported development conversation')
            prompt = user_messages[0]
        if not isinstance(prompt, str):
            raise ValueError('Unknown development prompt representation')
        if prompt not in expected:
            matches = [p for p in expected if p in prompt]
            if len(matches) != 1:
                raise ValueError('Cannot uniquely align development export')
            prompt = matches[0]
        if prompt in seen:
            raise ValueError('Duplicate development prediction')
        seen.add(prompt)
        def text_answer(value):
            if isinstance(value, dict) and value.get('role') == 'assistant' and not value.get('tool_calls'):
                value = value.get('content')
            if not isinstance(value, str):
                raise ValueError('Expected plain-text exported development answer')
            return value
        reference = text_answer(item['completion'])
        answer = text_answer(item['prediction'])
        normalize = lambda value: value.strip()
        if normalize(reference) != expected[prompt]:
            raise ValueError('Development reference differs from frozen simulator label')
        scored.append({'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(),
                       'reference': expected[prompt], 'prediction': answer,
                       'correct': normalize(answer) == expected[prompt],
                       'valid_label': normalize(answer) in LABELS})
    summary = {'scope': 'development only', 'n': len(scored),
               'accuracy': sum(p['correct'] for p in scored) / len(scored),
               'valid_rate': sum(p['valid_label'] for p in scored) / len(scored),
               'normalization': 'strip leading/trailing whitespace only', 'predictions': scored}
    save(OUT / 'dev-audit.json', summary)
    event(f'Independently aligned all {len(scored)} development predictions: exact accuracy {summary["accuracy"]:.4f}, valid labels {summary["valid_rate"]:.4f}.')


def collect():
    verify(approval=True)
    slm_id = read(RUN / 'submission.json')['id']
    status = cli('slm', 'status', slm_id)
    save(RUN / 'platform-status.json', status)
    state = status['status']
    previous = read(RUN / 'status.json').get('platform_status')
    phase = 'training'
    live_logs = OUT / 'live-logs.json'
    if live_logs.exists() and 'Evaluating base student model:' in str(read(live_logs)):
        phase = 'development_evaluation'
    public_status('collecting' if state == 'JOB_SUCCESS' else 'running', phase, platform_status=state)
    if previous != state:
        event(f'Training status: {state}.')
    if state in {'JOB_FAILURE', 'JOB_CANCELLED', 'JOB_CANCELED', 'JOB_STOPPED'}:
        save(OUT / 'logs.json', cli('slm', 'logs', slm_id))
        public_status('failed', 'training', platform_status=state)
        event('Platform job terminated without valid model; no quality verdict.')
        return True
    if state != 'JOB_SUCCESS':
        return False
    if (RUN / 'collection-complete.json').exists():
        public_status('complete', 'local_evaluation', platform_status=state)
        return True
    metrics = cli('slm', 'metrics', slm_id)
    # A metrics payload may contain short-lived signed URLs; only save scores.
    save(OUT / 'metrics.json', {k: v for k, v in metrics.items() if not k.endswith('_url')})
    cli('slm', 'download-predictions', '--file-name', str(OUT / 'dev-predictions.jsonl'), slm_id)
    audit_development_predictions()
    save(OUT / 'logs.json', cli('slm', 'logs', slm_id))
    cli('slm', 'download-metadata', '--destination', str(OUT / 'metadata'), slm_id)
    public_status('running', 'downloading_adapter', platform_status=state)
    cli('slm', 'download', '--destination', str(OUT / 'artifacts'), slm_id, timeout=1800)
    extract_artifacts()
    save(RUN / 'collection-complete.json', {'slm_id': slm_id, 'completed_at': dt.datetime.now(dt.timezone.utc).isoformat()})
    public_status('complete', 'local_evaluation', platform_status=state, dev_metrics=read(OUT / 'metrics.json'))
    event('Development metrics and trained adapter collected. Final-test inference remains independent and local.')
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['ready', 'freeze', 'verify', 'approve', 'upload', 'submit', 'poll', 'watch', 'extract'])
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (RUN / '.run.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == 'ready':
            public_status('preparing', 'awaiting_data')
        elif args.action == 'freeze':
            freeze()
        elif args.action == 'verify':
            verify(); print('Frozen input hashes verified.')
        elif args.action == 'approve':
            approve()
        elif args.action == 'upload':
            upload()
        elif args.action == 'submit':
            submit()
        elif args.action == 'extract':
            extract_artifacts()
        else:
            failures = 0
            while True:
                try:
                    done = collect()
                    failures = 0
                    if done or args.action == 'poll':
                        break
                except (RuntimeError, subprocess.TimeoutExpired) as exc:
                    failures += 1
                    save(RUN / 'last-poll-error.json', {'error': str(exc), 'failures': failures})
                    if args.action != 'watch' or failures >= 5:
                        raise
                time.sleep(30)


if __name__ == '__main__':
    main()
