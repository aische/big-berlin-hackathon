# Factory Observatory

A local Three.js bottling-line demonstration backed by deterministic simulated events, grounded shift notes, a generative Qwen student trained through Distil, and an independently evaluated final split.

## Run the application

From the repository root:

```bash
python3 experiments/factory-diagnostics/run_demo.py
```

Open <http://127.0.0.1:8787>. The launcher starts local inference and the application, or reuses healthy existing servers. It never submits a paid job. It loads the trained adapter when available; otherwise the UI explicitly reports that tuned inference is unavailable. Stop a launcher-owned session with Ctrl-C. Reusing an existing base-only server does not hot-load a new adapter: restart that server after conversion.

Requirements: Python 3.9+, Node/npm for building the frontend, and `llama-server` on PATH (Homebrew installation is also detected). Install frontend dependencies and build with `npm ci` and `npm run build` inside `apps/factory-observatory`. Assets are bundled locally, without an external CDN.

The base GGUF is about 4 GB. Its pinned repository revision and verified checksum are recorded in `deployment/base-provenance.json`. Download it to the deployment directory from:

<https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q8_0.gguf>

The adapter is produced by the authorized Distil run. See `RUN_LOG.md` and `deployment/README.md`. Model weights, environments and runtime logs are excluded from git.

## Demo sequence

1. Watch bottles move through infeed, filling, capping, inspection and outfeed. Select a machine to inspect its recorded events. Playback is a replay of a deterministic simulated run, not live factory telemetry.
2. Switch the same physical run between source and retrofit terminology. Look at the maintenance note and reveal the simulator truth separately.
3. Inspect the exact model input in Dataset: a bounded causal window of 20 events, the site profile and a contemporaneous note. Earlier animation history and later events are not supplied to the model.
4. Run a comparison. Both models receive the same input and system prompt. The base uses no adapter; the tuned arm applies the trained adapter to the same Q8 base. Missing inference produces an error, never a substituted oracle answer.
5. Open Evaluation for the full held-out comparison and verdict. One appealing example is not evidence of aggregate improvement.

## Data and evaluation

There are 900 independent scenario families, each with source and retrofit text renderings. Split families before rendering: 600 train, 60 development, 240 final. The submitted training subset has 720 rows: all 600 retrofit examples plus 120 source retention examples. Distil's 120-row test file is **development**, not the final test. All 480 final observations stay local. Interactive final-test access remains sealed until evaluation completes.

The six labels cover normal operation, material starvation, transfer jams, cap-feed interruption, inspection synchronization faults and insufficient evidence. Normal includes resolved faults and authorized pauses. The oracle derives persistence from visible readings; some pauses require the shift note. Labels come from simulator rules, so this run is **supervised fine-tuning**, not teacher-generated distillation.

Run checks from this experiment directory:

```bash
python3 -m unittest test_simulator test_server test_evaluate -v
python3 evaluate.py --split dev --models base --limit 4
python3 evaluate.py --split test --models base,tuned
```

Final evaluation is resumable and uses all 480 observations per model. Its fingerprints prevent mixing different data, prompts, model files or inference code. `policy.json` fixes the thresholds; `evaluation/results.json` supplies the app. Development smoke results remain separate. Metrics include macro F1, exact accuracy, valid output, fault recall, false alarms, paired uncertainty and conventional lexical baselines. Source-to-retrofit degradation and adaptation are separate claims; a failed gate stays failed.

## What this can establish

This is a small synthetic adaptation experiment, not industrial validation. Train and test share a simulator and a finite rendering vocabulary, with separate scenario families and parameter combinations. The site change primarily changes wording and station aliases, rather than introducing new physical fault mechanisms. Generalization to unseen vendors or real factories is untested.

A tailored parser plus the known simulator rules can solve this closed world. The experiment does not establish that language models are inherently better than rules or conventional ML. Their proposed benefit is handling combined textual evidence with a compact local model; the measured comparison must support any stronger claim. Local processing and modest memory motivate the design; isolated UI response times are not a controlled latency benchmark.

Paper reviews and methodological boundaries are in `docs/factory-log-paper-review`. The Windows-log work informs the synthetic fine-tuning idea, and TwinFlow informs simulator-established fault labels. Neither validates this particular synthetic text benchmark.
