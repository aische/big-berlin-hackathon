import unittest
from select_model import choose


class SelectionTests(unittest.TestCase):
    def model(self, name, size, score, qualified=True):
        return dict(candidate=name, parameters_b=size, mean_variant_macro_f1=score,
                    qualified=qualified, median_latency_ms=1000*size)

    def test_smaller_within_declared_tolerance_wins(self):
        rows = [self.model('large', 4, .96), self.model('small', .6, .95)]
        self.assertEqual(choose(rows, .02)['candidate'], 'small')

    def test_mean_score_does_not_hide_failed_class_gate(self):
        rows = [self.model('large', 4, .99, False), self.model('small', .6, .89)]
        self.assertEqual(choose(rows, .02)['candidate'], 'small')

    def test_no_qualified_model_does_not_relax_rules(self):
        self.assertIsNone(choose([self.model('large', 4, .99, False)], .02))

    def test_material_quality_difference_keeps_larger(self):
        rows = [self.model('large', 4, .96), self.model('small', .6, .90)]
        self.assertEqual(choose(rows, .02)['candidate'], 'large')
