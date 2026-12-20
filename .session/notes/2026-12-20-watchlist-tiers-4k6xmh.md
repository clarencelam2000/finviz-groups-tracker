## 2026-12-20 — Watchlist v2: Focus / Ready / Later lists (WATCH-TIERS)

**Status:** PR open, owner merge tier (touches `worker-positions/`). Not merged. Worker change
needs no migration (lists live in the unused `watchlist.meta` JSON column) and deploys on merge.

**Owner ask (overnight, autonomous):** revamp the watchlist; sub-lists Focus (today) / Ready (this
week) / Later (this month); tie in the flipper's ★ marks; set goals/KPIs/user stories.

**What landed**
- Worker `src/watchlist.js`: `WATCH_TIERS`, `WATCH_TIER_TTL` (Later 21, others 10), `WATCH_NOTE_MAX`
  140, `validateWatchMeta`, `mergeAddMeta`, `ttlForTier`; POST takes tier/note, PATCH takes
  `{tier}`/`{note}` alone; a list change restarts the count; renew/restore use the list's TTL.
  +tests in `test/watchlist.test.js`, `test/index.test.js` (395 pass).
- PWA `docs/index.html`: Morning → Watchlist grouped by list with compact rows (status, list
  buttons, price/day %, % since added vs SPY from `/bars`, RS/TT/ext21, note, mornings left; full old
  card under Details), header counts, per-list Flip / Copy (TradingView) / Finviz / median; chart
  flipper "Watch on" row + keys 1/2/3 + "Watch all marked on [list]"; Today `#today-watch` Focus
  strip; note field in the + Watch panel; positions logged from a watch card carry
  `meta.from_watch`.
- Fixed during the work: Today strip and took strip both fetching /watchlist raced the
  WATCHLIST-LOOP error flag (3 fetches after a 500); the strip now waits for the took load.
- Release 2026.12.20.11, sw CACHE v213 (one bullet folded into .10 per the same-day rule).
- Docs: README rows, `docs/CLAUDE.md` table + § Watchlist lists, worker README/CLAUDE.md,
  spec `planning/watchlist-v2.md` (stories, SMART goals, KPIs with D1 queries), before/after
  screenshots `planning/mocks/watchlist-v{1-cards,2-rows}.png` (6 vs 3 names per phone screen).
- Tests: `tests/test_pwa_watch_tiers.py` (Node, 13), `tests/test_pwa_watch_tiers_ui.py`
  (Playwright, 6; ran locally twice green). Non-browser suite 2715 pass; smoke check all clear.

**Review fixes (reviewer subagent on PR #629):** a list tap on an unloaded watchlist POSTed over a
watched name and wiped its level → `watchListReady()` loads first, saves nothing if it can't (test
`test_list_tap_after_a_failed_load_patches_and_never_posts_over_the_level`); pre-tiers rows keep
their created_at date as added_date on re-add; "Watch all marked" busy guard; note box picks up the
stored note once the list loads; flipper loads the watchlist on open.

**Known / not done** (SPRINT): WATCH-TIERS-PUSH, WATCH-TIERS-RECORD, WATCH-TIERS-AGE,
QW-LOOKUP-FLAKE (pre-existing ~1-in-4 local failure of
`test_lookup_ticker_result_has_working_watch_button`, same on unchanged code).

**Decisions made for the owner** (listed in the spec): Later = 21 mornings; tapping the lit list
un-sorts; no auto-moving between lists; "since added" computed from bars, nothing stored at add.
