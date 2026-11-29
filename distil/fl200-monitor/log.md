# fl200-monitor

Entry: B (upload: simulator-labelled rows)   ·   Backend: CLI
Task type: question-answering (JSON output)   ·   Teacher: zai.glm-5.3-low-thinking   ·   Student(s): Qwen3.5-2B (main), Qwen3.5-0.8B (planned, parallel)
Metric: llm-as-a-judge (reference-based, graded 5 criteria)   ·   Judge: zai.glm-5.3-low-thinking, rubric in job_description.json
Budget: $80 (user decision 2026-11-28) and 4–6 iterations   ·   Spent: $5.57 actually charged (balance $194.43); dry-run estimates of submitted jobs sum to $51.67
Review thresholds: hackathon mode, blind review of smokes skipped (read smoke rows directly)
Run sizes: smoke 128 rows, first train set 1,500 rows, top-up 300–700 rows, 3,000 max
Scope: ../../docs/use-case.md (task, input inventory, costly mistakes, open questions) · Coverage table: -

Phase status: 0 done · 1 done (user confirmed) · 2 done (job description v1 frozen) · 3 done (simulator test set frozen) · 4 done (iteration 1: target reached) · 5 local deployment done (llama-server, base + LoRA) · size sweep running (4 smaller students on D2)
Root Dataset: a6ff4aa7-0780-46e6-b350-8bedeab89882 (draft job description v1)
Test set: in root Dataset (150 rows, simulator ground truth; groups: 5 faults x warning/alarm 12 each, normal 30 of which 15 traps) · meta: raw-inputs/meta/test_meta.jsonl
Target: 0.963 (teacher mean; test references come from the simulator, not the teacher, so the teacher score is not inflated) · Teacher score: 0.967, 0.960 (llm-as-a-judge; strict local 'all' identical) · Noise: evaluation ±0.007 · Base student: stock Qwen3.5-2B via Ollama, local strict 'all' 0.233
Production model: none (local stock baselines via Ollama: see ../../eval/preds/)
Best model: 7ae086d8-8a54-4077-8f93-ed48d89dd2e4 (Qwen3.5-0.8B, 0.965; strict 0.967) · Best Dataset: d3a0bab5-30fa-4fcb-a963-7a9e6e978dec (D2, 1,512 train rows)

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
| P1 | SLM (pilot, throwaway) | 6ef85e4c-e480-490a-957d-40e0ef6cbd23 | S1 | Qwen3.5-2B on the 233 smoke rows: early comparison and deployment-path test | 0.32 | 0.911 (base 0.588) |
| D1 | Dataset (synthgen train, full) | 74007d28-6c54-4142-a9f5-17cd5fbeb15b | D0 | full-1: 1,500 rows, smoke-1 settings + fixes | 38.87 | done: +1,508 rows, 95% validator pass |
| D2 | Dataset (upload) | d3a0bab5-30fa-4fcb-a963-7a9e6e978dec | none (from D1) | D1 minus 4 rows with 31 lines (dataset-uploads/d2-full1-clean/filter.py): 1,512 train, same 150 test | 0 | done |
| M1 | SLM | 50e20bca-9ce2-4b0c-9081-428487656669 | D2 | iteration 1, Qwen3.5-2B | 2.03 est., refunded | JOB_FAILURE (platform) |
| M2 | SLM | 3a1c338f-d8b2-44c9-935d-7c124bffdddb | D2 | iteration 1, Qwen3.5-0.8B | 0.81 est., refunded | JOB_FAILURE (platform) |
| M1r | SLM | be64854f-b4f0-4247-a546-f657b95df116 | D2 | retry of M1, Qwen3.5-2B | 2.03 est. | 0.955 (base 0.569) |
| M2r | SLM | 7ae086d8-8a54-4077-8f93-ed48d89dd2e4 | D2 | retry of M2, Qwen3.5-0.8B | 0.81 est. | 0.965 (base 0.379) |
| S-a | SLM | e6f57b25-0d5e-49a8-975c-8fa4cd83bd33 | D2 | size sweep, Qwen3-0.6B | 0.81 est. | running |
| S-b | SLM | 1fe1f559-637d-45c5-a4d9-e03a0d05ca39 | D2 | size sweep, LFM2.5-350M | 0.81 est. | running |
| S-c | SLM | 7bf8581a-9c0a-41e8-a700-37cdfee6c7d9 | D2 | size sweep, gemma-3-270m-it | 0.81 est. | running |
| S-d | SLM | b4b897e4-f443-400f-87e7-5bd2e2cceffe | D2 | size sweep, SmolLM2-135M-Instruct | 0.81 est. | running |

## Ledger

## Ledger, test set D0 (150 rows)
Target 0.963 · Noise: evaluation ±0.007, training not measured · Base: 0.569 (2B), 0.379 (0.8B), from these trainings · closed = (score − base) / (target − base)

| Iteration | Hypothesis | Change | Trained on | SLM | Score | By group | closed | vs best | Cost $ | Kept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | initial train set | full-1 generated, cleaned | D2 (1,512 rows; validator 95%) | M1r Qwen3.5-2B be64854f | 0.955 | strict 'all' 0.947; traps 15/15, normal 12/15, sensor 24/24 | 0.98 | best (2B) | 2.03 | yes |
| 1 | initial train set, smaller student | same | D2 | M2r Qwen3.5-0.8B 7ae086d8 | 0.965 | strict 'all' 0.967; traps 15/15, normal 15/15, sensor 24/24 | 1.01 | best | 0.81 | yes |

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
- 2026-11-28: full-1 done: 1,508 rows, 95% validator pass, mix and checks good (run.md). Dropped 4 rows with 31 lines locally (filter.py, 1,516 -> 1,512) and uploaded D2 d3a0bab5-30fa-4fcb-a963-7a9e6e978dec. Iteration-1 trainings priced on D2: Qwen3.5-2B $2.03, Qwen3.5-0.8B $0.81 (8,085,798 SFT tokens each).
- 2026-11-28: correction (user noticed): the balance shows only the pilot training charged ($200.00 -> $199.68). Teacher evaluations, smoke-1 and full-1 (GLM-5.3 teacher jobs, estimates $5.92 + $3.32 + $38.87) were not charged, contrary to platform.md (charged at submission). Cause unknown, possibly hackathon pricing for the teacher. From now on track actual charges via `distil billing balance` after each submission; estimates separately.
- 2026-11-28: user approved both iteration-1 trainings. Submitted M1 Qwen3.5-2B (50e20bca-9ce2-4b0c-9081-428487656669) and M2 Qwen3.5-0.8B (3a1c338f-d8b2-44c9-935d-7c124bffdddb) on D2. Balance right after: $199.68 (not charged yet). Pilot timing: ~33 min GPU queue/setup, 156 s training for 233 rows x 2 epochs.
- 2026-11-28: pilot P1 done: llm-as-a-judge base 0.588 -> tuned 0.911; local strict 'all' 0.893 vs stock 2B 0.233; traps 13/15. Balance now $196.85: the two iteration-1 trainings ($2.03 + $0.81) were charged a few minutes after submission; teacher jobs still uncharged.
- 2026-11-28: M1 and M2 both JOB_FAILURE before training started: platform-side SkyPilot error on every launch attempt (`InvalidSkyPilotConfigError ... Found unsupported field 'max_launching_jobs_per_user'` in the API server's jobs config). Not caused by our config or data (the pilot on the same settings trained at 19:53 UTC). Both refunded: balance back to $199.68. Logs: model-training/it1-*/output/job.log.
- 2026-11-28: user asked to retry once. Resubmitted M1r (be64854f-b4f0-4247-a546-f657b95df116) and M2r (7ae086d8-8a54-4077-8f93-ed48d89dd2e4) on D2 with the same configs.
- 2026-11-29: M1r and M2r succeeded overnight. llm-as-a-judge: 2B 0.569 -> 0.955, 0.8B 0.379 -> 0.965 (target 0.963, noise ±0.007). Local strict 'all': 0.8B 0.967, 2B 0.947 (teacher 0.967/0.960). Stop: target reached in iteration 1. Best model: Qwen3.5-0.8B M2r. Balance $196.85 (both trainings charged).
- 2026-11-29: the pilot GGUF build hung on the Qwen3.5-2B base download (stalled at 3.4 GB, .incomplete blob since 21:10); killed. Deploying the 0.8B best model instead.
- 2026-11-29: local deployment of M2r (Qwen3.5-0.8B). Merged-model route failed: merge in memory is correct (96 LoRA layers, weights change) but the merged GGUF (bf16 Q8_0 and fp32 F16 alike) answers like the stock model: 0.193 strict on 150 rows, 0.167 on 30. Runtime LoRA works: base GGUF F16 + adapter GGUF F16 (convert_lora_to_gguf.py) in llama-server: 0.960 strict on all 150 rows (platform 0.967), median 1.40 s per window on the M2 Pro, offline. deploy/build_gguf.sh now builds base + adapter; merge script removed.
- 2026-11-29: user asked for a size sweep (smallest student that still works, for on-device use). Same D2 data and settings as M2r, only base.student_model_name changed (model-training/sweep-small/input/). Dry runs $0.81 each (8,085,798 SFT tokens, low tier). Submitted 10:36 CET: Qwen3-0.6B e6f57b25, LFM2.5-350M 1fe1f559, gemma-3-270m-it 7bf8581a, SmolLM2-135M-Instruct b4b897e4. Balance before: $196.85, right after: $193.62 (all four charged at submission).
- 2026-11-29: SmolLM2-135M done 10:54 (18 min): judge 0.017 -> 0.392, strict 'all' 0.187 (eval/preds/finetuned_smollm2-135m_sweep.jsonl, converted with preds_to_eval.py). Too small for this task: misses every trap, confuses faults; still beats stock Qwen3.5-0.8B (0.033).
- 2026-11-29: LFM2.5-350M done 11:03 (27 min): judge 0.112 -> 0.913, strict 'all' 0.900; traps 15/15, sensor faults 24/24, all alarms right; misses are early warnings (motor_overload 7/12, bearing_wear 8/12). Less than half the size of Qwen3.5-0.8B (0.967).
- 2026-11-29: Qwen3-0.6B done 11:04 (28 min): judge 0.179 -> 0.935, strict 'all' 0.927; traps 15/15, sensor 24/24, all alarms right; misses early warnings (bearing_wear and motor_overload 8/12 each).
- 2026-11-29: gemma-3-270m-it JOB_FAILURE 11:08: training ran, but the platform's evaluation could not load the adapter (vLLM: "base_model.model.lm_head.weight is unsupported LoRA weight"; log in sweep-small/output-gemma-3-270m/job.log). Platform-side, not retried (would fail the same way). Refunded: balance $194.43. Actual spend now $5.57.
- 2026-11-29: sent distil feedback (agent, negative, train-model) about the gemma-3-270m-it eval failure (lm_head LoRA rejected by vLLM), with the SLM id.
- 2026-11-29: local deployment of LFM2.5-350M (S-b): base GGUF F16 711 MB + adapter 48 MB via deploy/build_gguf.sh, llama-server on 127.0.0.1:8082. 150 test rows, workers 1, dashboard paused: strict 'all' 0.907 (platform 0.900), median 1.05 s per window (p90 1.11). Same conditions, Qwen3.5-0.8B: 0.960, median 1.76 s. Per request ~0.59 s prompt processing (2,746 tokens, mostly the manual) + ~0.52 s for ~70 output tokens.
