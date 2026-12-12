import unittest
from admetrics.ml_readiness import profile

class ReadinessTests(unittest.TestCase):
    def fixture(self):
        d=[{"delivery_id":str(i),"ad_id":"a" if i<4 else "b","delivery_date":f"2027-01-0{i+1}"} for i in range(5)]
        a=[{"ad_id":"a","campaign_id":"x"},{"ad_id":"b","campaign_id":"y"}]
        r=[{"delivery_id":str(i),"event":"order","reported_on":f"2027-01-0{i+1}","settles_on":f"2027-01-0{i+1}","count":i} for i in range(5)]
        return d,a,r
    def test_split(self):
        d,a,r=self.fixture()
        x=profile(d,a,r)["events"]["order"]
        self.assertEqual((x["strict_train_rows"],x["test_rows"]),(4,1))
    def test_late_label(self):
        d,a,r=self.fixture()
        r[0]["settles_on"]="2027-01-06"
        self.assertEqual(profile(d,a,r)["events"]["order"]["strict_train_rows"],3)
    def test_campaign_overlap(self):
        d,a,r=self.fixture()
        a[1]["campaign_id"]="x"
        self.assertEqual(profile(d,a,r)["events"]["order"]["strict_train_rows"],0)
    def test_duplicate_delivery(self):
        d,a,r=self.fixture()
        with self.assertRaises(ValueError): profile(d+d,a,r)
    def test_ambiguous_report(self):
        d,a,r=self.fixture()
        self.assertEqual(profile(d,a,r+[r[0]])["exclusions"]["ambiguous_latest"],1)
