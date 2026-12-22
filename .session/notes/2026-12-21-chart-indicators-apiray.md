## 2026-12-21 — Price chart indicators: RSI / MACD panels, 9EMA toggle, ATR-from-50MA read + 7-ATR dots (CHART-IND)

**Status:** PR open, ready for review. Safe to close once merged + live smoke run.

**What landed (one shared renderer `priceChartHtml`, so every price chart: Lookup, card charts, chart flipper):**
- Pure `rsiSeries` (Wilder 14, matches the StockCharts textbook example), `macdSeries` (12/26/9), `ext50Series` ((close − SMA50) ÷ Wilder ATR14), computed on the whole pull then cut in `priceChartModel`; also `ema9`.
- Legend buttons (saved in `fvt_chart_overlays_v1`): `— 9EMA` (off by default), `● 7+ ATR` dots (on), `▸ RSI` / `▸ MACD` panels (closed by default, 44 px each, `IND_PANEL_PX`). The default chart height doesn't change.
- Tap read: "±N.N ATR from 50MA" every day (yellow at ≥ 7); RSI / MACD values shown when their panel is open.
- Dots: `.pc-ext-dot` over the bar's high when ext ≥ `EXT50_DOT_ATR` (7); the still-trading last bar counts (verified on MOD, live +9.2 ATR).
- Guide `ext50_dot` + moaty-metrics section; README + docs/CLAUDE.md rows; What's New folded into today's 2nd entry (2-per-day cap); sw.js v217.
- Tests: `tests/test_pwa_chart_indicators.py` (Node).

**Found, not fixed:** Lab tab pageerror `sec.notes.map is not a function` on default too → issue #643.

**Next:** after merge, `node scripts/dev/pwa_smoke.js` on live; check a ≥7-ATR name (radar `c/s50/atr`, e.g. ADT, INSM, MOD) shows dots.
