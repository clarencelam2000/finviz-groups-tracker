## 2026-12-22 — Charts: Measure divergence, day steps, trade story

Status: PR open, owner tier. #651 (measure, ruler, thumb bar) merged and live.
- MEASURE-DIV (owner ask): RSI / MACD both days, `pcSwing` names bullish / bearish divergence between two swings of one kind, lines on each panel. PC-NUDGE: ‹ › one-day steps.
- CHART-TRADE-STORY: B / T badges, stop staircase, +R lines, R in the read on Positions charts. Worker `GET /positions` gains `story` (read-only, no migration, additive); the PWA works without it.
- Weekly candles not built: `/bars` holds one year. See SPRINT CHART-WEEKLY.
Next: owner feedback; remaining CHART-QOL ideas.
Review round (PR #653): 6 findings fixed: measured days survive redraws (`pcHeldDay`), swings use bars left of the view, unconfirmed new swings are labelled, armed Measure + ‹ ›, mouse leaving the plot, rounding-size MACD gaps.
