# Factory Observatory

A local Three.js bottling line turns simulated machine events and maintenance notes into a diagnostic dataset. A generative small language model classifies each evidence window; Distil trains candidate students, and a separate evaluator compares the selected student with its base model on held-out runs.

The simulator, animated interface, training pipeline and evaluation safeguards are implemented. **The corrected experiment has not yet produced a final trained-model result.** Pending scores are shown as pending, and model failures never fall back to the simulator's answer.

## Preview the factory

Requirements: Python 3.9+, Node.js 20.19+ or 22.12+, and npm. From the repository root:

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
