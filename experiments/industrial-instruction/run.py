"""One priced Distil training, resumable collection, fail-closed benchmark verdict."""
import argparse
import collections
import datetime
import fcntl
import hashlib
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLI = ROOT.parents[1] / '.tools/distil'
RUN = ROOT / 'model-training/it1-qwen4b'
OUT = RUN / 'output'


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(path)


def cli(*args):
    result = subprocess.run([str(CLI), *args, '--output', 'json'], capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    data = json.loads(result.stdout)
    if isinstance(data, dict) and data.get('error'):
        raise RuntimeError(data['error'])
    return data


def event(message):
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (ROOT / 'events.jsonl').open('a') as f:
        f.write(json.dumps({'time': stamp, 'message': message}) + '\n')
    with (ROOT / 'log.md').open('a') as f:
        f.write(f'\n- {stamp}: {message}\n')
    print(message, flush=True)


def verify():
    manifest = read(ROOT / 'manifest.json')
    for relative, expected in manifest['sha256'].items():
        actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f'Frozen input changed: {relative}')
    meta = read(ROOT / 'split-metadata.json')
    for key in ['group', 'stem_sha256', 'excerpt_sha256', 'prompt_sha256']:
        for a, b in [('train', 'test'), ('train', 'dev'), ('dev', 'test')]:
            if {r[key] for r in meta[a]} & {r[key] for r in meta[b]}:
                raise ValueError(f'Split overlap: {key}, {a}, {b}')
    from prepare import shingles, too_similar
    sets = {}
    for split in ['train', 'dev', 'test']:
        path = ROOT / 'data/dev.jsonl' if split == 'dev' else ROOT / f'dataset-uploads/frozen-v1/{split}.jsonl'
        sets[split] = [shingles(json.loads(line)['messages'][0]['content'].split('Technician question:\n')[1].split('\nOptions:')[0]) for line in path.read_text().splitlines()]
    for a, b in [('train', 'test'), ('train', 'dev'), ('dev', 'test')]:
        if any(too_similar(x,y) for x in sets[a] for y in sets[b]):
            raise ValueError(f'Near-duplicate split overlap: {a}, {b}')
    return manifest


def budget_ok(quote, policy, already_spent=0):
    cost = quote['price']['usd']
    return isinstance(cost, (float, int)) and math.isfinite(cost) and cost >= 0 and quote['sufficient_balance'] is True and cost + already_spent <= policy['budget_usd']


def submit():
    verify()
    if (ROOT / 'submission.json').exists():
        event('Existing submission found; not submitting another paid job.')
        return
    if (ROOT / 'submission-intent.json').exists():
        raise RuntimeError('Unresolved submission intent. Check platform SLM list before retrying; duplicate charge prevented.')
    dataset_id = read(ROOT / 'upload.json')['id']
    price = cli('slm', 'create-from-dataset', '--dry-run', dataset_id)
    save(ROOT / 'price.json', price)
    # Reserve archived quotes too until a refund is explicitly reconciled.
    previous = sum(read(p)['price']['usd'] for p in (ROOT / 'archive').glob('*/price.json'))
    if not budget_ok(price, read(ROOT / 'policy.json'), previous):
        raise RuntimeError(f'Budget/balance check failed: {price}')
    (RUN / 'input').mkdir(parents=True, exist_ok=True)
    for name in ['config.yaml', 'job_description.json']:
        shutil.copy2(ROOT / 'dataset-uploads/frozen-v1' / name, RUN / 'input' / name)
    event(f'Reserved ${price["price"]["usd"]:.2f} of $40 cap for one training; dataset {dataset_id}.')
    save(ROOT / 'submission-intent.json', {'dataset_id': dataset_id, 'price': price, 'manifest_sha256': hashlib.sha256((ROOT / 'manifest.json').read_bytes()).hexdigest()})
    result = cli('slm', 'create-from-dataset', dataset_id)
    save(ROOT / 'submission.json', result)
    event(f'Submitted SLM {result["id"]}: https://app.distillabs.ai/slms/{result["id"]}')


def valid_format(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-E](?:,[A-E])*', value.strip()):
        return False
    letters = value.strip().split(',')
    return letters == sorted(set(letters))


def verdict(base, tuned, valid, policy):
    if not all(isinstance(x, (int, float)) and math.isfinite(x) and 0 <= x <= 1 for x in [base, tuned, valid]):
        return 'INVALID_RUN'
    gain = tuned - base
    if gain + 1e-12 >= policy['minimum_gain'] and tuned >= policy['minimum_tuned_accuracy'] and valid >= policy['minimum_valid_format_rate']:
        return 'GO'
    if gain <= 0 or tuned < policy['minimum_tuned_accuracy'] or valid < policy['minimum_valid_format_rate']:
        return 'NO_GO'
    return 'INCONCLUSIVE'


def prompt_text(prompt):
    if isinstance(prompt, list):
        users = [m['content'] for m in prompt if isinstance(m, dict) and m.get('role') == 'user']
        if len(users) == 1:
            return users[0]
    if isinstance(prompt, dict) and 'messages' in prompt:
        return prompt_text(prompt['messages'])
    return prompt if isinstance(prompt, str) else None


def answer_text(answer):
    # Current Distil exports assistant message objects; older docs show strings.
    if isinstance(answer, str):
        return answer
    if isinstance(answer, dict) and answer.get('role') == 'assistant' and not answer.get('tool_calls'):
        content = answer.get('content')
        return content if isinstance(content, str) else None
    return None


def report():
    manifest = verify()
    metrics = read(OUT / 'metrics.json')
    predictions = [json.loads(line) for line in (OUT / 'predictions.jsonl').read_text().splitlines() if line.strip()]
    meta = read(ROOT / 'split-metadata.json')['test']
    expected = {m['prompt_sha256']: m for m in meta}
    if len(predictions) != len(meta):
        raise ValueError(f'Expected {len(meta)} predictions; got {len(predictions)}')
    scored, matched = [], set()
    for prediction in predictions:
        prompt = prompt_text(prediction.get('prompt'))
        if prompt is None:
            raise ValueError('Unknown prediction prompt schema; cannot verify row alignment')
        key = hashlib.sha256(prompt.encode()).hexdigest()
        if key not in expected:
            # Some exports serialize the chat template around the user text.
            original_rows = [json.loads(x) for x in (ROOT / 'dataset-uploads/frozen-v1/test.jsonl').read_text().splitlines()]
            possible = [m for m, r in zip(meta, original_rows) if r['messages'][0]['content'] in prompt]
            if len(possible) != 1:
                raise ValueError('Prediction does not uniquely match a frozen test row')
            key = possible[0]['prompt_sha256']
        if key in matched:
            raise ValueError('Duplicate prediction row')
        matched.add(key)
        item = expected[key]
        reference = answer_text(prediction.get('completion'))
        if not isinstance(reference, str) or re.sub(r'\s', '', reference) != item['answer']:
            raise ValueError('Reference differs from frozen test answer')
        answer = answer_text(prediction.get('prediction'))
        if not isinstance(answer, str):
            raise ValueError('Prediction must be text')
        exact = re.sub(r'\s', '', answer) == item['answer']
        scored.append({**item, 'prediction': answer, 'exact': exact, 'valid_format': valid_format(answer)})
    base = metrics['base_model_performance']['binary']
    tuned = metrics['tuned_model_performance']['binary']
    local = sum(r['exact'] for r in scored)/len(scored)
    if not isinstance(tuned, (int, float)) or abs(local-tuned) > 1e-6:
        raise ValueError(f'Local/platform exact match mismatch: {local} versus {tuned}')
    valid = sum(r['valid_format'] for r in scored)/len(scored)
    policy = read(ROOT / 'policy.json')
    result = {'verdict': verdict(base, tuned, valid, policy), 'scope': policy['verdict_scope'], 'base_accuracy': base, 'tuned_accuracy': tuned, 'gain_percentage_points': 100*(tuned-base), 'valid_format_rate': valid, 'base_struggles': base < policy['baseline_struggles_below'], 'test_rows': len(meta), 'test_source_groups': len({r['group'] for r in meta}), 'price_usd': read(ROOT / 'price.json')['price']['usd'], 'slm_id': read(ROOT / 'submission.json')['id'], 'paired_confidence_interval': None, 'limitations': manifest['limitations']}
    group_scores = {}
    for group in sorted({r['group'] for r in scored}):
        members = [r for r in scored if r['group'] == group]
        group_scores[group] = {'n': len(members), 'tuned_accuracy': sum(r['exact'] for r in members)/len(members)}
    result['groups'] = group_scores
    if (ROOT / 'posthoc-sensitivity.json').exists():
        result['posthoc_sensitivity'] = read(ROOT / 'posthoc-sensitivity.json')
        result['limitations'].append('Post-result audit found 9 test rows with duplicate original option blocks; headline score remains frozen. See the separately labelled sensitivity check.')
    save(ROOT / 'verdict.json', result)
    save(OUT / 'scored-predictions.json', scored)
    (ROOT / 'RESULTS.md').write_text(f'# {result["verdict"]}: hackathon benchmark result\n\nBase: **{base:.1%}** → tuned: **{tuned:.1%}**; gain **{100*(tuned-base):+.1f} percentage points**.\n\nValid output: {valid:.1%}. Test: {len(meta)} questions across {result["test_source_groups"]} source groups. Quoted charge: ${result["price_usd"]:.2f}.\n\n[Distil run](https://app.distillabs.ai/slms/{result["slm_id"]})\n\nThis is agreement with synthetic benchmark labels. GO means the frozen demo thresholds passed; it is not statistical significance, engineering correctness, or deployment approval.\n\n' + '\n'.join('- ' + x for x in result['limitations']) + '\n')
    if 'posthoc_sensitivity' in result:
        sensitivity = result['posthoc_sensitivity']
        with (ROOT / 'RESULTS.md').open('a') as f:
            f.write(f'\n## Post-hoc sensitivity check\n\nRemoving the 9 questions with duplicated option blocks leaves 191 rows. Tuned accuracy: {sensitivity["tuned_accuracy"]:.1%}; base accuracy is bounded between {sensitivity["base_accuracy_bounds"][0]:.1%} and {sensitivity["base_accuracy_bounds"][1]:.1%}, because base per-row predictions are unavailable. Improvement is therefore at least {sensitivity["gain_pp_lower_bound"]:.1f} percentage points on those remaining rows. This is a deterministic bound, not a confidence interval; it does not resolve other label-quality concerns. No test labels or headline thresholds were changed.\n')
    event(f'Final verdict {result["verdict"]}: base {base:.3f}, tuned {tuned:.3f}, gain {100*(tuned-base):+.1f} pp.')
    return result


def collect():
    verify()
    slm_id = read(ROOT / 'submission.json')['id']
    status = cli('slm', 'status', slm_id)
    save(ROOT / 'status.json', status)
    print(json.dumps(status), flush=True)
    state = status['status']
    if state in ['JOB_FAILURE', 'JOB_CANCELLED', 'JOB_CANCELED', 'JOB_STOPPED']:
        save(OUT / 'logs.json', cli('slm', 'logs', slm_id))
        save(ROOT / 'verdict.json', {'verdict': 'INVALID_RUN', 'reason': state, 'slm_id': slm_id})
        (ROOT / 'RESULTS.md').write_text(f'# INVALID_RUN\n\nPlatform status: {state}. No valid before/after comparison is available.\n\n[Distil run](https://app.distillabs.ai/slms/{slm_id})\n\nSee model-training/it1-qwen4b/output/logs.json for the failure evidence. This is not evidence against fine-tuning.\n')
        event(f'Final verdict INVALID_RUN: platform status {state}; no model-quality conclusion.')
        return True
    if state != 'JOB_SUCCESS':
        return False
    save(OUT / 'metrics.json', cli('slm', 'metrics', slm_id))
    cli('slm', 'download-predictions', '--file-name', str(OUT / 'predictions.jsonl'), slm_id)
    save(OUT / 'logs.json', cli('slm', 'logs', slm_id))
    cli('slm', 'download-metadata', '--destination', str(OUT / 'metadata'), slm_id)
    report()
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['verify', 'submit', 'poll', 'watch', 'report'])
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (ROOT / '.run.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            if args.action == 'verify':
                verify(); print('Frozen inputs and split isolation verified.')
            elif args.action == 'submit':
                submit()
            elif args.action == 'report':
                print(json.dumps(report(), indent=2))
            else:
                read_failures = 0
                while True:
                    try:
                        if collect() or args.action == 'poll':
                            break
                        read_failures = 0
                    except (RuntimeError, subprocess.TimeoutExpired) as exc:
                        read_failures += 1
                        if args.action != 'watch' or read_failures >= 5:
                            raise
                        event(f'Read-only collection failed ({read_failures}/5); retry in 30s. No new paid job: {exc}')
                    time.sleep(30)
        except Exception as exc:
            save(ROOT / 'runner-error.json', {'error': str(exc), 'action': args.action})
            if isinstance(exc, (ValueError, KeyError, TypeError)) and args.action in ['report', 'poll', 'watch']:
                save(ROOT / 'verdict.json', {'verdict': 'INVALID_RUN', 'reason': str(exc)})
                (ROOT / 'RESULTS.md').write_text('# INVALID_RUN\n\n' + str(exc) + '\n\nNo success claim is permitted until the integrity or scoring error is resolved.\n')
            event(f'Runner stopped safely: {exc}')
            raise


if __name__ == '__main__':
    main()
