import unittest
from unittest.mock import patch
from admetrics.optimizer import optimize, cents

class OptimizerTests(unittest.TestCase):
    def test_cents(self):
        self.assertEqual(cents("55.009"),5500)
    def test_unsupported(self):
        with self.assertRaises(NotImplementedError):
            optimize({"request":{"objective":"unsupported"}})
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

    @patch("admetrics.optimizer.compute",return_value=[])
    @patch("admetrics.optimizer.candidates")
    def test_net_value(self,mock_candidates,mock_compute):
        mock_candidates.return_value=[
            {"scope_id":"s","ad_id":"a","scope_cap_usd":100,"ad_cap_usd":50,"eligible":True,"cost_per_outcome_usd":5},
            {"scope_id":"s","ad_id":"b","scope_cap_usd":100,"ad_cap_usd":100,"eligible":True,"cost_per_outcome_usd":20}]
        r=optimize({"request":{"case_id":"fixture","objective":"net_value","budget_usd":"100","outcome_value_usd":"15","incentive_cost_usd":"2"}})
        self.assertEqual(r["unallocated_budget_usd"],50)
        self.assertEqual(r["projected_net_value_usd"],80)
