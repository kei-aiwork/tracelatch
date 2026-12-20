import unittest
from demo import run
class Integration(unittest.TestCase):
    def test_recovery(self):
        r=run([('Save records.','30 days'),('Keep receipts for 30 days.','30 days')]); self.assertEqual(r[-1]['decision'],'READY_FOR_SEMANTIC_REVIEW'); self.assertEqual(len(r),2)
    def test_repeat(self):
        r=run([('Save records.','30 days')]*5); self.assertEqual(r[-1]['decision'],'CHANGE_STRATEGY'); self.assertEqual(len(r),2)
