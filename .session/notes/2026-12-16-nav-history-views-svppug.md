## 2026-12-16 — Back button steps between sub-views (NAV-HISTORY-VIEWS)

**Status:** PR open, safe to close once merged.

**What landed**
- `docs/index.html`: `NAV_VIEWS` map (themes → themesView, picks → picksView, morning → morningSubtab).
  Hashes `#themes/<radar|participation|ranks|leaders|etfs>`, `#picks/<all|focus>`, `#morning/<picks|watchlist>`.
  `switchTab` pushes `navTabHash(tab)` (with the current view); toggles call `navViewChanged(tab)`;
  `navRoute` sets the view before `switchTab`; `navLabel` shows "Themes · Leaders" in the long-press list.
  Bare `#themes` / `#picks` from older links still parse (keep the current view).
- Tests: `tests/test_pwa_nav_history.py` round-trip + a Playwright Back walk through Themes views and a `#morning/watchlist` deep link.
- Release folded into 2026.12.16.10 (bullet 2), CACHE v175.

**Not done / next**
- Strength and vs Mkt sub-views are not in `NAV_VIEWS` (Strength view isn't part of the backlog ask); add a row there if wanted.
- Local smoke: all tabs ok; only problem is the 404 for `pre_close_bench.json` (RS-TODAY file not written yet by a 15:30 run — not this PR).
