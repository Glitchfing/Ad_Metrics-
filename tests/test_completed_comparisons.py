import unittest
from admetrics.completed_comparisons import comparisons
class CompletedTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(comparisons({"request":{},"reports":{"ab_tests":[]}}),[])
    def test_missing_delivery(self):
        e={"request":{},"deliveries":[],"reports":{"ab_tests":[{"comparison_id":"c","arm_id":"a","delivery_id":"d"}]}}
        r=comparisons(e)[0]
        self.assertEqual(r["arm_details"][0]["status"],"review_required")
        self.assertEqual(r["held_fixed"],[])
