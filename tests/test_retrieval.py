import unittest
from admetrics.retrieval import rank, packet
class RetrievalTests(unittest.TestCase):
    def test_rank(self):
        docs=[{"source_id":"a","text":"holiday pickup"},{"source_id":"b","text":"summer shoes"}]
        self.assertEqual(rank("holiday",docs)[0]["source_id"],"a")
    def test_empty(self):
        self.assertEqual(rank("unknown",[{"source_id":"a","text":"pickup"}]),[])
    def test_duplicate(self):
        with self.assertRaises(ValueError): rank("x",[{"source_id":"a","text":"x"}]*2)
    def test_preservation(self):
        e={"request":{"campaign_id":"c","question":"pickup"},"ads":[{"ad_id":"a","ad_copy":"pickup"}],"limits":[{"limit_id":"l"}]}
        self.assertEqual(packet(e,{"campaign_id":"c"},0)["mandatory_evidence"],e)
    def test_mismatch(self):
        with self.assertRaises(ValueError): packet({"request":{"campaign_id":"c"}},{"campaign_id":"d"})
