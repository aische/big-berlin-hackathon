"""Two independent frozen-development teacher checks, with paid-job intent guards."""
import argparse
import fcntl
import json
import math
from pathlib import Path
import re
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import distil_run as common
from evaluate import score

HERE = Path(__file__).resolve().parent


def update_spending():
    total = common.account_spending()
    if (ROOT / 'training/status.json').exists():
        status = common.read(ROOT / 'training/status.json')
        status.update(budget_usd=200, spent_usd=total)
        common.save(ROOT / 'training/status.json', status)
    return total


def submit(name):
    common.verify(approval=True)
    run = HERE / name
    run.mkdir(parents=True, exist_ok=True)
    if (run / 'submission.json').exists():
        return
    if (run / 'submission-intent.json').exists():
        raise RuntimeError('Unresolved teacher submission intent; reconcile before retry')
    source = ROOT / 'training'
    for filename in ['config.yaml', 'job_description.json']:
        shutil.copyfile(source / filename, run / filename)
    dataset_id = common.read(source / 'upload.json')['id']
    result = common.paid_job(run, ['teacher-evaluation', 'create-from-dataset', dataset_id],
                             {'frozen_inputs': common.sha(source / 'frozen-inputs.json')})
    common.event(f'{name}: https://app.distillabs.ai/teacher-evaluations/{result["id"]}')


def text_answer(answer):
    if isinstance(answer, dict) and answer.get('role') == 'assistant' and not answer.get('tool_calls'):
        answer = answer.get('content')
    if not isinstance(answer, str):
        raise ValueError('Unknown answer schema')
    return answer


def report(run):
    episodes = [e for e in common.read(ROOT / 'data/episodes.json')['episodes'] if e['split'] == 'dev']
    expected = {e['input']: e for e in episodes}
    exported = common.rows(run / 'predictions.jsonl')
    if len(exported) != 120:
        raise ValueError('Expected exactly 120 development predictions')
    seen, aligned = set(), []
    for item in exported:
        prompt = item['prompt']
        if isinstance(prompt, dict):
            prompt = prompt.get('messages')
        if isinstance(prompt, list):
            prompt = [m['content'] for m in prompt if m.get('role') == 'user']
            if len(prompt) != 1:
                raise ValueError('Unexpected user-message count')
            prompt = prompt[0]
        if prompt not in expected:
            matches = [x for x in expected if isinstance(prompt, str) and x in prompt]
            if len(matches) != 1:
                raise ValueError('Cannot align teacher prediction to frozen row')
            prompt = matches[0]
        episode = expected[prompt]
        if episode['id'] in seen:
            raise ValueError('Duplicate prediction')
        seen.add(episode['id'])
        normalized = text_answer(item['prediction']).strip()
        if text_answer(item['completion']).strip() != episode['condition']:
            raise ValueError('Reference mismatch')
        aligned.append({'episode_id': episode['id'], 'family_id': episode['family_id'],
                        'variant': episode['variant'], 'reference': episode['condition'],
                        'raw_prediction': text_answer(item['prediction']), 'prediction': normalized,
                        'correct': normalized == episode['condition'], 'model': 'zai.glm-5.3-low-thinking'})
    metrics = {}
    for variant in ['source', 'retrofit', 'overall']:
        group = [r for r in aligned if variant == 'overall' or r['variant'] == variant]
        metrics[variant] = score([r['reference'] for r in group], [r['prediction'] for r in group])
    common.save(run / 'results.json', {'status': 'complete', 'scope': 'development only',
               'teacher_evaluation_id': common.read(run / 'submission.json')['id'],
               'metrics': metrics, 'predictions': aligned, 'normalization': 'strip leading/trailing whitespace only'})
    common.event(f'{run.name}: teacher development accuracy {metrics["overall"]["accuracy"]:.6f}, valid rate {metrics["overall"]["valid_rate"]:.6f}.')


def poll(name):
    common.verify(approval=True)
    run = HERE / name
    if (run / 'results.json').exists():
        return True
    evaluation_id = common.read(run / 'submission.json')['id']
    status = common.cli('teacher-evaluation', 'status', evaluation_id)
    common.save(run / 'status.json', status)
    if status['status'] in ['JOB_FAILURE', 'JOB_CANCELLED', 'JOB_CANCELED', 'JOB_STOPPED']:
        common.save(run / 'logs.json', common.cli('teacher-evaluation', 'logs', evaluation_id))
        raise RuntimeError(f'Teacher job terminated: {status["status"]}')
    if status['status'] != 'JOB_SUCCESS':
        return False
    metrics = common.cli('teacher-evaluation', 'metrics', evaluation_id)
    common.save(run / 'metrics.json', {k:v for k,v in metrics.items() if not k.endswith('_url')})
    common.cli('teacher-evaluation', 'download-predictions', '--file-name', str(run / 'predictions.jsonl'), evaluation_id)
    common.save(run / 'logs.json', common.cli('teacher-evaluation', 'logs', evaluation_id))
    common.cli('teacher-evaluation', 'download-metadata', '--destination', str(run / 'metadata'), evaluation_id)
    report(run)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['submit', 'watch', 'poll'])
    args = parser.parse_args()
    with (HERE / '.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == 'submit':
            for name in ['dev-1', 'dev-2']:
                submit(name)
            common.save(HERE / 'balance-after.json', common.cli('billing', 'balance'))
            update_spending()
        else:
            while True:
                done = [poll(name) for name in ['dev-1', 'dev-2']]
                if all(done) or args.action == 'poll':
                    break
                time.sleep(30)
            if all(done):
                results = [common.read(HERE / name / 'results.json') for name in ['dev-1', 'dev-2']]
                accuracies = [r['metrics']['overall']['accuracy'] for r in results]
                paired_f1 = [sum(r['metrics'][v]['macro_f1'] for v in ['source', 'retrofit']) / 2 for r in results]
                common.save(HERE / 'summary.json', {'scope': 'development only', 'teacher': 'zai.glm-5.3-low-thinking',
                    'mean_accuracy': sum(accuracies)/2, 'observed_repeat_difference': abs(accuracies[0]-accuracies[1]),
                    'accuracy_runs': accuracies, 'paired_macro_f1_runs': paired_f1,
                    'paired_macro_f1_noise': abs(paired_f1[0]-paired_f1[1]), 'note': 'Two repeats provide a limited observed noise estimate, not a confidence interval.'})


if __name__ == '__main__':
    main()
