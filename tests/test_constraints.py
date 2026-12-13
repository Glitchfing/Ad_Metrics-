import unittest
from admetrics.constraints import candidates

class ConstraintTests(unittest.TestCase):
    def test_null_peer_cap(self):
        e={"request":{"as_of":"2026-06-05"},"scopes":[{"scope_id":"s","eligible":0,"max_spend_usd":None}],"ads":[{"ad_id":"a","ad_source":"peer"}],"limits":[]}
        m={"scope_id":"s","ad_id":"a","secondary_pass":True,"cost_per_outcome_usd":5}
        r=candidates(e,[m])[0]
        self.assertFalse(r["eligible"])
        self.assertEqual(r["ad_cap_usd"],0)
        self.assertIn("missing_scope_cap",r["reasons"])
    def test_null_client_cap(self):
        e={"request":{"as_of":"2026-06-05"},"scopes":[{"scope_id":"s","eligible":1,"max_spend_usd":None}],"ads":[{"ad_id":"a","ad_source":"campaign"}],"limits":[]}
        m={"scope_id":"s","ad_id":"a","secondary_pass":True,"cost_per_outcome_usd":5}
        self.assertFalse(candidates(e,[m])[0]["eligible"])

    def test_minimum_evidence_boundary(self):
        e={"request":{"as_of":"2026-06-05","question":"Require at least 9 confirmed outcomes before funding an unproven option."},"scopes":[{"scope_id":"s","eligible":1,"max_spend_usd":100}],"ads":[{"ad_id":"a","ad_source":"campaign"}],"limits":[]}
        for count,expected in [(8,False),(9,True),(10,True),(None,False)]:
            m={"scope_id":"s","ad_id":"a","secondary_pass":True,"cost_per_outcome_usd":5,"confirmed_outcomes":count}
            self.assertEqual(candidates(e,[m])[0]["eligible"],expected)
