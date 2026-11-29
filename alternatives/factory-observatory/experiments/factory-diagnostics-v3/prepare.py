"""Create frozen simulator-supervised JSONL; final test never enters dataset/."""
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import re

from simulator import LABELS, VERSION, digest, make_episode, make_scenario, visible_events

ROOT = Path(__file__).resolve().parent
PARTITIONS = {"train": 100, "dev": 10, "test": 40}  # families per label


def write_json(path, value):
    path.write_text(json.dumps(value, separators=(",", ":")) + "\n" if path.name == "episodes.json" else json.dumps(value, indent=2) + "\n")


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows))


def messages(episode):
    return {"messages": [{"role": "user", "content": episode["input"]},
                         {"role": "assistant", "content": episode["condition"]}]}


def audit(episodes, scenarios):
    families = defaultdict(set)
    texts, observations, bundles = defaultdict(set), defaultdict(set), defaultdict(set)
    structural = defaultdict(set)
    max_characters = 0
    for e in episodes:
        split = e["split"]
        families[e["family_id"]].add(split)
        texts[digest(e["input"])].add(split)
        # Preserve measured numbers/timing but remove run/event/bottle IDs and text.
        visible = visible_events(e["events"], e["cutoff_s"])
        normalized = []
        for event in visible:
            values = {k: v for k, v in event["values"].items()
                      if k not in ("arrival_id", "bottle_id", "trigger_id", "frame_id")}
            normalized.append([round(event["t"] - visible[0]["t"], 4), event["station"], values])
        observations[digest([e["profile"]["persistence_s"], normalized])].add(split)
        # Report shared mechanism templates honestly; numeric uniqueness is not
        # evidence of generalization to new physics or new language templates.
        structural[digest(re.sub(r"\d+(?:\.\d+)?", "#", "\n".join(x["message"] for x in visible)))].add(split)
        for n in e["notes"]:
            assert n["t"] <= e["cutoff_s"]
        body = "\n".join(x["message"] for x in visible) + "\n" + "\n".join(n["text"] for n in e["notes"])
        assert not any(label in body for label in LABELS)
        assert e["family_id"] not in e["input"] and e["split"] + "-" not in e["input"]
        assert all(x["t"] <= e["cutoff_s"] for x in visible)
        assert all(i in {x["id"] for x in visible + e["notes"]} for i in e["evidence_ids"])
        max_characters = max(max_characters, len(e["input"]))
    for s in scenarios:
        bundles[digest([s.step_s, s.threshold_s, s.capacity, s.supply_period, s.supply_phase,
                        s.start_tick, s.end_tick, s.cutoff_tick, s.planned_hold])].add(s.split)
    phrasing_counts = {split: {label: dict(Counter(
        "receive_acquire" if "Receive permit" in e["input"] else "entry_strobe"
        for e in episodes if e["split"] == split and e["condition"] == label and e["variant"] == "retrofit"))
        for label in LABELS} for split in PARTITIONS}
    for split, count in PARTITIONS.items():
        for label in LABELS:
            assert phrasing_counts[split][label] == {"receive_acquire": count//2, "entry_strobe": count//2}
    crosses = lambda groups: sum(len(splits) > 1 for splits in groups.values())
    result = dict(cross_split_families=crosses(families), cross_split_exact_inputs=crosses(texts),
                  cross_split_normalized_observations=crosses(observations),
                  cross_split_parameter_bundles=crosses(bundles),
                  shared_number_masked_render_templates=crosses(structural),
                  future_events_in_inputs=0, future_notes_in_inputs=0, gold_labels_in_event_or_note_text=0,
                  derived_diagnostic_counters_in_public_events=0,
                  oracle_observations="raw timestamped readings from last20 events plus contemporaneous notes; no pre-window diagnostic history",
                  material_note_episodes=sum("n1" in e["evidence_ids"] for e in episodes),
                  note_presence_by_label={label: sum(bool(e["notes"]) for e in episodes if e["condition"] == label) for label in LABELS},
                  independent_rendering_phrases_by_split_label=phrasing_counts,
                  maximum_input_characters=max_characters,
                  maximum_input_approximate_tokens=(max_characters + 2) // 3,
                  token_estimator="characters / 3; conservative estimate, not a model tokenizer",
                  passed=True)
    assert not any(result[k] for k in ("cross_split_families", "cross_split_exact_inputs",
                                      "cross_split_normalized_observations", "cross_split_parameter_bundles"))
    assert max_characters <= 3600, "Input exceeds the approximate 1200-token ceiling"
    return result


def main():
    for dirname in ("data", "dataset"):
        (ROOT / dirname).mkdir(exist_ok=True)
    episodes, scenarios = [], []
    retained_source = set()
    for split, count in PARTITIONS.items():
        for label in LABELS:
            for index in range(count):
                scenario = make_scenario(split, label, index)
                scenarios.append(scenario)
                if split == "train" and index % 5 == 0:
                    retained_source.add(scenario.family_id)
                for variant in ("source", "retrofit"):
                    episode = make_episode(scenario, variant)
                    assert episode["condition"] == label, (scenario, episode["condition"])
                    episodes.append(episode)
    checks = audit(episodes, scenarios)
    write_json(ROOT / "data/episodes.json", dict(version=VERSION, labels=LABELS, episodes=episodes))
    write_json(ROOT / "data/scenarios.private.json", dict(version=VERSION, scenarios=[asdict(s) for s in scenarios]))
    split_rows = {split: [e for e in episodes if e["split"] == split] for split in PARTITIONS}
    for split, rows in split_rows.items():
        write_jsonl(ROOT / "data" / f"{split}.jsonl", rows)
    train = [e for e in split_rows["train"] if e["variant"] == "retrofit" or e["family_id"] in retained_source]
    dev = split_rows["dev"]
    write_jsonl(ROOT / "dataset/train.jsonl", [messages(e) for e in train])
    write_jsonl(ROOT / "dataset/test.jsonl", [messages(e) for e in dev])
    files = ["dataset/train.jsonl", "dataset/test.jsonl", "data/train.jsonl", "data/dev.jsonl", "data/test.jsonl", "data/episodes.json", "data/scenarios.private.json"]
    manifest = dict(version=VERSION, frozen=True, generator_seed=98623,
                    revision_reason="Independent audit found physical-seed parity leaked label groups through synonyms. V3 assigns balanced nuisance phrases using a separate SHA256 rendering RNG; no final prediction outcomes informed the revision.",
                    prior_run_disposition="factory-diagnostics is incomplete sealed pilot only; 319 base final-view predictions were journaled, no aggregate final metrics inspected before audit-driven revision.",
                    supervision="deterministic simulation SFT; no teacher labels or augmentation",
                    output_format="one of six exact labels, no JSON or explanation",
                    evidence_contract="duration/attempt counts derived from visible raw timestamped observations; hold authorization requires note n1",
                    partition_unit="physical scenario family; source/retrofit views never separated",
                    independence="disjoint causal parameter bundles and RNG seeds; mechanisms and renderer templates shared",
                    families={split: sorted({e["family_id"] for e in rows}) for split, rows in split_rows.items()},
                    counts={split: dict(families=len(rows)//2, episodes=len(rows),
                                       labels=dict(Counter(e["condition"] for e in rows))) for split, rows in split_rows.items()},
                    upload=dict(train_rows=len(train), train_retrofit_rows=600, train_source_rows=120,
                                source_retention="120 / 600 source families = 20%; 120 / 720 upload rows = 16.7%",
                                test_rows=len(dev), test_partition="dev", final_test_uploaded=False,
                                training_episode_ids=[e["id"] for e in train], development_episode_ids=[e["id"] for e in dev]),
                    checks=checks, hashes={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in files},
                    limitations=["Invented line with simple discrete conveyor mechanics; not validated against a factory.",
                                 "Balanced synthetic prevalence and one unresolved primary fault per run.",
                                 "Distinct timing/configuration bundles are held out, while fault physics and text templates are shared.",
                                 "No evidence of real installation transfer or superiority over contextual rules is implied.",
                                 "The first trained output is a label only; oracle evidence is displayed separately.",
                                 "Input token ceiling is estimated by characters/3 unless a tokenizer audit is separately supplied."])
    write_json(ROOT / "data/manifest.json", manifest)
    write_json(ROOT / "data/integrity.json", checks)
    sections = ["# Actual frozen dataset samples", "These examples are copied from generated training/development inputs. Labels are simulator supervision, not model predictions.",
                "720 upload training rows: 600 retrofit + 120 source (20% source-family retention; 16.7% of rows). Upload test has 120 development views. The 480 final views stay local in `data/test.jsonl`.",
                "One physical run has two text renderings. Its recorded cutoff, state and condition stay fixed. Recovery cases are labeled normal only after observable resumed production; early symptoms abstain."]
    sample_specs = [("train", "normal", "source"), ("train", "transfer_jam", "retrofit"),
                    ("dev", "cap_feed_interruption", "retrofit"), ("dev", "insufficient_evidence", "source")]
    for split, label, variant in sample_specs:
        e = next(e for e in episodes if e["split"] == split and e["condition"] == label and e["variant"] == variant)
        sections += [f"## {e['id']}", "```text\n" + e["input"] + "\n```", f"Expected output: `{e['condition']}`. Oracle evidence: {', '.join(e['evidence_ids'])}."]
    e = next(e for e in episodes if e["split"] == "train" and "I approved" in e["notes"][0]["text"])
    sections += ["## Material maintenance-note example: " + e["id"],
                 "The log shows inhibited transfer and refused downstream acceptance. The contemporaneous note establishes that this pause is authorized. Removing the note makes the conservative oracle abstain.",
                 "```text\n" + e["input"] + "\n```", "Expected output: `normal`. Essential evidence includes `n1`."]
    (ROOT / "SAMPLES.md").write_text("\n\n".join(sections) + "\n")
    print(json.dumps(dict(counts=manifest["counts"], upload={k: v for k, v in manifest["upload"].items() if not k.endswith("ids")}, checks=checks), indent=2))


if __name__ == "__main__":
    main()
