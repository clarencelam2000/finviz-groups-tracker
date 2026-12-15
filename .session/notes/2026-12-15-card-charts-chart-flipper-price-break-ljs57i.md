## 2026-12-15 — Merged #558; candle chart on every card, Picks chart flipper, price-break guard (CARD-CHART / CHART-FLIP / PRICE-BREAK)

**Status:** #558 merged (owner asked). Follow-up PR open (docs/ feature, owner tier). Safe to close once it merges; then CARD-CHART-LIVE and PRICE-BREAK-PY.

**#558 review:** CI all green, read the full index.html diff (loadBars error path can't loop, `__openRadar` takes the kind,
theme fetch dedupe, skip = node-missing only). No blockers → merged. Live check (GROUP-ETF-LIVE): Airlines → JETS r .98,
Technology → XLK, space → UFO, LLY RS 14 new highs, `pwa_smoke.js` live all clear.

**This PR (PWA only, no data/CSV/worker change):**
- **CARD-CHART:** "Show chart" on Picks, Morning, Watch, Positions → `cardChartHtml()` with pills Quick chart (default) /
  TradingView, saved under `CARD_CHART_SRC_KEY`. Lookup keeps TradingView behind its toggle (its This stock card already
  shows the candle chart). `priceChartHtml(..., { levels })` draws dashed lines: Positions entry + current stop
  (`posChartLevels`), Watch above/below level (`watchChartLevels`). Range re-draw keeps levels (`_priceChartOpts`).
- **CHART-FLIP (the surprise):** Picks "▶ Flip N charts" next to "View all N charts in Finviz" → full-screen one-chart-at-a-time
  in the list's order (Focus: score; All: bucket → group → least extended), facts line (ATR vs 50MA, % off high, $/day,
  earnings ≤10d), ‹ › / swipe / arrows / Esc, Lookup ›, + Watch. Preloads `CHART_FLIP_PRELOAD` (2) next names.
- **PRICE-BREAK:** found while flipping: Yahoo left EMBJ's 11/17 ×0.24 unadjusted, so chart/MAs/ATR/RS were nonsense.
  `loadBars()` → pure `barsAfterBreak()` (move beyond `PRICE_BREAK_RATIO` 2.5× either way starts the bars after it) + amber
  note. Legend now lists only MA lines that are drawn.
- Release folded into 2026.12.15.6 (Dec 15 already has 2 entries; two Lookup bullets merged to stay at 6), sw v159.
  README + docs/CLAUDE.md rows. Tests: `tests/test_pwa_card_chart.py` (5 Node + 2 Playwright); `test_pwa_picks_chart.py`
  now sets the source to `tv` (it tests the TradingView embed).

**Decided myself (flagged to owner):** Quick chart is the default on cards (TradingView one tap, remembered); 2.5× break
line (misses 2:1 splits by design); flipper on Picks only.

- **PRICE-BREAK-PY (same PR, 4th commit):** `scripts/price_history.after_price_break()` in close_spark, ATRP and the
  21EMA read. Real Yahoo check over all 163 picks tickers: 1 break (EMBJ), no false hits. EMBJ now gets no ATRP/21EMA
  read (20 clean bars) instead of ATRP 12.2% (true ~3.7%) and a 21EMA far above price (reclaim status inputs, owner tier).

**Next:** CARD-CHART-LIVE, CHART-FLIP-MORE (idea).
Sandbox: Python Playwright needs `/opt/pw-browsers/chromium-1259` → `chromium-1243` symlinks (not committed).
