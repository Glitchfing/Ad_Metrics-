import unittest
from admetrics.creative_frames import select
class FrameTests(unittest.TestCase):
    def test_funded_only(self):
        e={"deliveries":[{"delivery_id":"d","scope_id":"s","ad_id":"a"}],"ads":[{"ad_id":"a","media_path":"media/a.mp4"}],"reports":{"video_segment_metrics":[{"delivery_id":"d","segment_report_id":"v","segment_start_ms":0,"segment_end_ms":1000,"playbacks_at_start":10,"playbacks_at_end":5,"cta_clicks":2}]}}
        self.assertEqual(select(e,set()),[])
        r=select(e,{("s","a")})
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]["sample_ms"],[0,500])
        self.assertFalse(r[0]["visual_inspection"])
    def test_empty(self):
        self.assertEqual(select({"deliveries":[],"ads":[],"reports":{"video_segment_metrics":[]}},set()),[])
