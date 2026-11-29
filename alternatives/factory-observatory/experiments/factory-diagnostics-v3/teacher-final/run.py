"""Final teacher benchmark: selection before upload, publication before result reads.

Prepared before selection. Run `prepare`, `submit`, then `watch` only after the
parent explicitly releases the frozen selection. No generation or training occurs.
"""
import argparse
from collections import Counter
import datetime as dt
import fcntl
import json
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import distil_run as c
import evaluate
import server
import complete_comparison

HERE = Path(__file__).resolve().parent
MODEL = 'zai.glm-5.3-low-thinking'
_VERIFIED_SELECTION = None


def selection_gate():
    selected = c.read(ROOT / 'selection.json')
    if not selected.get('base_path') or not selected.get('adapter_path'):
        raise evaluate.IntegrityError('Selection must identify exact base and adapter files')
    global _VERIFIED_SELECTION
    paths = [ROOT / 'selection.json', Path(selected['base_path']), Path(selected['adapter_path']),
             ROOT / 'data/manifest.json', ROOT / 'policy.json', ROOT / 'training/job_description.json']
    signature = tuple((str(p), p.stat().st_size, p.stat().st_mtime_ns, p.stat().st_ino) for p in paths)
    if signature != _VERIFIED_SELECTION:
        evaluate.verify_selection(Path(selected['base_path']), Path(selected['adapter_path']))
        _VERIFIED_SELECTION = signature
    if selected.get('decoding') != {'temperature': 0, 'seed': 29112026, 'max_tokens': 64, 'enable_thinking': False}:
        raise evaluate.IntegrityError('Selected local decoding differs from the frozen protocol')
    return selected


def write_rows(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(value, ensure_ascii=False) + '\n' for value in values))


def final_inputs():
    # This function does not read outcomes. It is forbidden until selection freezes.
    selection_gate()
    manifest = c.read(ROOT / 'data/manifest.json')
    path = ROOT / 'data/test.jsonl'
    if c.sha(path) != manifest['hashes']['data/test.jsonl']:
        raise evaluate.IntegrityError('Frozen final data hash mismatch')
    episodes = c.rows(path)
    if len(episodes) != 480 or len({e['id'] for e in episodes}) != 480:
        raise evaluate.IntegrityError('Expected 480 unique final episode IDs')
    if any(e['split'] != 'test' or e['condition'] not in c.LABELS for e in episodes):
        raise evaluate.IntegrityError('Unexpected final split/label')
    if Counter(e['variant'] for e in episodes) != {'source': 240, 'retrofit': 240}:
        raise evaluate.IntegrityError('Final variants are not paired240/240')
    return server.planned_final_episodes(episodes, selection_gate())


def prepare():
    selection_gate()
    if (HERE / 'input-manifest.json').exists():
        verify()
        return
    episodes = final_inputs()
    target = HERE / 'input'; target.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / 'training/config.yaml', target / 'config.yaml')
    # No trace-processing or generation instructions enter this benchmark.
    frozen = c.read(ROOT / 'training/job_description.json')
    job = {name: frozen[name] for name in ['task_description', 'llm_as_a_judge_instructions']}
    if job['task_description'] != server.system_prompt():
        raise evaluate.IntegrityError('Teacher and local system prompts differ')
    c.save(target / 'job_description.json', job)
    write_rows(target / 'train.jsonl', [])
    write_rows(target / 'traces.jsonl', [])
    write_rows(target / 'test.jsonl', [{'messages': [{'role': 'user', 'content': e['input']},
                  {'role': 'assistant', 'content': e['condition']}]} for e in episodes])
    c.save(HERE / 'input-manifest.json', {
        'scope': 'Final evaluation only, after development-only selection; no training/generation',
        'dataset_sha256': c.sha(ROOT / 'data/test.jsonl'),
        'selection_sha256': c.sha(ROOT / 'selection.json'),
        'system_prompt_sha256': evaluate.digest(server.system_prompt()),
        'policy_sha256': c.sha(ROOT / 'policy.json'),
        'files': {p.name: c.sha(p) for p in target.iterdir() if p.is_file()},
        'episode_ids': [e['id'] for e in episodes], 'rows': len(episodes),
        'evaluation_plan_sha256': selection_gate().get('evaluation_plan_sha256'),
        'teacher_model': MODEL, 'normalization': 'strip_only'})
    c.event(f'Prepared final teacher benchmark only after selection:{len(episodes)} planned frozen final inputs, empty train/traces, unchanged task prompt/judge, no trace-labeling guidance.')


def verify():
    selection_gate()
    manifest = c.read(HERE / 'input-manifest.json')
    if manifest['selection_sha256'] != c.sha(ROOT / 'selection.json'):
        raise evaluate.IntegrityError('Selection changed after teacher benchmark preparation')
    if manifest['dataset_sha256'] != c.sha(ROOT / 'data/test.jsonl'):
        raise evaluate.IntegrityError('Final data changed after benchmark preparation')
    if manifest['system_prompt_sha256'] != evaluate.digest(server.system_prompt()):
        raise evaluate.IntegrityError('Frozen system prompt changed')
    for name, digest in manifest['files'].items():
        if c.sha(HERE / 'input' / name) != digest:
            raise evaluate.IntegrityError(f'Prepared teacher input changed: {name}')
    if c.rows(HERE / 'input/train.jsonl') or c.rows(HERE / 'input/traces.jsonl'):
        raise evaluate.IntegrityError('Final-only dataset must have empty train and traces')
    return manifest


def upload():
    verify()
    if not (HERE / 'upload.json').exists():
        result = c.cli('dataset', 'create', '--data', str(HERE / 'input'))
        c.save(HERE / 'upload.json', result)
        c.event(f'Final-only evaluation dataset uploaded: https://app.distillabs.ai/datasets/{result["id"]}')
    result = c.read(HERE / 'upload.json')
    if not (HERE / 'upload-verified.json').exists():
        c.cli('dataset', 'download', '-d', str(HERE / 'upload-check'), result['id'])
        for name in ['train.jsonl', 'test.jsonl', 'traces.jsonl']:
            if c.rows(HERE / 'upload-check' / name) != c.rows(HERE / 'input' / name):
                raise evaluate.IntegrityError(f'Uploaded final-only dataset changed: {name}')
        c.save(HERE / 'upload-verified.json', {'id': result['id'], 'verified': True})
    return result['id']


def submit():
    verify()
    dataset = upload()
    result = c.paid_job(HERE / 'job', ['teacher-evaluation', 'create-from-dataset', dataset],
                        {'input_manifest_sha256': c.sha(HERE / 'input-manifest.json')})
    c.event(f'Final teacher job: https://app.distillabs.ai/teacher-evaluations/{result["id"]}. No result reads until matched local final evaluation is publishable.')


def public_gate():
    verify()
    complete_comparison.require_public(server.read(ROOT / 'evaluation/results.json', {}))


def text_answer(value):
    if isinstance(value, dict) and value.get('role') == 'assistant' and not value.get('tool_calls'):
        value = value.get('content')
    if not isinstance(value, str):
        raise evaluate.IntegrityError('Unexpected teacher answer schema')
    return value


def export():
    public_gate()  # Must precede prediction/metric reads, including cached files.
    episodes = final_inputs()
    expected = {e['input']: e for e in episodes}
    exported = c.rows(HERE / 'output/predictions.jsonl')
    if len(exported) != len(episodes):
        raise evaluate.IntegrityError('Teacher export must contain every planned final row')
    seen, aligned = set(), []
    for row in exported:
        prompt = row['prompt']
        if isinstance(prompt, dict):
            prompt = prompt.get('messages')
        if isinstance(prompt, list):
            users = [m['content'] for m in prompt if m.get('role') == 'user']
            if len(users) != 1:
                raise evaluate.IntegrityError('Unexpected exported user-message count')
            prompt = users[0]
        if prompt not in expected:
            # Distil may flatten the fixed system+user pair into one string.
            matches = [p for p in expected if isinstance(prompt, str) and p in prompt]
            if len(matches) != 1:
                raise evaluate.IntegrityError('Cannot uniquely align final teacher input')
            prompt = matches[0]
        ep = expected[prompt]
        if ep['id'] in seen:
            raise evaluate.IntegrityError('Duplicate final teacher episode')
        seen.add(ep['id'])
        if text_answer(row['completion']).strip() != ep['condition']:
            raise evaluate.IntegrityError('Teacher reference differs from frozen oracle')
        aligned.append({'episode_id': ep['id'], 'input_sha256': evaluate.digest(ep['input']),
                        'prediction': text_answer(row['prediction']), 'label': ep['condition']})
    payload = {'status': 'complete', 'split': 'test', 'model_name': MODEL,
               'normalization': 'strip_only', 'dataset_sha256': c.sha(ROOT / 'data/test.jsonl'),
               'selection_sha256': c.sha(ROOT / 'selection.json'),
               'evaluation_plan_sha256': c.read(HERE / 'input-manifest.json').get('evaluation_plan_sha256'),
               'n_views': len(episodes),
               'teacher_evaluation_id': c.read(HERE / 'job/submission.json')['id'],
               'predictions': aligned}
    # Reuse the downstream consumer's complete contract validation.
    validated = complete_comparison.teacher_benchmark(payload, episodes, payload['dataset_sha256'])
    c.save(HERE / 'results.json', payload)
    c.save(HERE / 'metrics.json', validated)
    c.event(f'Final teacher benchmark aligned and verified for all{len(episodes)} planned frozen inputs after local publication gate passed; raw strings preserved, invalid labels remain errors.')


def reconcile():
    balance = c.cli('billing', 'balance'); c.save(HERE / 'balance-after.json', balance)
    available = balance['balance']['usd']; reserved = c.account_spending()
    c.save(ROOT / 'training/account-ledger.json', {
        'timestamp': dt.datetime.now(dt.timezone.utc).isoformat(),
        'scope': 'Cumulative account movement since initial$200 funding, including industrial/v2/v3 and finalteacher; not solely selected model.',
        'initial_funding_usd': 200, 'available_balance_usd': available,
        'actual_debit_usd': round(200 - available, 8), 'quoted_reserved_usd': reserved,
        'quote_minus_observed_debit_usd': round(reserved - (200 - available), 8),
        'source': 'Distil billing balance API saved in teacher-final/balance-after.json',
        'interpretation': 'Observed balance movement and conservative quotes are distinct; teacher charge timing/credits may remain unverified.'})


def poll():
    verify()
    if (HERE / 'results.json').exists():
        public_gate()
        return True
    job = c.read(HERE / 'job/submission.json')['id']
    state = c.cli('teacher-evaluation', 'status', job)
    c.save(HERE / 'job/platform-status.json', state)
    if state['status'] in ['JOB_FAILURE', 'JOB_CANCELLED', 'JOB_CANCELED', 'JOB_STOPPED']:
        # No logs here: they can contain final metrics. Preserve the state, never retry paid creation.
        raise RuntimeError(f'Final teacher job terminated: {state["status"]}')
    if state['status'] != 'JOB_SUCCESS':
        return False
    try:
        public_gate()
    except evaluate.IntegrityError:
        c.save(HERE / 'status.json', {'status': 'sealed', 'phase': 'awaiting_local_final_completion',
                                     'platform_status': state['status']})
        return False
    metrics = c.cli('teacher-evaluation', 'metrics', job)
    c.save(HERE / 'output/platform-metrics.json', {k:v for k,v in metrics.items() if not k.endswith('_url')})
    c.cli('teacher-evaluation', 'download-predictions', '--file-name', str(HERE / 'output/predictions.jsonl'), job)
    c.cli('teacher-evaluation', 'download-metadata', '-d', str(HERE / 'output/metadata'), job)
    c.save(HERE / 'output/logs.json', c.cli('teacher-evaluation', 'logs', job))
    export(); reconcile()
    c.save(HERE / 'status.json', {'status': 'complete', 'phase': 'final_teacher_exported',
                                 'platform_status': state['status']})
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'verify', 'submit', 'poll', 'watch', 'export'])
    args = parser.parse_args()
    with (HERE / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == 'prepare': prepare()
        elif args.action == 'verify': verify()
        elif args.action == 'submit': submit()
        elif args.action == 'export': export()
        else:
            while not poll():
                if args.action == 'poll': break
                time.sleep(30)

if __name__ == '__main__':
    main()
