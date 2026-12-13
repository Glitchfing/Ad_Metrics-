import unittest
from admetrics.booking_integration import assess
class BookingIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.r={"case_id":"x","question":"Book one block for $40.","budget_usd":100,"objective":"max_confirmed_outcomes"}
        self.m=[{"scope_id":"s","ad_id":"a","eligible":True,"secondary_pass":True,"historical_spend_usd":20,"confirmed_outcomes":5,"scope_cap_usd":100,"ad_cap_usd":50}]
        self.p={"case_id":"x","reviewed":True,"mode":"at_most_one_block","options":[{"scope_id":"s","ad_id":"a","option_id":"o","price_span":[19,22],"confirmed_outcomes":999}]}
        self.p["options"][0]["price_span"] = [self.r["question"].index("$"),self.r["question"].index("$")+3]
    def test_reuse(self):
        self.assertEqual(assess(self.r,self.m,self.p)["decision"]["selected"]["projected_outcomes"],10)
    def test_cap(self):
        self.m[0]["ad_cap_usd"]=30
        self.assertIsNone(assess(self.r,self.m,self.p)["decision"]["selected"])
    def test_span(self):
        self.p["options"][0]["price_span"]=[0,4]
        with self.assertRaises(ValueError): assess(self.r,self.m,self.p)
    def test_no_review(self):
        self.assertEqual(assess(self.r,self.m)["status"],"review_required")
    def test_missing_finance(self):
        self.r["objective"]="net_value"
        self.assertIsNone(assess(self.r,self.m,self.p)["decision"]["selected"])
