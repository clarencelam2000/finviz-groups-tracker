## 2026-12-22 — Charts: weekly candles and full screen

Status: PR open, for the owner to merge. #653 (Measure divergence, trade story) merged and live, smoke clean.
- CHART-WEEKLY: no data collection change. Daily bars were never stored; the ticker-lookup worker asks Yahoo live. `/bars?t=X&tf=w` pulls 5y and returns weekly bars; the PWA fetches them only when W is on. `_priceCharts` stays daily; `pcBars()` swaps.
- CHART-FULLSCREEN: `#chart-full`, tools copied in and out.
- Fixed on the way: ⓘ inside the chart flipper opened the Guide behind the flipper (z-index).
Next: after merge, `curl ".../bars?t=NVDA&tf=w"` must say `"tf":"w"` (the worker's weekly path has only run locally on live Yahoo data). Remaining ideas: SPRINT § CHART-QOL.
Review round (PR #654): 9 findings plus one older bug, all fixed. Main ones: weekly history cut on volatile names (STEM 262 weeks → 6; the cut now runs on daily bars in the worker), bars swapping mid-slide, D → W → D changing a measurement, RS strip vanishing when a benchmark fails, handles off their lines in full screen.
