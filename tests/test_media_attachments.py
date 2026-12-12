import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from admetrics.media_inspection import inspect

class AttachmentTests(unittest.TestCase):
    def test_multiple_and_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"media";p.mkdir()
            for name in ("a.jpg","b.jpg"): (p/name).write_bytes(b"same")
            with patch("admetrics.media_inspection.shutil.which",return_value="probe"), patch("admetrics.media_inspection.subprocess.run") as run:
                run.return_value.stdout='{"streams":[{"codec_type":"video","width":10,"height":20}],"format":{"duration":"0.04"}}'
                r=inspect(d,[{"ad_id":"a","media_path":"media/a.jpg\nmedia/b.jpg"}])[0]
                self.assertEqual(run.call_count,1)
            self.assertEqual(r["status"],"metadata_extracted")
            self.assertEqual(len(r["attachments"]),2)
            self.assertTrue(r["attachments"][1]["cache_hit"])
            self.assertIsNone(r["attachments"][0]["duration_seconds"])
    def test_partial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"media";p.mkdir();(p/"a.jpg").write_bytes(b"a")
            with patch("admetrics.media_inspection.shutil.which",return_value=None):
                r=inspect(d,[{"ad_id":"a","media_path":"media/a.jpg\nmedia/missing.jpg"}])[0]
            self.assertEqual(r["status"],"partial_or_mixed")
            self.assertEqual(r["attachments"][1]["status"],"missing")
    def test_blank_lines(self):
        self.assertEqual(inspect(".",[{"ad_id":"a","media_path":" \n "}])[0]["status"],"text_only")
