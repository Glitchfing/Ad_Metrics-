import unittest
from admetrics.financial_intelligence import calculate,select_term
class FinancialTests(unittest.TestCase):
    def test_net(self):
        self.assertEqual(calculate(20,100,8,2)["net_contribution_usd"],"20")
    def test_missing(self):
        self.assertIsNone(calculate(20,100,8,None))
    def test_included(self):
        self.assertEqual(calculate(20,100,8,2,True)["net_contribution_usd"],"60")
    def test_scaling(self):
        for n in range(1,30):
            self.assertEqual(calculate(n,5*n,8,1)["net_per_spend_dollar"],"0.4")
    def test_cutoff(self):
        t={"ad_id":"x","event":"e","source_id":"r","published_on":"2026-01-02","effective_on":"2026-01-01"}
        self.assertIsNone(select_term([t],"x","e","2026-01-01"))
        self.assertEqual(select_term([t],"x","e","2026-01-02"),t)
        self.assertIsNone(select_term([t,t],"x","e","2026-01-02"))
    def test_zero_and_invalid(self):
        self.assertIsNone(calculate(0,0,8,1)["net_per_spend_dollar"])
        with self.assertRaises(ValueError): calculate(-1,10,8,1)
