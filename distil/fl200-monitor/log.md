# fl200-monitor

Entry: B (upload: simulator-labelled rows)   ·   Backend: CLI
Task type: question-answering (JSON output)   ·   Teacher: zai.glm-5.3-low-thinking   ·   Student(s): Qwen3.5-2B (main), Qwen3.5-0.8B (planned, parallel)
Metric: llm-as-a-judge (reference-based, graded 5 criteria)   ·   Judge: zai.glm-5.3-low-thinking, rubric in job_description.json
Budget: $80 (user decision 2026-11-28) and 4–6 iterations   ·   Spent: $48.43
Review thresholds: hackathon mode, blind review of smokes skipped (read smoke rows directly)
Run sizes: smoke 128 rows, first train set 1,500 rows, top-up 300–700 rows, 3,000 max
Scope: ../../docs/use-case.md (task, input inventory, costly mistakes, open questions) · Coverage table: -

Phase status: 0 done · 1 done (user confirmed) · 2 done (job description v1 frozen) · 3 done (simulator test set frozen) · 4 - · 5 -
Root Dataset: a6ff4aa7-0780-46e6-b350-8bedeab89882 (draft job description v1)
Test set: in root Dataset (150 rows, simulator ground truth; groups: 5 faults x warning/alarm 12 each, normal 30 of which 15 traps) · meta: raw-inputs/meta/test_meta.jsonl
Target: 0.963 (teacher mean; test references come from the simulator, not the teacher, so the teacher score is not inflated) · Teacher score: 0.967, 0.960 (llm-as-a-judge; strict local 'all' identical) · Noise: evaluation ±0.007 · Base student: stock Qwen3.5-2B via Ollama, local strict 'all' 0.233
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
| TE1 | TeacherEvaluation | a843f5df-400c-48cb-8e43-dc5f1f51dc6f | D0 | GLM-5.3 low-thinking, job description v1, run 1 | 2.96 | 0.967 |
| TE2 | TeacherEvaluation | 6b53088d-86ac-46bb-ad0c-7d6972a31566 | D0 | GLM-5.3 low-thinking, job description v1, run 2 (noise) | 2.96 | 0.960 |
| S1 | Dataset (synthgen train, smoke) | 284d2053-98ea-4f54-b38a-5470df8bed03 | D0 | smoke-1: 128 rows, iteration-1 settings (side branch, not a parent) | 3.32 | done: +225 rows, 91% validator pass |
| P1 | SLM (pilot, throwaway) | 6ef85e4c-e480-490a-957d-40e0ef6cbd23 | S1 | Qwen3.5-2B on the 233 smoke rows: early comparison and deployment-path test | 0.32 | running |
| D1 | Dataset (synthgen train, full) | 74007d28-6c54-4142-a9f5-17cd5fbeb15b | D0 | full-1: 1,500 rows, smoke-1 settings + fixes | 38.87 | running |

## Ledger

(no trainings yet)

## Log

- 2026-11-28: CLI 0.43.0, logged in, balance $200.00. Entry B chosen: the simulator's labelled rows (raw-inputs/) are the user's files.
- 2026-11-28: converted raw-inputs/{train,test}.jsonl to chat rows (convert.py): 8 train, 150 test, 0 identical rows, longest row 7,348 chars incl. system prompt. Uploaded as D0.
- 2026-11-28: teacher evaluation on D0 priced at $2.96 per run (398,656 tokens). Not submitted yet: waiting for the Phase 1/2 gate.
- 2026-11-28: user confirmed the task definition and approved the teacher check; budget set to $80. Submitted TE1 and TE2 (2 x $2.96).
- 2026-11-28: TE1 0.967, TE2 0.960 (llm-as-a-judge graded); binary 0.13/0.12 (exact string, evidence lists differ); reference-free 1.0. Local strict scorer on the downloaded predictions gives the same 0.967/0.960. Teacher misses only early warnings (motor_overload warning 3/12 wrong in TE1, one conveyor and one valve warning); all 15 traps correct.
- 2026-11-28: local stock baselines (Ollama, thinking off, strict 'all'): Qwen3.5-0.8B 0.033, Qwen3.5-2B 0.233, phi4-mini 3.8B 0.440, Qwen3.5-4B in progress.
- 2026-11-28: user approved freezing: job description v1, judge and the 150-row simulator test set are frozen. No prompt rounds (teacher 0.96, misses only 5 early warnings).
- 2026-11-28: iteration 1 settings written (synthetic-data-generation-train/smoke-1). Priced: smoke 128 rows $3.32, full 1,500 rows $38.87. Training not priced yet (needs the generated rows); estimate from token counts ~$20-30 per 2B training because the 1,300-token system prompt is in every row.
- 2026-11-28: user approved the smoke. Submitted smoke-1 (284d2053-98ea-4f54-b38a-5470df8bed03) on D0, $3.32.
- 2026-11-28: smoke-1 done (see run.md): format and labels pass on all 225 rows; fixes needed: alarm-line texts (5 label leaks), controller thresholds, sensor set brg/tmp/vib, mix (CIP 1, bearing alarm 6, normals 13%).
- 2026-11-28: training is far cheaper than estimated: $0.32 for 233 rows x 2 epochs (1.24M SFT tokens, medium tier); 1,500 rows will be ~$2. User approved both: pilot training P1 on S1 ($0.32) and full-1 D1 on D0 with the smoke fixes, not re-smoked ($38.87).
