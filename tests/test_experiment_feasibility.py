import unittest
from admetrics.experiment_feasibility import assess

class FeasibilityTests(unittest.TestCase):
    def plan(self):
        return {"arms":[{"name":"control","unit_cost_usd":2,"sample_size":10,"delivery_days":2,"settlement_days":3,"reporting_days":1},{"name":"variant","cost_usd":25,"delivery_days":1,"settlement_days":2,"reporting_days":1}],"fee_usd":5,"result_deadline":"2027-01-07"}
    def test_exact_boundary(self):
        r=assess(self.plan(),50,"2027-01-01")
        self.assertEqual(r["estimated_cost_usd"],50)
        self.assertTrue(r["fits_budget"])
        self.assertTrue(r["fits_deadline"])
    def test_budget_monotonicity(self):
        for budget in range(100):
            self.assertEqual(assess(self.plan(),budget,"2027-01-01")["fits_budget"],budget>=50)
    def test_arm_permutation(self):
        p=self.plan()
        a=assess(p,50,"2027-01-01")
        p["arms"].reverse()
        b=assess(p,50,"2027-01-01")
        for key in ("estimated_cost_usd","fits_budget","fits_deadline","earliest_result_date"):
            self.assertEqual(a[key],b[key])
    def test_unknown_fee(self):
        p=self.plan()
        del p["fee_usd"]
        self.assertIsNone(assess(p,50,"2027-01-01")["fits_budget"])
    def test_deadline_failure(self):
        p=self.plan()
        p["result_deadline"]="2027-01-06"
        self.assertFalse(assess(p,50,"2027-01-01")["fits_deadline"])
    def test_unknown_timing(self):
        p=self.plan()
        del p["arms"][0]["reporting_days"]
        self.assertIsNone(assess(p,50,"2027-01-01")["fits_deadline"])
    def test_negative_cost(self):
        p=self.plan()
        p["fee_usd"]=-1
        with self.assertRaises(ValueError):
            assess(p,50,"2027-01-01")
