"""Final-report tests use only temporary synthetic artifacts."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import evaluate
import server
import write_results as report


class ReportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        root_patch = patch.object(server, 'ROOT', self.root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        server.write(self.root / 'data/manifest.json', {'hashes': {'data/test.jsonl': 'a'*64}})
        self.selection = {k: 'b'*64 for k in ('base_sha256','adapter_sha256','training_dataset_sha256',
                                             'system_prompt_sha256','policy_sha256')}
        self.selection.update(frozen=True, selection_scope='development_only', selected_model='Synthetic student',
                              dataset_manifest_sha256=evaluate.file_hash(self.root / 'data/manifest.json'),
                              base_path='/local/base.gguf', adapter_path='/local/adapter.gguf')
        server.write(self.root / 'selection.json', self.selection)
        self.metric = {'n':240, 'accuracy':.75, 'macro_f1':.73, 'valid_rate':1.0}
        self.result = dict(status='complete', split='test', verdict='NO_GO',
                           selection_sha256=server.json_digest(self.selection),
                           metrics={key:dict(self.metric) for key in evaluate.CELLS},
                           gates=[{'name':'target_macro_f1_gain','value':.01,'threshold':.1,'passed':False}],
                           shift_claim={'verdict':'NOT_DEMONSTRATED'},
                           paired_target_gain={'estimate':.01,'ci95':[-.02,.03]},
                           teacher={'status':'complete','split':'test','model_name':'Synthetic teacher','normalization':'strip_only',
                                    'dataset_sha256':'a'*64,'source_results_sha256':'d'*64,
                                    'metrics':{'source':dict(self.metric),'retrofit':dict(self.metric),'overall':dict(self.metric,n=480)}},
                           simple_baselines={'matched_training_unigram_nb':{'source':dict(self.metric,accuracy=.9),'retrofit':dict(self.metric,accuracy=.9)},
                                             'train_only_unigram_nb':{'source':dict(self.metric),'retrofit':dict(self.metric)}},
                           supplementary_comparisons={'matched_training_unigram_nb':{'training_dataset_sha256':'b'*64,
                                                     'scope':'exact_selected_student_training_data','training_rows':2144}})
        self.save_result()
        self.lineage = {'hashes':{'train.jsonl':'b'*64},'train_rows':2144,'simulator_rows':720,'teacher_accepted_rows':1424}
        server.write(self.root / 'training/candidates/dataset-manifest.json', self.lineage)
        server.write(self.root / 'training/spending.json', {'spent_usd':24.5})

    def save_result(self):
        server.write(self.root / 'evaluation/results.json', self.result)

    def test_complete_report_honest_gates_counts_baselines_and_costs(self):
        before = deepcopy(self.result)
        path = report.write_report()
        content = path.read_text()
        for expected in ('NO_GO','NOT_DEMONSTRATED','2,144','1,424','90.0%',
                         'not measured account debit','not supplied','seed-only reference','exact student training data',
                         'not validated factory reliability','same physical holdout','selection.json'):
            self.assertIn(expected, content)
        self.assertEqual(server.read(self.root / 'evaluation/results.json'), before)
        self.assertEqual(server.read(self.root / 'selection.json'), self.selection)

    def test_pending_refuses_before_lineage_read_or_report_write(self):
        self.result['status'] = 'pending'
        self.save_result()
        with patch.object(report, 'validate') as validate:
            with self.assertRaises(report.IntegrityError):
                report.write_report()
            validate.assert_not_called()
        self.assertFalse((self.root / 'RESULTS.md').exists())

    def test_changed_selection_refused(self):
        server.write(self.root / 'selection.json', dict(self.selection, candidate='changed'))
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_missing_or_development_teacher_refused(self):
        for teacher in ({},dict(self.result['teacher'],split='dev'),dict(self.result['teacher'],status='pending')):
            with self.subTest(teacher=teacher.get('split')):
                self.result['teacher'] = teacher
                self.save_result()
                with self.assertRaises(report.IntegrityError):
                    report.write_report()

    def test_missing_matched_training_baseline_refused(self):
        self.result['simple_baselines'].pop('matched_training_unigram_nb')
        self.save_result()
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_mismatched_training_hash_refused(self):
        self.lineage['hashes']['train.jsonl'] = 'wrong'
        server.write(self.root / 'training/candidates/dataset-manifest.json',self.lineage)
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_mismatched_teacher_dataset_refused(self):
        self.result['teacher']['dataset_sha256'] = 'wrong'
        self.save_result()
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_inconsistent_counts_refused(self):
        self.lineage['teacher_accepted_rows'] = 0
        server.write(self.root / 'training/candidates/dataset-manifest.json',self.lineage)
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_nonfinite_metric_refused(self):
        self.result['metrics']['tuned_retrofit']['accuracy'] = float('nan')
        self.save_result()
        with self.assertRaises(report.IntegrityError):
            report.write_report()

    def test_actual_debit_auto_detected_and_distinct_from_quotes(self):
        server.write(self.root / 'training/account-ledger.json',dict(actual_debit_usd=2.13,
                     timestamp='synthetic snapshot',scope='Entire funded account, including earlier work'))
        content = report.write_report().read_text()
        self.assertIn('Measured account debit: **$2.130000**',content)
        self.assertIn('Recorded quote reservations: **$24.500000**',content)
        self.assertIn('synthetic snapshot',content)
        self.assertIn('including earlier work',content)
        self.assertIn('does not establish that teacher operations were free',content)

    def test_invalid_actual_debit_never_silently_replaced_with_quote(self):
        server.write(self.root / 'training/account-ledger.json',dict(actual_debit_usd=-1,scope='account'))
        with self.assertRaises(report.IntegrityError):
            report.write_report()


if __name__ == '__main__':
    unittest.main()
