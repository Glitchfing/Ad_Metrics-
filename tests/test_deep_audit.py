import unittest
from admetrics.deep_audit import relationship, date_value

class DeepAuditTests(unittest.TestCase):
    def test_many_to_one(self):
        r=relationship(["a","a","b","missing",None],["a","b"])
        self.assertEqual(r["matched_cardinality"],"N:1")
        self.assertEqual(r["inner_join_rows"],3)
        self.assertEqual(r["left_unmatched"],1)
    def test_many_to_many(self):
        self.assertEqual(relationship(["a","a"],["a","a"])["inner_join_rows"],4)
    def test_no_overlap(self):
        self.assertIsNone(relationship(["a"],["b"])["matched_cardinality"])
    def test_date_parse(self):
        self.assertIsNotNone(date_value("2026-12-01T12:00:00Z"))
        self.assertIsNone(date_value("pending"))
