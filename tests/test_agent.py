import unittest
from unittest.mock import patch
from admetrics.agent import run_case

class AgentTests(unittest.TestCase):
    @patch("admetrics.agent.compact")
    @patch("admetrics.agent.retrieve_brief")
    @patch("admetrics.agent.load_case")
    def test_pipeline(self,load,brief,compact):
        load.return_value={"request":{"case_id":"x","campaign_id":"c","question":"Compare ads"}}
        brief.return_value={"campaign_id":"c"}
        compact.return_value={"reasoning_view":{"decision":{"allocations":[],"candidate_decisions":[]}}}
        result=run_case("dataset","x")
        load.assert_called_once_with("dataset","x")
        brief.assert_called_once_with("dataset","c")
        compact.assert_called_once_with(load.return_value,brief.return_value)
        self.assertEqual(result["reasoning_view"]["decision"],{"allocations":[],"candidate_decisions":[]})
        self.assertIn("comparison",result["reasoning_view"]["request_interpretation"]["intent_hints"])
        self.assertEqual(result["reasoning_view"]["financial_analysis"]["rows"],[])
        self.assertFalse(result["execution"]["submission_ready"])
        self.assertEqual(result["execution"]["model_calls"],0)
    @patch("admetrics.agent.load_case",side_effect=ValueError("missing"))
    def test_failure_propagates(self,load):
        with self.assertRaises(ValueError): run_case("dataset","x")
