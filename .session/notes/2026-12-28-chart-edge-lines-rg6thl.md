## 2026-12-28 — Tested entries on every chart (CHART-EDGE-LINES)

**Status:** built, PR open. Owner asked: "Keep going with the chart work, proceed autonomously".

- `edgeChart` / `pcEdgeHtml` / `pcDaySoFar` in `docs/index.html`: tonight's Live edges drawn as lines on any chart of the stock, with words under the chart's buttons (not above it: they load late and would push the chart under a finger). Switch: ☰ Lines → ◎ Tested entries.
- Checked with live prices on 2026-12-28 (MRNA, ATEX, CECO): lines, "today so far", 1D, full screen, switch off.
- #745 review fixed 8 points; the main ones: nothing drawn after a split since the board, today read from the intraday bars on 5D, win share and the QQQ split beside the average R.
- CHART-HOURLY: 1H pill, 21 sessions of 1-hour candles (`PC_INTRA`, worker `HOUR_DAYS`). Three months was too many candles for a phone (441), so it is one.
  Built from 30-minute bars: Yahoo's own hourly feed has no 12:30 bar on half days (seen 11/27 and 12/24). A daily bar missing more than five sessions back costs only the levels before it.
- POSITION-GAP-LINE: the stock's own overnight gaps against the stop, in Entry & stop (`pcNightGaps`). In R, no position size.
- CHART-COMPARE: + beside the RS pills, any ticker (`__rsOwnOpen`, kind `own`).
- Next: check the first live VARS run (`data/themes/vars_days.csv`); nothing else is left on the chart list.
