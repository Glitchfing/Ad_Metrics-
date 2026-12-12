import unittest
from unittest.mock import patch
from admetrics.decision_engine import decide

class DecisionTests(unittest.TestCase):
    @patch("admetrics.decision_engine.creative",return_value=[])
    @patch("admetrics.decision_engine.experiments",return_value=[])
    @patch("admetrics.decision_engine.optimize")
    def test_integration(self,opt,exp,video):
        opt.return_value={"case_id":"fixture","allocations":[{"budget_usd":60,"projected_outcomes":10}],"unallocated_budget_usd":20,"candidate_decisions":[],"limitations":[]}
        e={"limits":[],"reports":{"ab_tests":[],"video_segment_metrics":[],"outcome_reports":[],"secondary_reports":[{"report_id":"pending"}]}}
        r=decide(e)
        self.assertEqual(r["decision_metrics"]["projected_cpa_usd"],6)
        self.assertEqual(r["unallocated_budget_usd"],20)
        self.assertIn("pending",r["evidence_refs"])
