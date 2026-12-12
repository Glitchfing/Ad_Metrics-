import unittest
from admetrics.experiment_request import extract, assess_request

class ExperimentRequestTests(unittest.TestCase):
    def setUp(self):
        self.req={"case_id":"synthetic","question":"Do not spend $20. Test 10 users for 3 days.","budget_usd":"100","as_of":"2027-01-01"}
        self.decision={"case_id":"synthetic","allocations":[{"budget_usd":60}],"unallocated_budget_usd":40}
    def test_spans(self):
        for item in extract(self.req["question"]):
            a,b=item["span"]
            self.assertEqual(item["text"],self.req["question"][a:b])
        self.assertEqual(len(extract(self.req["question"])),3)
    def test_negation_not_enforced(self):
        r=assess_request(self.req,self.decision)
        self.assertEqual(r["status"],"review_required")
        self.assertNotIn("feasibility",r)
    def test_budget_reconciliation(self):
        self.decision["unallocated_budget_usd"]=41
        with self.assertRaises(ValueError): assess_request(self.req,self.decision)
    def test_missing_provenance(self):
        p={"case_id":"synthetic","reviewed":True,"plan":{"arms":[{"name":"a","cost_usd":20},{"name":"b"}]}}
        with self.assertRaises(ValueError): assess_request(self.req,self.decision,p)
    def test_reviewed_plan(self):
        self.req["question"]="Each arm costs $10; fee $0."
        q=self.req["question"]
        span=lambda s:[q.index(s),q.index(s)+len(s)]
        p={"case_id":"synthetic","reviewed":True,"plan":{"arms":[{"name":"a","cost_usd":10},{"name":"b","cost_usd":10}],"fee_usd":0},"sources":{"arms.0.cost_usd":span("$10"),"arms.1.cost_usd":span("$10"),"fee_usd":span("$0")}}
        self.assertTrue(assess_request(self.req,self.decision,p)["feasibility"]["fits_budget"])
