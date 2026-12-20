import json
import sys
import unittest
from tracelatch import digest, evidence, LoopGuard
from codex_demo import SOURCE, evaluate, evaluate_stream, usage
from runner import run


class Release(unittest.TestCase):
    def check(self, sources, quote=SOURCE):
        record = dict(source_id='A', source_quote=quote, artifact_quote='30 days',
                      operation='summarize', limitation='returns only')
        return evidence({'A': digest(SOURCE)}, sources, [record], SOURCE, digest(SOURCE))

    def test_current(self):
        self.assertEqual(self.check({'A': SOURCE})['status'], 'READY_FOR_SEMANTIC_REVIEW')

    def test_missing(self):
        self.assertEqual(self.check({})['errors'], ['SOURCE_MISSING_OR_CHANGED:A'])

    def test_old(self):
        old = SOURCE.replace('30', '60')
        self.assertEqual(self.check({'A': old}, old)['errors'], ['SOURCE_MISSING_OR_CHANGED:A'])

    def test_invented(self):
        self.assertEqual(self.check({'A': SOURCE}, '90 days')['errors'], ['QUOTE_MISMATCH:A'])

    def test_repeat(self):
        guard = LoopGuard()
        rows = run([sys.executable, '-c', 'print("bad")'], evaluate, guard=guard)
        self.assertEqual([r['decision'] for r in rows], ['CONTINUE', 'CHANGE_STRATEGY'])
        self.assertEqual(guard.reserve(1), 'STOP')

    def test_timeout_terminal(self):
        rows = run([sys.executable, '-c', 'import time; time.sleep(3)'], evaluate, timeout=.1)
        self.assertEqual(rows, [dict(attempt=1, decision='STOP', failure='TIMEOUT')])

    def test_schema(self):
        obj = dict(artifact=SOURCE, artifact_quote=SOURCE, source_quote=SOURCE,
                   operation='copy', limitation='returns')
        valid = json.dumps(obj)
        for bad in (json.dumps(dict(obj, extra=True)), '{"artifact":"x",' + valid[1:]):
            self.assertEqual(evaluate(bad)[2], 'INVALID_RESPONSE')
        message = json.dumps(dict(type='item.completed', item=dict(type='agent_message', text=valid)))
        self.assertFalse(evaluate_stream(message)[0])
        self.assertTrue(evaluate_stream(message + '\n{"type":"turn.completed"}')[0])

    def test_usage_unknown(self):
        self.assertIsNone(usage('{"type":"turn.completed","usage":{}}'))

    def test_invalid_limits(self):
        with self.assertRaises(ValueError):
            LoopGuard(max_attempts=float('nan'))
