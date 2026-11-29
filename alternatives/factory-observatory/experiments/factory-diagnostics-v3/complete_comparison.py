"""Add supplementary comparisons only after the frozen final evaluation is public.

No inference, network requests, selection changes, or decision-gate changes.

Examples (run only after final completion):
  python3 complete_comparison.py --matched-baseline
  python3 complete_comparison.py --teacher-results teacher-final/results.json
  python3 complete_comparison.py --matched-baseline --dry-run

Teacher input contract: status='complete', split='test', normalization='strip_only',
model_name, dataset_sha256 (SHA256 of data/test.jsonl), and predictions containing
all planned {episode_id, input_sha256, prediction, label} rows (480 without a plan). input_sha256 uses
 evaluate.digest(input), matching the local evaluator. Supplied aggregate scores
are ignored; invalid output strings count as errors after edge whitespace trim.
"""
import argparse
from collections import Counter
from copy import deepcopy
import fcntl
import json
from pathlib import Path

import evaluate
import server

IntegrityError = evaluate.IntegrityError


def require_public(result):
    if result.get('split') != 'test' or not server.publication_allowed(result):
        raise IntegrityError('Final comparison is sealed: complete matched evaluation and frozen selection required')


def final_episodes(root):
    """Called only after publication permission, never during pending evaluation."""
    path = root / 'data/test.jsonl'
    manifest = server.read(root / 'data/manifest.json', {})
    expected = manifest.get('hashes', {}).get('data/test.jsonl')
    if not expected or evaluate.file_hash(path) != expected:
        raise IntegrityError('Final dataset differs from the frozen manifest')
    episodes = evaluate.read_jsonl(path)
    if len(episodes) != 480 or len({e['id'] for e in episodes}) != 480:
        raise IntegrityError('Final dataset must contain exactly 480 unique episodes')
    if any(e.get('split') != 'test' or e.get('condition') not in evaluate.LABELS
           or not isinstance(e.get('input'), str) for e in episodes):
        raise IntegrityError('Invalid final episode split, label, or input')
    if Counter(e.get('variant') for e in episodes) != {'source': 240, 'retrofit': 240}:
        raise IntegrityError('Final dataset must contain 240 observations per equipment profile')
    families = {}
    for e in episodes:
        families.setdefault(e['family_id'], []).append(e['variant'])
    if len(families) != 240 or any(sorted(v) != ['retrofit', 'source'] for v in families.values()):
        raise IntegrityError('Final dataset must contain paired independent families')
    episodes = server.planned_final_episodes(episodes, server.read(root / "selection.json", {}))
    return episodes, expected


def metrics_for(episodes, predictions):
    return {variant: evaluate.score(
        [e['condition'] for e in episodes if variant == 'overall' or e['variant'] == variant],
        [predictions[e['id']] for e in episodes if variant == 'overall' or e['variant'] == variant])
        for variant in ('source', 'retrofit', 'overall')}


def matched_baseline(root, selection, episodes):
    path_value, expected = selection.get('training_dataset_path'), selection.get('training_dataset_sha256')
    if not isinstance(path_value, str) or not path_value or not expected:
        raise IntegrityError('Selection must bind the exact student training dataset path and SHA256')
    path = Path(path_value)
    if not path.is_absolute():
        path = root / path
    if evaluate.file_hash(path) != expected:
        raise IntegrityError('Selected training dataset hash mismatch')
    rows = evaluate.read_jsonl(path)
    pairs = []
    for row in rows:
        messages = row.get('messages', [])
        if len(messages) != 2 or [m.get('role') for m in messages] != ['user', 'assistant']:
            raise IntegrityError('Expected the exact two-message student training format')
        text, label = messages[0].get('content'), messages[1].get('content')
        if not isinstance(text, str) or label not in evaluate.LABELS:
            raise IntegrityError('Invalid selected training input or label')
        pairs.append((text, label))
    if not pairs:
        raise IntegrityError('Selected training dataset is empty')
    if {text for text, _ in pairs} & {e['input'] for e in episodes}:
        raise IntegrityError('Selected training data contains a final-test input')
    classifier = evaluate.NaiveBayes(pairs)
    metrics = metrics_for(episodes, {e['id']: classifier.predict(e['input']) for e in episodes})
    provenance = dict(scope='exact_selected_student_training_data', training_rows=len(rows),
                      training_dataset_path=str(path.resolve()), training_dataset_sha256=expected,
                      classifier='unigram_multinomial_nb', alpha=1,
                      tuning='none; fixed evaluator tokenization and hyperparameters')
    return metrics, provenance, path


def teacher_benchmark(payload, episodes, dataset_hash):
    if (payload.get('status') != 'complete' or payload.get('split') != 'test'
            or payload.get('normalization') != 'strip_only'):
        raise IntegrityError('Teacher benchmark must be complete final test with strip_only normalization')
    if payload.get('dataset_sha256') != dataset_hash:
        raise IntegrityError('Teacher benchmark dataset hash mismatch')
    if not isinstance(payload.get('model_name'), str) or not payload['model_name'].strip():
        raise IntegrityError('Teacher model identity is required')
    rows = payload.get('predictions')
    if not isinstance(rows, list) or len(rows) != len(episodes):
        raise IntegrityError('Teacher benchmark must contain every planned prediction')
    by_id = {e['id']: e for e in episodes}
    predictions = {}
    for row in rows:
        episode_id = row.get('episode_id')
        if episode_id not in by_id or episode_id in predictions:
            raise IntegrityError('Teacher prediction has duplicate or unknown episode ID')
        episode = by_id[episode_id]
        if row.get('input_sha256') != evaluate.digest(episode['input']):
            raise IntegrityError('Teacher prediction input hash mismatch')
        if row.get('label') != episode['condition']:
            raise IntegrityError('Teacher reference label mismatch')
        if not isinstance(row.get('prediction'), str):
            raise IntegrityError('Teacher prediction must preserve its raw output string')
        predictions[episode_id] = row['prediction'].strip()
    if set(predictions) != set(by_id):
        raise IntegrityError('Teacher predictions do not cover the entire frozen test')
    return dict(status='complete', split='test', model_name=payload['model_name'],
                normalization='strip_only', dataset_sha256=dataset_hash,
                metrics=metrics_for(episodes, predictions))


def complete_comparison(add_baseline=False, teacher_path=None, dry_run=False):
    if not add_baseline and teacher_path is None:
        raise IntegrityError('Choose --matched-baseline and/or --teacher-results')
    root = server.ROOT
    result_path = root / 'evaluation/results.json'
    original = server.read(result_path, {})
    require_public(original)  # Must precede every read of final examples or teacher rows.
    selection = server.read(root / 'selection.json', {})
    episodes, dataset_hash = final_episodes(root)
    result = deepcopy(original)
    provenance = result.setdefault('supplementary_comparisons', {})
    training_path = None
    if add_baseline:
        metrics, binding, training_path = matched_baseline(root, selection, episodes)
        baselines = result.setdefault('simple_baselines', {})
        # Preserve the evaluator's original baseline and explicitly identify its weaker dataset.
        if 'train_only_unigram_nb' in baselines:
            provenance['train_only_unigram_nb'] = {'scope': 'seed_only', 'training_dataset_path': 'dataset/train.jsonl'}
        baselines['matched_training_unigram_nb'] = metrics
        provenance['matched_training_unigram_nb'] = binding
    teacher_hash = None
    if teacher_path is not None:
        teacher_path = Path(teacher_path)
        teacher_hash = evaluate.file_hash(teacher_path)
        result['teacher'] = teacher_benchmark(server.read(teacher_path, {}), episodes, dataset_hash)
        result['teacher']['source_results_sha256'] = teacher_hash
    provenance['helper_sha256'] = evaluate.file_hash(Path(__file__))
    # Refuse stale writes if any bound source changed during computation.
    current = server.read(result_path, {})
    require_public(current)
    if current != original or server.read(root / 'selection.json', {}) != selection:
        raise IntegrityError('Evaluation or frozen selection changed during completion')
    if evaluate.file_hash(root / 'data/test.jsonl') != dataset_hash:
        raise IntegrityError('Final dataset changed during completion')
    if training_path and evaluate.file_hash(training_path) != selection['training_dataset_sha256']:
        raise IntegrityError('Selected training dataset changed during completion')
    if teacher_path is not None and evaluate.file_hash(teacher_path) != teacher_hash:
        raise IntegrityError('Teacher results changed during completion')
    if not dry_run:
        server.write(result_path, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--matched-baseline', action='store_true')
    parser.add_argument('--teacher-results', type=Path)
    parser.add_argument('--dry-run', action='store_true', help='Validate and compute without writing results')
    args = parser.parse_args()
    if not args.matched_baseline and args.teacher_results is None:
        parser.error('Choose --matched-baseline and/or --teacher-results')
    try:
        # Coordinate with the existing evaluator and other completion invocations.
        lock_path = server.ROOT / 'evaluation/test/.run.lock'
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = complete_comparison(args.matched_baseline, args.teacher_results, args.dry_run)
        print(json.dumps(dict(status='validated' if args.dry_run else 'updated',
                              matched_baseline='matched_training_unigram_nb' in result.get('simple_baselines', {}),
                              teacher=result.get('teacher', {}).get('status', 'pending'),
                              selection_and_gates='unchanged')))
        return 0
    except (IntegrityError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps(dict(status='refused', error=str(error))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
