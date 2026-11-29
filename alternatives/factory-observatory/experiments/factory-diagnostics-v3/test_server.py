"""Boundary checks: model inputs, adapter isolation, and sealed final data."""
import unittest
import tempfile
import json
import hashlib
from pathlib import Path
from unittest.mock import patch
import server


class ModelBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.ep = {'id': 'dev-example', 'input': 'Visible readings only',
                   'condition': 'transfer_jam', 'private_fault': 'DO_NOT_SEND'}

    def test_base_never_receives_oracle_or_adapter(self):
        def reply(path, body=None, **kwargs):
            self.assertEqual(body['lora'], [])
            self.assertEqual(body['messages'], [
                {'role': 'system', 'content': 'Frozen task'},
                {'role': 'user', 'content': 'Visible readings only'}])
            return {'choices': [{'message': {'content': 'normal'}}]}
        with patch.object(server, 'system_prompt', return_value='Frozen task'), patch.object(server, 'runtime_request', side_effect=reply):
            result = server.predict(self.ep, 'base')
        self.assertEqual(result['prediction'], 'normal')
        self.assertFalse(result['correct'])

    def test_tuned_cannot_silently_use_base(self):
        with patch.object(server, 'runtime_request', return_value=[]):
            with self.assertRaisesRegex(RuntimeError, 'not loaded'):
                server.predict(self.ep, 'tuned')

    def test_invalid_output_is_not_repaired(self):
        with patch.object(server, 'system_prompt', return_value='Frozen task'), patch.object(server, 'runtime_request', return_value={'choices': [{'message': {'content': 'The answer is transfer_jam.'}}]}):
            result = server.predict(self.ep, 'base')
        self.assertFalse(result['valid'])
        self.assertFalse(result['correct'])

    def test_interactive_state_seals_final_inputs(self):
        rows = [dict(self.ep, split=s, family_id=s, variant='retrofit') for s in ('train', 'dev', 'test')]
        with patch.object(server, 'episodes', return_value=rows), patch.object(server, 'evaluation', return_value={'status': 'pending'}):
            state = server.state()
        self.assertEqual([e['split'] for e in state['episodes']], ['dev'])
        self.assertTrue(state['dataset']['final_test_sealed'])

    def test_partial_final_results_are_redacted(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            server.write(Path(directory) / 'evaluation/results.json', {
                'status': 'pending', 'metrics': {'secret': 1},
                'predictions': [{'prediction': 'secret'}], 'gates': ['secret']})
            server.write(Path(directory) / 'evaluation/progress.json', {'completed': {'base': 12}})
            result = server.evaluation()
            self.assertEqual(result['metrics'], {})
            self.assertEqual(result['predictions'], [])
            self.assertEqual(result['gates'], [])
            self.assertEqual(result['progress']['completed'], {'base': 12})
            self.assertNotIn('secret', json.dumps(result))

    def test_complete_results_require_matching_frozen_selection(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(server, 'ROOT', Path(directory)):
            root = Path(directory)
            manifest = root / 'data/manifest.json'
            server.write(manifest, {'frozen': True})
            selection = {'frozen': True, 'selection_scope': 'development_only',
                         'dataset_manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}
            server.write(root / 'selection.json', selection)
            result = {'status': 'complete', 'selection_sha256': server.json_digest(selection),
                      'metrics': {cell: {'n': 240} for cell in ('base_source', 'base_retrofit', 'tuned_source', 'tuned_retrofit')}}
            self.assertTrue(server.publication_allowed(result))
            self.assertFalse(server.publication_allowed(dict(result, selection_sha256='changed')))
            result['metrics']['tuned_retrofit']['n'] = 239
            self.assertFalse(server.publication_allowed(result))


if __name__ == '__main__':
    unittest.main()
