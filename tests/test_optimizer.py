import unittest
from unittest.mock import patch
from admetrics.optimizer import optimize, cents

class OptimizerTests(unittest.TestCase):
    def test_cents(self):
        self.assertEqual(cents("55.009"),5500)
    def test_unsupported(self):
        with self.assertRaises(NotImplementedError):
            optimize({"request":{"objective":"net_value"}})
    @patch("admetrics.optimizer.compute",return_value=[])
    @patch("admetrics.optimizer.candidates")
    def test_caps_and_pending(self,mock_candidates,mock_compute):
        mock_candidates.return_value=[
            {"scope_id":"s","ad_id":"a","scope_cap_usd":110,"ad_cap_usd":110,"eligible":True,"cost_per_outcome_usd":6},
            {"scope_id":"b","ad_id":"b","scope_cap_usd":70,"ad_cap_usd":55,"eligible":True,"cost_per_outcome_usd":9},
            {"scope_id":"b","ad_id":"c","scope_cap_usd":70,"ad_cap_usd":70,"eligible":False,"cost_per_outcome_usd":1}]
        r=optimize({"request":{"case_id":"fixture","objective":"cost_per_outcome","budget_usd":"180"}})
        self.assertEqual([a["budget_usd"] for a in r["allocations"]],[110,55])
        self.assertEqual(r["unallocated_budget_usd"],15)
