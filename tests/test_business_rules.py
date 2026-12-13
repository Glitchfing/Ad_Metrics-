import unittest
from admetrics.business_rules import compile_rules,check_minimum
class BusinessRulesTests(unittest.TestCase):
    def test_exact_source(self):
        q="Choose an ad. Require at least 10 confirmed outcomes before funding an unproven option."
        r=compile_rules({"question":q})
        m=r["minimum_evidence_candidates"][0]
        self.assertEqual(m["minimum"],10)
        self.assertEqual(q[slice(*m["span"])],m["source_text"])
        self.assertEqual(r["enforced_rules"],[])
    def test_negation(self):
        self.assertEqual(compile_rules({"question":"Do not require at least 10 confirmed outcomes before funding an unproven option."})["minimum_evidence_candidates"],[])
    def test_boundary(self):
        self.assertTrue(check_minimum(10,10))
        self.assertFalse(check_minimum(9,10))
        self.assertIsNone(check_minimum(None,10))
    def test_invalid(self):
        with self.assertRaises(ValueError): check_minimum(-1,10)
