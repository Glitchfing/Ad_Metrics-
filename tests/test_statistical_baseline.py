import unittest
from datetime import date
from admetrics.statistical_baseline import predict,evaluate

def row(i,day,spend,count,campaign="a",event="order",available=None):
    return dict(delivery_id=str(i),observed=date(2027,1,day),available=date(2027,1,available or day),
                spend=spend,count=count,campaign=campaign,event=event)

class BaselineTests(unittest.TestCase):
    def test_weighted(self):
        a,b,t=row(1,1,10,2),row(2,2,90,9),row(3,3,100,12)
        self.assertAlmostEqual(predict([a,b],t)["prediction"],11)
    def test_late(self):
        self.assertIsNone(predict([row(1,1,10,2,available=3)],row(2,3,10,2)))
    def test_future(self):
        self.assertIsNone(predict([row(1,4,10,2)],row(2,3,10,2)))
    def test_campaign(self):
        a,t=row(1,1,10,2),row(2,3,10,2,campaign="b")
        self.assertIsNone(predict([a],t))
        self.assertEqual(predict([a],t,"unseen_campaign")["prediction"],2)
    def test_event(self):
        self.assertIsNone(predict([row(1,1,10,2,event="click")],row(2,3,10,2)))
    def test_zero(self):
        self.assertEqual(predict([row(1,1,10,0)],row(2,3,10,2))["prediction"],0)
    def test_permutation(self):
        a,b,t=row(1,1,10,2),row(2,2,90,9),row(3,3,100,12)
        self.assertEqual(predict([a,b],t),predict([b,a],t))
    def test_coverage(self):
        a,b=row(1,1,10,2),row(2,2,10,3)
        self.assertEqual(evaluate([a,b],"within_campaign")["order"]["coverage"],.5)
