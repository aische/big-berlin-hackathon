# Manufacturing QA: one-run Distil experiment

This experiment measures whether QLoRA improves **Qwen3-4B-Instruct-2507** on a small, mutated subset of the public Industrial-Instruction benchmark. It is a hackathon feasibility experiment, not a paper reproduction or evidence of safe engineering advice.

**Completed result: GO — 43.5% → 66.0%, +22.5 percentage points; net cost $0.42.** See [RESULTS.md](RESULTS.md), [error analysis](ERROR_ANALYSIS.md), and [actual examples](SAMPLES.md). The post-result audit found nine test rows with duplicate option blocks; a separately labelled sensitivity check preserves at least a 20.9-point gain.

The user approved starting autonomously, using Distil directly, and spending up to $30–40. The hard cap is **$40**, with a target below $30. No local training, synthetic generation, additional student sweep, or deployment is included in this first run.

## Data and task

- Source: [Parssky/industrial-instruction-dataset](https://huggingface.co/datasets/Parssky/industrial-instruction-dataset), **pana_qa_v1** (Qwen-generated).
- License metadata: **CC-BY-NC-4.0**, with underlying document conditions. Preserve attribution; this is not a commercial-use determination.
- Scope: English industrial component questions with five answer choices and one source excerpt of at most 3,500 characters. The full excerpt is supplied to both base and tuned models. No retrieval difference between models.
- Output: a generated, alphabetically sorted list of answer letters, e.g. `A,C`. This measures constrained generative QA, not explanation quality.
- Mutation: a factory support-ticket wrapper and deterministic option permutation with correct label remapping. No engineering values are changed. Cross-option references and duplicate choice text are excluded.
- New split: **795 train / 60 dev / 200 test**. The released train/test partitions are pooled and re-split. These results must not be compared directly with the paper's published numbers.
- Isolation: source-excerpt header groups, identical question stems, and exact excerpts are disjoint across splits. Near-duplicate dev/train questions are removed against held-out inputs at four-word-shingle Jaccard similarity ≥0.65 before any scoring. This is a heuristic, not proof of equipment-family or semantic independence.
- Coverage: 27 training source groups, 5 development groups, 12 test groups. See `coverage.json` and `split-metadata.json`.

`data/dev.jsonl` is local only. It is not uploaded as train or test. Distil's trainer-internal evaluation is disabled, preventing its test split from being used for checkpoint selection. There is one fixed, two-epoch run, followed by base and tuned evaluation on the same test split.

## Frozen demo verdict

Primary metric: Distil `binary`, exact answer-string agreement ignoring whitespace. The local scorer verifies tuned predictions against the frozen references and checks agreement with the platform score.

- **GO:** gain ≥10 percentage points, tuned accuracy ≥50%, valid output ≥99%.
- **NO_GO:** no improvement, tuned accuracy <50%, or valid output <99%.
- **INCONCLUSIVE:** some gain, but below 10 points, while other requirements pass.
- **INVALID_RUN:** failed/cancelled training, changed frozen inputs, missing/duplicated/misaligned predictions, or inconsistent scoring.

The base is described as struggling only if measured accuracy is below 50%; this is not assumed. A GO is permission to pursue a demo, not a statistical significance claim or production approval. The 50% threshold is a hackathon feasibility target, not an engineering reliability target.

Distil exposes base aggregate scores but only tuned per-example predictions. Consequently this first run cannot provide paired confidence intervals, base error slices, or paired before/after example answers. No training-seed variance, clean-test regression, inference latency, or teacher comparison is claimed. Small related source groups make a naive row-level confidence interval misleading, so none is fabricated. A later rigorous follow-up should collect both models' per-row answers and use a source-group bootstrap plus an independent label audit.

## Run and resume

From this directory, using the project-local CLI at `../../.tools/distil`:

```sh
.venv/bin/python -m unittest -v test_experiment.py
.venv/bin/python run.py verify
.venv/bin/python run.py submit  # prices first; refuses another submission if one exists
.venv/bin/python run.py watch   # no new paid jobs; polls every 30 seconds
```

`run.py poll` checks once; `run.py report` rescans already downloaded outputs. The watcher requires this computer/process to stay running. A closed process can resume without retraining. An ambiguous submission response leaves an intent marker and blocks automatic resubmission to avoid double charges.

Outputs: `submission.json`, `status.json`, `model-training/it1-qwen4b/output/`, `verdict.json`, and `RESULTS.md`. Input hashes and source-file hashes are in `manifest.json`. `events.jsonl` and `log.md` record operational decisions. Authentication stays in Distil's user configuration, outside this repo.

## Data-quality observations

Preflight found duplicate option text and options referring to other answer letters; these were removed by global rules before model scoring. A sample of training rows also contained ambiguous or unsupported synthetic labels. For example, one pressure-sensor selection question labelled only a DIP variant although a listed SMD variant appeared to meet the same requirements. Some compressor fault questions require general engineering knowledge absent from the attached excerpt. Remaining labels are preserved as published, not silently relabelled to match a model.

The first early submission was cancelled after a deeper overlap check found near-identical SAM D21 questions across train/test. Five training questions were excluded, the split was frozen again before any scores, and a corrected run submitted. The cancelled inputs and identifiers are retained under `archive/cancelled-v1/`. See the log for charges/refund confirmation.

## Next step

After the verdict, inspect errors and label ambiguity. If the demo target passes, download and serve the adapter locally, collect real base and tuned example answers with the identical prompt, and build the side-by-side factory ticket demo. If it fails, decide from the errors whether to improve labels, change task scope, or run another small experiment; no automatic additional spending is included.

Research: [paper and agent-readable text](../../docs/industrial-instruction/README.md), [Distil feasibility](../../docs/industrial-instruction/feasibility.md). Platform references: [training](https://www.distillabs.ai/docs/build/model-training/), [config](https://www.distillabs.ai/docs/reference/config/), [metrics](https://www.distillabs.ai/docs/reference/metrics/).
