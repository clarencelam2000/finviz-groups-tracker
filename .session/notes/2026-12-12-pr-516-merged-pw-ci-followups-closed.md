## 2026-12-12 — PR #516 merged; PW-CI-FOLLOWUPS closed

**Status:** PR open; safe to close once CI is green and it merges.

- Merged #516 (free-port browser tests, picks report leads with exMED) after resolving notes-only conflicts with the default branch; all 13 checks green.
- This PR: `test_pwa_focus_parity.py` now uses `tests/static_server.py` (no browser test uses a fixed port any more); the rule in `branch-commit-discipline.md` says to use that server instead of "a port no other file uses". PW-CI-FOLLOWUPS marked done.
- Next: CI-FAST-WAITS (replace fixed sleeps in browser tests) is now unblocked.
