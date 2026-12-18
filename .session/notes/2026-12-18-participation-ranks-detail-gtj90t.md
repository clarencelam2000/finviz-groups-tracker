## 2026-12-18 — Themes: Participation and Ranks row detail, heat maps, rank-climber study

**Status:** PR open, safe to close once merged.

### What landed
- Participation and Ranks rows open in place (`toggleGroupOpen`, one at a time): a three-panel
  chart (basket return since view start · rank by 1M return with top-quarter band · % above
  21EMA with 10SMA dotted, thrust / broad-thrust marks), 1M/3M/6M pills, scrub read, fact cells
  (1W/1M/3M, rank vs 5/10/20d, Leading/Mediocre/Lagging, template, burst), stocks above/below
  21EMA by RS + "within 0.5 ATR" list, Flip charts deck, closest ETFs, Radar › / Lookup › / Lab link.
- Heat-map view on both (one cell per session, red → slate → green; Ranks = rank scaled 0–100).
- Participation: Δ column vs 5/10/20 sessions, Rising sort, 1M rank on each row, saved prefs
  (`PART_PREFS_KEY`), redrawn sparkline (30/70 zones, thrust ticks), legend for every term.
  Ranks rows add "NN% >21EMA". Guide `group_detail`.
- Lab section `groups` (10-year Q5−Q1 table + chart). New research measure `g_rank_chg5/10`
  (`RANK_CHG_NS` in `scripts/radar_measures.py`): +1.93pp 7/10 years vs `p21` +2.87 8/10,
  `g_ext21` +3.24; flat in 2018/2019/2022. Written up in
  `knowledge/theme-radar-study-2026-12.md` § Rank climbers.
- Tests: `tests/test_pwa_group_detail.py` (Node + Playwright), `test_radar_measures.py`
  rank-change test, `test_pwa_theme_ranks.py` updated (row now opens the detail; Radar › inside).

### Gotchas
- Node-grab tests extract text ranges of `index.html`; a `window.X = ...` inside a grabbed range
  breaks them (no `window` in Node). `window.__gdRange` sits right after `window.__openRadar`'s
  function for that reason.
- Rerun the study: bars cached in gitignored `exports/bars_10y/` (~40 min to fetch 2,083 symbols),
  trades pickle `exports/bars_10y_trades.pkl` (built with `analyze_radar_stages` load_bars +
  trades, ~10 min), then `python3 scripts/analyze_radar_measures.py --bars-cache exports/bars_10y
  --trades-in exports/bars_10y_trades.pkl --parts 1 --json OUT` (~4 min).
- `test_functional_playwright.py::TestStreamlitLookbackSelector` fails in this container with or
  without these changes (Streamlit doesn't start); CI unaffected.

### Next
- SPRINT GROUP-DETAIL-PART-THEMES (small themes have no participation panel),
  GROUP-DETAIL-LOOKUP (reuse the chart on Lookup).
