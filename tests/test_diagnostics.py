import unittest
from admetrics.diagnostics import assess
class DiagnosticsTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(assess({},[])["funnel"],[])
    def test_funnel(self):
        e={"scopes":[{"scope_id":"s","case_id":"x"}],"ads":[{"ad_id":"a","campaign_id":"c","ad_source":"campaign"}],"deliveries":[{"scope_id":"s","ad_id":"a","delivery_id":"d","delivery_date":"2026-01-01","impressions":100,"clicks":20}]}
        r=assess(e,[{"scope_id":"s","ad_id":"a","confirmed_outcomes":None}])
        self.assertEqual(r["funnel"][0]["ctr_pct"],20)
        self.assertIsNone(r["funnel"][0]["outcomes_per_click"])
        self.assertFalse(r["funnel"][0]["nested_funnel_verified"])
    def test_peer(self):
        e={"scopes":[{"scope_id":"s","region":"A"},{"scope_id":"t","region":"B"}],"ads":[{"ad_id":"a","ad_source":"campaign"},{"ad_id":"b","ad_source":"competitor"}]}
        r=assess(e,[{"scope_id":"s","ad_id":"a"},{"scope_id":"t","ad_id":"b"}])
        self.assertEqual(r["peer_comparisons"][0]["different_dimensions"],["region"])
        self.assertFalse(r["peer_comparisons"][0]["funding_comparison_authorized"])
