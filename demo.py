"""Synthetic, offline integration demonstration."""
from tracelatch import evidence, digest, LoopGuard
import json

def run(outputs):
    source = 'Retain receipts for 30 days.'
    required = {'policy': digest(source)}
    guard = LoopGuard(max_attempts=5, max_same_failure=2, max_stagnant=4)
    trace = []
    for artifact, quote in outputs:
        if guard.reserve(1) == 'STOP': break
        result = evidence(required, {'policy': source}, [{'source_id':'policy','source_quote':source,'artifact_quote':quote,'operation':'Add retention rule','limitation':'Synthetic example'}], artifact, digest(artifact))
        if result['status'] == 'READY_FOR_SEMANTIC_REVIEW':
            trace.append({'attempt':guard.attempts,'decision':result['status']}); break
        decision = guard.observe(0, '|'.join(sorted(result['errors'])))
        trace.append({'attempt':guard.attempts,'decision':decision,'errors':result['errors']})
        if decision != 'CONTINUE': break
    return trace

if __name__ == '__main__':
    print(json.dumps({'recoverable':run([('Save records.','30 days'),('Keep receipts for 30 days.','30 days')]),'repeated_failure':run([('Save records.','30 days')]*5)},indent=2))
