"""Freeze a local development-only choice before any confirmatory inference."""
import argparse
import json
from pathlib import Path
import time

import evaluate
import server
from evaluation_plan import validate_selection_plan

ROOT = Path(__file__).resolve().parent
CANDIDATES = {'qwen06b': ('Qwen3-0.6B', .6), 'qwen4b': ('Qwen3-4B-Instruct-2507', 4)}


def assess(name, result):
    if result.get('split') != 'dev':
        raise ValueError('Selection may read development results only')
    metrics = result.get('metrics', {})
    if result.get('errors') or any(metrics.get(cell, {}).get('n') != 60 for cell in evaluate.CELLS):
        raise ValueError('Each candidate needs all 120 local development views for both base and tuned')
    source, target = metrics['tuned_source'], metrics['tuned_retrofit']
    gates = {
        'validity': min(source['valid_rate'], target['valid_rate']) >= .99,
        'target_macro_f1': target['macro_f1'] >= .80,
        'all_fault_recalls': all(target['per_class'][c]['recall'] >= .80 for c in evaluate.FAULTS),
        'normal_false_alarms': target['normal_false_alarm_rate'] <= .10,
        'source_retention': metrics['base_source']['macro_f1'] - source['macro_f1'] <= .05,
    }
    latencies = sorted(r['latency_ms'] for r in result['predictions'] if r['model'] == 'tuned')
    return {'candidate': name, 'model_name': CANDIDATES[name][0], 'parameters_b': CANDIDATES[name][1],
            'qualified': all(gates.values()), 'gates': gates,
            'mean_variant_macro_f1': (source['macro_f1'] + target['macro_f1']) / 2,
            'median_latency_ms': latencies[len(latencies)//2], 'metrics': metrics}


def choose(candidates, tolerance):
    qualified = [c for c in candidates if c['qualified']]
    if not qualified:
        return None
    best = max(c['mean_variant_macro_f1'] for c in qualified)
    tied = [c for c in qualified if c['mean_variant_macro_f1'] >= best - tolerance]
    return min(tied, key=lambda c: (c['parameters_b'], c['median_latency_ms']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-4b', type=Path, default=ROOT.parent / 'factory-diagnostics/deployment/Qwen3-4B-Instruct-2507-Q8_0.gguf')
    parser.add_argument('--base-06b', type=Path, default=ROOT / 'deployment/Qwen3-0.6B-Q8_0.gguf')
    parser.add_argument('--training-data', type=Path, required=True, help='The exact shared validated training JSONL')
    args = parser.parse_args()
    if (ROOT / 'selection.json').exists():
        raise SystemExit('Selection already frozen; it cannot be silently replaced')
    teacher = server.read(ROOT / 'teacher-checks/summary.json', {})
    if teacher.get('scope') != 'development only' or len(teacher.get('paired_macro_f1_runs', [])) != 2:
        raise SystemExit('Both corrected teacher development checks must be complete')
    tolerance = max(.02, teacher['paired_macro_f1_noise'])
    candidates, sources = [], {}
    for name in CANDIDATES:
        path = ROOT / 'evaluation/dev' / name / 'results.json'
        candidates.append(assess(name, server.read(path, {})))
        sources[name] = evaluate.file_hash(path)
    selected = choose(candidates, tolerance)
    report = {'scope': 'development only', 'candidates': candidates, 'tolerance': tolerance,
              'teacher': teacher, 'development_result_sha256': sources,
              'selected': selected['candidate'] if selected else None}
    server.write(ROOT / 'training/local-selection-report.json', report)
    if selected is None:
        print('NO QUALIFIED MODEL: development gates failed; no final-test selection frozen.')
        return 2
    name = selected['candidate']
    base = args.base_06b if name == 'qwen06b' else args.base_4b
    adapter = ROOT / 'deployment' / name / 'factory-diagnostics-lora-f16.gguf'
    receipt = {'version': 3, 'frozen': True, 'selection_scope': 'development_only',
               'frozen_at': time.time(), 'candidate': name, 'selected_model': selected['model_name'],
               'base_path': str(base.resolve()), 'adapter_path': str(adapter.resolve()),
               'base_sha256': evaluate.file_hash(base), 'adapter_sha256': evaluate.file_hash(adapter),
               'dataset_manifest_sha256': evaluate.file_hash(ROOT / 'data/manifest.json'),
               'system_prompt_sha256': evaluate.digest(server.system_prompt()),
               'policy_sha256': evaluate.file_hash(ROOT / 'policy.json'),
               'training_dataset_path': str(args.training_data.resolve()),
               'training_dataset_sha256': evaluate.file_hash(args.training_data),
               'selection_report_sha256': evaluate.file_hash(ROOT / 'training/local-selection-report.json'),
               'development_result_sha256': sources,
               'decoding': {'temperature': 0, 'seed': 29112026, 'max_tokens': 64, 'enable_thinking': False},
               'reason': 'Qualified development performance; smaller model preferred within predeclared tolerance.'}
    plan = server.read(ROOT / 'evaluation-plan.json')
    if plan is not None:
        receipt['evaluation_plan'] = plan
        receipt['evaluation_plan_sha256'] = evaluate.digest(plan)
        validate_selection_plan(receipt)
    # Exclusive create prevents an accidental second candidate selection.
    with (ROOT / 'selection.json').open('x') as f:
        f.write(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'selected_model': receipt['selected_model'], 'qualified': True, 'scope': 'development only'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
