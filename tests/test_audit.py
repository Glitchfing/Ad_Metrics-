"""Small self-contained fixture tests: no challenge data or network needed."""
from contextlib import closing
import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from admetrics.audit import open_readonly, profile_csv, run_audit


class AuditTests(unittest.TestCase):
    def test_csv_duplicates_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "marketing_requests.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerows([["case_id", "budget"], ["a", "50"], ["a", "60"]])
            warnings = []
            result, ids = profile_csv(path, warnings)
            self.assertEqual(result["duplicate_case_ids"], 1)
            self.assertEqual(ids, {"a"})
            self.assertTrue(warnings)

    def test_readonly_connection_does_not_write(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ads.sqlite"
            with closing(sqlite3.connect(path)) as connection, connection:
                connection.execute("CREATE TABLE records (id TEXT PRIMARY KEY, amount INTEGER)")
                connection.execute("INSERT INTO records VALUES ('a', 5)")
            with closing(open_readonly(path)) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM records").fetchone()[0], 1)
                with self.assertRaises(sqlite3.OperationalError):
                    connection.execute("INSERT INTO records VALUES ('b', 3)")

    def test_audit_requires_sources_and_preserves_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset = root / "dataset"
            dataset.mkdir()
            src = dataset / "ads.sqlite"
            with closing(sqlite3.connect(src)) as connection, connection:
                connection.execute("CREATE TABLE ads (ad_id TEXT, campaign_id TEXT)")
                connection.execute("INSERT INTO ads VALUES ('ad1', 'c1')")
            before = src.read_bytes()
            status = run_audit(dataset, root / "artifacts")
            self.assertFalse(status["phase_1_passed"])
            self.assertEqual(status["table_count"], 1)
            self.assertEqual(src.read_bytes(), before)
            self.assertTrue((root / "artifacts" / "database_schema.json").is_file())

    def test_cannot_write_artifacts_inside_dataset(self):
        with tempfile.TemporaryDirectory() as temp:
            dataset = Path(temp)
            with self.assertRaises(ValueError):
                run_audit(dataset, dataset / "artifacts")


if __name__ == "__main__":
    unittest.main()
