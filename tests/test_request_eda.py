import unittest
from admetrics.request_eda import summarize

class RequestEDATests(unittest.TestCase):
    def test_budget(self):
        p=summarize([{"budget":"10"},{"budget":"20"},{"budget":""},{"budget":"NaN"}])["profiles"]["budget"]
        self.assertEqual(p["median"],15)
        self.assertEqual(p["missing"],1)
        self.assertEqual(p["numeric_count"],2)
    def test_categories(self):
        self.assertEqual(summarize([{"objective":"sales"},{"objective":"sales"}])["profiles"]["objective"]["counts"],{"sales":2})
    def test_empty(self):
        self.assertEqual(summarize([])["rows"],0)
