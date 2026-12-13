import unittest
from unittest.mock import patch
from admetrics.allocation_validator import validate
class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.e={"request":{"case_id":"x","campaign_id":"c","budget_usd":100,"as_of":"2026-01-01"},"scopes":[{"scope_id":"s","eligible":1,"max_spend_usd":60}],"ads":[{"ad_id":"a","ad_source":"campaign","campaign_id":"c"}],"limits":[]}
        self.p={"case_id":"x","allocations_json":[{"scope":{"scope_id":"s"},"ad_variant_id":"a","allocation_usd":60}],"unallocated_budget_usd":40}
        self.m=[{"scope_id":"s","ad_id":"a","secondary_pass":True,"cost_per_outcome_usd":5}]
        mock=patch("admetrics.allocation_validator.compute",return_value=self.m)
        mock.start();self.addCleanup(mock.stop)
    def test_valid(self): self.assertTrue(validate(self.e,self.p)["passed"])
    def test_cap(self):
        self.p["allocations_json"][0]["allocation_usd"]=70
        self.p["unallocated_budget_usd"]=30
        self.assertIn("scope_cap_exceeded_or_unknown",validate(self.e,self.p)["errors"])
    def test_pending(self):
        self.m[0]["secondary_pass"]=None
        self.assertIn("secondary_not_confirmed_pass",validate(self.e,self.p)["errors"])
    def test_reconciliation(self):
        self.p["unallocated_budget_usd"]=30
        self.assertIn("budget_not_reconciled",validate(self.e,self.p)["errors"])
    def test_duplicate(self):
        self.p["allocations_json"]*=2
        self.assertIn("duplicate_placement",validate(self.e,self.p)["errors"])
