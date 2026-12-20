import unittest
from tracelatch import evidence, digest, LoopGuard
class Tests(unittest.TestCase):
    def check(self, source='Keep receipts.', artifact='Save receipts.', records=None, required=None, h=None):
        return evidence({'s':digest('Keep receipts.')} if required is None else required, {'s':source}, [{'source_id':'s','source_quote':'Keep receipts.','artifact_quote':'Save receipts.','operation':'Add retention step','limitation':'Review scope'}] if records is None else records,artifact,h or digest(artifact))['status']
    def test_valid(self): self.assertEqual(self.check(),'READY_FOR_SEMANTIC_REVIEW')
    def test_changed_source(self): self.assertEqual(self.check(source='Other'),'HOLD')
    def test_missing_record(self): self.assertEqual(self.check(records=[]),'HOLD')
    def test_bad_quote(self): self.assertEqual(self.check(artifact='Other'),'HOLD')
    def test_empty_requirements(self): self.assertEqual(self.check(required={}),'HOLD')
    def test_stale_artifact(self): self.assertEqual(self.check(h=digest('Old')),'HOLD')
    def test_budget(self):
        g=LoopGuard(budget=2); self.assertEqual(g.reserve(2),'CONTINUE'); self.assertEqual(g.reserve(1),'STOP')
    def test_attempts(self):
        g=LoopGuard(max_attempts=1); g.reserve(1); self.assertEqual(g.reserve(1),'STOP')
    def test_repeat(self):
        g=LoopGuard(); g.reserve(1); g.observe(0,'timeout'); g.reserve(1); self.assertEqual(g.observe(0,'timeout'),'CHANGE_STRATEGY')
    def test_stagnation(self):
        g=LoopGuard(max_stagnant=2); g.reserve(1); g.observe(0); g.reserve(1); self.assertEqual(g.observe(0),'STOP'); self.assertEqual(g.reserve(1),'STOP')
    def test_progress(self):
        g=LoopGuard(max_stagnant=2); g.reserve(1); g.observe(0); g.reserve(1); self.assertEqual(g.observe(1),'CONTINUE')
if __name__=='__main__': unittest.main()
