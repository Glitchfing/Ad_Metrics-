import unittest
from admetrics.semantic_agent import validate,source_lines

class SemanticLineTests(unittest.TestCase):
    def test_markdown_value(self):
        sources={"brief":"# Brief\n- **Budget** USD 580\n"}
        row={"kind":"financial","source":"brief","quote":"USD 580","interpretation":"Campaign budget","line_id":"brief:2"}
        result=validate({"requirements":[row]},sources)
        self.assertEqual(len(result["requirements"]),1)
        start,end=result["requirements"][0]["source_span"]
        self.assertEqual(sources["brief"][start:end],"USD 580")
    def test_wrong_line(self):
        sources={"brief":"First\nSecond"}
        row={"kind":"context","source":"brief","quote":"Second","interpretation":"Second","line_id":"brief:1"}
        self.assertEqual(len(validate({"requirements":[row]},sources)["rejected"]),1)
    def test_no_authorization(self):
        self.assertFalse(validate({"requirements":[]},{"question":"x"})["allocation_authorized"])
