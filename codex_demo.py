"""Explicitly opt in to sending one synthetic task to Codex."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

from tracelatch import digest, evidence, LoopGuard
from runner import run

SOURCE = 'Returns are accepted within 30 days.'
PROMPT = ('Use no tools. Return a JSON receipt for source A: ' + SOURCE +
          ' Write a customer summary in artifact. Copy the entire source into source_quote '
          'and the entire summary into artifact_quote. Describe operation and limitation.')
FIELDS = 'artifact source_quote artifact_quote operation limitation'.split()
SCHEMA = dict(type='object', properties={k: dict(type='string') for k in FIELDS},
              required=FIELDS, additionalProperties=False)
INVALID = (False, 0, 'INVALID_RESPONSE')


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate field')
    return obj


def evaluate(stdout):
    try:
        data = json.loads(stdout, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return INVALID
    if not isinstance(data, dict) or set(data) != set(FIELDS):
        return INVALID
    if any(not isinstance(v, str) or not v.strip() for v in data.values()):
        return INVALID
    artifact = data['artifact']
    try:
        result = evidence({'A': digest(SOURCE)}, {'A': SOURCE},
                          [dict(data, source_id='A')], artifact, digest(artifact))
    except UnicodeError:
        return INVALID
    if result['errors']:
        return False, 0, 'EVIDENCE_MISMATCH'
    return True, 1, ''


def events(out):
    try:
        rows = [json.loads(line, object_pairs_hook=unique) for line in out.splitlines() if line.strip()]
    except (ValueError, RecursionError):
        return []
    return rows if all(isinstance(r, dict) for r in rows) else []


def evaluate_stream(out):
    rows = events(out)
    kinds = [r.get('type') for r in rows]
    if not rows or kinds[-1] != 'turn.completed' or kinds.count('turn.completed') != 1:
        return INVALID
    if any(k in ('error', 'turn.failed') for k in kinds):
        return INVALID
    items = [r.get('item') for r in rows if r.get('type') == 'item.completed']
    messages = [i.get('text') for i in items if isinstance(i, dict) and i.get('type') == 'agent_message']
    return evaluate(messages[-1]) if messages and isinstance(messages[-1], str) else INVALID


def usage(out):
    reports = [r.get('usage') for r in events(out) if r.get('type') == 'turn.completed']
    keys = ('input_tokens', 'cached_input_tokens', 'output_tokens')
    if len(reports) == 1 and isinstance(reports[0], dict):
        u = reports[0]
        if all(type(u.get(k)) is int and u[k] >= 0 for k in keys):
            return {k: u[k] for k in keys}
    return None


def command(binary):
    return [binary, 'exec', '--sandbox', 'read-only', '--skip-git-repo-check',
            '--ephemeral', '--ignore-user-config', '--json', '--output-schema',
            'receipt.json', PROMPT]


def smoke(binary, *, env=None, options=()):
    with tempfile.TemporaryDirectory() as cwd:
        Path(cwd, 'receipt.json').write_text(json.dumps(SCHEMA), encoding='utf-8')
        args = command(binary)
        args[2:2] = options
        return run(args, evaluate_stream, guard=LoopGuard(max_attempts=2, budget=2),
                   timeout=120, cwd=cwd, env=env, usage=usage)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    if not parser.parse_args().live:
        parser.error('Use --live to authorize Codex usage.')
    binary = shutil.which('codex')
    if not binary:
        parser.error('Install Codex CLI first.')
    trace = smoke(binary)
    print(json.dumps(trace, indent=2))
    return 0 if trace[-1]['decision'] == 'READY_FOR_SEMANTIC_REVIEW' else 1


if __name__ == '__main__':
    raise SystemExit(main())
