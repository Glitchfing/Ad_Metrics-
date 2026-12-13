import unittest
from admetrics.experiment_design import extract
class DesignTests(unittest.TestCase):
    def test_agreement(self):
        r={"arm_id":"a","changed_element":"The attachment changed from video to text only.","held_fixed":"Both arms shared copy, CTA, and spend."}
        d=extract([r,{**r,"arm_id":"b"}])
        self.assertEqual(d["held_fixed"],["copy","CTA","spend"])
        self.assertEqual(d["varied"],["attachment changed from video to text only"])
    def test_disagreement(self):
        self.assertEqual(extract([{"arm_id":"a","held_fixed":"Both arms shared copy."},{"arm_id":"b","held_fixed":"Both arms shared spend."}])["held_fixed"],[])
    def test_empty(self):
        self.assertEqual(extract([])["varied"],[])
