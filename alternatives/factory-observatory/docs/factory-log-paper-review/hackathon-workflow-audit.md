# Audit against the official Distil hackathon workflow

Reviewed 29 November 2026 against the local sibling repository's `README.md` and `hackathon.md` (skill version 1.0.0): [official guide](https://github.com/distil-labs/hackathon/blob/main/hackathon.md).

## Finding

The first factory run is genuine simulator-supervised fine-tuning, but does not complete the guide's teacher-driven distillation workflow. Describing the short optimizer stage as completion of that workflow was too broad. The factory simulation, independent splits, local baseline and UI remain useful.

The saved quote and account debit both equal $0.2297565. Training used 720 simulator-labelled rows for two epochs; logs report 85.3492 seconds for the optimizer stage. The guide's approximate 50 minutes for a 4B run includes evaluation and other job stages. These are different measurements. Other teams' spending cannot be explained without their job ledgers.

| Requirement | Existing pilot | Follow-through |
| --- | --- | --- |
| Supported generative student | Qwen3-4B-Instruct-2507, supported | Retain as pilot and comparison arm |
| Teacher checks and noise estimate | Not run | Two parallel teacher evaluations on development data |
| Teacher-generated, validated training rows | Not run; simulator supplies labels | Ground generation in training evidence, smoke 128 rows, audit semantic correctness before scaling |
| Two student sizes | Only 4B | Compare a smaller supported student on the validated dataset |
| Label-task training settings | Two epochs rather than recommended three | Use guide settings for subsequent distillation runs; preserve pilot provenance |
| Untouched evaluation | Separate 480 observations from 240 simulation runs | Keep final-test data out of generation and model selection |
| Offline model and demo | Base is serving; trained export pending | Collect adapter, compare locally, connect real results to UI |

Simulator labels remain the benchmark ground truth. Teacher text must not invent physical evidence, change the meaning of maintenance permissions, or leak a class through stock wording. A format-only validator is insufficient for generation. Generated rows need a semantic validator and a grounded consistency audit before use. Evaluation remains on simulator-derived held-out runs, not teacher-created labels alone.

Development results guide iterations. The pilot's already-running final evaluation is a separately recorded experiment; final-test failures must not become training examples or prompt edits. Freeze the selection procedure for subsequent runs using development data and report repeated use of this benchmark transparently.

## Revised budget authorization

The user explicitly superseded the earlier $40 cap and authorized all available funds in the existing Distil account. Verified available balance at reconciliation: $199.3468735, after cumulative charges of $0.6531265. No automatic top-up is authorized. Dry-run every paid job, track outstanding commitments, and stop before exceeding the account's available funds. This supersedes the budget field in the pilot's frozen policy without changing that file or invalidating its evaluation fingerprints.

The Distil worker remains the sole paid-job owner. The temporary hold on new jobs was released for the paired development teacher checks; existing training collection and local baseline evaluation continue. Spending is a ceiling, not a target: stop on adequate quality, plateau, deadline or insufficient funds.
