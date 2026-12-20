# TraceLatch v0.4.0-beta.1

## Features

- Pinned source digests and exact excerpt checks.
- Bounded subprocess attempts and repeated-failure detection.
- Timeout handling and structured JSON output validation.
- Optional Codex JSONL adapter and local mock API fixture.
- Token usage reporting.

## Validation

- All 32 offline tests passed on Linux.
- GitHub Actions passed all 9 configurations across Linux, Windows, and macOS using Python 3.10, 3.12, and 3.13.
- Live model integration verified through an authenticated Codex CLI session.
- Structured JSON output, evidence validation, execution control, and actual token usage reporting successfully tested.
- Live smoke test completed successfully on the first attempt.

## Limitations

- This is a beta release.
- Evidence matching does not guarantee semantic correctness.
- Human review remains necessary.
- Live model usage may incur costs.

## License

MIT License.
