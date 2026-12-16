## 2026-12-15 — ETF board on Themes, ETF → groups on Lookup, wider ETF universe (ETF-BOARD)

**Status:** PR open (owner tier: workflow + `docs/`). Safe to close once it merges; then ETF-BOARD-LIVE.

**Owner ask:** improve/extend the recent ETF work (BASKET-ETF), autonomously; "surprise me".

**Landed (one PR, no CSV change, no data files committed):**
- `scripts/basket_etfs.py`: universe now `ETF_GROUPS` by kind (market/sector/industry/commodity/country,
  ~250 names, ~200 pass $5M/day), measured first (`knowledge/investigations/etf-universe-widen-2026-12-15.md`:
  REM .98 for mortgage REITs, equal-weight RSP* fit median baskets better). `ETF_RANGE` 6mo → 1y.
  basket_etfs.json schema 2: `etfs[T].kind` + `tracks` (top `ETF_TRACKS_N` baskets by r). Equal r → more-traded ETF.
  New DERIVED `data/themes/etf_board.json` (`build_board`, `trend_facts`, `fund_name`): 84 shared SPY dates,
  closes per ETF, `a21/a50/a200`, `h52` (% below 52w closing high), Yahoo fund name. ~130 KB.
- PWA: Themes → **ETFs** (5th sub-view): pills All / Closest to a group / Sectors / Industries & themes /
  Market / Commodities / Countries; 1W/1M/3M return rank, Δ vs 5/10/20d, rank line, `21 50 200` flags,
  % off high, pp vs SPY, ≈ tracked group; rows → Lookup. Pure `etfBoardRows` reuses `basketRankSeries`.
  Lookup on an ETF: "Groups this ETF tracks" (`etfTracks`, same r ≥ 0.8 & > SPY rule; chip → Radar).
  Radar's Closest ETFs block shows the basket's own 1M next to the ETFs' 1M.
- Guide `etf_board` (+ moaty-metrics), basket_etfs detail "about 200", Themes intro "Five looks",
  release folded into 2026.12.15.2 (Dec 15 already had 2 entries), sw v155. Agent feed 2.3 lists basket_etfs.json (etf_board waits for its first file: ETF-BOARD-FEED).
- No data committed on purpose: a data file in a PR that merges after tonight's run would overwrite fresher data.
  Until the first run: ETFs view shows a wait line, Lookup shows no tracks block (schema 1 has none).

**Checks:** `tests/test_basket_etfs.py` (10) + new `tests/test_pwa_etf_board.py` (Node, 6) pass; full non-browser
suite 1516 pass; `check_static` OK; pwa_smoke on local server all clear; Node Playwright with locally built
files: board renders, no overflow, pills/sorts, Lookup SMH/MORT blocks, ETF board link, chip → Radar. Caught by
`test_pwa_inline_handlers`: an inline `openThemesView` call (IIFE scope) → `window.__openEtfBoard`.

**Review (subagent):** fixed — feed/freshness tests need listed files to exist (etf_board held back), `tracks` now drops baskets where SPY fits better before the top-3 cut, saved 'closest' pill falls back to All without basket data, "N ranked" counts only ETFs priced today.
CI caught one more: `test_pwa_leaders` slices the script up to `    window.__openRadar`, so `window.__openEtfBoard` moved next to `etfTracksHtml`. All CI checks green after that.

**Next:** ETF-BOARD-FEED, ETF-BOARD-LIVE, BASKET-ETF-UNIVERSE-2, BASKET-ETF-PICKS (owner yes on placement).
