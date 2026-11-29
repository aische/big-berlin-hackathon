"""Write a judge-readable report only from a completed, publication-approved comparison.

Run from this directory after complete_comparison.py has added the matched-data NB
and complete aligned teacher benchmark. No inference, network, selection, or gate changes.
Optional --account-ledger accepts {actual_debit_usd:number, scope:string, as_of:string};
training/spending.json is reported separately as reserved quote totals, never actual debit.
"""
import argparse
import json
import math
from pathlib import Path

import evaluate
import server

IntegrityError = evaluate.IntegrityError


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def text(value):
    return str(value).replace('\n', ' ').replace('|', '\\|').replace('`', "'")


def percent(value):
    return f'{100*value:.1f}%' if number(value) else 'Not recorded'


def decimal(value):
    return f'{value:.3f}' if number(value) else 'Not recorded'


def validate(result, selection, lineage):
    if result.get('split') != 'test' or not server.publication_allowed(result):
        raise IntegrityError('Final results remain sealed or do not match frozen development selection')
    if result.get('verdict') not in ('GO', 'NO_GO', 'INCONCLUSIVE'):
        raise IntegrityError('A recorded final decision is required')
    for key in ('base_sha256', 'adapter_sha256', 'training_dataset_sha256', 'dataset_manifest_sha256', 'system_prompt_sha256', 'policy_sha256'):
        value = selection.get(key, '')
        if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
            raise IntegrityError('Complete artifact fingerprints are required for the final report')
    teacher = result.get('teacher', {})
    if teacher.get('status') != 'complete' or teacher.get('split') != 'test' or teacher.get('normalization') != 'strip_only':
        raise IntegrityError('Complete aligned final teacher comparison required')
    baseline = result.get('simple_baselines', {}).get('matched_training_unigram_nb', {})
    binding = result.get('supplementary_comparisons', {}).get('matched_training_unigram_nb', {})
    if (not selection.get('training_dataset_sha256')
            or binding.get('training_dataset_sha256') != selection['training_dataset_sha256']
            or binding.get('scope') != 'exact_selected_student_training_data'):
        raise IntegrityError('Matched-training baseline must bind the selected student training data')
    n = server.evaluation_counts(selection)[0]
    cells = [(result.get('metrics', {}).get(k, {}), n) for k in evaluate.CELLS]
    cells += [(teacher.get('metrics', {}).get(k, {}), n) for k, n in (('source', n), ('retrofit', n), ('overall', 2*n))]
    cells += [(baseline.get(k, {}), n) for k in ('source', 'retrofit')]
    for metric, n in cells:
        if metric.get('n') != n or any(not number(metric.get(k)) or not 0 <= metric[k] <= 1 for k in ('accuracy', 'macro_f1')):
            raise IntegrityError('Missing, incomplete, or invalid final comparison metrics')
    if lineage.get('hashes', {}).get('train.jsonl') != selection['training_dataset_sha256']:
        raise IntegrityError('Training lineage is not bound to the selected training file')
    counts = [lineage.get(k) for k in ('train_rows', 'simulator_rows', 'teacher_accepted_rows')]
    if any(not isinstance(n, int) or isinstance(n, bool) or n < 0 for n in counts) or counts[0] != counts[1]+counts[2]:
        raise IntegrityError('Audited training row counts are missing or inconsistent')
    if binding.get('training_rows') != counts[0]:
        raise IntegrityError('Training lineage count differs from the matched-data baseline')
    if not result.get('gates') or result.get('shift_claim', {}).get('verdict') not in ('SUPPORTED', 'NOT_DEMONSTRATED'):
        raise IntegrityError('Predeclared gates and separate shift decision must be recorded')


def render(result, selection, lineage, spending, ledger=None):
    """Pure renderer; callers must validate publication and provenance first."""
    model = text(selection.get('selected_model', selection.get('candidate', 'Selected student')))
    metrics, teacher = result['metrics'], result['teacher']
    n, views = server.evaluation_counts(selection)
    scope = 'time-limited balanced final subset, declared before final inference' if selection.get('evaluation_plan') else 'full frozen final test'
    lines = ['# Factory Observatory — final comparison', '',
             f"**Predeclared result: {text(result['verdict'])}.** Selected model: **{model}**.", '',
             f"**Equipment-shift claim: {text(result['shift_claim']['verdict'])}.** This is a separate decision: passing the recovery gates alone does not establish a demonstrated equipment-shift effect.", '',
             f'The model diagnoses six conditions from timestamped simulated machine events and grounded maintenance notes. These measurements cover {n} held-out physical families, each rendered as original and updated equipment logs ({views} observations): {scope}. Model selection used development data only.', '',
             '## Before and after training', '',
             '| Model | Equipment | Accuracy | Macro F1 | Valid output | n |',
             '|---|---|---:|---:|---:|---:|']
    for key, label, profile in [('base_source','Before training','Original'),('base_retrofit','Before training','Updated'),
                                ('tuned_source','After training','Original'),('tuned_retrofit','After training','Updated')]:
        m = metrics[key]
        lines.append(f"| {label} | {profile} | {percent(m['accuracy'])} | {decimal(m['macro_f1'])} | {percent(m.get('valid_rate'))} | {m['n']} |")
    bootstrap = result.get('paired_target_gain', {})
    interval = bootstrap.get('ci95')
    ci = f"[{decimal(interval[0])}, {decimal(interval[1])}]" if isinstance(interval, list) and len(interval) == 2 else 'Not recorded'
    lines += ['', f"Updated-equipment macro-F1 gain: **{decimal(bootstrap.get('estimate'))}**; paired family bootstrap 95% interval: **{ci}**. Resampling uses physical families, not independent paired text variants.", '',
              '## Teacher and conventional controls', '',
              f"Teacher: **{text(teacher.get('model_name', 'Recorded teacher'))}**. Teacher and student use the same final observations and exact labels; only outer whitespace is trimmed. Invalid strings remain errors.", '',
              '| Model / control | Original accuracy | Original F1 | Updated accuracy | Updated F1 |',
              '|---|---:|---:|---:|---:|']
    rows = [(model, {'source': metrics['tuned_source'], 'retrofit': metrics['tuned_retrofit']}),
            (text(teacher.get('model_name', 'Teacher')), teacher['metrics'])]
    names = {'matched_training_unigram_nb':'Unigram NB — exact student training data',
             'train_only_unigram_nb':'Unigram NB — seed-only reference',
             'seed_only_unigram_nb':'Unigram NB — seed-only reference',
             'context_blind_keywords':'Context-blind keyword rules'}
    rows += [(names[k], value) for k, value in result.get('simple_baselines', {}).items() if k in names]
    for label, values in rows:
        source, target = values.get('source', {}), values.get('retrofit', {})
        lines.append(f"| {label} | {percent(source.get('accuracy'))} | {decimal(source.get('macro_f1'))} | {percent(target.get('accuracy'))} | {decimal(target.get('macro_f1'))} |")
    lines += ['', 'The matched-data NB receives exactly the selected student training rows. The seed-only and context-blind controls are weaker references. A conventional baseline may outperform the student; these results do not establish universal ML superiority.', '',
              '## Decision gates', '', '| Predeclared gate | Observed | Threshold | Passed |', '|---|---:|---:|---|']
    for gate in result['gates']:
        lines.append(f"| {text(gate['name']).replace('_',' ')} | {decimal(gate.get('value'))} | {decimal(gate.get('threshold'))} | {'Yes' if gate.get('passed') is True else 'No'} |")
    lines += ['', 'The verdict and shift decision above are copied from the frozen evaluator; this report does not replace or relax its gates.', '',
              '## Training and artifact provenance', '',
              f"Both candidates trained on **{lineage['train_rows']:,} rows**: **{lineage['simulator_rows']:,} simulator-supervised seeds** plus **{lineage['teacher_accepted_rows']:,} accepted teacher labels**. Teacher disagreements were rejected, not silently replaced with simulator labels. The simulator supplies evidence and an independent reference; reference labels are excluded from model input.", '',
              'Selection and artifact hashes below come from the frozen local selection.json receipt; its hash and public training provenance are in the [public run receipt](training/PUBLIC_RUN_RECEIPT.json). Local base and tuned inference use the same selected base checkpoint; the adapter is enabled only for the tuned arm.', '',
              '| Artifact | SHA256 |', '|---|---|']
    for key, label in [('base_sha256', 'Selected base'), ('adapter_sha256', 'Selected adapter'),
                       ('training_dataset_sha256', 'Exact student training JSONL'), ('dataset_manifest_sha256', 'Frozen benchmark manifest'),
                       ('system_prompt_sha256', 'Task prompt'), ('policy_sha256', 'Predeclared evaluation policy')]:
        lines.append(f"| {label} | `{text(selection.get(key, 'Not recorded'))}` |")
    lines += ['', f"Base artifact: `{text(Path(selection.get('base_path', 'Not recorded')).name)}`. Adapter artifact: `{text(Path(selection.get('adapter_path', 'Not recorded')).name)}`.",
              f"Teacher result SHA256: `{text(teacher.get('source_results_sha256', 'Not recorded'))}`.", '',
              '## Cost accounting', '']
    if number(spending.get('spent_usd')):
        lines.append(f"Recorded quote reservations: **${spending['spent_usd']:.6f}**. These are conservative submitted-job reservations, **not measured account debit**.")
    else:
        lines.append('Quote reservation total: not recorded in the available ledger.')
    if ledger and number(ledger.get('actual_debit_usd')) and ledger['actual_debit_usd'] >= 0 and ledger.get('scope'):
        lines.append(f"Measured account debit: **${ledger['actual_debit_usd']:.6f}**. Scope: {text(ledger['scope'])}. As of: {text(ledger.get('as_of', ledger.get('timestamp', 'not recorded')))}.")
    else:
        lines.append('Measured account debit: not supplied to this report. No quote is relabeled as an actual charge.')
    lines.append('Account movement can lag billing or reflect credits; an unresolved teacher debit does not establish that teacher operations were free.')
    lines += ['', '## Limits and reproducibility', '',
              '- This is invented, balanced simulation, not validated factory reliability or real-site transfer.',
              '- V3 corrects rendering leakage in the same physical holdout; it is not a fresh independent physical test. The earlier partial final pilot was stopped without inspecting final outcomes.',
              '- Source and updated views share physical mechanisms and rendering templates. A contextual parser can implement this closed-world oracle.',
              '- Outputs are labels only. Displayed evidence comes from the simulator, not generated model reasoning.',
              '- Samples are illustrative inputs, not selected proof of performance. See [samples](SAMPLES.md), [method and launch instructions](README.md), and [training lineage](training/TRAINING_LINEAGE.md).', '',
              'From this experiment directory, after the frozen final evaluation has completed:', '', '```sh',
              'python3 complete_comparison.py --matched-baseline --teacher-results teacher-final/results.json',
              'python3 write_results.py',
              'python3 run_demo.py', '```', '',
              'The report writer refuses pending or mismatched comparisons and requires both the aligned teacher and matched-training NB. The launcher checks the frozen selection and artifact hashes. Local-only artifact receipts and results must be present to reproduce this report.', '']
    return '\n'.join(lines)


def write_report(account_ledger=None, output=None):
    root = server.ROOT
    result_path = root / 'evaluation/results.json'
    result = server.read(result_path, {})
    if result.get('split') != 'test' or not server.publication_allowed(result):
        raise IntegrityError('Final report stays sealed until publication is allowed')
    selection = server.read(root / 'selection.json', {})
    lineage = server.read(root / 'training/candidates/dataset-manifest.json', {})
    validate(result, selection, lineage)
    manifest = server.read(root / 'data/manifest.json', {})
    if result['teacher'].get('dataset_sha256') != manifest.get('hashes', {}).get('data/test.jsonl'):
        raise IntegrityError('Teacher comparison must match the current frozen final dataset')
    spending = server.read(root / 'training/spending.json', {})
    if account_ledger is None and (root / 'training/account-ledger.json').exists():
        account_ledger = root / 'training/account-ledger.json'
    ledger = server.read(Path(account_ledger), {}) if account_ledger else None
    if account_ledger and (not ledger or not number(ledger.get('actual_debit_usd')) or ledger['actual_debit_usd'] < 0 or not ledger.get('scope')):
        raise IntegrityError('Account ledger requires explicit nonnegative actual_debit_usd and scope')
    report = render(result, selection, lineage, spending, ledger)
    if server.read(result_path, {}) != result or server.read(root / 'selection.json', {}) != selection or not server.publication_allowed(result):
        raise IntegrityError('Final results or selection changed while writing the report')
    path = Path(output) if output else root / 'RESULTS.md'
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(report)
    temporary.replace(path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--account-ledger', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    try:
        path = write_report(args.account_ledger, args.output)
        print(json.dumps({'status': 'written', 'path': str(path)}))
        return 0
    except (IntegrityError, OSError, KeyError, TypeError, ValueError) as error:
        print(json.dumps({'status': 'refused', 'error': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
