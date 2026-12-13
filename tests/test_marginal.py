import unittest
from admetrics.marginal import assess
class MarginalTests(unittest.TestCase):
    def test_shared_cap(self):
        rows=[dict(scope_id="s",ad_id=a,eligible=True,scope_cap_usd=50,ad_cap_usd=50,cost_per_outcome_usd=c) for a,c in [("a",5),("b",10)]]
        d={"candidate_decisions":rows,"allocations":[dict(scope_id="s",ad_id="a",budget_usd=45)]}
        r=assess({},d)
        self.assertEqual(r["next_increment_candidate"]["ad_id"],"a")
        self.assertEqual(r["rows"][1]["remaining_headroom_usd"],5)
        d["allocations"][0]["budget_usd"]=50
        self.assertIsNone(assess({},d)["next_increment_candidate"])
    def test_pending(self):
        d={"candidate_decisions":[dict(scope_id="s",ad_id="a",eligible=False,scope_cap_usd=50,ad_cap_usd=50,cost_per_outcome_usd=5)],"allocations":[]}
        self.assertIsNone(assess({},d)["next_increment_candidate"])
