## 2026-12-15 — Strength → Map treemap (GROUP-MAP) + quick search from any tab (QUICK-SEARCH)

**Status:** PR open (owner tier: `docs/`). Safe to close once it merges; then check the live Map on a phone.

**Owner ask:** pick the highest-value feature/UI work I can do autonomously with high confidence; surprise them.

**Pick and why:** the app had no at-a-glance picture of where money is moving across all 144 industries at once
(lists, rotation scatter, Radar all need reading row by row). A Finviz-style map answers "what's green, where"
in one look, uses only data the app already loads (snapshots, deltas, taxonomy), so no pipeline/CSV risk.

**Landed (one PR, no CSV change):**
- Strength tab third pill **Map**: sectors (taxonomy; unmapped → Other) holding their industries, squarified.
  Colour pills: 1D/1W/1M/3M/6M/YTD return, vs SPY 1M (`rs_month`), Week rank Δ5d, Month rank Δ20d.
  Size: Equal (default) or Market cap. Full colour = 90th pct of |value| (outliers clamp), unit floors keep a
  flat day grey. Tile labels shortened (`groupMapShortName`: "Utilities - Regulated Gas" → "Reg Gas",
  family tags kept for Banks/Insurance/REIT/Software/Drug/RE). • = group has picks today. Highest/Lowest 5 chips.
- Tap tile → group peek sheet; tap sector strip → sector peek. Prefs saved (`fvt_group_map_prefs_v1`).
- Guide `group_map` (+ moaty-metrics), README + docs/CLAUDE.md constants, release folded into 2026.12.15.9
  (merged two near-duplicate ETF bullets to make room; today already had 2 entries), sw v162.
- Tests: `tests/test_pwa_group_map.py` (9 Node + 1 Playwright). Full non-browser suite 1,797 passed; local smoke all clear.

**Decided myself:** peek sheet (not jump to Lookup) so you can tap around the map; Equal size default (market cap
makes ~half the tiles too small to label on a phone); height 1.7× width so every tile shows its number.

**Second feature, same PR (#563): QUICK-SEARCH.** 🔍 in the header (or `/`, Ctrl/⌘-K) opens a search over
tickers (picks with company names, watchlist, industry members loaded on open), industries/sectors/themes
(+ aliases like "semis") and 24 app screens ("map", "heatmap", "leaders", "trend template", "focus"...).
Enter picks the top row; ticker-shaped queries always get "Look up X". Empty = Lookup recents. Why: 11 tabs
scroll sideways on a phone; Lookup was the only search and sat 8 tabs in. Tests `tests/test_pwa_quick_search.py`
(8 Node + 1 Playwright). Release: shared the Map bullet (today's entry was at the 6-bullet cap).

**Review (#563 comment):** fresh-context reviewer found 2 minor bugs (Map hid the Retry card; "Other" sector strip
opened a non-existent sector), both fixed. Pre-existing sandbox failure, not ours:
`test_functional_playwright.py::TestStreamlitLookbackSelector` (fails on default too).

**Next:** GROUP-MAP-THEMES (idea, ask first). Open PR #561 also touches releases.json/sw.js: whichever merges
second needs a one-line rebase of the release entry + cache number.
Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed).
