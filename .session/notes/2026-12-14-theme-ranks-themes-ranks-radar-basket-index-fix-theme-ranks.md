## 2026-12-14 — Theme ranks (Themes → Ranks) + radar basket-index fix (THEME-RANKS)

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Safe to close once it merges; then THEME-RANKS-LIVE.

**Owner ask:** use the theme/industry → stock maps more; work autonomously; surprise with something high-confidence.

**Where the maps were already used:** Lookup "Inside <industry>" (members, participation, radar), Lookup Finviz themes,
Themes → Radar/Participation, rank chart breadth + bursts, Movers/Momentum card %>21EMA, Picks ⚡ wave chip, AI brief participation.
Gap: Finviz ranks industries but never its 40 themes, and nothing in the app ranked them.

**Landed (one PR, no CSV change):**
- **Themes → Ranks** (third sub-view): every Finviz theme (or industry) ranked by its radar basket return over
  1W/1M/3M, rank change vs 5/10/20 sessions (▲ = up), Climbers/Fallers sorts, 40-session rank line, ⚡ for a new wave,
  tap → Radar. Pure `basketRankSeries()`/`basketRankRows()`. Prefs saved (`fvt_theme_rank_prefs_v1`).
- **Bug fix found on the way:** radar `idx` compounded the MEAN daily move, so one bad Yahoo bar swung a basket:
  SPWR unadjusted ×43 reverse split put Energy-Renewable at +47% for the month (median stock −12.5%); AGXI's stale
  quote put Electrical Equipment & Parts at +45.5% for a week (Finviz −1.8%). Now the MEDIAN daily move (radar
  schema 3). Against Finviz industry `perf_week` (12 dates): corr 0.835 → 0.856, max error 47 → 40pp.
  The Radar chart line uses the same index, so it's fixed there too.
- Ranks show a wait line until a schema-3 radar file exists (tonight's run after merge), so no wrong ranks ship.
- Guide `theme_ranks` (+ moaty-metrics), README/CLAUDE.md constants, release folded into 2026.12.14.11, sw v149.
- Tests: `tests/test_pwa_theme_ranks.py` (3 Node + 2 Playwright), `test_basket_index_ignores_one_bad_bar`.
  Full suite 1,894 passed (Streamlit lookback deselected, sandbox only).

**Next:** THEME-RANKS-LIVE, RADAR-BAD-BARS (per-name flags), THEME-RANKS-PICKS (theme + its rank on Picks rows).
