import tempfile
import unittest
from pathlib import Path
from admetrics.briefs import index_briefs, retrieve_brief, ground_request

class BriefTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.folder=self.root/"campaign_briefs"
        self.folder.mkdir()
        (self.folder/"brand.md").write_text("# Brand\n- **Campaign ID** `campaign_03`\nBudget USD 580",encoding="utf-8")
    def test_id_not_filename(self):
        self.assertEqual(retrieve_brief(self.root,"campaign_03")["source_path"],"campaign_briefs/brand.md")
    def test_request_preserved(self):
        r={"campaign_id":"campaign_03","budget_usd":"180","decision_deadline":"2026-06-07"}
        self.assertEqual(ground_request(self.root,r)["request"],r)
    def test_missing(self):
        with self.assertRaises(ValueError): retrieve_brief(self.root,"campaign_99")
    def test_duplicate(self):
        (self.folder/"other.md").write_text("- **Campaign ID** `campaign_03`",encoding="utf-8")
        with self.assertRaises(ValueError): index_briefs(self.root)
    def test_missing_id(self):
        (self.folder/"other.md").write_text("# No ID",encoding="utf-8")
        with self.assertRaises(ValueError): index_briefs(self.root)
