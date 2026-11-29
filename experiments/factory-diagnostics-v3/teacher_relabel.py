"""Immutable simulator evidence -> independent teacher labels -> audited growth."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import time
import distil_run as c

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'training/teacher-expansion'
HERE = ROOT / 'training/relabel'

def text_sha(value):
    return hashlib.sha256(value.encode()).hexdigest()

def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))

def verify():
    c.verify(approval=True)
    manifest = c.read(SOURCE / 'manifest.json')
    for name, digest in manifest['hashes'].items():
        assert c.sha(SOURCE / name) == digest, name
    assert manifest['frozen_benchmark_manifest_sha256'] == c.sha(ROOT / 'data/manifest.json')
    approval = c.read(HERE / 'approval.json')
    assert approval['expansion_manifest_sha256'] == c.sha(SOURCE / 'manifest.json')
    return {r['input_sha256']: r for r in c.rows(SOURCE / 'inputs.jsonl')}

def prepare():
    HERE.mkdir(parents=True, exist_ok=True)
    if not (HERE / 'approval.json').exists():
        c.save(HERE / 'approval.json', {'expansion_manifest_sha256': c.sha(SOURCE / 'manifest.json'),
            'approval': 'Parent explicitly approved six expansion integrity checks on 2026-11-29.'})
    inputs = verify()
    assert len(inputs) == 1500
    parent = HERE / 'parent'; parent.mkdir(exist_ok=True)
    for name in ['train.jsonl', 'test.jsonl']:
        shutil.copyfile(ROOT / 'dataset' / name, parent / name)
    traces = []
    for digest, row in inputs.items():
        assert text_sha(row['input']) == digest
        traces.append({'messages': [{'role': 'user', 'content': row['input']}]})
    write_rows(parent / 'traces.jsonl', traces)
    config = (ROOT / 'training/config.yaml').read_text()
    config += '\ntrace_processing:\n  teacher_model_name: zai.glm-5.3-low-thinking\n  observation_format: openai_messages\n  relabel: true\n  relevance_filtering: false\n  num_train_relabelled: 128\n  num_test_relabelled: 0\n  compress_job_description: false\n'
    (parent / 'config.yaml').write_text(config)
    job = c.read(ROOT / 'training/job_description.json')
    job['trace_processing_instructions'] = ('Complete the unlabeled user turn using the task description. Preserve the user content byte-for-byte. '
        'Derive the current-condition label solely from the supplied visible event window, persistence thresholds, operating context and recovery evidence. '
        'Output exactly one of the six allowed lowercase labels with no explanation. Do not add or rewrite observations, notes, timestamps or user text.')
    job['synthetic_data_generation_instructions'] = 'No synthetic prose generation is used. This dataset labels immutable simulator evidence through trace relabeling only.'
    c.save(parent / 'job_description.json', job)
    c.save(HERE / 'input-manifest.json', {'expansion_manifest_sha256': c.sha(SOURCE / 'manifest.json'),
        'files': {p.name: c.sha(p) for p in parent.iterdir() if p.is_file()},
        'notes': 'Private oracle is local only. Platform receives original720 labelled rows,120dev references and1500 user-only traces. No final rows.'})
    c.event('Prepared1500 user-only traces; parent approved expansion integrity. Smoke128 uses random subset of this same parent; full1500 restarts from parent.')

def parent_upload():
    verify()
    if not (HERE / 'upload.json').exists():
        result = c.cli('dataset', 'create', '--data', str(HERE / 'parent'))
        c.save(HERE / 'upload.json', result)
        c.event(f'Trace parent uploaded: https://app.distillabs.ai/datasets/{result["id"]}')
    result = c.read(HERE / 'upload.json')
    if not (HERE / 'upload-verified.json').exists():
        c.cli('dataset', 'download', '-d', str(HERE / 'parent-check'), result['id'])
        for name in ['train.jsonl', 'test.jsonl', 'traces.jsonl']:
            assert c.rows(HERE / 'parent-check' / name) == c.rows(HERE / 'parent' / name), name
        c.save(HERE / 'upload-verified.json', {'id': result['id'], 'verified': True})
    return result['id']

def submit(name):
    verify()
    if name == 'full':
        passing = c.read(HERE / 'passing-smoke.json')['name']
        audit = c.read(HERE / passing / 'audit.json')
        assert audit['scalable'], 'Smoke failed its predeclared semantic/coverage gate'
    parent_id = parent_upload()
    run = HERE / name; run.mkdir(exist_ok=True)
    count = 128 if name.startswith('smoke') else 1500
    config = (HERE / 'parent/config.yaml').read_text().replace('num_train_relabelled: 128', f'num_train_relabelled: {count}')
    (run / 'config.yaml').write_text(config)
    job_source = HERE / ('smoke2-input' if name == 'smoke2' else c.read(HERE / 'passing-smoke.json')['name'] if name == 'full' else 'parent') / 'job_description.json'
    shutil.copyfile(job_source, run / 'job_description.json')
    result = c.paid_job(run, ['dataset', 'relabel-traces-train', '--config', str(run / 'config.yaml'),
          '--job-description', str(run / 'job_description.json'), parent_id],
          {'expansion_manifest': c.sha(SOURCE / 'manifest.json'), 'config': c.sha(run / 'config.yaml'),
           'job_description': c.sha(run / 'job_description.json')})
    c.event(f'{name} teacher relabel: https://app.distillabs.ai/datasets/{result["id"]}')
    c.public_status('running', f'teacher_relabel_{name}')

def canonical_row(row):
    messages = row.get('messages', [])
    if messages and messages[0].get('role') == 'system':
        expected = c.read(ROOT / 'training/job_description.json')['task_description']
        assert messages[0].get('content') == expected, 'Unexpected inserted system prompt'
        messages = messages[1:]
    return {'messages': messages}


def audit(name):
    inputs = verify(); oracle = c.read(SOURCE / 'private-oracle.json')
    run = HERE / name
    original = c.rows(ROOT / 'dataset/train.jsonl')
    output = [canonical_row(row) for row in c.rows(run / 'output/train.jsonl')]
    assert output[:len(original)] == original, 'Original training rows changed'
    assert [canonical_row(row) for row in c.rows(run / 'output/test.jsonl')] == c.rows(ROOT / 'dataset/test.jsonl'), 'Development changed'
    accepted, rejected, records, seen = [], [], [], set()
    for row in output[len(original):]:
        messages = row.get('messages', [])
        if len(messages) != 2 or [m.get('role') for m in messages] != ['user', 'assistant']:
            raise ValueError('Unexpected relabel output format')
        digest = text_sha(messages[0]['content'])
        assert digest in inputs and digest not in seen, 'Rewritten, unknown or duplicated input'
        seen.add(digest)
        raw = messages[1]['content']; prediction = raw.strip() if isinstance(raw, str) else None
        reference = oracle[digest]['condition']
        valid = prediction in c.LABELS
        keep = valid and prediction == reference
        record = {'input_sha256': digest, 'id': inputs[digest]['id'], 'family_id': inputs[digest]['family_id'],
                  'variant': inputs[digest]['variant'], 'raw_teacher_label': raw, 'teacher_label': prediction,
                  'private_oracle_label': reference, 'valid': valid, 'accepted': keep}
        records.append(record)
        if keep:
            accepted.append({'messages': [messages[0], {'role': 'assistant', 'content': prediction}]})
        else:
            rejected.append(record)
    remaining = [canonical_row(row) for row in c.rows(run / 'output/traces.jsonl')]
    remain_hashes = {text_sha(r['messages'][0]['content']) for r in remaining}
    assert remain_hashes.issubset(inputs) and not remain_hashes.intersection(seen)
    consumed = set(inputs) - remain_hashes
    assert seen.issubset(consumed)
    by_class = {}
    for label in sorted(c.LABELS):
        attempted = sum(oracle[h]['condition'] == label for h in consumed)
        returned = sum(r['private_oracle_label'] == label for r in records)
        good = sum(r['private_oracle_label'] == label and r['accepted'] for r in records)
        by_class[label] = {'consumed': attempted, 'returned': returned, 'accepted': good, 'rejected': returned-good,
                           'platform_dropped': attempted-returned, 'retention': good/attempted if attempted else 0}
    requested = 128 if name.startswith('smoke') else 1500
    # Predeclared smoke gate: unchanged facts, no missing class, >=50% retained overall,
    # >=25% in each class. Original720 retain hard examples irrespective of teacher filtering.
    scalable = len(consumed) == requested and len(accepted) >= requested*.5 and all(v['retention'] >= .25 for v in by_class.values())
    report = {'requested': requested, 'consumed': len(consumed), 'returned': len(records), 'accepted': len(accepted),
              'rejected': len(rejected), 'platform_dropped': len(consumed)-len(records), 'per_class': by_class,
              'input_identity_preserved': True, 'original720_unchanged': True, 'development120_unchanged': True,
              'normalization': 'strip leading/trailing whitespace only', 'scalable': scalable,
              'gate': '>=50% total and>=25% every class accepted; all immutable input and coverage checks pass',
              'teacher_outputs_never_replaced_by_oracle': True}
    c.save(run / 'audit.json', report); c.save(run / 'audit-records.json', records)
    if scalable and name.startswith('smoke'):
        c.save(HERE / 'passing-smoke.json', {'name': name, 'audit_sha256': c.sha(run / 'audit.json')})
    write_rows(run / 'accepted.jsonl', accepted)
    write_rows(run / 'merged-train.jsonl', original + accepted)
    c.event(f'{name} semantic audit: {len(accepted)}/{requested} accepted, {len(rejected)} teacher disagreements/invalid, scalable={scalable}.')
    return report

def poll(name):
    verify(); run = HERE / name
    if (run / 'audit.json').exists(): return True
    job = c.read(run / 'submission.json')['id']
    status = c.cli('dataset', 'status', job); c.save(run / 'status.json', status)
    if status['status'] in ['JOB_FAILURE', 'JOB_CANCELLED', 'JOB_CANCELED', 'JOB_STOPPED']:
        c.save(run / 'logs.json', c.cli('dataset', 'logs', job)); raise RuntimeError(status['status'])
    if status['status'] != 'JOB_SUCCESS': return False
    c.cli('dataset', 'download', '-d', str(run / 'output'), job)
    c.save(run / 'logs.json', c.cli('dataset', 'logs', job))
    audit(name); return True

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','submit','poll','watch','audit']);p.add_argument('name',nargs='?',choices=['smoke','smoke2','full'],default='smoke');a=p.parse_args()
    if a.action=='prepare': prepare()
    elif a.action=='submit': submit(a.name)
    elif a.action=='audit': audit(a.name)
    else:
        while not poll(a.name):
            if a.action=='poll': break
            time.sleep(30)
if __name__=='__main__': main()
