# GO: hackathon benchmark result

Base: **43.5%** → tuned: **66.0%**; gain **+22.5 percentage points**.

Valid output: 100.0%. Test: 200 questions across 12 source groups. Quoted charge: $0.42.

[Distil run](https://app.distillabs.ai/slms/31a97c06-e5f0-40bb-aa03-01a0170b90f9)

This is agreement with synthetic benchmark labels. GO means the frozen demo thresholds passed; it is not statistical significance, engineering correctness, or deployment approval.

- Source header grouping is heuristic; complete document IDs and equipment-family IDs are unavailable.
- Synthetic public labels are not engineering ground truth.
- Single training seed; no training variance estimate.
- Base per-row predictions unavailable from Distil; no paired confidence interval or clean-regression claim.
- This is a new grouped subset, not the paper original split or a reproduction of published scores.
- Post-result audit found 9 test rows with duplicate original option blocks; headline score remains frozen. See the separately labelled sensitivity check.

## Post-hoc sensitivity check

Removing the 9 questions with duplicated option blocks leaves 191 rows. Tuned accuracy: 66.5%; base accuracy is bounded between 40.8% and 45.5%, because base per-row predictions are unavailable. Improvement is therefore at least 20.9 percentage points on those remaining rows. This is a deterministic bound, not a confidence interval; it does not resolve other label-quality concerns. No test labels or headline thresholds were changed.
