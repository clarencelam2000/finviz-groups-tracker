## 2026-12-11 — PR #489 high review + merge

Status: merged, safe to close.
- Review fixes pushed before merge: `playwright-changes` filter also triggers on `tests/conftest.py` and `scripts/delta_config.py` (browser tests import it); watchlist-loop test asserts ≥1 fetch so it can't pass vacuously; PICK-FILTERS-COUNTS bullet moved back under its own entry.
- Open nits tracked as SPRINT PW-CI-FOLLOWUPS: browser tests still hit the live worker's `/watchlist` (stub it in every `_mock_worker`); repo guard doesn't check the shard regex; stale "--ignore= list" references (planning/ai-evidence-pack-schema.md, SPRINT AI-NEXT-P0b/REPO-GUARDS rows, test_pwa_atrp/burst docstrings); shared ports (8191 etc.) despite the "unique port" rule; no push/schedule backstop run of the browser tests.
