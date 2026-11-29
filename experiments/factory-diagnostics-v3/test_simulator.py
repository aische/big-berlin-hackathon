"""Behavioral checks for physics, conservative labeling, leakage and frozen files."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import unittest

from simulator import (LABELS, STATIONS, make_episode, make_scenario, oracle,
                       render_message, rendering_assignment, simulate, visible_events)

ROOT = Path(__file__).resolve().parent


class PhysicsTests(unittest.TestCase):
    def test_renderer_nuisance_balanced_per_label_not_seed_parity(self):
        for split, count in (("train", 100), ("dev", 10), ("test", 40)):
            phrase_label_counts = {0: {}, 1: {}}
            for label in LABELS:
                assignments = rendering_assignment(split, label, count)
                for bit in (0, 1):
                    phrase_label_counts[bit][label] = assignments.count(bit)
                self.assertEqual(assignments.count(0), count//2)
                self.assertEqual(assignments.count(1), count//2)
                scenarios = [make_scenario(split, label, i) for i in range(count)]
                self.assertEqual([s.rendering_bit for s in scenarios], assignments)
                self.assertEqual(len({s.seed % 2 for s in scenarios}), 1)
                self.assertEqual(len({s.rendering_bit for s in scenarios}), 2)
            # Optimal lookup using only the phrase bit has exactly chance-level
            # accuracy on the balanced six-class benchmark, in every partition.
            phrase_only_correct = sum(max(counts.values()) for counts in phrase_label_counts.values())
            self.assertEqual(phrase_only_correct / (count * len(LABELS)), 1/6)
        s = make_scenario("train", "transfer_jam", 0)
        a, b = [make_episode(replace(s, rendering_bit=bit), "retrofit") for bit in (0, 1)]
        self.assertNotEqual(a["input"], b["input"])
        self.assertEqual(a["condition"], b["condition"])
        self.assertEqual([e["values"] for e in a["events"]], [e["values"] for e in b["events"]])

    def test_conservation_and_causal_processing_at_every_step(self):
        for label in LABELS:
            for index in range(8):
                events = simulate(make_scenario("train", label, index))
                previous_exits = 0
                for offset in range(0, len(events), 5):
                    row = {e["station"]: e["values"] for e in events[offset:offset+5]}
                    self.assertEqual(row["infeed"]["arrivals"], row["outfeed"]["exited"] + sum(v["queue"] for v in row.values()))
                    counts = [row["infeed"]["arrivals"], row["filler"]["completed"], row["capper"]["completed"],
                              row["inspection"]["completed"], row["outfeed"]["exited"]]
                    self.assertEqual(counts, sorted(counts, reverse=True))
                    self.assertLessEqual(row["outfeed"]["exited"] - previous_exits, 1)
                    previous_exits = row["outfeed"]["exited"]
                    self.assertTrue(all(type(v) in (int, float, bool) for station in row.values() for v in station.values()))

    def test_early_decisive_and_recovered_cutoffs(self):
        for label in LABELS[1:5]:
            for index in range(2):  # Initial twelve-family-style smoke suite.
                s = make_scenario("train", label, index)
                episode = make_episode(s, "source")
                raw = simulate(s)
                early = visible_events(raw, round(s.start_tick * s.step_s, 4))
                self.assertEqual(oracle(early, episode["profile"])[0], "insufficient_evidence")
                self.assertEqual(episode["condition"], label)
                recovered = replace(s, end_tick=s.start_tick+3, cutoff_tick=s.start_tick+8)
                self.assertEqual(make_episode(recovered, "source")["condition"], "normal")

    def test_matched_hold_and_jam(self):
        jam = make_scenario("train", "transfer_jam", 0)
        held = replace(jam, fault="none", planned_hold=True)
        self.assertEqual(make_episode(jam, "source")["condition"], "transfer_jam")
        self.assertEqual(make_episode(held, "source")["condition"], "normal")

    def test_maintenance_note_is_required_to_explain_hold(self):
        s = make_scenario("train", "normal", 4)
        e = make_episode(s, "retrofit")
        visible = visible_events(e["events"], e["cutoff_s"])
        self.assertEqual(oracle(visible, e["profile"], e["notes"])[0], "normal")
        self.assertEqual(oracle(visible, e["profile"])[0], "insufficient_evidence")
        future_note = [dict(e["notes"][0], t=e["cutoff_s"] + 1)]
        self.assertEqual(oracle(visible, e["profile"], future_note)[0], "insufficient_evidence")
        self.assertIn("n1", e["evidence_ids"])

    def test_raw_window_must_establish_duration_and_count(self):
        for label in LABELS[1:5]:
            e = make_episode(make_scenario("train", label, 0), "source")
            visible = visible_events(e["events"], e["cutoff_s"])
            self.assertEqual(oracle(visible, e["profile"], e["notes"])[0], label)
            # Injected pre-window counter values must not rescue an unsupported
            # single snapshot or change the label of the sufficient raw window.
            for event in visible:
                event["values"].update(blocked_s=9999, missed_attempts=9999,
                                       missed_s=9999, mismatch_streak=9999, no_supply_s=9999)
            self.assertEqual(oracle(visible[-5:], e["profile"], e["notes"])[0], "insufficient_evidence")
            self.assertEqual(oracle(visible, e["profile"], e["notes"])[0], label)

    def test_same_physics_different_rendering(self):
        for label in LABELS:
            s = make_scenario("train", label, 0)
            a, b = [make_episode(s, variant) for variant in ("source", "retrofit")]
            self.assertEqual(a["condition"], b["condition"])
            self.assertEqual(a["cutoff_s"], b["cutoff_s"])
            self.assertEqual([(e["t"], e["station"], e["values"]) for e in a["events"]],
                             [(e["t"], e["station"], e["values"]) for e in b["events"]])
            self.assertNotEqual(a["input"], b["input"])

    def test_future_events_cannot_change_cutoff_label(self):
        s = make_scenario("train", "insufficient_evidence", 0)
        e = make_episode(s, "retrofit")
        raw = simulate(s)
        modified = deepcopy(raw)
        for event in modified:
            if event["t"] > e["cutoff_s"]:
                event["values"] = {key: False for key in event["values"]}
        self.assertEqual(visible_events(raw, e["cutoff_s"]), visible_events(modified, e["cutoff_s"]))
        self.assertEqual(oracle(visible_events(modified, e["cutoff_s"]), e["profile"])[0], "insufficient_evidence")
        self.assertEqual(oracle([], e["profile"])[0], "insufficient_evidence")

    def test_persistence_requires_declared_context(self):
        s = make_scenario("train", "transfer_jam", 0)
        e = make_episode(s, "source")
        events = visible_events(e["events"], e["cutoff_s"])
        profile = dict(e["profile"], persistence_s=10000)
        self.assertEqual(oracle(events, profile)[0], "insufficient_evidence")
        for event in events:
            if event["station"] == "filler":
                event["values"]["downstream_available"] = False
                event["values"]["transfer_requested"] = False
            if event["station"] == "outfeed":
                event["values"]["planned_hold"] = True
                event["values"]["downstream_available"] = False
        notes = [dict(id="n1", t=e["cutoff_s"], text="Scheduled downstream pause is authorized.")]
        self.assertEqual(oracle(events, e["profile"], notes)[0], "normal")


class FrozenDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads((ROOT / "data/episodes.json").read_text())
        cls.episodes = cls.payload["episodes"]
        cls.manifest = json.loads((ROOT / "data/manifest.json").read_text())

    def test_counts_pair_grouping_and_balance(self):
        self.assertEqual(len(self.episodes), 1800)
        grouped = {}
        for e in self.episodes:
            grouped.setdefault(e["family_id"], []).append(e)
        self.assertEqual(len(grouped), 900)
        for views in grouped.values():
            self.assertEqual({e["variant"] for e in views}, {"source", "retrofit"})
            self.assertEqual(len({(e["split"], e["condition"]) for e in views}), 1)
        for split, per_class in (("train", 200), ("dev", 20), ("test", 80)):
            for label in LABELS:
                self.assertEqual(sum(e["split"] == split and e["condition"] == label for e in self.episodes), per_class)

    def test_uploads_exclude_final_and_match_visible_input(self):
        uploads = {}
        for name in ("train", "test"):
            uploads[name] = [json.loads(line) for line in (ROOT / "dataset" / f"{name}.jsonl").read_text().splitlines()]
        self.assertEqual(len(uploads["train"]), 720)
        self.assertEqual(len(uploads["test"]), 120)
        final_inputs = {e["input"] for e in self.episodes if e["split"] == "test"}
        for rows in uploads.values():
            for row in rows:
                self.assertEqual([m["role"] for m in row["messages"]], ["user", "assistant"])
                self.assertNotIn(row["messages"][0]["content"], final_inputs)
                self.assertIn(row["messages"][1]["content"], LABELS)
        self.assertEqual({row["messages"][0]["content"] for row in uploads["test"]},
                         {e["input"] for e in self.episodes if e["split"] == "dev"})

    def test_oracle_evidence_visibility_and_no_private_truth_in_text(self):
        for e in self.episodes:
            visible = visible_events(e["events"], e["cutoff_s"])
            self.assertEqual(oracle(visible, e["profile"], e["notes"])[0], e["condition"])
            self.assertLessEqual(len(visible), 20)
            self.assertTrue(set(e["evidence_ids"]) <= {event["id"] for event in visible + e["notes"]})
            for event in visible:
                self.assertIn(event["message"], e["input"])
                self.assertLessEqual(event["t"], e["cutoff_s"])
                self.assertFalse(any(label in event["message"] for label in LABELS))
                self.assertFalse(set(event["values"]) & {"planned_hold", "no_supply_s", "blocked_s", "missed_attempts", "missed_s", "mismatch_streak"})
            for event in e["events"]:
                if event["t"] > e["cutoff_s"]:
                    self.assertNotIn(f"{event['id']} {event['t']:g}s ", e["input"])
            for note in e["notes"]:
                self.assertLessEqual(note["t"], e["cutoff_s"])
                self.assertFalse(any(label in note["text"] for label in LABELS))
            self.assertNotIn(e["family_id"], e["input"])
            self.assertLessEqual(len(e["input"]), 3600)

    def test_manifest_hashes(self):
        for path, expected in self.manifest["hashes"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), expected)
        self.assertTrue(self.manifest["checks"]["passed"])
        self.assertFalse(self.manifest["upload"]["final_test_uploaded"])


if __name__ == "__main__":
    unittest.main()
