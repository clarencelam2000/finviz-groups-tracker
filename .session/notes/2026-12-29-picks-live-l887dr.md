## 2026-12-29 — Watchlist → Picks live (was the Morning / Pre-close read)

**Status:** #772 merged and checked live (worker, app, 118 of 118 quotes). Follow-up PR: overnight fetching, two broken checks, the PR-pitch rules.

**Owner's ask:** the Picks read was "quite hard to read, verbose", still tied to two Finviz scrapes a day, and "gapped through don't chase" is "blanket statement territory that I dislike".

**What landed**
- `docs/index.html` § PICKS-LIVE: one line a stock at live Yahoo prices, grouped by where the price is against the prior day's high / low, with "since 10:35"; a "last 30 minutes" strip; tap for ticket,
  chart and numbers. My list and Tested entries use the same quotes. After tonight's list lands it switches to the next session's levels. The 10:05 / 15:30 files are the fallback; their jobs are unchanged.
- Removed: Morning / Pre-close / Ext hours toggle, the long cards, verdict words (chase risk, caution, ok to act). The owner's 0.6 / 1.0 ATR colours and the Focus-sort rule stay.
- `worker` `/ext`: `reg.open`, `reg.or`, and `&path=1` = the day in 5-minute steps. Deploys by itself on merge. Until then the app shows no day line and no "since".
- Study `knowledge/gap-through-2026-12.md`: opens over the prior high made +0.25R, +0.18 to +0.40R at every size; breaks during the day +0.14 to +0.33R (order inside the day unknown on 20%).
- Tests: `tests/test_pwa_picks_live.py`, `tests/test_gap_through.py`; Morning tests rewritten; `conftest.py` answers `/ext` with no quotes in every browser test so real prices can't leak in.

**Gotchas**
- Cloud Playwright wants a newer Chromium than the container has: a scratch folder of symlinks + `PLAYWRIGHT_BROWSERS_PATH` works without touching `/opt`.
- `liveState()` differs from `pick_status.py` on purpose when a stock did both (went over and undercut): the later one names it.
- `PATH_STEP` in the worker must equal the 300 in `livePathSince()`.

**Review (fresh subagent):** 5 real findings, all fixed with tests: ticket froze price and low when only the risk was edited; an earlier day's kept quotes read "Live"; My list compared a live price with the 10:05 SPY; no split check; a missing SPY hid every quote.

**Next**
- After merge: check the live app shows "since" times (worker deployed) and the after-hours / next-session switch in the evening.
- `GAP-ORDER` (SPRINT): settle gaps vs breaks during the day from the archived 5-minute bars.
- Follow-up (same night): `Tests` went red on default after the merge because `test_pwa_vars_days` read tonight's real radar file; the stale-data check had been crashing since the Quick tests PR. Both fixed.
- Ideas pitched to the owner next: GAP-LIVE-EDGE, LIVE-CROSS-PUSH, GAP-ORDER, EXT-BATCH.
- 2026-12-30, owner: "Sure go ahead, proceed autonomously"; on the 5-minute check: "just treat as a small finding and pls do not use these three months as some big datapoint". 774 merged first, so the follow-up PR carries: Live edges `gp`, the order note, level alerts (`worker-positions/src/levels.js`, new cron, no migration).
