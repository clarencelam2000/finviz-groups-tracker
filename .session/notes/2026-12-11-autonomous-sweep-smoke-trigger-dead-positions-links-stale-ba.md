## 2026-12-11 — Autonomous sweep: smoke trigger, dead Positions links, stale backlog

**Status:** PR open for owner merge; safe to close once it merges.

**What landed (branch `claude/amazing-dirac-npcg2p`):**
- **SMOKE-TRIGGER (ops):** the PWA smoke `workflow_run` on "pages build and deployment" never fired (2 Pages deploys after #502 merged, 0 smoke runs). Now `push` on `docs/**` to default (waits up to ~6 min until Pages serves that release, then smokes live) + weekday `schedule` 01:17 UTC for data commits (those are GITHUB_TOKEN pushes, which start no workflows).
- **INLINE-HANDLER-SCOPE / WS5-WATCHADD-FIX (bug):** the app runs inside an IIFE, but inline `onclick` runs globally. Four "Positions tab" links called closure-private `switchTab` (tap did nothing, ReferenceError), and the watchlist "Try again" button touched `state` directly. Fixed with `window.switchTab` and `window.watchlistRetryLoad`; verified in headless Chromium (Positions opens, no page errors). Guard `tests/test_pwa_inline_handlers.py` checks every inline handler (fails on old code). Release 2026.12.11.6, sw v135. Local smoke: all clear.
- **THEME-BREADTH-REFRESH-BACKOFF:** already implemented (pacing 1.5 s, 429 backoff 30/90 s, no Chromium fallback on a rate limit); added the missing tests, closed.
- **FINVIZ-CLOUD:** Finviz plain HTTP reachable again on a second day (groups / screener / stock all 200 with data). Docs updated, closed.
- **Board cleanup:** PICKS-FIX-A/B (done long ago), WS5-HELD-TIMEOUT (60 straight green held runs).

**Checked, no action:** every pipeline workflow green on 2026-12-10; first `theme_breadth.yml` run wrote 472 rows (5 sessions, latest 12-10). AI-STALE-SHA and FINVIZ-GRID-WAIT fixes (#496) merged after the 12-10 runs, so tonight's (12-11) EOD AI run and tomorrow's 10:05 morning log are their first live checks.

**Needs owner:** PR #489 (17 Playwright fixes + CI job) now conflicts with default in `tests.yml`, branch-commit-discipline.md, SPRINT and session-notes. Not my branch to push; it needs a rebase in its own session.

**Next:** after merge, check the first `PWA smoke` push run is green with release 2026.12.11.6; check the first scheduled smoke run fires (~01:17 UTC Tue).
