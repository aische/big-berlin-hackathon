"""Freeze a small, source-grouped manufacturing QA experiment before inference."""
import collections
import hashlib
import json
import random
import re
from pathlib import Path

import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parent
SEED = 20261128


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def normalized(text):
    return ' '.join(re.findall(r'\w+', text.lower()))


def shingles(text):
    words = normalized(text).split()
    return {tuple(words[i:i+4]) for i in range(len(words)-3)}


def too_similar(a, b, threshold=0.65):
    return bool(a | b) and len(a & b) / len(a | b) >= threshold


def parse_question(question):
    stem, choices = question.split('Options:', 1)
    parts = re.split(r'(?:^|\s)([A-E])\.\s', choices.strip())
    if parts[0] or parts[1::2] != list('ABCDE'):
        raise ValueError('Expected exactly A-E options')
    options = dict(zip(parts[1::2], parts[2::2]))
    if len({normalized(v) for v in options.values()}) != 5:
        raise ValueError('Duplicate choice text makes label matching ambiguous')
    # Cross-option references require semantic rewriting when choices move.
    # Exclude them; keep physical sensor names such as 'muting sensors A and B'.
    for text in [stem, *options.values()]:
        if re.search(r'\b(?:all|none) of the above\b|\boptions? [A-E]\b|^\s*(?:both|either|neither)\s+[A-E]\s+(?:and|or)\s+[A-E]\b', text, re.I):
            raise ValueError('Option refers to another option')
    return stem.strip(), options


def mutate(question, answer, key):
    stem, choices = parse_question(question)
    order = list('ABCDE')
    random.Random(SEED + int(key[:12], 16)).shuffle(order)
    # Identity is valid but avoid it so every row exercises remapping.
    if order == list('ABCDE'):
        order = order[1:] + order[:1]
    mapping = {old: new for new, old in zip('ABCDE', order)}
    text = stem + '\nOptions:\n' + '\n'.join(f'{new}. {choices[old].strip()}' for new, old in zip('ABCDE', order))
    return text, ','.join(sorted(mapping[a] for a in answer)), mapping


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def main():
    if (ROOT / 'manifest.json').exists():
        raise SystemExit('Already frozen; use a new experiment directory for another split.')
    rows, exclusions = [], collections.Counter()
    for split in ['train', 'test']:
        for index, raw in enumerate(pq.read_table(ROOT / 'data/raw' / f'{split}.parquet').to_pylist()):
            if len(raw['documents']) != 1:
                exclusions['multiple_excerpts'] += 1
                continue
            doc = raw['documents'][0]
            if len(doc) > 3500 or len(raw['question']) > 1800:
                exclusions['too_long'] += 1
                continue
            try:
                stem, _ = parse_question(raw['question'])
                assert raw['answer'] and len(set(raw['answer'])) == len(raw['answer']) and set(raw['answer']) <= set('ABCDE')
            except (ValueError, AssertionError):
                exclusions['malformed'] += 1
                continue
            # Conservative header grouping also merges excerpts sharing a header.
            group = digest(normalized(doc)[:160])
            rows.append(dict(raw, group=group, stem=normalized(stem), source_split=split, source_index=index))
    # Union source-header groups linked by identical question stems.
    parent = {r['group']: r['group'] for r in rows}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    stems = {}
    for row in rows:
        if row['stem'] in stems:
            a, b = find(row['group']), find(stems[row['stem']])
            parent[max(a, b)] = min(a, b)
        stems[row['stem']] = row['group']
    groups = collections.defaultdict(list)
    seen = set()
    for row in rows:
        row['group'] = find(row['group'])
        if row['stem'] in seen:
            exclusions['duplicate_stem'] += 1
            continue
        seen.add(row['stem'])
        groups[row['group']].append(row)
    keys = sorted(groups)
    random.Random(SEED).shuffle(keys)
    ntest, ndev = max(12, len(keys)//5), max(5, len(keys)//10)
    allocations = {'test': keys[:ntest], 'dev': keys[ntest:ntest+ndev], 'train': keys[ntest+ndev:]}
    limits = {'test': 200, 'dev': 60, 'train': 800}
    selected = {}
    # Round robin caps the influence of any one source group.
    for split, group_keys in allocations.items():
        queues = []
        for key in group_keys:
            items = sorted(groups[key], key=lambda r: digest(str(SEED) + r['question']))
            queues.append(items)
        chosen = []
        for i in range(max(map(len, queues), default=0)):
            for items in queues:
                if i < len(items) and len(chosen) < limits[split]:
                    chosen.append(items[i])
        selected[split] = chosen
    # Exclude near-duplicate development/training questions against held-out
    # inputs before any model scores. Never use labels to choose exclusions.
    duplicate_audit = []
    for split, protected in [('dev', selected['test']), ('train', selected['test'] + selected['dev'])]:
        protected_sets = [(r, shingles(r['stem'])) for r in protected]
        kept = []
        for row in selected[split]:
            query = shingles(row['stem'])
            matches = [r for r, s in protected_sets if too_similar(query, s)]
            if matches:
                exclusions['near_duplicate_' + split] += 1
                duplicate_audit.append({'removed_split': split, 'removed_id': digest(row['question']), 'protected_ids': [digest(r['question']) for r in matches]})
            else:
                kept.append(row)
        selected[split] = kept
    print('Eligible groups:', len(keys), 'Rows:', {s: len(v) for s, v in selected.items()}, 'Exclusions:', dict(exclusions))
    assert len(selected['train']) >= 500 and len(selected['test']) >= 150
    upload = ROOT / 'dataset-uploads/frozen-v1'
    upload.mkdir(parents=True, exist_ok=True)
    all_meta, coverage = {}, {}
    for split, items in selected.items():
        records, meta = [], []
        for row in items:
            key = digest(row['question'])
            question, answer, mapping = mutate(row['question'], row['answer'], key)
            prompt = 'Factory technical-support ticket\n\nReference excerpt:\n' + row['documents'][0] + '\n\nTechnician question:\n' + question
            records.append({'messages': [{'role': 'user', 'content': prompt}, {'role': 'assistant', 'content': answer}]})
            meta.append({'id': key, 'group': row['group'], 'source_split': row['source_split'], 'source_index': row['source_index'], 'answer': answer, 'option_mapping': mapping, 'prompt_sha256': digest(prompt), 'stem_sha256': digest(row['stem']), 'excerpt_sha256': digest(normalized(row['documents'][0]))})
        path = upload / f'{split}.jsonl' if split != 'dev' else ROOT / 'data/dev.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records))
        all_meta[split] = meta
        coverage[split] = {'rows': len(meta), 'source_groups': len({m['group'] for m in meta}), 'answer_cardinality': dict(collections.Counter(len(m['answer'].split(',')) for m in meta)), 'max_input_characters': max(len(r['messages'][0]['content']) for r in records)}
    for field in ['group', 'stem_sha256', 'excerpt_sha256']:
        for a, b in [('train', 'test'), ('train', 'dev'), ('dev', 'test')]:
            assert not {x[field] for x in all_meta[a]} & {x[field] for x in all_meta[b]}, (a, b, field)
    config = {
        'base': {'task': 'question-answering', 'student_model_name': 'Qwen3-4B-Instruct-2507', 'teacher_model_name': 'zai.glm-5.3-low-thinking', 'llm_num_parallel_requests': 32, 'random_seed': SEED, 'enable_thinking': False},
        'tuning': {'num_train_epochs': 2, 'use_qlora': True, 'per_device_train_batch_size': 4, 'gradient_accumulation_steps': 4, 'learning_rate': 0.0002, 'lora_r': 64, 'enable_trainer_internal_eval': False, 'max_completion_length': 64},
        'evaluation': {'llm_as_a_judge_model_name': 'zai.glm-5.3-low-thinking'},
        'synthgen': {'train_generation_target': 0, 'test_generation_target': 0, 'validation_instructions': 'Check the engineering facts against the reference excerpt. Reject unsupported answers or answers not formatted as sorted comma-separated option letters.', 'mutators': [{'name': 'ticket', 'values': ['a factory component troubleshooting question', 'a factory component specification question']}]}}
    (upload / 'config.yaml').write_text(yaml.safe_dump(config, sort_keys=False))
    write_json(upload / 'job_description.json', {
        'task_description': 'Answer industrial component questions for a factory technical-support benchmark. Read the provided reference excerpt and question, and select all correct options. There may be one or multiple correct options. Use the option letters shown in this ticket; their order varies. Output only the selected uppercase letters in alphabetical order separated by commas, without spaces, explanation, brackets or punctuation. Example formats: B or A,C. Do not output an explanation.',
        'llm_as_a_judge_instructions': 'Output good if the prediction contains exactly the same set of option letters as the reference, and no other answer; otherwise output bad. This is benchmark-label agreement, not an independent engineering validation.',
        'synthetic_data_generation_instructions': 'No generation is planned. If explicitly enabled in a later experiment, make industrial component questions grounded in supplied excerpts, with five options and sorted comma-separated correct option letters.'})
    write_json(ROOT / 'split-metadata.json', all_meta)
    write_json(ROOT / 'coverage.json', coverage)
    write_json(ROOT / 'near-duplicate-audit.json', {'method': 'Exclude dev against test, then train against test and dev at 4-word-shingle Jaccard >= 0.65, before scoring.', 'removed': duplicate_audit})
    policy = {'budget_usd': 40, 'target_budget_usd': 30, 'max_training_jobs': 1, 'minimum_gain': 0.10, 'minimum_tuned_accuracy': 0.50, 'minimum_valid_format_rate': 0.99, 'baseline_struggles_below': 0.50, 'verdict_scope': 'single-run hackathon benchmark demonstration, not significance or deployment approval'}
    write_json(ROOT / 'policy.json', policy)
    frozen = [upload / name for name in ['config.yaml', 'job_description.json', 'train.jsonl', 'test.jsonl']] + [ROOT / name for name in ['split-metadata.json', 'coverage.json', 'policy.json', 'data/dev.jsonl']]
    write_json(ROOT / 'manifest.json', {'seed': SEED, 'source': 'https://huggingface.co/datasets/Parssky/industrial-instruction-dataset', 'config': 'pana_qa_v1', 'license': 'CC-BY-NC-4.0; upstream source-document conditions also apply', 'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT / 'data/raw').glob('*.parquet')}, 'sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen}, 'exclusions': dict(exclusions), 'coverage': coverage, 'limitations': ['Source header grouping is heuristic; complete document IDs and equipment-family IDs are unavailable.', 'Synthetic public labels are not engineering ground truth.', 'Single training seed; no training variance estimate.', 'Base per-row predictions unavailable from Distil; no paired confidence interval or clean-regression claim.', 'This is a new grouped subset, not the paper original split or a reproduction of published scores.']})
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    main()
