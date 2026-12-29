## 2026-12-28 — Character change, AVWAP finder and chart ATR ideas

Status: CHART-ATR-READ, CHART-OR-ATR and MEASURE-AVWAP built (release 2026.12.28.5). Owner said yes to the character-change stages and the build order.

- First VARS days run checked: 176 names logged at 17:31 ET, radar schema 11, 70 of 70 sampled counts match a recompute from Yahoo bars (each move over the same day's ATR), card shows on the live app.
- Sprint: CHART-ATR-READ, CHART-OR-ATR, MEASURE-AVWAP, AVWAP-FINDER, CHARACTER-CHANGE and its follow-ups, VARS-SCREEN, VARS-VIEWS.
- Owner on AVWAPs: build it and show him, no entries in R yet; he is wary of our criteria limiting us.
- SURFACE-AUDIT added (owner): every read against every place it could show; VARS-SCREEN is its first gap.
- Candle range uses the ATR before the candle; weekly candles use weekly ATRs, because daily bars don't reach back as far as the weekly chart.
- AVWAP-FINDER built (release 2026.12.28.6): on IONQ cut at 2025-03-20, 05-12 and 08-21 it picks the 2025-01-07 high.
- Next: character change (stages Resistance, Broke above, Now support and the mirror), then SURFACE-AUDIT.
