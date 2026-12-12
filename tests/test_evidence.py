import unittest
from admetrics.evidence import visible, ratio
class EvidenceTests(unittest.TestCase):
    def test_cutoff(self):
        self.assertTrue(visible({"reported_on":"2026-06-05"},"2026-06-05"))
        self.assertFalse(visible({"reported_on":"2026-06-06"},"2026-06-05"))
        self.assertFalse(visible({"reported_on":None},"2026-06-05"))
    def test_ratio(self):
        self.assertIsNone(ratio(5,0))
        self.assertIsNone(ratio(None,5))
        self.assertEqual(ratio(0,5),0)
        self.assertEqual(ratio(5,10,100),50)
