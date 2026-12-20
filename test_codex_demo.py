import unittest,json
from codex_demo import evaluate,command,SOURCE
class CodexDemoTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(evaluate(json.dumps(dict(artifact=SOURCE,source_quote=SOURCE,artifact_quote=SOURCE,operation='summarize',limitation='only returns'))),(True,1,''))
    def test_invalid_json(self): self.assertEqual(evaluate('bad'),(False,0,'INVALID_RESPONSE'))
    def test_wrong_quote(self):
        self.assertEqual(evaluate(json.dumps(dict(artifact=SOURCE,source_quote='90 days',artifact_quote=SOURCE,operation='summarize',limitation='only returns'))),(False,0,'EVIDENCE_MISMATCH'))
    def test_read_only(self): self.assertIn('read-only',command('codex'))
    def test_wrong_type(self): self.assertEqual(evaluate('[]'),(False,0,'INVALID_RESPONSE'))
