"""Local evidence and execution policy checks. No network or model access."""
from hashlib import sha256
from dataclasses import dataclass, field

def digest(text: str) -> str:
    return sha256(text.encode('utf-8')).hexdigest()

def evidence(required, sources, records, artifact, artifact_hash):
    """Check exact excerpts and pinned snapshots, not semantic correctness."""
    errors = []
    records = list(records)
    if any(not isinstance(r, dict) or not isinstance(r.get('source_id'), str) for r in records):
        return {'status': 'HOLD', 'errors': ['INVALID_RECORD']}
    if not required: errors.append('EMPTY_REQUIREMENTS')
    if digest(artifact) != artifact_hash: errors.append('ARTIFACT_CHANGED')
    for key, expected in required.items():
        source = sources.get(key)
        if source is None or digest(source) != expected:
            errors.append('SOURCE_MISSING_OR_CHANGED:' + key)
            continue
        matches = [r for r in records if r.get('source_id') == key]
        if not matches: errors.append('RECORD_MISSING:' + key)
        for r in matches:
            if not all(isinstance(r.get(k), str) and r[k].strip() for k in ('source_quote','artifact_quote','operation','limitation')):
                errors.append('INCOMPLETE_RECORD:' + key)
            elif r['source_quote'] not in source or r['artifact_quote'] not in artifact:
                errors.append('QUOTE_MISMATCH:' + key)
    if any(r.get('source_id') not in required for r in records): errors.append('UNKNOWN_SOURCE')
    return {'status': 'HOLD' if errors else 'READY_FOR_SEMANTIC_REVIEW', 'errors': errors}

@dataclass
class LoopGuard:
    max_attempts: int = 8
    max_same_failure: int = 2
    max_stagnant: int = 3
    budget: int = 100
    attempts: int = 0
    spent: int = 0
    stagnant: int = 0
    best_progress: int = 0
    failures: dict = field(default_factory=dict)
    stopped: bool = False

    def __post_init__(self):
        if any(type(n) is not int or n <= 0 for n in (self.max_attempts, self.max_same_failure, self.max_stagnant, self.budget)): raise ValueError('Positive limits required')

    def reserve(self, cost: int):
        """Reserve caller-supplied cost units before starting an attempt."""
        if type(cost) is not int or cost <= 0: raise ValueError('Positive integer cost required')
        if self.stopped or self.attempts >= self.max_attempts or self.spent + cost > self.budget:
            self.stopped = True
            return 'STOP'
        self.attempts += 1
        self.spent += cost
        return 'CONTINUE'

    def observe(self, progress: int, failure: str = ''):
        """Progress is a caller-measured monotonic milestone, not text changes."""
        if self.stopped: return 'STOP'
        if progress > self.best_progress:
            self.best_progress = progress
            self.stagnant = 0
        else: self.stagnant += 1
        if failure: self.failures[failure] = self.failures.get(failure,0)+1
        if self.stagnant >= self.max_stagnant:
            self.stopped = True
            return 'STOP'
        if failure and self.failures[failure] >= self.max_same_failure: return 'CHANGE_STRATEGY'
        return 'CONTINUE'
