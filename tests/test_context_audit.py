import unittest
from admetrics.context_audit import profile

class ContextAuditTests(unittest.TestCase):
    def setUp(self):
        self.scopes=[{"scope_id":"s","case_id":"c","region":"Boston"}]
        self.ads=[{"ad_id":"a","campaign_id":"p"},{"ad_id":"b","campaign_id":"p"}]
        self.rows=[{"delivery_id":"1","scope_id":"s","ad_id":"a","delivery_date":"2026-01-01","clicks":10,"impressions":100},
                   {"delivery_id":"2","scope_id":"s","ad_id":"b","delivery_date":"2026-01-01","clicks":20,"impressions":100}]
    def test_matched(self):
        r=profile(self.rows,self.scopes,self.ads)
        self.assertEqual(r["matched_pair_count"],1)
        self.assertAlmostEqual(r["matched_pairs"][0]["difference_pp"],10)
        self.assertFalse(r["matched_pairs"][0]["causal_effect_established"])
    def test_different_date(self):
        self.rows[1]["delivery_date"]="2026-01-02"
        self.assertEqual(profile(self.rows,self.scopes,self.ads)["matched_pair_count"],0)
    def test_different_campaign(self):
        self.ads[1]["campaign_id"]="q"
        self.assertEqual(profile(self.rows,self.scopes,self.ads)["matched_pair_count"],0)
    def test_invalid_counts(self):
        self.rows[1]["clicks"]=101
        self.assertEqual(profile(self.rows,self.scopes,self.ads)["counts"]["invalid_date_or_counts"],1)
    def test_duplicate(self):
        with self.assertRaises(ValueError): profile(self.rows+self.rows,self.scopes,self.ads)
    def test_permutation(self):
        self.assertEqual(profile(self.rows,self.scopes,self.ads),profile(self.rows[::-1],self.scopes,self.ads))
