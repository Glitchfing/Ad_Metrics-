import unittest
from admetrics.metrics import confirmed
class MetricTests(unittest.TestCase):
    def test_pending(self):
        self.assertFalse(confirmed({"reported_on":"2026-06-05","settles_on":"2026-06-08","count":None},"2026-06-05",["count"]))
    def test_zero(self):
        self.assertTrue(confirmed({"reported_on":"2026-06-05","count":0},"2026-06-05",["count"]))
    def test_future_settlement(self):
        self.assertFalse(confirmed({"reported_on":"2026-06-05","settles_on":"2026-06-08","count":4},"2026-06-05",["count"]))
