"""Guard/contract checks using synthetic fixtures only; never read actual final rows."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('final_teacher_runner',Path(__file__).with_name('run.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class FinalTeacherTests(unittest.TestCase):
    def test_missing_selection_blocks_prepare_before_final_rows(self):
        with patch.object(r.c,'read',return_value={}) as read, patch.object(r.c,'rows') as rows, patch.object(r.c,'cli') as cli:
            with self.assertRaises(r.evaluate.IntegrityError):r.prepare()
            self.assertEqual(read.call_count,1);rows.assert_not_called();cli.assert_not_called()
    def test_export_does_not_read_predictions_before_public_gate(self):
        with patch.object(r,'public_gate',side_effect=r.evaluate.IntegrityError('sealed')), patch.object(r.c,'rows') as rows:
            with self.assertRaises(r.evaluate.IntegrityError):r.export()
            rows.assert_not_called()
    def test_completed_cloud_job_stays_sealed_without_metrics_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(r,'HERE',Path(tmp)), patch.object(r,'verify'), patch.object(r.c,'read',return_value={'id':'testjob'}), patch.object(r.c,'cli',return_value={'status':'JOB_SUCCESS'}) as cli, patch.object(r,'public_gate',side_effect=r.evaluate.IntegrityError('sealed')):
            self.assertFalse(r.poll());cli.assert_called_once_with('teacher-evaluation','status','testjob')
    def test_contract_preserves_invalid_raw_prediction(self):
        episodes=[{'id':f'e{i}','input':f'exact input <{i}>','condition':'normal','variant':'source' if i<120 else 'retrofit'} for i in range(240)]
        exported=[{'prompt':[{'role':'user','content':e['input']}],'completion':'normal','prediction':'normal'} for e in episodes]
        exported[0]['prediction']=' nor mal '
        with tempfile.TemporaryDirectory() as tmp, patch.object(r,'HERE',Path(tmp)), patch.object(r,'public_gate'), patch.object(r,'final_inputs',return_value=episodes), patch.object(r.c,'rows',return_value=exported), patch.object(r.c,'read',return_value={'id':'testjob'}), patch.object(r.c,'sha',return_value='frozenhash'), patch.object(r.c,'event'):
            r.export()
            import json
            payload=json.loads((Path(tmp)/'results.json').read_text())
            self.assertEqual(payload['predictions'][0]['prediction'],' nor mal ')
            self.assertEqual(payload['predictions'][0]['input_sha256'],r.evaluate.digest(episodes[0]['input']))
            metrics=json.loads((Path(tmp)/'metrics.json').read_text())
            self.assertEqual(metrics['metrics']['overall']['valid_rate'],239/240)
            self.assertEqual(payload['normalization'],'strip_only')
if __name__=='__main__':unittest.main()
