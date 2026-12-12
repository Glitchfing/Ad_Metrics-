import unittest
from datetime import date
from admetrics.uncertainty import assess

def row(i,s,c):
    return dict(delivery_id=str(i),observed=date(2027,1,i),spend=s,count=c,campaign="a",event="order")

class UncertaintyTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(1,10,1),row(2,10,2),row(3,10,3)]
    def test_range(self):
        a=assess(self.rows,10)
        self.assertEqual(a["projection"],2)
        self.assertEqual(a["scenario_projection_range"],[1,3])
        self.assertEqual(a["leave_one_date_out_projection_range"],[1.5,2.5])
    def test_abstention(self):
        self.assertIsNone(assess(self.rows[:2],10)["projection"])
    def test_extrapolation(self):
        self.assertIn("above_observed_delivery_spend",assess(self.rows,11)["flags"])
    def test_permutation(self):
        self.assertEqual(assess(self.rows,10),assess(self.rows[::-1],10))
    def test_zero(self):
        self.assertIn("all_zero_history",assess([row(i,10,0) for i in range(1,4)],10)["flags"])
    def test_duplicate(self):
        with self.assertRaises(ValueError): assess(self.rows+self.rows,10)
    def test_mixed(self):
        self.rows[0]["event"]="click"
        with self.assertRaises(ValueError): assess(self.rows,10)
    def test_negative_budget(self):
        with self.assertRaises(ValueError): assess(self.rows,-1)
