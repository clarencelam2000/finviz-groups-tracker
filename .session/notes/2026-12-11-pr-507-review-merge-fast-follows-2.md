## 2026-12-11 — PR #507 review + merge, fast follows

**Status:** safe to close once the fast-follow PR merges.

- **PR #507 merged** (squash `2f89e36d`) after resolving conflicts with #489 (tests.yml took the grep-based browser-test discovery; SPRINT/notes unioned). CI fully green incl. the 4 Playwright shards; 1,526 non-browser tests pass locally. Data checked: headers unchanged, no dup keys, SPY/QQQ/IWM have a row on every session since 09-28.
- **Fast follows (this PR):** (1) Focus score badge in `docs/index.html` gets `data-focus-ticker` / `data-focus-score`; `test_pwa_focus_parity.py` reads those instead of the `text-indigo-300` class and the "strip trailing digits" ticker parse. No visible change (`no-release`). (2) Agent feed: manifest `notes` from `build_signals.HISTORY_NOTES` (benchmark backfill caveat), `SCHEMA_VERSION` 2.0 → 2.1 (additive), README/CLAUDE.md rows, test.
- **SPRINT:** BENCH-QUOTE-FIX-4 (done by #507) and BENCH-ETF-3 (done here) closed.
- **Live checks still open:** tonight's EOD deltas for 12-11 have `rs_*` filled; tomorrow's 10:05 morning run uses `as_of=today` (only names with earnings 3–10 days out should move); the next `build_signals` run writes `notes` + `schema_version` 2.1 to `data/api/manifest.json`. EMRG-19 re-run ~2026-12-16. Merged branch `claude/affectionate-noether-ecxj2x` could not be deleted from here (proxy 403); delete in the GitHub UI.
