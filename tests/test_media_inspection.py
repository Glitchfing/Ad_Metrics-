import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from admetrics.media_inspection import inspect,resolve_media

class MediaTests(unittest.TestCase):
    def test_text(self):
        self.assertEqual(inspect(".",[{"ad_id":"a","media_path":""}])[0]["status"],"text_only")
    def test_escape(self):
        with self.assertRaises(ValueError): resolve_media(".","../outside.mp4")
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(inspect(d,[{"ad_id":"a","media_path":"media/missing.mp4"}])[0]["status"],"missing")
    def test_no_probe(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"media";p.mkdir();(p/"a.jpg").write_bytes(b"abc")
            with patch("admetrics.media_inspection.shutil.which",return_value=None):
                r=inspect(d,[{"ad_id":"a","media_path":"media/a.jpg"}])[0]
            self.assertEqual(r["status"],"ffprobe_unavailable")
            self.assertEqual(r["bytes"],3)
            self.assertFalse(r["visual_inspection"])
