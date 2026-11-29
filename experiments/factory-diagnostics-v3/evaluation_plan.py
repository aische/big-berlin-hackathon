"""Predeclare a balanced time-limited final subset before any final inference."""
from collections import Counter, defaultdict
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate_selection_plan(selection, episodes=None):
    plan = selection.get('evaluation_plan')
    if plan is None:
        return {'scope': 'full_final_test', 'n_views': 480, 'n_per_variant': 240, 'episode_ids': None}
    if (not isinstance(plan, dict) or plan.get('frozen') is not True
            or selection.get('evaluation_plan_sha256') != digest(plan)):
        raise ValueError('Final evaluation plan is not frozen or its hash differs')
    expected_hash = hashlib.sha256((ROOT / 'data/manifest.json').read_bytes()).hexdigest()
    if plan.get('dataset_manifest_sha256') != expected_hash:
        raise ValueError('Final plan does not match the frozen benchmark manifest')
    ids, families = plan.get('episode_ids', []), plan.get('family_ids', [])
    n = plan.get('n_per_variant')
    if (not isinstance(n, int) or isinstance(n, bool) or n < 6 or n % 6
            or plan.get('n_views') != 2*n or len(ids) != 2*n or len(set(ids)) != 2*n
            or len(families) != n or len(set(families)) != n):
        raise ValueError('Final plan counts or identifiers are invalid')
    if episodes is not None:
        by_id = {e['id']: e for e in episodes}
        if not set(ids) <= set(by_id):
            raise ValueError('Final plan contains unknown observations')
        rows = [by_id[i] for i in ids]
        groups = defaultdict(list)
        for row in rows:
            if row['split'] != 'test':
                raise ValueError('Final plan must use held-out observations only')
            groups[row['family_id']].append(row)
        if set(groups) != set(families):
            raise ValueError('Final plan family mapping differs')
        for pair in groups.values():
            if len(pair) != 2 or {e['variant'] for e in pair} != {'source', 'retrofit'}:
                raise ValueError('Final plan must retain both views of each family')
            if len({e['condition'] for e in pair}) != 1:
                raise ValueError('Paired reference labels differ')
        counts = Counter(pair[0]['condition'] for pair in groups.values())
        if len(counts) != 6 or set(counts.values()) != {n//6}:
            raise ValueError('Final plan is not balanced across all six classes')
    return plan


def main():
    if (ROOT / 'selection.json').exists() or any((ROOT / 'evaluation/test').glob('*/predictions.jsonl')):
        raise SystemExit('Cannot change the final scope after selection or final inference')
    rows = [json.loads(line) for line in (ROOT / 'data/test.jsonl').read_text().splitlines()]
    groups = defaultdict(list)
    for e in rows:
        if e['variant'] == 'source':
            groups[e['condition']].append(e['family_id'])
    seed = 'factory-deadline-2026-11-29-v1'
    chosen = set()
    for label in sorted(groups):
        ranked = sorted(groups[label], key=lambda family: hashlib.sha256((seed+'|'+family).encode()).hexdigest())
        chosen.update(ranked[:20])
    plan = {
        'version': 1, 'frozen': True, 'scope': 'balanced_final_subset',
        'frozen_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'reason': 'User imposed a less-than-30-minute completion and video deadline before final inference.',
        'selection_method': 'Lowest SHA256(seed|family_id) within each reference class; 20 families per class; both views retained.',
        'seed': seed, 'n_views': 240, 'n_per_variant': 120,
        'full_benchmark_views': 480, 'full_benchmark_families': 240,
        'family_ids': sorted(chosen), 'episode_ids': sorted(e['id'] for e in rows if e['family_id'] in chosen),
        'dataset_manifest_sha256': hashlib.sha256((ROOT / 'data/manifest.json').read_bytes()).hexdigest(),
        'final_outcomes_used': False,
    }
    validate_selection_plan({'evaluation_plan': plan, 'evaluation_plan_sha256': digest(plan)}, rows)
    with (ROOT / 'evaluation-plan.json').open('x') as f:
        f.write(json.dumps(plan, indent=2)+'\n')
    print(json.dumps({'scope': plan['scope'], 'families': len(chosen), 'views_per_model': 240, 'plan_sha256': digest(plan)}))


if __name__ == '__main__':
    main()
