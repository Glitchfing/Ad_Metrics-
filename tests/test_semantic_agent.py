import unittest
from admetrics.semantic_agent import validate
class SemanticTests(unittest.TestCase):
    def test_grounded(self):
        r=validate({"requirements":[{"kind":"financial","source":"question","quote":"$12 per order","interpretation":"unit value"}]},{"question":"Use $12 per order"})
        self.assertEqual(len(r["requirements"]),1)
        self.assertFalse(r["allocation_authorized"])
    def test_invented(self):
        r=validate({"requirements":[{"kind":"financial","source":"question","quote":"$99","interpretation":"value"}]},{"question":"Use $12"})
        self.assertEqual(len(r["rejected"]),1)
    def test_invalid(self):
        with self.assertRaises(ValueError): validate({}, {})
