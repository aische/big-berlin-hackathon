# Factory Observatory v3

A local Three.js bottle-line demonstration with deterministic physical events, contemporaneous shift notes, and a generative local diagnostic model. The six outputs are `normal`, `material_starvation`, `transfer_jam`, `cap_feed_interruption`, `inspection_sync_fault`, and `insufficient_evidence`.

**Final adaptation verdict: GO.** The four planned evaluation cells are complete. See [measured results](RESULTS.md), [aggregate JSON](FINAL_RESULTS.json), and the [supplementary walkthrough](video/factory-observatory-demo.mp4). The separate equipment-shift claim is NOT_DEMONSTRATED. These results concern a balanced simulation subset, not real-factory reliability.

## Run locally

Run these commands from the `alternatives/factory-observatory` project root. Requirements are Python 3.9+, `llama-server` on PATH, and Node/npm for the frontend build. Install frontend dependencies once with `npm ci` in `apps/factory-observatory`; the launcher runs `npm run build` if the built UI is missing.

Generated observations and cloud receipts are kept out of Git. On a fresh checkout, first run `python3 experiments/factory-diagnostics-v3/prepare.py` to reproduce the frozen simulator data. `python3 experiments/factory-diagnostics-v3/training_expansion.py` reproduces the additional training-only pool needed by its integrity tests. These commands make local files and do not submit paid jobs. Existing runs must keep their frozen files and receipts intact.

After model selection is frozen:

```bash
python3 experiments/factory-diagnostics-v3/run_demo.py
```

The default reads absolute `base_path` and `adapter_path` from `selection.json`, verifies their hashes plus the dataset, policy and prompt hashes, and opens the UI/API on port 8787 with inference on port 8081. Open [Factory Observatory](http://127.0.0.1:8787). It refuses an incomplete selection instead of quietly substituting a base-only model.

For an explicit development demo using the shared 4B base:

```bash
python3 experiments/factory-diagnostics-v3/run_demo.py \
  --base-only \
  --base-path experiments/factory-diagnostics/deployment/Qwen3-4B-Instruct-2507-Q8_0.gguf \
  --model-port 8081 --port 8788
```

For the official Qwen 0.6B quantization:

```bash
python3 experiments/factory-diagnostics-v3/run_demo.py \
  --base-only \
  --base-path experiments/factory-diagnostics-v3/deployment/Qwen3-0.6B-Q8_0.gguf \
  --model-port 8082 --port 8788
```

For development with an adapter, replace `--base-only` with `--adapter-path /absolute/path/to/adapter.gguf`. Explicit path overrides are labeled development mode; they do not freeze model selection or authorize final publication.

The launcher verifies `/props` model path and alias, and the exact adapter id/path. Base-only mode requires no loaded adapters. Existing APIs are reused only when a launcher-owned receipt proves the experiment, dataset, runtime URL, model fingerprints, listening PID and process start time match. An externally started API on 8787 is deliberately refused because its bound inference URL cannot be verified; stop it in its owning session or use a fresh `--port`. Servers are never silently replaced.

`FACTORY_MODEL_URL` is passed to the child API using the requested `--model-port`. Ctrl-C or SIGTERM stops only child servers created by this launcher. Reused model/API servers remain running. Logs and API identity receipts are stored under `runtime/`.

To require a fully published final result as well as selected artifacts, add `--require-publication`. Optionally add `--publication-sha256 HASH` to verify the exact `evaluation/results.json` file.

## Download provenance and offline use

The shared 4B file is a community Q8_0 quantization of Qwen3-4B-Instruct-2507, pinned to the Unsloth repository revision recorded in [`../factory-diagnostics/deployment/base-provenance.json`](../factory-diagnostics/deployment/base-provenance.json):

- [Pinned 4B Q8_0 download](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q8_0.gguf)
- SHA256: `391c1e410fd9f4cf2de2b510273b56a84c19ce18f4fa3bfb3774031dac4ef068`

The 0.6B file comes from the official Qwen GGUF repository, pinned in [`deployment/base-0.6b-provenance.json`](deployment/base-0.6b-provenance.json):

- [Pinned 0.6B Q8_0 download](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf)
- SHA256: `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`

Adapters come from the authorized training workflow, with artifact/conversion hashes recorded separately. Once dependencies, model files and the selected adapter are downloaded, the demo needs no internet connection. Frontend assets are bundled locally. The launcher does not download models, install dependencies, submit training or call paid services.

The current adapter converter reuses the pinned tool environment in `experiments/factory-diagnostics/deployment`. On a fresh machine, `bash experiments/factory-diagnostics/deployment/setup_converter.sh` installs that environment (requires `uv` and internet). Candidate architecture configs are committed under `deployment/qwen06b/base-config` and `deployment/qwen4b/base-config`; trained adapters and artifact receipts are local outputs, not bundled with this source checkpoint.

## Benchmark boundary

The frozen benchmark has 900 physical families: 600 training, 60 development and 240 final, each with source and retrofit text views. The original training upload has 720 rows; its 120-row platform test file is **development only**. The full final pool contains 480 views.

Before final inference, the submission deadline prompted a declared balanced subset: **120 physical families, 20 per class, with both equipment views retained: 240 observations per model**. Selection uses a fixed SHA256 ordering within each class, not model outcomes. The [evaluation plan](evaluation-plan.json) binds the full benchmark manifest and is embedded in the frozen model-selection receipt. Results must be described as this subset, not the full final pool. The remaining final families are unevaluated.

V3 is an audit-driven rendering correction of the same physical holdout, **not a new independent physical test set**. An audit found that seed parity selected synonymous retrofit phrases associated with label groups. V3 uses an independent, stratified rendering assignment, with both phrases equally frequent in every class and split. A phrase-only predictor is exactly at the six-class chance rate. The previous local run stopped with 319 durable base predictions; it remains an incomplete, sealed pilot. No final aggregate outcomes informed this correction.

Events come from bottle queues and processing transitions; the same observed state drives the animation and model text. The model sees 20 timestamped events, operating context and a grounded note at or before its fixed cutoff. The oracle derives persistence from that visible window. A planned pause may require the note to distinguish it from an unexplained stop. Animation history, private fault schedules and future events are not model inputs.

The separate teacher expansion contains 1,500 new training-only physical families, disjoint from every frozen family, seed and parameter bundle. It selects 1,248 retrofit and 252 source views, with 250 cases per class and balanced rendering phrases. The teacher receives immutable simulator evidence and supplies a label; it does not invent physics or rewrite evidence. Teacher outputs must preserve the exact input and agree with a separately stored simulator oracle. Disagreements are rejected, never silently overwritten. The platform's 128-row smoke sample may be random; the local balanced preview is not claimed to be that sample. See `training/teacher-expansion/manifest.json`, the private audit map, and `RUN_LOG.md` for actual acceptance and job status.

## Verification and evaluation

From this experiment directory:

```bash
python3 run_demo.py --help
python3 run_demo.py --self-test
python3 -m unittest test_simulator test_training_expansion test_server test_evaluate -v
```

Development inference uses explicit artifact paths and the desired runtime URL:

```bash
FACTORY_MODEL_URL=http://127.0.0.1:8082 python3 evaluate.py \
  --split dev --candidate qwen06b --models base --limit 4 \
  --base-path deployment/Qwen3-0.6B-Q8_0.gguf
```

Final evaluation is permitted only after `selection.json` freezes the development-selected artifacts, dataset, prompt, policy and evaluation plan. Both model arms use the same 240 planned observations, input/prompt and decoding settings, and the same quantized base. Do not choose prompts or models from final results. Resumption rejects mismatched fingerprints; partial final metrics and predictions stay sealed.

Reported measures include accuracy, macro F1, output validity, per-class fault recall, normal false alarms, paired family bootstrap uncertainty, and fixed keyword / training-only naive Bayes baselines. Adaptation and the source-to-retrofit shift claim are separate gates. Label-only model outputs do not provide grounded rationales; displayed evidence belongs to the simulator/input.

This is a balanced invented simulation with shared mechanisms and finite text templates, not validated industrial reliability or demonstrated transfer between real sites. A sufficiently tailored contextual parser can implement its oracle. Weak lexical baselines do not prove that language models universally outperform conventional ML or rules. [Launcher verification notes](qa/verification.md) distinguish the checks actually run from pending integration checks.
