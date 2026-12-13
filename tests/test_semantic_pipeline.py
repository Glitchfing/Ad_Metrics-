import unittest
from admetrics.semantic_pipeline import route

class SemanticPipelineTests(unittest.TestCase):
    def test_route(self):
        row={"kind":"financial","source":"question","source_span":[0,3],"quote":"fee"}
        result=route({"reasoning_view":{"financial_analysis":{}}},{"requirements":[row]})
        self.assertEqual(result[0]["tool"],"financial_analysis")
        self.assertEqual(result[0]["status"],"analysis_available")
        self.assertFalse(result[0]["funding_authorized"])
    def test_missing_tool(self):
        row={"kind":"experiment","source":"question","source_span":[0,4],"quote":"test"}
        self.assertEqual(route({"reasoning_view":{}},{"requirements":[row]})[0]["status"],"review_required")
    def test_empty(self):
        self.assertEqual(route({"reasoning_view":{}},{"requirements":[]}),[])
