import sys, unittest
from runner import run
from tracelatch import LoopGuard, evidence, digest

class RunnerTests(unittest.TestCase):
    def test_real_process_evidence(self):
        source='Keep records.'
        def evaluate(out):
            result=evidence({'s':digest(source)}, {'s':source}, [{'source_id':'s','source_quote':source,'artifact_quote':'Keep records.','operation':'Add rule','limitation':'Synthetic'}],out,digest(out))
            return result['status']=='READY_FOR_SEMANTIC_REVIEW',0,'EVIDENCE'
        self.assertEqual(run([sys.executable,'-c','print("Keep records.")'],evaluate)[-1]['decision'],'READY_FOR_SEMANTIC_REVIEW')
    def test_repeat_stops(self):
        t=run([sys.executable,'-c','print("bad")'],lambda _: (False,0,'EVIDENCE'))
        self.assertEqual(len(t),2); self.assertEqual(t[-1]['decision'],'CHANGE_STRATEGY')
    def test_timeout(self):
        t=run([sys.executable,'-c','import time; time.sleep(5)'],lambda _: (True,0,''),timeout=.1,guard=LoopGuard(max_same_failure=1))
        self.assertEqual(t[-1]['failure'],'TIMEOUT')
    def test_limit(self):
        t=run([sys.executable,'-c','pass'],lambda _: (False,0,'x'),guard=LoopGuard(max_attempts=1))
        self.assertEqual(t[-1]['failure'],'LIMIT')
    def test_launch_error(self):
        self.assertEqual(run(['/nonexistent-command-example'],lambda _: (True,0,''))[-1]['failure'],'LAUNCH_ERROR')
