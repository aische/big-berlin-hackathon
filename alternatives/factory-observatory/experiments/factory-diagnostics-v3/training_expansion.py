"""Separate train-only physical families for independently audited teacher labels.

Never rewrites the frozen benchmark or accepts teacher-generated prose as physical
truth. Public inputs contain no expected output. Private oracle labels are keyed
by SHA256 of exact UTF-8 input bytes. The balanced128 file is a local preview; a
platform random128 smoke subset must be audited against the entire private map.
"""
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random

from simulator import (LABELS, Scenario, make_episode, oracle, rendering_assignment,
                       simulate, visible_events)

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "training/teacher-expansion"
EXPANSION_SEED = 202611291500
PER_CLASS = 250


def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def jsonl_write(path, values):
    path.write_text("".join(json.dumps(v, separators=(",", ":")) + "\n" for v in values))


def bundle(s):
    # Same definition used by the frozen benchmark's parameter collision audit.
    return (s.step_s, s.threshold_s, s.capacity, s.supply_period, s.supply_phase,
            s.start_tick, s.end_tick, s.cutoff_tick, s.planned_hold)


def candidate(index, requested_label, within_class_index):
    """A disjoint parameter namespace, with overlapping operating ranges.

    The fractional cadence offset deliberately prevents identical frozen bundles;
    capacity, supply gaps, cutoff and recovery schedules also vary causally. Shared
    physics is disclosed: different combinations are not unseen fault mechanisms.
    """
    seed = 9000001 + index * 13
    rng = random.Random(seed)
    # Unique cadence lattice in the same operating range, offset from every
    # frozen cadence; randomized recipe order keeps cadence independent of label.
    step = round(.8001 + index * .0005, 4)
    threshold = round(step * (2.04 + rng.randrange(40) * .02), 5)
    cutoff = rng.randrange(16, 30)
    start, end, fault, hold = cutoff-4, 1000, requested_label, False
    if requested_label == "normal":
        mode = within_class_index % 6
        if mode < 4:
            fault = LABELS[mode+1]
            end = cutoff - rng.randrange(3, 6)
            start = end - rng.randrange(2, 6)
        else:
            fault = "none"
            hold = mode == 4
    elif requested_label == "insufficient_evidence":
        fault = LABELS[1 + within_class_index % 4]
        start = cutoff
    return Scenario(f"exp3-{index:05d}", "train_expansion", seed, step, threshold,
                    rng.randrange(2, 6), rng.randrange(4, 11), rng.randrange(4),
                    fault, start, end, cutoff, hold, rng.randrange(10000, 99999),
                    rendering_assignment("train_expansion", requested_label, PER_CLASS)[within_class_index])


def public_row(episode):
    return dict(id=episode["id"], family_id=episode["family_id"], variant=episode["variant"],
                input=episode["input"], input_sha256=sha_text(episode["input"]))


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    frozen_manifest = json.loads((ROOT / "data/manifest.json").read_text())
    frozen_before = {name: file_hash(ROOT / name) for name in frozen_manifest["hashes"]}
    assert frozen_before == frozen_manifest["hashes"], "Frozen benchmark changed before expansion"
    frozen_raw = json.loads((ROOT / "data/scenarios.private.json").read_text())["scenarios"]
    frozen_scenarios = [Scenario(**s) for s in frozen_raw]
    frozen_bundles = {bundle(s) for s in frozen_scenarios}
    frozen_seeds = {s.seed for s in frozen_scenarios}
    frozen_families = {s.family_id for s in frozen_scenarios}
    frozen_inputs = set()
    for split in ("train", "dev", "test"):
        with (ROOT / "data" / f"{split}.jsonl").open() as stream:
            for line in stream:
                frozen_inputs.add(sha_text(json.loads(line)["input"]))

    # Interleave label generation so IDs and deterministic physical seeds do not
    # expose a label block or integer-parity grouping. Intent stays private and
    # is used only to stratify generation; the visible-observation oracle labels.
    recipes = [(label, index) for label in LABELS for index in range(PER_CLASS)]
    random.Random(EXPANSION_SEED).shuffle(recipes)
    scenarios, views, private_oracle = [], [], {}
    actual_counts = Counter()
    new_bundles, new_seeds, new_ids = set(), set(), set()
    for index, (requested, within_class_index) in enumerate(recipes):
        s = candidate(index, requested, within_class_index)
        assert bundle(s) not in frozen_bundles | new_bundles
        assert s.seed not in frozen_seeds | new_seeds and s.family_id not in frozen_families | new_ids
        new_bundles.add(bundle(s)); new_seeds.add(s.seed); new_ids.add(s.family_id)
        scenarios.append(s)
        pair = [make_episode(s, variant) for variant in ("source", "retrofit")]
        # simulate() asserts physical conservation/causal completion every tick.
        for e in pair:
            visible = visible_events(e["events"], e["cutoff_s"])
            actual, evidence = oracle(visible, e["profile"], e["notes"])
            assert actual == e["condition"]
            assert actual == requested, "Generator strata no longer match observable truth"
            assert all(event["t"] <= e["cutoff_s"] for event in visible)
            assert all(note["t"] <= e["cutoff_s"] for note in e["notes"])
            assert not any(label in message for label in LABELS for message in
                           [event["message"] for event in visible] + [n["text"] for n in e["notes"]])
            row = public_row(e)
            assert row["input_sha256"] not in frozen_inputs | private_oracle.keys()
            assert e["family_id"] not in e["input"] and str(s.seed) not in e["input"]
            views.append(row)
            private_oracle[row["input_sha256"]] = dict(condition=actual, evidence_ids=evidence,
                id=e["id"], family_id=e["family_id"], variant=e["variant"], cutoff_s=e["cutoff_s"],
                rendering_bit=s.rendering_bit, provenance="oracle from visible raw events and notes; not teacher label")
        assert [(e["t"], e["values"]) for e in pair[0]["events"]] == [(e["t"], e["values"]) for e in pair[1]["events"]]
        actual_counts[pair[0]["condition"]] += 1

    # 42 source + 208 retrofit rows/class => 252:1248, approximately 1:5.
    # Both the selected retrofit rows and all physical families remain exactly
    # balanced across rendering nuisance bits within every class.
    selected_source = set()
    for label in LABELS:
        for bit in (0, 1):
            ids = sorted(s.family_id for s in scenarios if s.rendering_bit == bit and
                         private_oracle[next(v["input_sha256"] for v in views if v["family_id"] == s.family_id and v["variant"] == "source")]["condition"] == label)
            rng = random.Random(sha_text(f"source-choice-v3:{label}:{bit}"))
            rng.shuffle(ids)
            selected_source.update(ids[:21])
    inputs = [row for row in views if row["variant"] == ("source" if row["family_id"] in selected_source else "retrofit")]
    random.Random(EXPANSION_SEED+1).shuffle(inputs)
    smoke = []
    for label_index, label in enumerate(LABELS):
        quotas = {"source": 4 if label_index < 3 else 3,
                  "retrofit": (22 if label_index < 2 else 21) - (4 if label_index < 3 else 3)}
        for variant, count in quotas.items():
            pool = [r for r in inputs if r["variant"] == variant and private_oracle[r["input_sha256"]]["condition"] == label]
            smoke.extend(pool[:count])
    random.Random(EXPANSION_SEED+2).shuffle(smoke)
    assert len(inputs) == 1500 and len(smoke) == 128
    assert len({r["family_id"] for r in inputs}) == 1500
    assert actual_counts == Counter({label: PER_CLASS for label in LABELS})
    assert max(len(r["input"]) for r in views) <= 3600
    jsonl_write(OUTPUT / "inputs.jsonl", inputs)
    jsonl_write(OUTPUT / "paired-views.jsonl", views)
    jsonl_write(OUTPUT / "smoke-inputs.jsonl", smoke)
    json_write(OUTPUT / "smoke-ids.json", [r["id"] for r in smoke])
    json_write(OUTPUT / "private-oracle.json", private_oracle)
    json_write(OUTPUT / "scenarios.private.json", [asdict(s) for s in scenarios])
    def distribution(rows, field):
        return dict(Counter(private_oracle[r["input_sha256"]][field] for r in rows))
    checks = dict(cross_frozen_parameter_bundles=0, cross_frozen_seeds=0, cross_frozen_family_ids=0,
                  cross_frozen_exact_inputs=0, duplicate_new_families=0, duplicate_new_parameter_bundles=0,
                  future_observations=0, naked_reference_labels_in_evidence=0,
                  observable_oracle_agreement=True, physical_invariants=True, paired_truth_identical=True,
                  all_teacher_inputs_unlabeled=True, maximum_input_characters=max(len(r["input"]) for r in inputs),
                  frozen_benchmark_unchanged={name: file_hash(ROOT / name) for name in frozen_before} == frozen_before)
    assert checks["frozen_benchmark_unchanged"]
    paths = ("inputs.jsonl", "paired-views.jsonl", "smoke-inputs.jsonl", "smoke-ids.json", "private-oracle.json", "scenarios.private.json")
    manifest = dict(version="factory-v3-teacher-expansion-1", purpose="training only; never development or final evaluation",
                    generator_seed=EXPANSION_SEED, families=1500, paired_views=3000, teacher_input_rows=1500,
                    selected_variants=dict(Counter(r["variant"] for r in inputs)), selected_labels=distribution(inputs, "condition"),
                    smoke_rows=128, smoke_labels=distribution(smoke, "condition"),
                    smoke_note="Local balanced preview only. Platform smoke may randomly select128 from all1500; audit against full private map.",
                    hashes={p: file_hash(OUTPUT / p) for p in paths}, frozen_benchmark_manifest_sha256=file_hash(ROOT / "data/manifest.json"),
                    input_hash_definition="SHA256 of exact input string UTF-8 bytes, without JSON encoding",
                    checks=checks, rendering_by_label={label:dict(Counter(private_oracle[r["input_sha256"]]["rendering_bit"] for r in inputs
                        if r["variant"] == "retrofit" and private_oracle[r["input_sha256"]]["condition"] == label)) for label in LABELS},
                    supervision_boundary="Teacher receives input only and writes an exact label. Compare against private oracle; reject disagreement instead of replacing teacher output.",
                    limitations=["Invented causal simulator, not real industrial observations.",
                                 "New combinations share mechanisms and templates with the frozen benchmark.",
                                 "Teacher-label agreement is an audit filter, not proof of teacher-prose fidelity; no teacher prose is requested."])
    json_write(OUTPUT / "manifest.json", manifest)
    samples = ["# New train-only teacher input samples", "Reference labels below are PRIVATE simulator review material; they are absent from public inputs.jsonl."]
    for label in LABELS:
        row = next(r for r in inputs if private_oracle[r["input_sha256"]]["condition"] == label)
        samples += [f"## {row['id']}", "```text\n" + row["input"] + "\n```", f"Private oracle: `{label}`."]
    (OUTPUT / "SAMPLES.private.md").write_text("\n\n".join(samples) + "\n")
    print(json.dumps({k: manifest[k] for k in ("families", "teacher_input_rows", "selected_variants", "selected_labels", "smoke_rows", "checks", "rendering_by_label")}, indent=2))


if __name__ == "__main__":
    main()
