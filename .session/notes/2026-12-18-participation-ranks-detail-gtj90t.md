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

---

## 2026-12-18 (second PR) — Participation data fix, fuller themes, more heat maps, group EV study

**Status:** second PR open (branch restarted from default after #595 merged); safe to close once merged.

### What landed
- **BREADTH-NULL-LAST:** run 50210481334 wrote 12/17 breadth from a Yahoo spark read with null
  final closes (1,326 of 1,850 priced), so Participation's Min stocks filter hid most industries
  and the broad thrust disappeared. `spark_closes_filled` fills from `fulldayPrice`;
  `keep_fuller_rows` (`BREADTH_KEEP_N_SHARE` 0.9) keeps the stored row; PWA `partSize` (max `nn`
  over 5 sessions) and `partCoverage` amber note. 12/17 repaired (1,851).
- **THEME-HOME:** `theme_baskets()` — a stock in ≤3 themes stays in all; 4+ → its 2 home themes
  by sub-theme votes (`data/themes/theme_subthemes.json`, static 12/10 snapshot). Tested 5 rules
  over 49 broad episodes (table in `knowledge/theme-breadth-overheat-2026-12.md`). Theme breadth
  history rebuilt from 2025-03-17. Breadth files gain `nn` and `m`. Radar uses the same baskets.
- PWA: Lookup ★ on counted themes; flipper "Template n/8 (misses …)" / "N of M pass template";
  Leaders and ETFs heat maps (`LEADERS_HEAT_*`).
- **GROUP-EV:** `scripts/analyze_group_ev.py`, Lab section `groups_ev`, ledger rows 80–85,
  `knowledge/theme-radar-study-2026-12.md` § GROUP-EV. Headline: top-10 g_ext21 × up tape × U&R
  × 50SMA exit +0.174R; climbers add nothing; weak tape inverts.

### Gotchas
- `theme_breadth.py --backfill` from `exports/bars_10y` writes 10 years of theme rows; trim to the
  stored window (≥ 2025-03-17) or the CSV grows ~5×. Monkeypatch `members_stale` → False to keep
  members fixed during a local rebuild.
- The radar picks up the new theme baskets on its next nightly run (no local rebuild done).

### Next
- THEME-HOME-REFRESH, GROUP-EV-PICKS, SPLIT-ADJ-BREADTH-NULL (SPRINT).

### Follow-up in the same PR (owner questions: tight stops, replication, Lab separation)
- **Tight stops:** GROUP-EV's 0.25-ATR "robustness" floor and "500R trades aren't useful"
  were wrong (working agreement rule 7). `analyze_group_ev.py` now keeps every stop, adds
  `gain_atr` (move in ATR) to examples (§12), stop-width bins (§13), and the check run at
  `MIN_STOP_CHECK_ATR` 0.1: top10 · up · U&R · 50SMA +0.183R, 6/10 years (all stops +0.174R,
  7/10). Stops < 0.05 ATR: −1.22R, avg loss −3.9R (gap-throughs). Rule 7 addendum written.
- **REPLICATION (rule 13):** every study commits its scripts, a Rerun block with a check figure,
  definitions, variants, gaps, and subagent model/prompt. In root CLAUDE.md and the testing table
  of `branch-commit-discipline.md`. Theme-rule scripts moved from the scratchpad into
  `scripts/analyze_theme_baskets.py` (sizes/corr/early reproduce); full h20/h40 table published —
  raw has the best h40 edge (+1.49pp) but 32 theme pairs > 0.9 correlation.
- **Lab:** sections carry `added` + `batch`; headings per batch, "· added Dec 18" chip (LAB-BATCH).
- New SPRINT item GROUP-EV-SHAPE (exit mix / hold times / random control missing from the pickle).
