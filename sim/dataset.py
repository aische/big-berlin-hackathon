"""Turn simulator runs into labelled log windows and distil labs dataset files."""

from __future__ import annotations

import json
import random
from pathlib import Path

from .simulator import FAULTS, Line, Scenario, simulate

WINDOW = 30
MAX_EVIDENCE = 5


# ---------- windows and labels ----------
def window_text(lines: list[Line]) -> str:
    return "\n".join(f"[{i:02d}] {ln.text}" for i, ln in enumerate(lines, 1))


def window_valid(lines: list[Line], start: int, end: int) -> bool:
    """A line tied to an anchor (run-up after START, W-112 during CIP) needs its anchor inside the window."""
    return all(ln.anchor is None or start <= ln.anchor <= end for ln in lines[start : end + 1])


def label_window(win: list[Line], spec: dict) -> dict:
    """Ground truth for a window, derived from the symptom lines in it (the latest fault wins)."""
    signs = [(i, ln) for i, ln in enumerate(win, 1) if ln.sign]
    if not signs:
        return {"status": "normal", "fault": "none", "component": "none", "action": "none", "evidence": []}
    fault, component = signs[-1][1].fault, signs[-1][1].component
    signs = [(i, ln) for i, ln in signs if ln.fault == fault]
    status = "alarm" if any(ln.kind == "alarm" for _, ln in signs) else "warning"
    # strongest evidence first, latest first within a kind; then back to line order
    ranked = sorted(signs, key=lambda x: (-x[1].priority, -x[0]))[:MAX_EVIDENCE]
    return {
        "status": status,
        "fault": fault,
        "component": component,
        "action": spec["faults"][fault]["action"][status],
        "evidence": sorted(i for i, _ in ranked),
    }


def label(lines: list[Line], start: int, end: int, scenario: Scenario, spec: dict) -> dict:
    return label_window(lines[start : end + 1], spec)


def answer_json(lbl: dict) -> str:
    return json.dumps(lbl, ensure_ascii=False)


# ---------- system prompt (the model's contract) ----------
def system_prompt(spec: dict) -> str:
    m = spec["machine"]
    sensors = "\n".join(
        f"- {k}: {s['name']}, normal {s['normal'][0]}-{s['normal'][1]} {s['unit']}" for k, s in spec["sensors"].items()
    )
    codes = "\n".join(f"- {c}: {t}" for c, t in spec["codes"].items())
    rules = "\n".join(f"- {r}" for r in spec["rules"])
    faults = "\n".join(
        f"- {name}: component {f['component']}; {f['signature']}.\n"
        f"  warning action: \"{f['action']['warning']}\"\n  alarm action: \"{f['action']['alarm']}\""
        for name, f in spec["faults"].items()
    )
    fmts = "\n".join(f"- {v.strip()}" for v in spec["formats"].values())
    return f"""You monitor the {m['name']} ({m['id']}). {m['description'].strip()}
You receive the last {WINDOW} numbered log lines of the machine. Decide the machine's condition.

Log formats:
{fmts}

Sensors (log interval {spec['log_interval_seconds']} s):
{sensors}

Codes:
{codes}

Rules:
{rules}

Faults:
{faults}
For valve_clog use the valve number, e.g. filler_valve_V3. For sensor_fault use the sensor key, e.g. sensor_brg.

Output one JSON object with exactly these keys:
- "status": "normal" (no symptom of a fault), "warning" (symptoms or W- codes of a fault, no E- code yet) or "alarm" (the fault's E- code is in the window)
- "fault": one of "none", {", ".join(f'"{f}"' for f in FAULTS)}
- "component": the affected component, or "none"
- "action": the exact action text for that fault and status from the list above, or "none"
- "evidence": up to {MAX_EVIDENCE} line numbers that show the fault (E- and W- codes, operator symptom notes, QC deviations, readings out of range), ascending; [] when normal
Output only the JSON object."""


# ---------- sampling ----------
def sample_window(rng: random.Random, fault: str, status: str, context: str | None, seed: int, spec: dict,
                  tricky: bool = False, max_tries: int = 50):
    """Simulate runs until one has a window of WINDOW lines with the wanted label."""
    for attempt in range(max_tries):
        sc = Scenario.random(rng, fault=fault, context=context, seed=seed * 1000 + attempt)
        lines = simulate(sc, spec)
        if len(lines) < WINDOW:
            continue
        candidates = []
        for end in range(WINDOW - 1, len(lines)):
            start = end - WINDOW + 1
            if not window_valid(lines, start, end):
                continue
            lbl = label(lines, start, end, sc, spec)
            if lbl["status"] != status:
                continue
            if tricky and not any(ln.anchor is not None or ln.kind == "event" for ln in lines[start : end + 1]):
                continue
            candidates.append((start, end, lbl))
        if candidates:
            start, end, lbl = rng.choice(candidates)
            meta = {"seed": sc.seed, "fault": sc.fault, "status": status, "context": sc.context,
                    "firmware": sc.firmware, "tricky": tricky}
            return {"question": window_text(lines[start : end + 1]), "answer": answer_json(lbl)}, meta
    raise RuntimeError(f"no window for {fault}/{status}/{context}")


def plan(n: int, rng: random.Random) -> list[tuple[str, str, str | None, bool]]:
    """Class mix: 20% normal (half of them tricky contexts), the rest split over faults x {warning, alarm}."""
    n_normal = max(2, round(n * 0.2))
    items = []
    for i in range(n_normal):
        tricky = i % 2 == 0
        ctx = rng.choice(["startup", "cip", "changeover"]) if tricky else None
        items.append(("none", "normal", ctx, tricky))
    rest = n - n_normal
    combos = [(f, s) for f in FAULTS for s in ("warning", "alarm")]
    for i in range(rest):
        f, s = combos[i % len(combos)]
        items.append((f, s, None, False))
    rng.shuffle(items)
    return items


def build(n: int, seed_base: int, spec: dict):
    rng = random.Random(seed_base)
    rows, metas = [], []
    for i, (fault, status, ctx, tricky) in enumerate(plan(n, rng)):
        row, meta = sample_window(rng, fault, status, ctx, seed_base + i, spec, tricky=tricky)
        rows.append(row)
        metas.append(meta)
    return rows, metas


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------- distil labs files ----------
GEN_INSTRUCTIONS = """Write realistic log windows from the FL-200 filling line described in the task, exactly {window} numbered lines each ([01] to [{window}]).
Each window uses one controller firmware (fw3 key=value or fw2 positional pipe format), mixed with MES lines (QC checks every second interval while running, occasional operator notes in German or English).
Readings come every 30 seconds and change gradually; values stay inside the normal ranges unless a fault or an operating context explains them.
Vary: the fault and its stage (early symptoms only, W- codes, E- code with trip), the valve number and sensor, operating contexts that look alarming but are normal (run-up after START, W-112 during CIP, planned changeover stops), unrelated operator notes, and implausible sensor values that are sensor_fault rather than a machine fault.
The answer follows the task's JSON format exactly and is derived only from the lines in the window. A window never says its own label."""

JUDGE_INSTRUCTIONS = """Compare the predicted JSON with the reference JSON.
Score 1 if "status", "fault", "component" and "action" all match the reference exactly and "evidence" shares at least one line number with the reference (both empty when normal). Ignore key order and whitespace.
Score 0 if any of status, fault, component or action differs, the output is not valid JSON, or it contains anything besides the JSON object."""

VALIDATION_INSTRUCTIONS = """Work out the correct answer from the log lines and the task's rules yourself before reading the answer.
Reject the example if the window does not have exactly the stated number of lines, the log lines break the formats or normal ranges described in the task without a fault or context explaining it, the answer's status, fault, component or action differs from yours, an evidence line number does not point to a symptom line, or the answer contains anything besides the JSON object."""


def job_description(spec: dict) -> dict:
    return {
        "task_description": system_prompt(spec),
        "synthetic_data_generation_instructions": GEN_INSTRUCTIONS.format(window=WINDOW),
        "llm_as_a_judge_instructions": JUDGE_INSTRUCTIONS,
    }


CONFIG_YAML = """# Draft for distil-cli — check against its config rules before uploading.
base:
  task: question-answering
  student_model_name: Qwen3.5-2B          # also train Qwen3.5-4B in parallel
  teacher_model_name: zai.glm-5.3-low-thinking
  llm_num_parallel_requests: 32
tuning:
  num_train_epochs: 2                     # JSON output
  per_device_train_batch_size: 4
  gradient_accumulation_steps: 4
  learning_rate: 2e-4
evaluation:
  llm_as_a_judge_model_name: zai.glm-5.3-low-thinking
synthgen:
  output_is_json: true
  train_generation_target: 1500
  validation_instructions: >-
    {validation}
  mutators:
    - name: situation
      values:
        - "a normal window in steady production"
        - "a normal window with a run-up, CIP cleaning or planned changeover that looks alarming"
        - "early symptoms of a fault: readings drifting out of range, maybe an operator note, no codes yet"
        - "a fault with W- warning codes but no E- code"
        - "a fault reaching its E- code"
      target_distribution: [1, 1, 1, 2, 2]
    - name: firmware
      values: ["fw3 key=value controller lines", "fw2 positional pipe-separated controller lines"]
      target_distribution: [1, 1]
"""


def write_distil_files(out: Path, spec: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "job_description.json").write_text(json.dumps(job_description(spec), ensure_ascii=False, indent=2) + "\n")
    (out / "config.yaml").write_text(CONFIG_YAML.format(validation=" ".join(VALIDATION_INSTRUCTIONS.split())))
    (out / "system_prompt.txt").write_text(system_prompt(spec) + "\n")


def seed_rows(spec: dict, seed_base: int = 0):
    """A handful of hand-picked seed examples: one per fault, plus two tricky normals."""
    rng = random.Random(seed_base)
    picks = [("none", "normal", "startup", True), ("none", "normal", "cip", True),
             ("bearing_wear", "warning", None, False), ("motor_overload", "alarm", None, False),
             ("valve_clog", "warning", None, False), ("conveyor_jam", "alarm", None, False),
             ("sensor_fault", "warning", None, False), ("bearing_wear", "alarm", None, False)]
    rows, metas = [], []
    for i, (f, s, c, t) in enumerate(picks):
        row, meta = sample_window(rng, f, s, c, seed_base + i, spec, tricky=t)
        rows.append(row)
        metas.append(meta)
    return rows, metas
