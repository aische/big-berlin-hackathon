# Factory diagnostics run log

## Authorization and fixed decisions

User authorized end-to-end execution without routine questions on 29 November 2026. Parent integrity approval is required before the first paid submission. Total experiment budget is $40, including $0.42337 spent on the earlier industrial-instruction experiment, leaving $39.57663. No other worker submits paid jobs.

Backend: Distil CLI 0.43.0, skill 16.4.0, verified current and authenticated. Account balance before this experiment: $199.57663. CLI selected for reproducible, inspectable job operations; secrets remain in its existing session store.

Task: label-only simulated factory fault classification with six classes. Student Qwen3-4B-Instruct-2507, QLoRA, 2 epochs, batch 4, accumulation 4, rank 64, learning rate 0.0002, maximum completion 64. Teacher and judge config name GLM 5.3 low thinking, but labels come from the simulator oracle. This first run is simulator-supervised fine-tuning, **not teacher distillation**. No teacher generation/evaluation job is required before training.

Data: 600 train families, 60 development families, 240 final-test families. Train uses 600 retrofit and 120 balanced source retention rows (720 total); Distil test contains both variants of development (120 rows). Final test contains 480 paired source/retrofit rows and remains local. Platform scores are development scores only. Exact label matching and label validity are primary; whitespace alone may be normalized, never case or extra explanatory text.

The user requested an early full training. The previous industrial-QA run established these memory settings on this student. No extra paid smoke job is submitted; row lengths are audited before submission. Local inference uses a quantized base and converted LoRA, preserving the exact system prompt, with matched base/tuned settings. Platform exports contain tuned per-example predictions only and cannot substantiate final four-cell results.

## Durable state

- `training/frozen-inputs.json`: byte hashes approved for upload and training.
- `training/data-approval.json`: internal parent integrity approval, bound to manifest hash.
- `training/upload.json`: free dataset upload identifier.
- `training/price.json`: exact dry-run training quote.
- `training/submission-intent.json`: fsynced before paid submission; unresolved intent blocks retries.
- `training/submission.json`: returned paid job identifier.
- `training/status.json`: public UI-safe state; no credentials.
- `training/output/`: development metrics, predictions, metadata, logs and training artifacts.

## Spending ledger

| Item | Reserved/charged USD | State |
| --- | ---: | --- |
| Previous industrial-instruction experiment | 0.42337 | Prior spending |
| Factory fine-tuning | 0.2297565 | Submitted SLM `185e6649-7c4e-42fe-986e-ce3cc8e4ce3f` |
| Cumulative | 0.6531265 | $39.3468735 remains under the user cap |

## Events


- 2026-11-29T10:51:20.670977+00:00: Frozen inputs validated: {'train.jsonl': {'rows': 720, 'labels': {'normal': 120, 'material_starvation': 120, 'transfer_jam': 120, 'cap_feed_interruption': 120, 'inspection_sync_fault': 120, 'insufficient_evidence': 120}, 'max_input_characters': 2634}, 'test.jsonl': {'rows': 120, 'labels': {'normal': 20, 'material_starvation': 20, 'transfer_jam': 20, 'cap_feed_interruption': 20, 'inspection_sync_fault': 20, 'insufficient_evidence': 20}, 'max_input_characters': 2627}, 'families': {'train': 600, 'dev': 60, 'test': 240}}

- 2026-11-29T10:54:32.779013+00:00: Refreshing unapproved draft input hashes after parent-requested data revision; no job submitted.

- 2026-11-29T10:54:32.782681+00:00: Frozen inputs validated: {'train.jsonl': {'rows': 720, 'labels': {'normal': 120, 'material_starvation': 120, 'transfer_jam': 120, 'cap_feed_interruption': 120, 'inspection_sync_fault': 120, 'insufficient_evidence': 120}, 'max_input_characters': 2532}, 'test.jsonl': {'rows': 120, 'labels': {'normal': 20, 'material_starvation': 20, 'transfer_jam': 20, 'cap_feed_interruption': 20, 'inspection_sync_fault': 20, 'insufficient_evidence': 20}, 'max_input_characters': 2535}, 'families': {'train': 600, 'dev': 60, 'test': 240}}

- 2026-11-29T10:54:32.917462+00:00: Parent data integrity approval bound to frozen input hashes.

- 2026-11-29T10:54:36.352474+00:00: Dataset uploaded free: https://app.distillabs.ai/datasets/2f4db21a-7c54-47f0-b58c-23ca60a0f1b8

- 2026-11-29T10:54:42.785407+00:00: Exact full-training dry-run quote $0.22976; cumulative reserved $0.65313 / $40.00.

- 2026-11-29T10:54:46.828003+00:00: Training submitted once: https://app.distillabs.ai/slms/185e6649-7c4e-42fe-986e-ce3cc8e4ce3f

- 2026-11-29T10:55:02.710922+00:00: Training status: JOB_RUNNING.

- 2026-11-29T11:07Z: Account balance reconciled: $199.57663 before, $199.3468735 after, debit $0.2297565. The saved quote contains 919,026 SFT tokens at the medium tier. No teacher evaluation, generation, relabelling or paid deployment was submitted. Parent requested a guide audit and explicitly held all new paid teacher submissions; existing model collection continues.

- 2026-11-29T11:09:53.962058+00:00: Training status: JOB_SUCCESS.

- 2026-11-29T11:09:58.813177+00:00: Independently aligned all 120 development predictions: exact accuracy 0.9750, valid labels 1.0000.

## Revised budget authorization

29 November 2026: User superseded the original $40 cap with authorization to use all existing account funds: $199.3468735 available after $0.6531265 cumulative spending, equivalent to a $200 cumulative ceiling. No top-up. Two teacher checks use the existing frozen 120-row development set; final-test teacher benchmarking waits until model selection. The completed simulator-supervised pilot remains SFT; teacher-generated supervision will be tracked separately. Each new paid job still requires its own quote, durable intent, unique identifier and balance reconciliation.

- 2026-11-29T11:10:10.790756+00:00: Adapter extracted and path-checked: /Users/rezabanazadeh/Projects/hackathons/deepmind-hackathon/big-berlin-hackathon/experiments/factory-diagnostics/deployment/model/model-adapter

- 2026-11-29T11:10:10.792957+00:00: Development metrics and trained adapter collected. Final-test inference remains independent and local.

- 2026-11-29T11:10:13.687708+00:00: dev-1: teacher development check quoted $0.6822948, 120 frozen development rows.

- 2026-11-29T11:10:16.423093+00:00: dev-1: https://app.distillabs.ai/teacher-evaluations/e523d897-ff29-447d-bd59-1d76cf6f3e69

- 2026-11-29T11:10:17.775966+00:00: dev-2: teacher development check quoted $0.6822948, 120 frozen development rows.

- 2026-11-29T11:10:23.476581+00:00: dev-2: https://app.distillabs.ai/teacher-evaluations/e98dc19b-a480-43fd-98c4-86b43f928243

- 2026-11-29: Independent audit found a retrofit renderer nuisance associated with label groups. This v2 pilot is excluded from selection; its 97.5% development accuracy is diagnostic only. New work uses sibling factory-diagnostics-v3. Existing paid teacher checks continue without cancellation as historical diagnostics. No new v2 training or relabeling will be submitted.

- 2026-11-29T11:13:47.648863+00:00: dev-1: teacher development accuracy 0.650000, valid rate 1.000000.

- 2026-11-29T11:14:02.077201+00:00: dev-2: teacher development accuracy 0.666667, valid rate 1.000000.
