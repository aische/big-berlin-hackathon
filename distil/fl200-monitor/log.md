# fl200-monitor

Entry: B (upload: simulator-labelled rows)   ·   Backend: CLI
Task type: question-answering (JSON output)   ·   Teacher: zai.glm-5.3-low-thinking   ·   Student(s): Qwen3.5-2B (main), Qwen3.5-0.8B (planned, parallel)
Metric: llm-as-a-judge (reference-based, graded 5 criteria)   ·   Judge: zai.glm-5.3-low-thinking, rubric in job_description.json
Budget: $80 (user decision 2026-11-28) and 4–6 iterations   ·   Spent: $5.92 (committed)
Review thresholds: hackathon mode, blind review of smokes skipped (read smoke rows directly)
Run sizes: smoke 128 rows, first train set 1,500 rows, top-up 300–700 rows, 3,000 max
Scope: ../../docs/use-case.md (task, input inventory, costly mistakes, open questions) · Coverage table: -

Phase status: 0 done · 1 done (user confirmed) · 2 teacher check running · 3 - · 4 - · 5 -
Root Dataset: a6ff4aa7-0780-46e6-b350-8bedeab89882 (draft job description v1)
Test set: in root Dataset (150 rows, simulator ground truth; groups: 5 faults x warning/alarm 12 each, normal 30 of which 15 traps) · meta: raw-inputs/meta/test_meta.jsonl
Target: - · Teacher score: - · Noise: - · Base student: -
Production model: none (local stock baselines via Ollama: see ../../eval/preds/)
Best model: - · Best Dataset: -

## Rules

- SKILL.md standing rules apply (one change per iteration, data only grows, dry-run every submission, log everything). 2026-11-28
- Hackathon overrides (docs/full-instructions.md): llm_num_parallel_requests 32, 1,500 rows first then 300–700 top-ups, 2 epochs for JSON, batch 4x4 lr 2e-4, skip blind review of smokes and the memory smoke. 2026-11-28
- Test rows come from the user's own simulator (sim/), labels are exact ground truth from injected faults; the user built it for this purpose. 2026-11-28
- Project docs live in docs/, not .notes/. 2026-11-28

## Lineage

| # | Entity | Id | Parent | What it is | Cost $ | Status |
|---|---|---|---|---|---|---|
| D0 | Dataset (upload) | a6ff4aa7-0780-46e6-b350-8bedeab89882 | none | 8 seed rows (train) + 150 simulator test rows, converted to chat format with convert.py; job description v1 = data/system_prompt.txt + graded judge rubric | 0 | done |
| TE1 | TeacherEvaluation | a843f5df-400c-48cb-8e43-dc5f1f51dc6f | D0 | GLM-5.3 low-thinking, job description v1, run 1 | 2.96 | running |
| TE2 | TeacherEvaluation | 6b53088d-86ac-46bb-ad0c-7d6972a31566 | D0 | GLM-5.3 low-thinking, job description v1, run 2 (noise) | 2.96 | running |

## Ledger

(no trainings yet)

## Log

- 2026-11-28: CLI 0.43.0, logged in, balance $200.00. Entry B chosen: the simulator's labelled rows (raw-inputs/) are the user's files.
- 2026-11-28: converted raw-inputs/{train,test}.jsonl to chat rows (convert.py): 8 train, 150 test, 0 identical rows, longest row 7,348 chars incl. system prompt. Uploaded as D0.
- 2026-11-28: teacher evaluation on D0 priced at $2.96 per run (398,656 tokens). Not submitted yet: waiting for the Phase 1/2 gate.
- 2026-11-28: user confirmed the task definition and approved the teacher check; budget set to $80. Submitted TE1 and TE2 (2 x $2.96).
