import unittest
from admetrics.evaluate_metrics import numeric_match

class MetricEvaluationTests(unittest.TestCase):
    def test_rounding(self):
        self.assertTrue(numeric_match(100/30,3.33))
        self.assertFalse(numeric_match(3.4,3.33))
    def test_missing_is_not_zero(self):
        self.assertFalse(numeric_match(None,0))
        self.assertTrue(numeric_match(None,None))
        self.assertTrue(numeric_match(0,0))
