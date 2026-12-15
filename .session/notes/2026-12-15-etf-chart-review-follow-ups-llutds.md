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

---

### Update — ROT-SHARED (second PR of this session, after #556 merged)
- Owner asked to apply the rotation-map improvements to the other map (vs Mkt → Map) and DRY them.
- **Shared helpers** (`docs/index.html`): `rotationTailSvg(xy, col, o)` (fading segments, growing dots, date under the highlighted trail's start, `data-trail-n`) and `rotationLabels(pts, W, H, avoid, o)` (6 candidate spots, avoids dots/labels/quadrant names/SPY tag; `hide` leaves off names with no free spot unless `must`; `pri` places the highlighted and ringed groups first). Both maps use them.
- **vs Mkt → Map:** before, Industrials had ~8 overlapping names and Sectors had "Communication S…" running into "Consumer Defens…"; now none overlap (4 of 22 Industrials names left off, counted in the caption: "tap the dot"). Trails fade oldest → today. Axes unchanged: its 95th-pct symmetric axes with hollow pinned dots already handle outliers, and 0 = SPY is meaningful there.
- **One tap rule on both maps:** dot = highlight, same dot again = clear, strip under the chart = Lookup. The ETF map's "tap again → Lookup" from #556 changed to this; it gained a `.rot-focus` strip (ticker, name, from → to quadrant, Ratio/Mom).
- Tests: 3 new Node tests (label hide/must, avoid boxes, tail fade); `test_pwa_rotation_map.py` counts trail points from `.rot-tail[data-trail-n]` instead of the old polyline.
- Browser tests ran locally this time: the pinned Python Playwright wants `chromium_headless_shell-1259`; symlinking it to the installed `-1243` in `/opt/pw-browsers` (sandbox only, nothing committed) made them run.
- Release folded into 2026.12.15.5 (Radar bullets merged into one, new vs Mkt bullet), `sw.js` v158.
- **Not changed:** vs Mkt map label char width is an estimate (6.2 px at 10px); a very wide font could still touch. The ETF map's axes still don't pin outliers (bitcoin ETFs squash Commodities), since a 95th-percentile cut wouldn't remove 3 of 11 ETFs.
