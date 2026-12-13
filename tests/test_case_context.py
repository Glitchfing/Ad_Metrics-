import unittest
from admetrics.case_context import assess
class ContextTests(unittest.TestCase):
    def test_context_difference(self):
        e={"request":{"question":"Compare ads"},"scopes":[{"scope_id":"s","region":"A"},{"scope_id":"t","region":"B"}],"deliveries":[{"scope_id":"s","ad_id":"a","delivery_id":"d","delivery_date":"2026-01-01"},{"scope_id":"t","ad_id":"a","delivery_id":"e","delivery_date":"2026-01-01"}]}
        r=assess(e)
        self.assertEqual(r["comparisons"][0]["different_dimensions"],["region"])
        self.assertFalse(r["comparisons"][0]["matched_context_candidate"])
        self.assertFalse(r["tool_route"]["visual_review_candidate"])
    def test_visual_hint(self):
        r=assess({"request":{"question":"Test opening shot"}})
        self.assertTrue(r["tool_route"]["visual_review_candidate"])
        self.assertFalse(r["tool_route"]["automatic_media_processing"])
    def test_missing_not_equal(self):
        r=assess({"request":{},"deliveries":[{"scope_id":"s","ad_id":"a","delivery_id":"d"},{"scope_id":"s","ad_id":"b","delivery_id":"e"}]})
        self.assertIn("region",r["comparisons"][0]["unknown_dimensions"])
        self.assertFalse(r["comparisons"][0]["matched_context_candidate"])
