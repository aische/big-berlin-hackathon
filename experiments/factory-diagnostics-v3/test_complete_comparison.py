"""Synthetic-only tests: never open the experiment's actual final data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import complete_comparison as completion
import evaluate
import server


class CompletionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        root_patch = patch.object(server, 'ROOT', self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.episodes = [dict(id=f'test-{f}-{v}', family_id=f'test-{f}', split='test', variant=v,
                              input=f'Recent events:\nsynthetic {v} row {f}', condition=evaluate.LABELS[f % 6])
                         for f in range(240) for v in ('source', 'retrofit')]
        self.write_jsonl('data/test.jsonl', self.episodes)
        self.dataset_hash = evaluate.file_hash(self.root / 'data/test.jsonl')
        server.write(self.root / 'data/manifest.json', {'hashes': {'data/test.jsonl': self.dataset_hash}})
        self.train = [{'messages': [{'role': 'user', 'content': 'train sample '+label},
                                    {'role': 'assistant', 'content': label}]} for label in evaluate.LABELS]
        self.write_jsonl('training/accepted.jsonl', self.train)
        self.selection = dict(frozen=True, selection_scope='development_only',
                              dataset_manifest_sha256=evaluate.file_hash(self.root / 'data/manifest.json'),
                              training_dataset_path='training/accepted.jsonl',
                              training_dataset_sha256=evaluate.file_hash(self.root / 'training/accepted.jsonl'))
        server.write(self.root / 'selection.json', self.selection)
        self.original = dict(status='complete', split='test', verdict='NO_GO', gates=[{'pass': False}],
                             selection_sha256=server.json_digest(self.selection),
                             metrics={cell: {'n': 240, 'accuracy': .2} for cell in evaluate.CELLS},
                             simple_baselines={'train_only_unigram_nb': {'source': {'n': 240}}})
        server.write(self.root / 'evaluation/results.json', self.original)
        self.teacher = dict(status='complete', split='test', model_name='Synthetic teacher',
                            normalization='strip_only', dataset_sha256=self.dataset_hash,
                            metrics={'overall': {'accuracy': -999}},
                            predictions=[dict(episode_id=e['id'], input_sha256=evaluate.digest(e['input']),
                                              prediction='  '+e['condition']+'\n', label=e['condition']) for e in self.episodes])
        self.teacher_path = self.root / 'teacher.json'
        server.write(self.teacher_path, self.teacher)

    def write_jsonl(self, name, rows):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(row)+'\n' for row in rows))

    def rejected_teacher(self, payload):
        server.write(self.teacher_path, payload)
        with self.assertRaises(completion.IntegrityError):
            completion.complete_comparison(teacher_path=self.teacher_path)
        self.assertEqual(server.read(self.root / 'evaluation/results.json'), self.original)

    def test_pending_refuses_before_final_or_teacher_read(self):
        server.write(self.root / 'evaluation/results.json', dict(self.original, status='pending'))
        with patch.object(evaluate, 'read_jsonl') as read, patch.object(completion, 'teacher_benchmark') as teacher:
            with self.assertRaises(completion.IntegrityError):
                completion.complete_comparison(True, self.teacher_path)
            read.assert_not_called()
            teacher.assert_not_called()

    def test_wrong_selection_refuses_before_final_read(self):
        server.write(self.root / 'selection.json', dict(self.selection, model_name='changed'))
        with patch.object(evaluate, 'read_jsonl') as read:
            with self.assertRaises(completion.IntegrityError):
                completion.complete_comparison(True)
            read.assert_not_called()

    def test_missing_paired_cell_refuses_before_final_read(self):
        self.original['metrics']['tuned_retrofit']['n'] = 239
        server.write(self.root / 'evaluation/results.json', self.original)
        with patch.object(evaluate, 'read_jsonl') as read:
            with self.assertRaises(completion.IntegrityError):
                completion.complete_comparison(True)
            read.assert_not_called()

    def test_matched_baseline_exact_training_and_unchanged_gates(self):
        with patch.object(evaluate, 'NaiveBayes', wraps=evaluate.NaiveBayes) as classifier:
            result = completion.complete_comparison(True)
        classifier.assert_called_once_with([(r['messages'][0]['content'], r['messages'][1]['content']) for r in self.train])
        for key in ('status', 'selection_sha256', 'verdict', 'gates', 'metrics'):
            self.assertEqual(result[key], self.original[key])
        self.assertEqual(result['simple_baselines']['train_only_unigram_nb'], self.original['simple_baselines']['train_only_unigram_nb'])
        self.assertEqual(result['supplementary_comparisons']['train_only_unigram_nb']['scope'], 'seed_only')
        metrics = result['simple_baselines']['matched_training_unigram_nb']
        self.assertEqual(metrics['source']['n'], 240)
        self.assertEqual(metrics['retrofit']['n'], 240)
        self.assertIn('macro_f1', metrics['retrofit'])
        self.assertEqual(result['supplementary_comparisons']['matched_training_unigram_nb']['training_rows'], 6)
        self.assertEqual(server.read(self.root / 'selection.json'), self.selection)

    def test_changed_training_hash_refused(self):
        self.write_jsonl('training/accepted.jsonl', self.train[:-1])
        with self.assertRaisesRegex(completion.IntegrityError, 'training dataset hash'):
            completion.complete_comparison(True)

    def test_changed_final_dataset_refused(self):
        self.write_jsonl('data/test.jsonl', self.episodes[:-1])
        with self.assertRaisesRegex(completion.IntegrityError, 'frozen manifest'):
            completion.complete_comparison(True)

    def test_teacher_wrong_dataset_rejected(self):
        self.rejected_teacher(dict(self.teacher, dataset_sha256='wrong'))

    def test_teacher_incomplete_rejected(self):
        self.rejected_teacher(dict(self.teacher, predictions=self.teacher['predictions'][:-1]))

    def test_teacher_duplicate_rejected(self):
        rows = self.teacher['predictions'][:]
        rows[-1] = rows[0]
        self.rejected_teacher(dict(self.teacher, predictions=rows))

    def test_teacher_wrong_input_rejected(self):
        self.teacher['predictions'][0]['input_sha256'] = 'wrong'
        self.rejected_teacher(self.teacher)

    def test_teacher_wrong_reference_label_rejected(self):
        self.teacher['predictions'][0]['label'] = 'transfer_jam'
        self.rejected_teacher(self.teacher)

    def test_teacher_dev_pending_or_different_normalization_rejected(self):
        for override in ({'split': 'dev'}, {'status': 'pending'}, {'normalization': 'remove_all_whitespace'}):
            with self.subTest(override=override):
                self.rejected_teacher(dict(self.teacher, **override))

    def test_teacher_scores_recomputed_strip_only_invalid_retained(self):
        self.teacher['predictions'][0]['prediction'] = ' nor mal '
        server.write(self.teacher_path, self.teacher)
        result = completion.complete_comparison(teacher_path=self.teacher_path)
        teacher = result['teacher']
        self.assertEqual(teacher['metrics']['overall']['n'], 480)
        self.assertEqual(teacher['metrics']['overall']['accuracy'], 479/480)
        self.assertEqual(teacher['metrics']['overall']['valid_rate'], 479/480)
        self.assertEqual(teacher['metrics']['retrofit']['accuracy'], 1)
        self.assertNotIn('predictions', teacher)
        self.assertEqual(result['verdict'], 'NO_GO')
        self.assertEqual(teacher['source_results_sha256'], evaluate.file_hash(self.teacher_path))

    def test_dry_run_never_writes(self):
        result = completion.complete_comparison(True, self.teacher_path, dry_run=True)
        self.assertIn('teacher', result)
        self.assertEqual(server.read(self.root / 'evaluation/results.json'), self.original)

    def test_teacher_update_preserves_matched_baseline(self):
        before = completion.complete_comparison(True)
        after = completion.complete_comparison(teacher_path=self.teacher_path)
        self.assertEqual(before['simple_baselines'], after['simple_baselines'])

    def test_changed_results_during_computation_refuse_write(self):
        original_score = completion.metrics_for
        def mutate(episodes, predictions):
            server.write(self.root / 'evaluation/results.json', dict(self.original, new_field=True))
            return original_score(episodes, predictions)
        with patch.object(completion, 'metrics_for', side_effect=mutate):
            with self.assertRaisesRegex(completion.IntegrityError, 'changed during completion'):
                completion.complete_comparison(teacher_path=self.teacher_path)
        self.assertNotIn('teacher', server.read(self.root / 'evaluation/results.json'))


if __name__ == '__main__':
    unittest.main()
