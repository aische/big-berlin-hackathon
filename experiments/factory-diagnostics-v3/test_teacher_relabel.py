"""Offline checks of the paid-output acceptance boundary; no platform operations."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import teacher_relabel as r

class RelabelAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.inputs={v['input_sha256']:v for v in r.c.rows(r.SOURCE/'inputs.jsonl')}
        self.oracle=r.c.read(r.SOURCE/'private-oracle.json')
        self.selected=r.c.rows(r.SOURCE/'smoke-inputs.jsonl')
        self.selected_hashes={v['input_sha256'] for v in self.selected}
        self.original=r.c.rows(r.ROOT/'dataset/train.jsonl')
        self.dev=r.c.rows(r.ROOT/'dataset/test.jsonl')
        for name,rows in [('train.jsonl',self.original),('test.jsonl',self.dev)]:r.write_rows(self.root/'dataset'/name,rows)
        (self.root/'training').mkdir()
        (self.root/'training/job_description.json').write_text((r.ROOT/'training/job_description.json').read_text())
        self.output=self.root/'relabel/smoke/output'
        self.generated=[{'messages':[{'role':'user','content':v['input']},{'role':'assistant','content':self.oracle[v['input_sha256']]['condition']}]} for v in self.selected]
        self.patches=[patch.object(r,'ROOT',self.root),patch.object(r,'HERE',self.root/'relabel'),patch.object(r,'verify',return_value=self.inputs),patch.object(r.c,'event')]
        for p in self.patches:p.start()
        self.write()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()
    def write(self):
        r.write_rows(self.output/'train.jsonl',self.original+self.generated)
        r.write_rows(self.output/'test.jsonl',self.dev)
        r.write_rows(self.output/'traces.jsonl',[{'messages':[{'role':'user','content':v['input']}]} for h,v in self.inputs.items() if h not in self.selected_hashes])
    def test_exact_teacher_labels_preserve_all_rows(self):
        result=r.audit('smoke');self.assertTrue(result['scalable']);self.assertEqual(result['accepted'],128)
        self.assertEqual(len(r.c.rows(self.root/'relabel/smoke/merged-train.jsonl')),848)
    def test_only_exact_frozen_system_insertion_is_allowed(self):
        system=r.c.read(self.root/'training/job_description.json')['task_description']
        rows=r.c.rows(self.output/'train.jsonl')
        for row in rows:row['messages'].insert(0,{'role':'system','content':system})
        r.write_rows(self.output/'train.jsonl',rows)
        self.assertEqual(r.audit('smoke')['accepted'],128)
        rows[0]['messages'][0]['content']='changed prompt'
        r.write_rows(self.output/'train.jsonl',rows)
        with self.assertRaisesRegex(AssertionError,'Unexpected inserted system'):r.audit('smoke')
    def test_internal_whitespace_is_invalid_and_never_corrected(self):
        self.generated[0]['messages'][1]['content']='nor mal';self.write();result=r.audit('smoke')
        self.assertEqual(result['accepted'],127);records=r.c.read(self.root/'relabel/smoke/audit-records.json')
        self.assertFalse(records[0]['valid']);self.assertFalse(records[0]['accepted'])
    def test_input_paraphrase_fails_closed(self):
        self.generated[0]['messages'][0]['content']+=' changed observation';self.write()
        with self.assertRaisesRegex(AssertionError,'Rewritten'):r.audit('smoke')
    def test_oracle_disagreement_is_rejected_without_replacement(self):
        for row in self.generated:row['messages'][1]['content']='normal'
        self.write();result=r.audit('smoke');self.assertFalse(result['scalable'])
        accepted=r.c.rows(self.root/'relabel/smoke/accepted.jsonl')
        self.assertTrue(all(row['messages'][1]['content']=='normal' for row in accepted))
    def test_development_changes_fail_closed(self):
        r.write_rows(self.output/'test.jsonl',self.dev[:-1])
        with self.assertRaisesRegex(AssertionError,'Development changed'):r.audit('smoke')
if __name__=='__main__':unittest.main()
