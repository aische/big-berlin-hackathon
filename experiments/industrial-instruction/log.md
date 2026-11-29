# Industrial-Instruction Qwen4B experiment

Entry: B (user-requested public dataset) · Backend: CLI 0.43.0
Task: question-answering · Student: Qwen3-4B-Instruct-2507
Teacher/judge setting: zai.glm-5.3-low-thinking · No generation/teacher evaluation submitted
Metric: binary exact benchmark-label agreement; local format and alignment checks
Budget: hard cap $40, aim below $30 · See price.json and billing records for charges
Scope: use-case.md · Coverage: coverage.json · Policy: policy.json
Phase status: 0–4 complete · 5 local demo deployment is the next step
Best model: 31a97c06-e5f0-40bb-aa03-01a0170b90f9 · Base: 0.435 · Tuned: 0.660 · Gain: +0.225 · Format valid: 1.000 · Training variance not measured

## Rules

- 2026-11-28: One completed training run, no local training or model sweep. Price every submission; never exceed $40 including conservatively reserved cancelled charges.
- Freeze inputs/thresholds before scores; no test-driven hyperparameter tuning. Dev is excluded from upload.
- Use public data as explicitly requested; skip generation, repeated teacher checks and independent blind review for the user's fast benchmark experiment. This differs from the generic Distil workflow.
- Skip memory smoke under the hackathon rule for 4B batch4, short bounded inputs. Revisit only on OOM.
- Do not send product feedback automatically: the user did not explicitly invoke the skill or authorize messaging others.
- Report samples alongside decisions, as requested by the user.

## Lineage

Free uploads: see upload.preflight-v0.json and upload.preflight-v1.json for preflight versions; archive/cancelled-v1/upload.json for the cancelled submission's dataset; upload.json for the corrected dataset.

Cancelled SLM: 929f41c9-c16c-4524-854c-e53777e4d9ce. A source-group split still admitted seven high-overlap train/test pairs involving five train rows. Cancellation requested before metrics; corrected split excludes those rows. No scores informed the correction. Preflight quote: $0.4263495.

Current SLM and quote: submission.json and price.json. Immutable request marker: submission-intent.json.

## Ledger

One corrected training, hypothesis: two QLoRA epochs improve agreement with shuffled industrial QA labels on unseen source groups. No baseline failure or improvement assumed. Completed: base 87/200, tuned 132/200; GO under frozen demo thresholds.

## Log

- 2026-11-28: Installed official CLI locally and required distil-cli skill; user completed device sign-in. Initial account balance $200.
- 2026-11-28: Downloaded only the 3 MB Qwen-generated QA Parquet files. Original hashes recorded. Full source document corpus not needed.
- 2026-11-28: Sample inspection found questionable labels; report benchmark agreement rather than engineering validation. Global structural filters remove duplicate option text and cross-option references. Retain remaining source labels.
- 2026-11-28: Eight automated checks pass, covering answer permutation, ambiguous choice exclusion, paraphrase detection, actual split integrity, verdict rules, budget, format, and tamper detection.


- 2026-11-28T20:35:03.107550+00:00: Reserved $0.43 of $40 cap for one training; dataset 3b30a8ee-afc2-494a-b380-c5c77167fa5a.

- 2026-11-28T20:35:09.750786+00:00: Submitted SLM 929f41c9-c16c-4524-854c-e53777e4d9ce: https://app.distillabs.ai/slms/929f41c9-c16c-4524-854c-e53777e4d9ce

- 2026-11-28T20:37:38.998639+00:00: Reserved $0.42 of $40 cap for one training; dataset 11098766-e914-44f2-9c2f-31e0730c2f65.

- 2026-11-28T20:37:42.903764+00:00: Submitted SLM 31a97c06-e5f0-40bb-aa03-01a0170b90f9: https://app.distillabs.ai/slms/31a97c06-e5f0-40bb-aa03-01a0170b90f9

- 2026-11-28T20:44:28.556968+00:00: Runner stopped safely: TypeError: getaddrinfo ENOTFOUND auth-api.distillabs.ai
     path: "https://auth-api.distillabs.ai/user_management/authenticate",
  syscall: "getaddrinfo",
 hostname: "auth-api.distillabs.ai",
    errno: 4,
     code: "ENOTFOUND"

      at nT (../../libs/workos-client/src/workosFetch.ts:17:26)
      at iV (../../libs/workos-client/src/refreshTokens.ts:19:28)
      at Hx (src/utils/session/refreshSession.ts:18:27)
      at P2e (src/data/getClient.ts:36:27)

- 2026-11-29T09:16:54.002788+00:00: Runner stopped safely: Reference differs from frozen test answer

- 2026-11-29T09:17:20.400247+00:00: Final verdict GO: base 0.435, tuned 0.660, gain +22.5 pp.

- 2026-11-29T09:18:54.472595+00:00: Final verdict GO: base 0.435, tuned 0.660, gain +22.5 pp.

- 2026-11-29: Corrected SLM completed successfully. QLoRA configuration, epoch count, prompt and rubric verified against returned metadata. Training itself took 303.3 seconds; logs span approximately 20:37 submission to 22:20 UTC final evaluation on Nov 28, with long infrastructure provisioning/authentication delay before the worker started. Do not promise five-minute end-to-end runs.
- 2026-11-29: Recovered from local DNS interruption without resubmitting. Prediction export uses assistant-message objects, unlike the string shape assumed by the initial scorer. Added explicit schema support, then reran all integrity checks and nine tests. All 200 references and inputs match; locally recomputed score equals platform binary. Earlier INVALID_RUN was a resolved parser mismatch, not a model failure.
- 2026-11-29: Base 43.5%, tuned 66.0%, +22.5 pp; valid format 100%. Constant-answer baseline 11%. Verdict GO for a hackathon benchmark demonstration. No paired inference, latency, training variance or production reliability claim.
- 2026-11-29: Final status for the cancelled run is JOB_STOPPED. Initial balance $200, final balance $199.57663, so net spend $0.42337 and cancelled charge refunded.
- 2026-11-29: Errors: 42 extra-choice, 20 different-choice, 6 missing-choice. Single-answer accuracy 89/144, multiple-answer 43/56. This does not establish causes without further label review.
- 2026-11-29: Post-result input audit found one train and nine test questions with an embedded original option block alongside the shuffled block. Reported without changing the frozen headline score. On the remaining 191 test rows, tuned is 127/191; base can be at most 87/191. Thus gain remains at least 40/191 = 20.94 pp. This is a post-hoc deterministic sensitivity bound, not statistical significance.
- 2026-11-29: Original SysDiagBench PDF and page-delimited full text also saved under docs/sysdiagbench; validated 12 pages, nonempty extraction on each page, and rendered first-page inspection.
