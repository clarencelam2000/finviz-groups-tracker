## 2026-12-14 — Lookup week-rank chart (LOOKUP-CHART)

**Status:** PR open (owner merges). Safe to close once it merges; then LOOKUP-CHART-LIVE.

**Owner ask:** the Lookup "Week rank · last 30d" sparkline is too short, hard to read, tap targets hard to hit; annotations/signals on it would be cool; work autonomously.

**Found:** 48px SVG auto-ranged to the window's own min/max (so #22–#143 filled the height), circles/text squashed by `preserveAspectRatio="none"`, no `touch-action` so iOS took any drag as a scroll and cancelled the scrub, and the tip hid on finger lift (a tap showed nothing).

**Landed (one PR, no CSV change):**
- `rankChartModel()` (pure) + `rankSparkline(name, groupKey, n, rangeKey)`: 120px plot, fixed 1..n scale, shaded top ¼ band, grid labels + last-rank pill in a gutter, dashed month rank, "best #N" marker, date axis, daily beat-S&P (1mo) strip (tall cell = `rs_new_high`, which can be true while still behind S&P), counts line. 1M/3M/6M pills (saved, `fvt_rank_chart_range_v1`), re-render only the chart block.
- Scrub: `touch-action:pan-y`, reading stays after lift, tap elsewhere clears; tip shows date, week rank, day change, month rank, vs S&P; **drag-to-measure** (rank move between two sessions + RS then/now).
- Guide `rank_chart` (+ moaty-metrics), README + docs/CLAUDE.md constants, release folded into 12-14 (now 2026.12.14.5), sw v143.
- Tests: `tests/test_pwa_rank_chart.py` (3 Node + 3 Playwright, touch context). Full suite green except the Streamlit lookback test that can't start in the sandbox (same on base). Local smoke all clear.

**Next:** LOOKUP-CHART-LIVE (real iPhone: tap/drag/scroll feel), LOOKUP-CHART-REUSE (owner taste).
