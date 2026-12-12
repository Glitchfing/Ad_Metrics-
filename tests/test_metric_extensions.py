import unittest
from admetrics.metrics import historical_net_value, measurement_status

class MetricExtensionTests(unittest.TestCase):
    def test_net_value(self):
        self.assertEqual(historical_net_value(10,50,{"outcome_value_usd":"20","incentive_cost_usd":"2"}),130)
    def test_missing_and_zero(self):
        self.assertIsNone(historical_net_value(None,50,{"outcome_value_usd":"20"}))
        self.assertEqual(historical_net_value(0,50,{"outcome_value_usd":"20"}),-50)
    def test_status(self):
        self.assertEqual(measurement_status(None,[{"settles_on":"2026-06-08"}],"2026-06-05"),"pending")
        self.assertEqual(measurement_status(None,[],"2026-06-05"),"unavailable")
        self.assertEqual(measurement_status(0,[],"2026-06-05"),"confirmed")
