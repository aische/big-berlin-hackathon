# Development-only model selection

Recorded 29 November 2026 before inspecting final-test performance. Existing final-base inference is a sealed collection operation, not an input to selection. The original `policy.json`, frozen dataset, system prompt and judge remain unchanged. The revised budget authorization is in `authorization.json`.

The first Qwen3-4B model is a simulator-supervised pilot. It is not evidence of teacher distillation. Future teacher-supervised candidates need an auditable record of which labels the teacher produced, independent label/fact checks, rejected rows, and the accepted training rows.

Use the same 120 development views (60 families, paired source and retrofit) for every candidate. Compare independently aligned exact labels, normalizing whitespace only. Invalid outputs remain errors. For final selection, run candidates locally with the frozen system prompt and the same deterministic decoding settings used by the final evaluator. Platform development metrics are supporting diagnostics because their sampling and precision differ.

Candidate qualification on local development requires all of:

- At least 99% valid labels overall and within each variant.
- Retrofit macro-F1 at least 0.80.
- Recall at least 0.80 for every fault class on retrofit development.
- Normal false-alarm rate at most 0.10 on retrofit development.
- Source macro-F1 regression no greater than 0.05 against that candidate's matching local base.

Rank qualified candidates by the mean of source and retrofit development macro-F1. Define the practical comparison tolerance before reading the teacher checks as the maximum of 0.02 and the absolute difference in this paired-variant mean macro-F1 between the two fixed-prompt teacher repeats. This is an operational tie rule, not a significance test or a reliable statistical confidence bound from two repeats. Within that tolerance, prefer the smaller resident model, then lower measured median latency. Show source and retrofit metrics alongside the aggregate so no aggregate hides a regression.

Use the two teacher checks to report teacher mean performance and observed repeat variation. Stop development iterations when a qualified student matches the teacher within the declared tolerance, two consecutive data iterations fail to exceed the best by that tolerance, available authorized funds would be exceeded, or the user stops work. These stopping decisions use development only.

Retain the pilot as a separate comparator. If teacher-supervised candidates fail qualification or underperform it materially, report that result; do not relabel the pilot as distilled. If no candidate qualifies, report no qualified model rather than relaxing these gates after seeing results.

Before final inference, write a selected-model record with the dataset, adapter/base hashes, local settings, development metrics, teacher noise estimate, and selection reason. Only the selected candidate gets the final tuned run on all 480 views. Combine with the already sealed matching base run, evaluate the teacher on the same final inputs only after selection, and disclose all four local cells. No final-based prompt edits, training changes, candidate switches, or threshold revisions are allowed.
