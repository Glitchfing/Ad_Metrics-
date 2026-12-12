import unittest
from admetrics.experiment_statistics import compare_binary, wilson, required_sample_size, guardrail

class StatisticsTests(unittest.TestCase):
    def test_no_design_no_inference(self):
        self.assertIsNone(compare_binary((20,100),(40,100))["p_value"])
    def test_swap(self):
        a=compare_binary((20,100),(40,100),design_verified=True)
        b=compare_binary((40,100),(20,100),design_verified=True)
        self.assertAlmostEqual(a["p_value"],b["p_value"])
        self.assertAlmostEqual(a["difference_ci"][0],-b["difference_ci"][1])
    def test_sparse(self):
        self.assertIsNone(compare_binary((0,10),(1,10),design_verified=True)["p_value"])
    def test_zero(self):
        self.assertIsNone(compare_binary((0,100),(10,100))["relative_uplift"])
        self.assertAlmostEqual(wilson(0,100)[0],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): wilson(11,10)
    def test_power(self):
        self.assertGreater(required_sample_size(.2,.02),required_sample_size(.2,.05))
    def test_guardrail(self):
        self.assertIsNone(guardrail(None,"<=",10))
        self.assertTrue(guardrail(10,"<=",10))
        self.assertFalse(guardrail(11,"<=",10))
    def test_missing(self):
        self.assertEqual(compare_binary(None,(10,100))["status"],"unavailable")
