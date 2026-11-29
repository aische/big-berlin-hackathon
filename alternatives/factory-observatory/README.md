# Factory Observatory — supplementary interactive experiment

This is additional work alongside the submitted [FL-200 project](../../README.md) and its [official competition recording](https://www.youtube.com/watch?v=QsdodALvFpA). It adds an interactive Three.js factory UI and a separately audited fine-tuning methodology. Its models, data, scores and supplementary video are distinct from the submitted version.

Run the commands below from `alternatives/factory-observatory/`.

A local Three.js bottling line turns simulated machine events and maintenance notes into a diagnostic dataset. A generative small language model classifies each evidence window; Distil trains candidate students, and a separate evaluator compares the selected student with its base model on held-out runs.

The supplementary experiment is complete: the selected Qwen3-4B model passed the frozen adaptation gates. On the predeclared balanced final subset, updated-log accuracy improved from **29.2% to 100.0%**, and original-log accuracy from **39.2% to 99.2%** (120 observations per profile). This is a simulated benchmark; the separate prior-capability/equipment-shift claim was **not demonstrated**.

[Read the measured results](experiments/factory-diagnostics-v3/RESULTS.md) · [Watch the supplementary walkthrough](experiments/factory-diagnostics-v3/video/factory-observatory-demo.mp4) · [Inspect training lineage](experiments/factory-diagnostics-v3/training/TRAINING_LINEAGE.md)

![Interactive factory and evidence stream](preview.png)

## Preview the factory

Requirements: Python 3.9+, Node.js 20.19+ or 22.12+, and npm. From this alternative project directory:

```sh
python3 experiments/factory-diagnostics-v3/prepare.py
cd apps/factory-observatory
npm ci
npm run build
cd ../..
python3 experiments/factory-diagnostics-v3/server.py
```

Open [the local factory](http://127.0.0.1:8787). This preview supports playback, machine selection, evidence windows and dataset inspection. Predictions additionally require a local `llama-server` and model weights; the [experiment README](experiments/factory-diagnostics-v3/README.md) documents model provenance and the verified launcher. Weights, generated observations, credentials and mutable cloud receipts are not included in Git.

## Experiment and evidence

- [Current v3 setup and limits](experiments/factory-diagnostics-v3/README.md)
- [Actual training and development samples](experiments/factory-diagnostics-v3/SAMPLES.md)
- [Frozen selection protocol](experiments/factory-diagnostics-v3/training/SELECTION_PROTOCOL.md)
- [Verification record](experiments/factory-diagnostics-v3/qa/verification.md)
- [Paper reviews and original PDFs](docs/factory-log-paper-review/README.md)
- [Methodology audit](docs/factory-log-paper-review/methodology-final-audit.md)
- [Hackathon requirements audit](docs/factory-log-paper-review/hackathon-requirements-audit.md)

Split by physical run before training: 600 training, 60 development and 240 final families, each with original and retrofit text views. A separate 1,500-family training pool is labeled by a teacher and checked against simulator truth. Teacher disagreements are rejected. Final evaluation is locked behind development-only model selection and artifact fingerprints.

The submission run uses a **predeclared balanced final subset: 120 physical families, both views, 240 observations per model**. This deadline amendment was frozen before final inference and is recorded in the [evaluation plan](experiments/factory-diagnostics-v3/evaluation-plan.json). It is not the full 480-view final pool.

The experiment tests adaptation within an invented simulation. It does not establish industrial reliability, superiority over a tailored rules engine, or a measured hardware/latency advantage. The earlier v2 pilot is excluded after a wording shortcut was found and corrected; v3 uses the same uninspected physical holdout with corrected wording.

## Checks

After preparing the simulator data:

```sh
cd experiments/factory-diagnostics-v3
python3 training_expansion.py
python3 -m unittest test_simulator test_training_expansion test_server test_evaluate test_selection test_teacher_relabel test_complete_comparison
python3 run_demo.py --self-test
```

`npm run build` in `apps/factory-observatory` checks TypeScript and builds the interface. Paid Distil operations require a signed-in CLI and local authorization/receipt files; launching the preview does not submit cloud work.
