from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluate import (CELLS, LABELS, IntegrityError, NaiveBayes, append_jsonl, digest,
                      keyword_prediction, load_journal, metric_cells,
                      ordered_episodes, paired_bootstrap, score, verdict, verify_runtime, verify_selection, file_hash)
import evaluate

POLICY = json.loads((Path(__file__).parent / "policy.json").read_text())


def fixtures():
    episodes, predictions = [], []
    for index, label in enumerate(LABELS):
        for variant in ("source", "retrofit"):
            e = dict(id=f"f{index}-{variant}", family_id=f"f{index}", condition=label, variant=variant, input="evidence " + label)
            episodes.append(e)
            for model in ("base", "tuned"):
                predictions.append(dict(episode_id=e["id"], model=model, prediction=label))
    return episodes, predictions


class MetricsTests(unittest.TestCase):
    def test_invalid_outputs_remain_in_denominator(self):
        predictions = list(LABELS)
        predictions[0] = "normal."
        result = score(list(LABELS), predictions)
        self.assertEqual(result["n"], 6)
        self.assertAlmostEqual(result["accuracy"], 5/6)
        self.assertAlmostEqual(result["valid_rate"], 5/6)
        self.assertEqual(result["per_class"]["normal"]["recall"], 0)
        self.assertEqual(result["normal_error_rate"], 1)
        self.assertEqual(result["normal_false_alarm_rate"], 0)

    def test_abstention_and_false_alarms_are_distinct(self):
        result = score(["normal", "normal"], ["transfer_jam", "insufficient_evidence"])
        self.assertEqual(result["normal_false_alarm_rate"], .5)
        self.assertEqual(result["normal_abstention_rate"], .5)
        self.assertEqual(result["normal_error_rate"], 1)

    def test_four_cells_and_duplicate_rejection(self):
        episodes, predictions = fixtures()
        metrics = metric_cells(episodes, predictions)
        self.assertEqual(set(metrics), set(CELLS))
        self.assertTrue(all(m["accuracy"] == 1 and m["n"] == 6 for m in metrics.values()))
        with self.assertRaises(IntegrityError):
            metric_cells(episodes, predictions + [predictions[0]])

    def test_paired_bootstrap_identical_predictions_has_zero_gain(self):
        episodes, predictions = fixtures()
        result = paired_bootstrap(episodes, predictions, 100, 42)
        self.assertEqual(result["n_families"], 6)
        self.assertEqual(result["estimate"], 0)
        self.assertEqual(result["ci95"], [0, 0])
        self.assertEqual(result, paired_bootstrap(episodes, predictions, 100, 42))

    def test_paired_bootstrap_rejects_multiple_cutoffs_per_family(self):
        episodes, predictions = fixtures()
        extra = dict(episodes[1], id="duplicate-cutoff")
        episodes.append(extra)
        predictions += [dict(episode_id=extra["id"], model=m, prediction=extra["condition"]) for m in ("base", "tuned")]
        with self.assertRaises(IntegrityError):
            paired_bootstrap(episodes, predictions, 10)

    def test_adaptation_can_pass_without_shift_claim(self):
        episodes, predictions = fixtures()
        metrics = metric_cells(episodes, predictions)
        metrics["base_source"]["macro_f1"] = .65
        metrics["base_retrofit"]["macro_f1"] = .65
        decision, _, shift = verdict(metrics, {"ci95": [.1, .4]}, POLICY, True)
        self.assertEqual(decision, "GO")
        self.assertEqual(shift["verdict"], "NOT_DEMONSTRATED")
        self.assertFalse(shift["demonstrated"])
        self.assertEqual(verdict(metrics, {"ci95": [.1, .4]}, POLICY, False)[0], "PENDING")

    def test_uncertainty_only_failure_is_inconclusive(self):
        episodes, predictions = fixtures()
        metrics = metric_cells(episodes, predictions)
        metrics["base_retrofit"]["macro_f1"] = .7
        self.assertEqual(verdict(metrics, {"ci95": [-.01, .3]}, POLICY, True)[0], "INCONCLUSIVE")
        metrics["tuned_retrofit"]["macro_f1"] = .5
        self.assertEqual(verdict(metrics, {"ci95": [-.01, .3]}, POLICY, True)[0], "NO_GO")


class JournalAndBaselineTests(unittest.TestCase):
    def test_final_requires_frozen_selection_and_identical_artifacts(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(evaluate, 'ROOT', Path(directory)):
            root = Path(directory)
            base, adapter = root / 'base.gguf', root / 'adapter.gguf'
            base.write_bytes(b'base'); adapter.write_bytes(b'adapter')
            (root / 'data').mkdir()
            (root / 'data/manifest.json').write_text('{}')
            (root / 'policy.json').write_text('{}')
            selected = {'frozen': True, 'selection_scope': 'development_only',
                        'dataset_manifest_sha256': file_hash(root / 'data/manifest.json'),
                        'system_prompt_sha256': digest('frozen task'), 'policy_sha256': file_hash(root / 'policy.json'),
                        'base_sha256': file_hash(base), 'adapter_sha256': file_hash(adapter)}
            with patch('evaluate.server.read', return_value={}), self.assertRaises(IntegrityError):
                verify_selection(base, adapter)
            with patch('evaluate.server.read', return_value=selected), patch('evaluate.server.system_prompt', return_value='frozen task'):
                self.assertEqual(verify_selection(base, adapter), selected)
                adapter.write_bytes(b'different weights')
                with self.assertRaises(IntegrityError):
                    verify_selection(base, adapter)

    def test_runtime_identity_matches_hashed_file_and_base_has_no_adapter(self):
        base, adapter = Path("/tmp/base.gguf"), Path("/tmp/adapter.gguf")
        props = dict(model_path=str(base), model_alias="factory-qwen", build_info="test")
        with patch("evaluate.server.runtime_request", side_effect=[props, []]):
            self.assertEqual(verify_runtime("base", base, adapter)["model_path"], str(base))
        with patch("evaluate.server.runtime_request", side_effect=[props, [dict(id=0, path=str(adapter))]]):
            with self.assertRaises(IntegrityError):
                verify_runtime("base", base, adapter)
        with patch("evaluate.server.runtime_request", side_effect=[dict(props, model_path="/tmp/other.gguf")]):
            with self.assertRaises(IntegrityError):
                verify_runtime("base", base, adapter)

    def test_tuned_runtime_requires_exact_adapter_path_and_id(self):
        base, adapter = Path("/tmp/base.gguf"), Path("/tmp/adapter.gguf")
        props = dict(model_path=str(base), model_alias="factory-qwen")
        with patch("evaluate.server.runtime_request", side_effect=[props, [dict(id=0, path=str(adapter))]]):
            self.assertEqual(len(verify_runtime("tuned", base, adapter)["adapters"]), 1)
        with patch("evaluate.server.runtime_request", side_effect=[props, [dict(id=1, path=str(adapter))]]):
            with self.assertRaises(IntegrityError):
                verify_runtime("tuned", base, adapter)

    def test_resume_bound_to_prompt_model_data_and_input(self):
        episode = dict(id="one", input="visible facts")
        binding = dict(model="base", dataset_sha256="d", system_prompt_sha256="p", model_fingerprint="m")
        row = dict(episode_id="one", model="base", mode="live", prediction="normal",
                   binding_sha256=digest(binding), input_sha256=digest(episode["input"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            self.assertEqual(load_journal(path, binding, [episode]), [])
            append_jsonl(path / "predictions.jsonl", row)
            self.assertEqual(load_journal(path, binding, [episode]), [row])
            for field in ("dataset_sha256", "system_prompt_sha256", "model_fingerprint"):
                changed = dict(binding, **{field: "different"})
                with self.assertRaises(IntegrityError):
                    load_journal(path, changed, [episode])
            with self.assertRaises(IntegrityError):
                load_journal(path, binding, [dict(episode, input="future facts")])

    def test_duplicate_journal_rejected(self):
        episode = dict(id="one", input="facts")
        binding = dict(model="base")
        row = dict(episode_id="one", model="base", mode="live", prediction="normal",
                   binding_sha256=digest(binding), input_sha256=digest("facts"))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            load_journal(path, binding, [episode])
            append_jsonl(path / "predictions.jsonl", row)
            append_jsonl(path / "predictions.jsonl", row)
            with self.assertRaises(IntegrityError):
                load_journal(path, binding, [episode])

    def test_nb_uses_training_text_and_ignores_label_menu(self):
        model = NaiveBayes([("Recent events:\nclear passage", "normal"),
                            ("Recent events:\ndark crown", "cap_feed_interruption")])
        self.assertEqual(model.predict("menu says transfer_jam\nRecent events:\ndark crown"), "cap_feed_interruption")
        self.assertNotIn("transfer_jam", model.vocabulary)

    def test_keyword_baseline_is_honestly_context_blind(self):
        text = "Recent events:\nold: cap not detected\nnow: cap detected; cycle finished"
        self.assertEqual(keyword_prediction(text), "cap_feed_interruption")

    def test_smoke_order_keeps_pair_and_rotates_classes(self):
        episodes, _ = fixtures()
        ordered = ordered_episodes(episodes)
        self.assertEqual(ordered[0]["family_id"], ordered[1]["family_id"])
        self.assertNotEqual(ordered[1]["condition"], ordered[2]["condition"])


if __name__ == "__main__":
    unittest.main()
