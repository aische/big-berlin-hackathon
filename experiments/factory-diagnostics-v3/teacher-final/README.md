# Final teacher benchmark

Prepared before selection; no final rows or outcomes were read to write this runner.

After the parent releases the frozen development-only selection:

```sh
python3 experiments/factory-diagnostics-v3/teacher-final/run.py prepare
python3 experiments/factory-diagnostics-v3/teacher-final/run.py submit
python3 experiments/factory-diagnostics-v3/teacher-final/run.py watch
```

`prepare` verifies the selected base/adapter, frozen prompt, policy and data hashes before building a separate dataset with the exact final rows in the frozen evaluation plan (240 views for the deadline-limited run) and empty train/traces. The teacher is GLM5.3low; task prompt and judge remain unchanged. It receives no trace-labeling repair instructions. Final inputs are uploaded solely for evaluation and are never training seeds.

`submit` verifies all input hashes, uploads and round-trip checks the final-only dataset, then uses the shared account budget lock, dry-run quote and persistent paid intent. An existing receipt is reused; an unresolved intent cannot auto-retry.

`watch` reads job status only until the selected local base/tuned final evaluation passes the existing publication gate. It does not read teacher metrics, predictions or logs before that gate. On completion it aligns every planned unique exact input/reference label and writes `results.json` using the `complete_comparison.py` contract. Raw teacher strings are preserved; the consumer applies `.strip()` only, keeping invalid labels as errors. `metrics.json` is supplementary and cannot change selection or gates.

Offline guard tests use synthetic fixtures only:

```sh
python3 -m unittest discover -s experiments/factory-diagnostics-v3/teacher-final -p test_runner.py -v
```
