import unittest
from admetrics.vertical_slice import summarize
class VerticalSliceTests(unittest.TestCase):
    def test_allocation_and_pending(self):
        r={"ad_id":"a","scope_id":"s","cost_per_outcome_usd":6,"primary_statuses":{"cost_per_outcome":"confirmed"},"secondary_rate_pct":None,"secondary_status":"pending","secondary_pass":None}
        v={"request":{"case_id":"x","objective":"cost_per_outcome","secondary_metric":"rate","secondary_operator":"<=","secondary_limit_pct":"10"},"brief":{"source_path":"campaign_briefs/x.md"},"decision":{"candidate_decisions":[r],"allocations":[],"unallocated_budget_usd":180,"rationale":"Pending","limitations":[]}}
        out=summarize({"reasoning_view":v})
        self.assertEqual(out["allocations_json"],[])
        self.assertEqual(out["unallocated_budget_usd"],180)
        self.assertIsNone(out["decision_metrics_json"][0]["secondary"]["meets_limit"])
        self.assertEqual(out["decision_metrics_json"][0]["secondary"]["status"],"pending")
