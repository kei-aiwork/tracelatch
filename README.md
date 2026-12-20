# TraceLatch 0.4.0-beta.1

A small Python library for checking evidence receipts and stopping repeated subprocess failures. It uses only the standard library. Licensed under MIT; see LICENSE. Live integration with the Codex CLI has been verified using an authenticated model session. Structured JSON output, evidence validation, execution control, and token usage reporting were successfully tested. Semantic correctness still requires human review.
## Quick start

Extract the archive into a new directory and open a terminal there. Use Python 3.10 or later (replace python with python3 if needed). No installation, credentials or network are required for these commands.

    python --version
    python -m unittest -v
    python demo.py

Expect 32 passing tests. The first demo reaches READY_FOR_SEMANTIC_REVIEW on attempt two. The second stops at CHANGE_STRATEGY on attempt two.

## Check a receipt

Keep tracelatch.py and runner.py on your Python import path. Try this from the extracted directory.

```python
from tracelatch import digest, evidence

approved = "Keep receipts for 30 days."
candidate = "Save receipts for 30 days."
records = [dict(source_id="rule", source_quote="30 days",
                artifact_quote="30 days", operation="State retention period",
                limitation="Receipts only")]
print(evidence({"rule": digest(approved)}, {"rule": approved}, records,
               candidate, digest(candidate)))
```

Supply a nonempty mapping of source IDs to independently trusted SHA-256 hex digests, a mapping of IDs to source strings, receipt dictionaries, artifact text and its expected digest. Hash exact UTF-8 text including line endings. Pin the approved artifact separately in production. The demos hash the current candidate for identification only.

HOLD includes errors for missing or changed sources, stale artifacts, missing or incomplete records, unknown IDs and mismatched excerpts. Exact substrings can be misleading. A reviewer must still check meaning, completeness and whether the operation and limitation are accurate.

## Bound a command

```python
import sys
from tracelatch import LoopGuard
from runner import run

def evaluate(text):
    ok = text.strip() == "expected"
    return ok, int(ok), "" if ok else "UNEXPECTED_TEXT"

print(run([sys.executable, "-c", "print('other')"], evaluate,
          guard=LoopGuard(max_attempts=4, budget=4), timeout=5))
```

Use a trusted evaluator returning success, a monotonic milestone count and a stable failure category. The runner reserves one unit per launch. It stops on success, repeated failure, stagnation, exhaustion, launch error or timeout. LIMIT marks a denied reservation without another launch. A nonzero exit counts as a failure. CHANGE_STRATEGY requires caller intervention. Retries repeat the command unchanged.

For direct LoopGuard use, call reserve(positive_integer_cost) before work and observe(progress, failure) after a failed attempt. Honor STOP and CHANGE_STRATEGY immediately. Failure counts accumulate across attempts. State is local to one sequential workflow. Budget units do not measure tokens or money.

Use only trusted commands in an isolated environment. The runner inherits the environment unless env is supplied, discards stderr and buffers stdout in memory. Timeout applies to process communication, excluding launch and evaluation. It kills the process group on POSIX and the direct process on Windows. Detached descendants and remote work may survive. There is no sandbox in the Python runner.

## Optional Codex checks

Install the official CLI with a supported Node.js and npm via `npm install -g @openai/codex`. Check `codex --version` and `codex exec --help`. Tested on Linux with 0.172.0-alpha.2. The adapter needs --json, --output-schema, --ephemeral, --ignore-user-config, --skip-git-repo-check and --sandbox read-only.

1. Run `python cli_fixture.py` on Linux with loopback sockets enabled. It starts a temporary local Responses API fixture, uses an empty CLI home and checks the transmitted schema and synthetic token counts (100 input, 10 cached, 20 output). No account is required.
2. For a real model, use a clean disposable environment with a dedicated test account and no private files, environment secrets, integrations or project instructions. Run `codex login`, then `codex login status`. Run `python codex_demo.py --live` only if authorized to send the synthetic returns task and consume account usage. The live command inherits your environment and authentication. Read-only mode and a temporary working directory alone cannot isolate credentials or prevent network access.

The live check allows two launches of up to 120 seconds each. Exit 0 means ready for human review, 1 means the run did not pass, and 2 indicates a usage or installation error. For NONZERO_EXIT check authentication, model access, networking and supported flags. INVALID_RESPONSE indicates malformed output or incompatible JSONL events. EVIDENCE_MISMATCH indicates an excerpt failure. Inspect the per-attempt usage object from turn.completed. Missing or incomplete counts appear as null or absent. Cached input is part of input. Never infer billing from these counters. A successful fixture run verifies CLI interoperability only. Hosted model access was verified in a live Codex CLI smoke test.
