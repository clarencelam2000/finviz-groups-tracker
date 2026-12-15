## 2026-12-15 — ETF chart review follow-ups (ETF-CHARTS-2, after #555)

**Status:** safe to close once the PR merges. Owner asked to merge #555 (done, merge commit `e23b51ff`) and then make every confident change from the review.

### What landed (this PR)
- **Group vs its ETFs chart** (Radar row, Lookup Inside, Lookup on an ETF): 1M / 3M pills (`ETF_OVERLAY_WINDOWS`, default 1M, saved as `etfBoardPrefs.chartWin`). At 1M the legend now equals the Closest ETFs chips and the Radar row's basket 1M (checked live: Semis −12.6%, SOXX −16.5%, SOXQ −15.3%, XSD −13.7%). Before, the chart was 63 sessions next to 1M chips (−22.2% next to −16.5%). Legend adds each ETF's gap to the group in points (`overlayGaps`, last session both priced) and the chart shows its top/bottom %.
- **Rotation map:** `rotationPick` (Sort → Rank on a set > 12 draws the 6 best + 6 worst by return; before, All + Rank drew 10 Leading of 12), `rotationDomain` (axes fit the dots + 100, no empty half), `rotationLabels` (4 candidate spots, no label/dot/quadrant-name overlaps), tails fade oldest → today, tap a dot = highlight it alone ("20d ago" marks the tail start), tap again = Lookup, background = show all (`state.rotFocus`, session-only), axis titles, row shows "from <quadrant>" under the quadrant, ≈ group on its own line. Rotation view hides Return/Change/Sort for Sectors and Change vs under Rank; Show is the first control.
- Tests: 5 new Node tests in `tests/test_pwa_etf_charts.py`. Release folded into 2026.12.15.4 (bullet 3 reworded), `sw.js` v157. Docs rows in `docs/CLAUDE.md`, README, `knowledge/moaty-metrics.md`.

### Verified
- Built real `etf_board.json` / `basket_etfs.json` locally from Yahoo (not committed), served `docs/`, iPhone 13 viewport: every pill set on Rotation, highlight → second tap opens Lookup, background clears; Radar Semis 1M/3M; Lookup NVDA/SMH/GLD charts; 0 page errors. `pwa_smoke.js` local: all clear. Non-browser pytest 1756 pass; the 183 failures are the sandbox's Python-Playwright launch failures (same set as base).

### Not done / next
- The Rotation map has no numeric ticks beyond the list's Ratio/Mom values (axis titles only).
- One console 404 ("fetching the script") seen once in the #555 review run, not reproduced; not chased.
- ETF-CHARTS-LIVE still waits for tonight's `etf_board.json` on the default branch; ETF-ROTATION-GROUPS (same map for industries/themes) is still an idea in SPRINT.
