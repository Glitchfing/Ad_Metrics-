import unittest
from admetrics.creative import analyze
from admetrics.experiments import analyze as experiments

class CreativeTests(unittest.TestCase):
    def test_dropoff(self):
        r={"delivery_id":"d","segment_report_id":"s","segment_start_ms":0,"segment_end_ms":3000,"playbacks_at_start":100,"playbacks_at_end":60,"cta_clicks":9}
        result=analyze({"reports":{"video_segment_metrics":[r]}})[0]
        self.assertEqual(result["segments"][0]["dropoff_pct"],40)
        self.assertEqual(result["opening_shot_test"]["end_ms"],3000)
    def test_zero(self):
        r={"delivery_id":"d","segment_report_id":"s","segment_start_ms":0,"segment_end_ms":3000,"playbacks_at_start":0,"playbacks_at_end":0,"cta_clicks":0}
        self.assertIsNone(analyze({"reports":{"video_segment_metrics":[r]}})[0]["largest_relative_dropoff"])
    def test_empty_experiments(self):
        self.assertEqual(experiments({"request":{},"deliveries":[],"reports":{"ab_tests":[]}}),[])
