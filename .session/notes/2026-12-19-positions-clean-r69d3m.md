## 2026-12-19 — Positions cleanup, earnings-null fix, error-recovery, test data independence

**Status:** PR open (see below). Safe to close once merged.

**Context:** owner reviewed PR #600 (merged 2026-12-18), then the repo was private for a while (raw data + Pages 404; owner made it public again). Owner asked for items 1–4 from the follow-up list (5 = sign out all devices → tracked as POS-SIGNOUT-ALL, tabled), 2x cleaner Positions UI with charts open, and the "Earnings in null days" bug.

**What landed**
- Earnings bug: `posOverlaysHtml` used global `isFinite(null)` (true). Now `Number.isFinite`. Manual log no longer has an earnings field; value comes from the picks row's Finviz `Earnings` if the ticker is in picks, else null — the nightly sweep already refreshes `days_to_earnings` from the held quote (`advance.js` normalizeBar / L294).
- POS-CLEAN card layout: P&L + R chip, `.pos-levels` Entry/Stop/Last/Shares, POS-LADDER bar (stop/entry/+1R/+2R + last), chips instead of banners, lighter chart toggle, charts open by default (`state.posChartClosed`). vs-SPY Details row waits on an in-flight SPY load (chart starts it first now).
- POS-RECORD-SPLIT: record "By setup · by month" table (Top RS / Picks / Manual from meta).
- ERR-RECOVER: `showError` no longer wipes `movers-content` (held gainers-list) → Refresh after a failed load threw in `setLoading`. Test `tests/test_pwa_err_recover.py` fails on old code.
- DATA-LOCAL: `tests/static_server.route_data_locally(page)` serves raw.githubusercontent `data/**` from the checkout; used in theme_ranks/radar/leaders/group_detail tests.
- Release 2026.12.19, CACHE v188.
- Test fix: `test_pwa_tape_chips::test_picks_badge_jumps_to_picks` failed on default too (first picks row NXT fails the Picks base filter); now tries groups until one renders a badge.

**Verification:** 101 Positions/Movers/watch/manual Playwright + 31 Themes + Node tests pass locally (Playwright via symlinked browsers dir, `knowledge/investigations/playwright-cloud-session-testing.md`). Screenshots checked at phone size.

**Next:** POS-CLEAN-2 (duplicate entry buttons at top, risk-free lock box), POS-SIGNOUT-ALL (tabled by owner), POS-HUB-2 remainder.
