import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prepare
import run


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads((run.ROOT/'policy.json').read_text())

    def test_mutation_keeps_answer_meaning(self):
        question = 'Which devices? Options: A. motor B. pump C. valve D. relay E. fan'
        _, original = prepare.parse_question(question)
        for number in range(50):
            mutated, answer, mapping = prepare.mutate(question, ['B', 'D'], prepare.digest(str(number)))
            _, choices = prepare.parse_question(mutated)
            self.assertEqual({choices[a].strip() for a in answer.split(',')}, {'pump', 'relay'})
            self.assertEqual({mapping[a] for a in ['B', 'D']}, set(answer.split(',')))

    def test_unsafe_choices_rejected(self):
        for last in ['Both A and B', 'All of the above', 'motor']:
            with self.assertRaises(ValueError):
                prepare.parse_question(f'Which? Options: A. motor B. pump C. valve D. relay E. {last}')

    def test_detects_paraphrase_from_preflight(self):
        a = 'Which of the following statements about the temperature sensor characteristics of the SAM D21E/G/J devices is correct based on the provided documentation?'
        b = a.replace('documentation', 'specifications')
        self.assertTrue(prepare.too_similar(prepare.shingles(a), prepare.shingles(b)))

    def test_verdict_requires_all_thresholds(self):
        self.assertEqual(run.verdict(.4, .5, 1, self.policy), 'GO')
        self.assertEqual(run.verdict(.5, .55, 1, self.policy), 'INCONCLUSIVE')
        self.assertEqual(run.verdict(.4, .49, 1, self.policy), 'NO_GO')
        self.assertEqual(run.verdict(.4, .6, .98, self.policy), 'NO_GO')
        self.assertEqual(run.verdict(.6, .5, 1, self.policy), 'NO_GO')
        self.assertEqual(run.verdict(None, .6, 1, self.policy), 'INVALID_RUN')
        self.assertEqual(run.verdict(float('nan'), .6, 1, self.policy), 'INVALID_RUN')

    def test_format_rejects_prose_and_repeated_labels(self):
        for answer in ['A,A', 'B,A', 'Answer: A', 'A, B', '[A]', '']:
            self.assertFalse(run.valid_format(answer), answer)
        self.assertTrue(run.valid_format('A,C'))

    def test_budget_counts_previous_jobs_and_refuses_unknown_prices(self):
        quote = {'price': {'usd': 39.9}, 'sufficient_balance': True}
        self.assertFalse(run.budget_ok(quote, self.policy, .43))
        self.assertTrue(run.budget_ok(quote, self.policy))
        quote['price']['usd'] = float('nan')
        self.assertFalse(run.budget_ok(quote, self.policy))
        quote['price']['usd'] = 1
        quote['sufficient_balance'] = False
        self.assertFalse(run.budget_ok(quote, self.policy))

    def test_real_inputs_are_frozen_and_isolated(self):
        run.verify()

    def test_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'data.txt').write_text('tampered')
            (root/'manifest.json').write_text(json.dumps({'sha256': {'data.txt': prepare.digest('original')}}))
            with patch.object(run, 'ROOT', root), self.assertRaisesRegex(ValueError, 'Frozen input changed'):
                run.verify()

    def test_report_matches_by_prompt_not_row_order_and_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root/'output'; out.mkdir()
            meta = [{'id': str(i), 'group': str(i), 'prompt_sha256': prepare.digest(f'prompt {i}'), 'answer': a} for i,a in enumerate(['A','B'])]
            (root/'split-metadata.json').write_text(json.dumps({'test': meta}))
            (root/'policy.json').write_text(json.dumps(self.policy))
            (root/'price.json').write_text(json.dumps({'price': {'usd': .42}}))
            (root/'submission.json').write_text(json.dumps({'id': 'fixture-only'}))
            (out/'metrics.json').write_text(json.dumps({'base_model_performance': {'binary': .5}, 'tuned_model_performance': {'binary': 1.0}}))
            predictions=[{'prompt': 'prompt 1', 'completion': {'role': 'assistant', 'content': 'B'}, 'prediction': {'role': 'assistant', 'content': 'B'}}, {'prompt': [{'role':'user','content':'prompt 0'}], 'completion': 'A', 'prediction': 'A'}]
            def write_preds(values):
                (out/'predictions.jsonl').write_text(''.join(json.dumps(p)+'\n' for p in values))
            write_preds(predictions)
            with patch.object(run, 'ROOT', root), patch.object(run, 'OUT', out), patch.object(run, 'verify', return_value={'limitations': []}), patch.object(run, 'event'):
                self.assertEqual(run.report()['verdict'], 'GO')
                write_preds([predictions[0], predictions[0]])
                with self.assertRaisesRegex(ValueError, 'Duplicate prediction'):
                    run.report()
                write_preds(predictions[:1])
                with self.assertRaisesRegex(ValueError, 'Expected 2 predictions'):
                    run.report()
                write_preds([dict(predictions[0], completion='C'),predictions[1]])
                with self.assertRaisesRegex(ValueError, 'Reference differs'):
                    run.report()


if __name__ == '__main__':
    unittest.main()
