import unittest
from admetrics.request_intelligence import interpret

class ExpandedRequestTests(unittest.TestCase):
    def test_discrete_finance(self):
        q="Book at most one complete block. No partial blocks. Use signed contribution per order and round projected outcomes down."
        r=interpret({"question":q})
        for k in ("fixed_booking","signed_terms","projection"):
            self.assertIn(k,r["intent_hints"])
        self.assertTrue(r["requires_semantic_review"])
        for matches in r["intent_hints"].values():
            for m in matches:
                self.assertEqual(q[slice(*m["span"])],m["text"])
    def test_evidence_and_sensitivity(self):
        r=interpret({"question":"Require at least 10 confirmed outcomes. Stress-test one additional return in the reviewed cohort."})
        for k in ("minimum_evidence","sensitivity","measurement_semantics"):
            self.assertIn(k,r["intent_hints"])
    def test_peer_context(self):
        r=interpret({"question":"Compare peer benchmark, audience language and placement approval. Can both arms report by Friday?"})
        for k in ("peer_benchmark","context","creative_approval","test_feasibility"):
            self.assertIn(k,r["intent_hints"])
    def test_no_invented_terms(self):
        r=interpret({"question":"Choose the best ad."})
        self.assertEqual(r["extracted_amounts"],[])
        self.assertNotIn("fixed_booking",r["intent_hints"])
