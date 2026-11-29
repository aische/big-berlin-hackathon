# FL-200 offline machine monitor

A small fine-tuned model that reads the raw logs of a (simulated) bottle filling line and says,
fully offline, whether the machine is healthy, what is failing, which component, what to do,
and which log lines prove it.

## Demo video

https://www.youtube.com/watch?v=QsdodALvFpA

## Quick start (macOS or Linux, runs offline after the first download)

```bash
brew install llama.cpp ollama        # llama-server for the fine-tuned models, Ollama for the stock model
pip3 install pyyaml
ollama pull qwen3.5:0.8b             # optional: the stock model, for comparison

./run_demo.sh                        # downloads the fine-tuned models (~2.4 GB, once), starts them, opens the dashboard
```

Then open http://127.0.0.1:8000, inject a fault and watch the models. `run_demo.sh` starts the fine-tuned
Qwen3.5-0.8B on port 8080 and the fine-tuned LFM2.5-350M on port 8082 with llama-server, adds the stock
Qwen3.5-0.8B from Ollama if it is installed, and runs the dashboard with all models analyzing the same windows.
Ctrl+C stops everything. Extra arguments go to the dashboard (`./run_demo.sh --port 8001`).

The fine-tuned models are attached to the [v1.0 release](https://github.com/aische/big-berlin-hackathon/releases/tag/v1.0)
(`deploy/download_models.sh` fetches them; `--small` for the 350M only):

| File | What it is |
|---|---|
| `qwen3.5-0.8b-base-F16.gguf` + `fl200-0.8b-lora-F16.gguf` | Qwen3.5-0.8B base + fine-tuned LoRA adapter (0.967 on the test set) |
| `lfm2.5-350m-base-F16.gguf` + `fl200-350m-lora-F16.gguf` | LFM2.5-350M base + fine-tuned LoRA adapter (0.900, ~1 s per window) |
| `fl200-*-adapter.tar.gz` | the original PEFT adapters as downloaded from distil labs |

Licenses: the trained models are under the distil labs R&D license (non-commercial prototyping and research,
`LICENSE-distil-trained-models.txt`), the base models under their own licenses (Qwen3.5: Apache 2.0,
LFM2.5: LFM Open License v1.0), all attached to the release.

## Why a simulator

There is no real factory here, so the machine is invented: [machine_spec.yaml](machine_spec.yaml)
is its operator manual (sensors, normal ranges, error codes, fault signatures, rules, actions).
The simulator turns that spec into realistic log streams and injects faults. Because every
fault is injected, every log window has an **exact ground-truth label**: test scores are measured
against the truth, not against another model's opinion.

What makes the logs hard enough that a regex won't do:

- two controller firmwares: `fw3` key=value, and `fw2` positional pipe format with numeric codes
- MES lines mixed in: QC fill checks and operator notes in German or English, some unrelated
- normal situations that look like faults: run-up vibration and W-207 right after START,
  W-112 during CIP cleaning, planned changeover stops
- `sensor_fault`: one sensor shows impossible values. The bearing is fine, so the right action is
  to replace the sensor, not the bearing
- similar faults: bearing wear (vibration first) vs motor overload (current and temperature, vibration normal)

## Layout

```
machine_spec.yaml        the fictional manual (domain knowledge)
sim/simulator.py         machine dynamics, fault injection, log formatting
sim/dataset.py           30-line windows, labels, system prompt, distil labs files
sim/__main__.py          CLI: stream | dataset | prompt
app/                     live dashboard: python3 -m app (stdlib server + static/index.html)
run_demo.sh              one command: download the models, start llama-server, run the dashboard
deploy/download_models.sh  fetch the fine-tuned models (GGUF) from the GitHub release
deploy/build_gguf.sh     build the GGUF files from a distil labs download instead
distil/fl200-monitor/    the distil labs run: log.md (every job, id, score, cost), configs, metrics, predictions
data/train.jsonl         8 seed examples (one per fault + tricky normals)
data/test.jsonl          150 held-out windows, ground truth from the simulator
data/sim_train.jsonl     1,500 simulator-labelled windows (optional training set)
data/job_description.json, data/config.yaml, data/system_prompt.txt   distil labs inputs
data/meta/               scenario info per row (for per-class scores)
eval/run_model.py        run any OpenAI-compatible endpoint over the test set
eval/score.py            per-field accuracy, evidence, latency; --by-class
```

## Usage

```bash
pip3 install pyyaml

# watch a live log stream (* marks symptom lines with --show-truth)
python3 -m sim stream --fault bearing_wear --context startup --delay 0.3 --show-truth
python3 -m sim stream --fault sensor_fault --firmware fw2 --out /tmp/fl200.log   # then: tail -f

# regenerate dataset + distil files (deterministic seeds; test and train never overlap)
python3 -m sim dataset --test 150 --sim-train 1500

# evaluate: base model, fine-tuned model, cloud model
python3 eval/run_model.py --base-url http://localhost:11434/v1 --model phi4-mini:3.8b --out eval/preds/base.jsonl
python3 eval/run_model.py --base-url http://127.0.0.1:8080/v1 --model fl200 --out eval/preds/student.jsonl
python3 eval/run_model.py --base-url https://generativelanguage.googleapis.com/v1beta/openai \
    --model gemini-2.5-flash --api-key-env GEMINI_API_KEY --out eval/preds/gemini.jsonl
python3 eval/score.py eval/preds/*.jsonl --by-class
```

## Live dashboard

`./run_demo.sh` (see Quick start) does all of the following. The same steps by hand, with the models from
`deploy/download_models.sh` in `deploy/models/`:

```bash
# 1. fine-tuned model in llama-server on port 8080 (base GGUF + LoRA adapter GGUF)
llama-server -m deploy/models/qwen3.5-0.8b-base-F16.gguf --lora deploy/models/fl200-0.8b-lora-F16.gguf \
  --jinja --host 127.0.0.1 --port 8080 --ctx-size 8192 --alias fl200 \
  --chat-template-kwargs '{"enable_thinking": false}'

# 2. stock model in Ollama (listens on 11434)
ollama pull qwen3.5:0.8b

# 3. dashboard with both models, in a second terminal
python3 -m app --model Fine-tuned http://127.0.0.1:8080/v1 fl200 \
               --model Base http://localhost:11434/v1 qwen3.5:0.8b
```

With the fine-tuned 350M model as a third card (the dashboard shows up to three models):

```bash
# fine-tuned LFM2.5-350M in a second llama-server on port 8082
llama-server -m deploy/models/lfm2.5-350m-base-F16.gguf --lora deploy/models/fl200-350m-lora-F16.gguf \
  --jinja --host 127.0.0.1 --port 8082 --ctx-size 8192 --alias fl200-350m \
  --chat-template-kwargs '{"enable_thinking": false}'

# dashboard with all three models (--same-windows: all analyze the same windows)
python3 -m app --same-windows --model Fine-tuned-0.8B http://127.0.0.1:8080/v1 fl200 \
               --model Fine-tuned-350M http://127.0.0.1:8082/v1 fl200-350m \
               --model Base http://localhost:11434/v1 qwen3.5:0.8b
```

Building the GGUF files yourself instead of downloading them (needs a distil labs account and llama.cpp's
Python converters): download the trained model from distil labs and convert the base model and the LoRA adapter.

```bash
distil slm download --destination model 7ae086d8-8a54-4077-8f93-ed48d89dd2e4 && tar -xf model/model.tar -C model
deploy/build_gguf.sh model fl200-0.8b          # writes deploy/models/*.gguf, prints the llama-server command
# the 350M: SLM 1fe1f559-637d-45c5-a4d9-e03a0d05ca39, then: deploy/build_gguf.sh <dir> fl200-350m
```

Other ways to run it:

```bash
python3 -m app                                                    # simulator only (ground truth, no model)
python3 -m app --model Base http://localhost:11434/v1 qwen3.5:4b  # any OpenAI-compatible endpoint
```

Each `--model` needs a running OpenAI-compatible server at its URL. The app checks them at startup and
warns about any it can't reach (`Connection refused` means nothing is listening on that port yet).

Open http://127.0.0.1:8000 (add `?truth` to start with the simulator's truth shown). The app uses only the
Python standard library and a single self-contained HTML page, so it runs with Wi-Fi off.

- **Inject fault**: bearing wear, motor overload, valve clog (pick the valve), conveyor jam, sensor fault (pick the sensor)
- **Traps**: CIP cleaning and format changeover should stay *normal*
- **Repair & restart**: unlocks once the fault's first symptom is in the log (a countdown shows when), then works
  mid-fault (early maintenance) or after a trip. Unacknowledged alarms repeat until repaired
- Each model analyzes the latest 30-line window in the background. Evidence lines are marked in the log;
  click an evidence chip to jump to it
- **Scoreboard** per model, against the simulator's truth for every window it analyzed: faults caught,
  false alarms, invalid answers (no JSON or no valid status)
- **Truth** toggle (`T`): shows the simulator's label for each model's own window (models trail the newest
  window by a few lines), whether each verdict matches it, and each model's running agreement rate
- **Same windows** toggle (or `--same-windows`): every model analyzes the same windows, and the next window
  starts once all have answered, so the cards stay comparable. Off, each model takes the newest window
  whenever it is free, and slower models skip more windows
- **Not scored** windows: ambiguous situations that training and test never contained are left out of all
  scores: a run-up or CIP whose START / CIP-start line has scrolled out, and symptoms of a fault that a
  maintenance note later in the window says was repaired
- Speed 0.5x to 4x (1x = one 30 s log interval per second), pause, and a switch between controller firmwares fw3 and fw2

Demo flow: start normally, run a CIP cycle (the base model raises false alarms, the fine-tuned one stays normal),
inject bearing wear and wait for the first symptom (~10 s), then the warning and the E-431 trip, repair, inject a sensor fault (the right answer is
"replace the sensor", not the bearing).

## Model output

```json
{"status": "warning", "fault": "valve_clog", "component": "filler_valve_V4",
 "action": "clean and recalibrate the affected filling valve at next stop", "evidence": [25, 27, 28, 29, 30]}
```

`status` is normal | warning | alarm. `fault` is none | bearing_wear | motor_overload | valve_clog |
conveyor_jam | sensor_fault. `action` is the manual's exact text for that fault and status.
A prediction counts as correct ("all") when status, fault, component and action match exactly and
`evidence` shares at least one line with the truth.

## Results

All rows: the 150 held-out test windows, full manual in the system prompt, scored against the simulator's
ground truth with `eval/score.py`. "All correct" means status, fault, component and exact action text match and
the evidence shares a line with the truth. Stock models run locally via Ollama with thinking off.

| Model | All correct | Diagnosis correct (ignoring evidence) | Traps correct (run-up, CIP, changeover) | Median latency |
|---|---|---|---|---|
| Qwen3.5 0.8B, stock | 0.033 | 0.167 | 4/15 | 3.0 s |
| Qwen3.5 2B, stock | 0.233 | 0.607 | 6/15 | 6.3 s |
| phi4-mini 3.8B, stock | 0.440 | 0.453 | 1/15 | 3.5 s |
| Qwen3.5 4B, stock | 0.473 | 0.873 | 6/15 | 4.9 s |
| GLM-5.3 (distil teacher, cloud), 2 runs | 0.967 / 0.960 | 0.967 / 0.960 | 15/15 | — |
| **Qwen3.5 2B, fine-tuned** (distil labs, 1,512 synthetic rows) | **0.947** | 0.947 | 15/15 | — |
| **Qwen3.5 0.8B, fine-tuned** (distil labs, 1,512 synthetic rows) | **0.967** | 0.967 | 15/15 | — |
| **Qwen3.5 0.8B, fine-tuned, local** (llama-server on an M2 Pro, offline) | **0.960** | 0.960 | 15/15 | 1.4 s |
| **LFM2.5 350M, fine-tuned, local** (llama-server on an M2 Pro, offline) | **0.907** | 0.907 | 15/15 | 1.05 s |

The fine-tuned 0.8B model matches the cloud teacher on every class, including all traps and sensor faults,
while the same model untrained gets 3% right. Platform scores (distil's judge, partial credit) agree:
2B 0.569 → 0.955, 0.8B 0.379 → 0.965, teacher 0.963.

Local speed side by side (same run, one request at a time, both servers loaded): LFM2.5 350M 1.05 s and
Qwen3.5 0.8B 1.76 s median per window. About half of the 350M's time is reading the 2,700-token prompt, mostly
the manual. Model files: 0.76 GB (350M) and 1.6 GB (0.8B), F16 base plus LoRA adapter.

Typical stock-model errors: false alarms on run-up, CIP and changeover windows; evidence as quoted log lines
instead of line numbers; missing keys; paraphrased action texts. The teacher only misses a few early warnings.

### How small can the model be?

The same 1,512 training rows and settings, only the student changed. Scored on the same 150 test windows.

| Fine-tuned student | Size | All correct | Diagnosis correct (ignoring evidence) | Traps correct | distil judge (base → tuned) |
|---|---|---|---|---|---|
| Qwen3.5 2B | 2B | 0.947 | 0.947 | 15/15 | 0.569 → 0.955 |
| **Qwen3.5 0.8B** | 800M | **0.967** | 0.967 | 15/15 | 0.379 → 0.965 |
| **Qwen3 0.6B** | 600M | **0.927** | 0.927 | 15/15 | 0.179 → 0.935 |
| **LFM2.5 350M** | 350M | **0.900** | 0.907 | 15/15 | 0.112 → 0.913 |
| SmolLM2 135M | 135M | 0.187 | 0.240 | 0/15 | 0.017 → 0.392 |

From 350M up, fine-tuned models get every trap right, and their remaining errors are early warnings, mostly
motor overload and bearing wear before the first warning code. A fine-tuned 350M model scores about twice the
stock Qwen3.5 4B (0.473) at less than a tenth of its size. At 135M the model learns the output format but not
the task. A gemma-3 270M run trained, but distil's evaluation could not load its adapter (platform-side, refunded).

## Notes

- The system prompt is built from the spec (`python3 -m sim prompt`). Changing the spec changes
  the prompt, so freeze the spec once training starts.
- The simulator is the only source of test labels. Never take test labels from the teacher.

## Additional interactive UI and fine-tuning methodology

[Factory Observatory](alternatives/factory-observatory/README.md) is a supplementary interactive Three.js factory UI with its own setup and documented fine-tuning evaluation. All additional code, research, results and its separate walkthrough are contained in [`alternatives/factory-observatory/`](alternatives/factory-observatory/). The submitted FL-200 project and official competition video above remain unchanged.

![Factory Observatory: animated bottling line and its live evidence stream](alternatives/factory-observatory/preview.png)
