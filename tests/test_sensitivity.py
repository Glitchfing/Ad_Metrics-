import unittest
from admetrics.sensitivity import guardrail,assess
class SensitivityTests(unittest.TestCase):
    def test_ceiling(self):
        self.assertEqual(guardrail(1,30,"<=",10)["tolerable_changes"],2)
    def test_floor(self):
        self.assertEqual(guardrail(95,100,">=",94)["tolerable_changes"],1)
    def test_fraction(self):
        self.assertEqual(guardrail(2,23,"<=",10)["boundary_count"],2)
    def test_failed(self):
        self.assertEqual(guardrail(4,25,"<=",10)["changes_to_pass"],2)
    def test_unknown(self):
        self.assertIsNone(guardrail(None,20,"<=",10))
        self.assertIsNone(guardrail(0,0,"<=",10))
    def test_monotonic(self):
        for d in range(1,50):
            for n in range(d+1):
                self.assertEqual(guardrail(n,d,"<=",13)["passes"],100*n<=13*d)
    def test_reversal(self):
        r=assess({"request":{}},[{"scope_id":"s","ad_id":"a","confirmed_outcomes":1,"historical_spend_usd":20}])
        self.assertIsNone(r["rows"][0]["one_outcome_reversal"]["cost_per_outcome_usd"])
        self.assertFalse(r["allocation_changed"])
