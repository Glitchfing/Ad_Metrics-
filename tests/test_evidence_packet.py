import unittest
from unittest.mock import patch
from admetrics.evidence_packet import compact,size

class PacketTests(unittest.TestCase):
    def setUp(self):
        self.e={"request":{"campaign_id":"c","question":"pickup"},"ads":[{"ad_id":"a","ad_copy":"pickup"},{"ad_id":"b","ad_copy":"other"}],"deliveries":[{"ad_id":"a"}],"scopes":[{"scope_id":"s"}],"limits":[{"limit_id":"l"}],"delivery_metrics":[],"reports":{"ab_tests":[],"outcome_reports":[{"report_id":"r"}]}}
        self.b={"campaign_id":"c","text":"brief"}
    @patch("admetrics.evidence_packet.decide",return_value={"candidate_decisions":[{"ad_id":"a"}],"evidence_refs":["r"],"allocations":[]})
    def test_preserve(self,m):
        p=compact(self.e,self.b)
        self.assertEqual(p["raw_evidence"],self.e)
        self.assertEqual(p["reasoning_view"]["limits"],self.e["limits"])
        self.assertEqual(p["reasoning_view"]["decision"],m.return_value)
        self.assertEqual([a["ad_id"] for a in p["reasoning_view"]["creatives"]],["a"])
        self.assertFalse(p["diagnostics"]["token_usage_measured"])
    def test_size(self):
        self.assertEqual(size({"x":"a"}),9)
    def test_mismatch(self):
        with self.assertRaises(ValueError): compact(self.e,{"campaign_id":"wrong"})
