from collections import Counter, defaultdict
import json
from pathlib import Path
import unittest

from simulator import LABELS, Scenario, make_episode
from training_expansion import OUTPUT, ROOT, bundle, file_hash, sha_text


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


class ExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = rows(OUTPUT / "inputs.jsonl")
        cls.paired = rows(OUTPUT / "paired-views.jsonl")
        cls.oracle = json.loads((OUTPUT / "private-oracle.json").read_text())
        cls.scenarios = [Scenario(**s) for s in json.loads((OUTPUT / "scenarios.private.json").read_text())]
        cls.manifest = json.loads((OUTPUT / "manifest.json").read_text())

    def test_unlabeled_inputs_have_one_independent_family_each(self):
        self.assertEqual(len(self.inputs), 1500)
        self.assertEqual(len({r["family_id"] for r in self.inputs}), 1500)
        for row in self.inputs:
            self.assertEqual(set(row), {"id", "family_id", "variant", "input", "input_sha256"})
            self.assertEqual(sha_text(row["input"]), row["input_sha256"])
            self.assertIn(row["input_sha256"], self.oracle)
            body = row["input"].split("Recent events:\n", 1)[1]
            self.assertFalse(any(label in body for label in LABELS))

    def test_balance_and_nuisance_parity(self):
        by_label = defaultdict(Counter)
        bits = defaultdict(Counter)
        for row in self.inputs:
            truth = self.oracle[row["input_sha256"]]
            by_label[truth["condition"]][row["variant"]] += 1
            if row["variant"] == "retrofit":
                bits[truth["condition"]][truth["rendering_bit"]] += 1
        for label in LABELS:
            self.assertEqual(by_label[label], Counter(source=42, retrofit=208))
            self.assertEqual(bits[label], Counter({0: 104, 1: 104}))

    def test_all_new_causal_bundles_and_seeds_disjoint_from_frozen(self):
        frozen = [Scenario(**s) for s in json.loads((ROOT / "data/scenarios.private.json").read_text())["scenarios"]]
        self.assertFalse({bundle(s) for s in self.scenarios} & {bundle(s) for s in frozen})
        self.assertFalse({s.seed for s in self.scenarios} & {s.seed for s in frozen})
        self.assertFalse({s.family_id for s in self.scenarios} & {s.family_id for s in frozen})
        self.assertEqual(len({bundle(s) for s in self.scenarios}), 1500)

    def test_paired_views_share_private_truth_and_partition(self):
        groups = defaultdict(list)
        for row in self.paired:
            groups[row["family_id"]].append(row)
        self.assertEqual(len(groups), 1500)
        for group in groups.values():
            self.assertEqual({r["variant"] for r in group}, {"source", "retrofit"})
            self.assertEqual(len({self.oracle[r["input_sha256"]]["condition"] for r in group}), 1)
        self.assertTrue(all(s.split == "train_expansion" for s in self.scenarios))

    def test_recompute_stratified_samples_from_physics(self):
        scenarios = {s.family_id: s for s in self.scenarios}
        for label in LABELS:
            selected = [r for r in self.inputs if self.oracle[r["input_sha256"]]["condition"] == label][:3]
            for row in selected:
                e = make_episode(scenarios[row["family_id"]], row["variant"])
                self.assertEqual(e["condition"], label)
                self.assertEqual(sha_text(e["input"]), row["input_sha256"])

    def test_smoke_is_subset_and_all_hashes_match(self):
        smoke = rows(OUTPUT / "smoke-inputs.jsonl")
        self.assertEqual(len(smoke), 128)
        self.assertTrue({r["input_sha256"] for r in smoke} <= {r["input_sha256"] for r in self.inputs})
        counts = Counter(self.oracle[r["input_sha256"]]["condition"] for r in smoke)
        self.assertEqual(set(counts.values()), {21, 22})
        for path, expected in self.manifest["hashes"].items():
            self.assertEqual(file_hash(OUTPUT / path), expected)
        frozen = json.loads((ROOT / "data/manifest.json").read_text())
        for path, expected in frozen["hashes"].items():
            self.assertEqual(file_hash(ROOT / path), expected)


if __name__ == "__main__":
    unittest.main()
