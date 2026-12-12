import unittest
from unittest.mock import patch
from admetrics.experiment_pipeline import analyze

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.e={"request":{"case_id":"new","budget_usd":100,"as_of":"2027-01-01"},"deliveries":[{"delivery_id":"d1","scope_id":"s","ad_id":"a"}],"reports":{"ab_tests":[{"comparison_id":"c","arm_id":"a","delivery_id":"d1"}]}}
        self.d={"case_id":"new","allocations":[{"budget_usd":60}],"unallocated_budget_usd":40}
    @patch("admetrics.experiment_pipeline.compute",return_value=[{"secondary_pass":True}])
    def test_arm_metrics(self,compute):
        r=analyze(self.e,self.d)
        c=r["historical_comparisons"][0]
        self.assertTrue(c["arms"][0]["metrics"]["secondary_pass"])
        self.assertIsNone(c["winner"])
        self.assertEqual(c["statistical_inference"]["status"],"unavailable")
        self.assertEqual(r["proposed_experiment"]["available_for_test_usd"],40)
    def test_missing_delivery(self):
        self.e["deliveries"]=[]
        self.assertIsNone(analyze(self.e,self.d)["historical_comparisons"][0]["arms"][0]["metrics"])
    def test_pooling_withheld(self):
        self.e["deliveries"].append({"delivery_id":"d2","scope_id":"s","ad_id":"a"})
        self.e["reports"]["ab_tests"].append({"comparison_id":"c","arm_id":"a","delivery_id":"d2"})
        self.assertIsNone(analyze(self.e,self.d)["historical_comparisons"][0]["arms"][0]["metrics"])
    @patch("admetrics.experiment_pipeline.compute",return_value=[{}])
    def test_overlap(self,compute):
        self.e["reports"]["ab_tests"].append({"comparison_id":"c","arm_id":"b","delivery_id":"d1"})
        self.assertTrue(analyze(self.e,self.d)["historical_comparisons"][0]["overlapping_deliveries"])
    def test_no_comparisons(self):
        self.e["reports"]["ab_tests"]=[]
        self.assertEqual(analyze(self.e,self.d)["historical_comparisons"],[])
