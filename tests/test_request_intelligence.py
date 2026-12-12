import unittest
from admetrics.request_intelligence import interpret

class RequestIntelligenceTests(unittest.TestCase):
    def test_reservation(self):
        r=interpret({"question":"Reserve $40 for a test."})
        self.assertEqual(r["extracted_amounts"][0]["amount_usd"],"40")
        self.assertEqual(r["extracted_amounts"][0]["status"],"unverified_hint")
    def test_negation_not_enforced(self):
        r=interpret({"question":"Do not reserve $40 for a test."})
        self.assertTrue(r["requires_semantic_review"])
    def test_sample_hints(self):
        r=interpret({"question":"Explain pending results at cutoff and propose an opening-shot test with a timestamp.","budget_usd":"180"})
        self.assertIn("creative_test",r["intent_hints"])
        self.assertIn("pending_evidence",r["intent_hints"])
        self.assertEqual(r["structured_requirements"]["budget_usd"],"180")
    def test_empty(self):
        self.assertEqual(interpret({})["extracted_amounts"],[])
