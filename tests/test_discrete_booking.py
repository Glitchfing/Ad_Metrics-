import unittest
from admetrics.discrete_booking import choose
def option(key,cost=60,**kw):
    return dict(option_id=key,cost_usd=cost,reviewed=True,source_id="quote",eligible=True,secondary_pass=True,historical_spend_usd=30,confirmed_outcomes=7,scope_cap_usd=100,**kw)
class BookingTests(unittest.TestCase):
    def test_whole_block(self):
        r=choose(100,[option("a",60),option("b",90)],"max_confirmed_outcomes")
        self.assertEqual(r["selected"]["option_id"],"b")
        self.assertEqual(r["unallocated_budget_usd"],"10")
    def test_floor(self):
        self.assertEqual(choose(100,[option("a",50)],"max_confirmed_outcomes")["selected"]["projected_outcomes"],11)
    def test_capacity(self):
        self.assertIsNone(choose(100,[option("a",60,remaining_capacity=5)],"max_confirmed_outcomes")["selected"])
    def test_unverified(self):
        a=option("a");a["reviewed"]=False
        self.assertIsNone(choose(100,[a],"max_confirmed_outcomes")["selected"])
    def test_permutation(self):
        a,b=option("a"),option("b")
        self.assertEqual(choose(100,[a,b],"cost_per_outcome")["selected"],choose(100,[b,a],"cost_per_outcome")["selected"])
    def test_net(self):
        self.assertEqual(choose(100,[option("a",60,unit_net_contribution_usd=10),option("b",90,unit_net_contribution_usd=5)],"net_value")["selected"]["option_id"],"a")
