# Use case: FL-200 offline machine monitor

## Task

Read the last 30 log lines of a bottle filling line and output one JSON verdict: is the machine
healthy, which fault is developing, which component, what to do, and which lines prove it.

## Why it must be a small local model

The monitor runs next to the machine, offline (factory networks are often isolated and operational
data stays in-house). It analyzes a new window every few seconds, so it has to be small and fast on
a laptop or edge box. A small stock model can't do the task even with the full manual in the prompt;
the goal is a fine-tuned small model that matches a big cloud model.

## Input

30 numbered log lines (`[01]` to `[30]`) from the simulated FL-200 line:

- controller lines in one of two firmware formats: fw3 key=value, or fw2 positional pipe-separated
  with numeric codes
- MES lines: QC fill checks and operator notes in German or English, some unrelated to the machine

The system prompt is the full operator manual (sensors and normal ranges, codes, rules, fault
signatures, action texts), built from `machine_spec.yaml` and frozen in `data/system_prompt.txt`.
Prompt plus window is about 3,200 tokens.

## Output

```json
{"status": "warning", "fault": "valve_clog", "component": "filler_valve_V4",
 "action": "clean and recalibrate the affected filling valve at next stop", "evidence": [25, 27, 28, 29, 30]}
```

- `status`: normal | warning | alarm
- `fault`: none | bearing_wear | motor_overload | valve_clog | conveyor_jam | sensor_fault
- `component`: drive_bearing, main_motor, filler_valve_V1..V6, infeed_conveyor, sensor_brg|tmp|vib, or none
- `action`: the manual's exact text for that fault and status, or none
- `evidence`: up to 5 line numbers showing the fault, ascending; [] when normal

## Examples

The 8 seed rows in `data/train.jsonl`, one per fault plus two tricky normals. Three representative ones:

1. CIP cleaning with W-112 warnings during the cycle: `normal`, no fault (the warnings are expected)
2. Bearing temperature jumping to 999.9 / -40.0 / NaN while vibration stays normal: `warning`,
   `sensor_fault`, `sensor_brg` (not bearing wear)
3. Vibration rising, then bearing temperature, then E-431: `alarm`, `bearing_wear`, `drive_bearing`

## Data

- No real data. A simulator generates logs with injected faults, so every window has an exact label.
- `data/test.jsonl`: 150 held-out windows, balanced (5 faults x warning/alarm, 12 each, plus 30 normal,
  half of them traps). Labels come from the simulator, never from a model.
- `data/train.jsonl`: 8 seed rows.
- `data/sim_train.jsonl`: 1,500 simulator-labelled rows, available if distil accepts uploaded training data.

## Costly mistakes

- False alarm on a normal situation that looks alarming: run-up after START, W-112 during CIP,
  planned changeover stop
- Sensor fault reported as a machine fault (replacing a good bearing)
- Confusing similar faults: bearing wear vs motor overload, conveyor jam vs valve clog
- Wrong component (wrong valve number) or invented action text
- Missing an early warning (symptoms present, no codes yet)

## Laptop

Apple M2 Pro, 16 GB RAM, 35 GB free disk. llama.cpp installed (`llama-server`, `llama-quantize`).

## Training plan

- JSON extraction settings: `question-answering`, llm-as-a-judge, `output_is_json: true`, 2 epochs,
  batch 4 x 4, learning rate 2e-4 (draft in `data/config.yaml`)
- Students: Qwen3.5-2B as the main model, Qwen3.5-0.8B in parallel
- Baselines: the same stock models (Ollama, thinking off), phi4-mini 3.8B, the teacher, optionally Gemini

## Open questions for the distil team

- Can we upload our own full training set (`sim_train.jsonl`, 1,500 rows) instead of, or in addition to,
  synthetic generation?
- Is `{"question", "answer"}` the right row format for `question-answering`?
- Any issue with inputs of about 3,200 tokens per row?
