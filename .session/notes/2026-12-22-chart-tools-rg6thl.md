## 2026-12-22 — Chart tools: measure, entry & stop ruler, flipper thumb bar

Status: PR open, waiting for the owner's merge (owner tier).
- Owner's concern: tap / slide / drag must not mush together. Rule adopted (docs/CLAUDE.md § PC_RULER_ROOM row): sliding on the chart always reads day by day; tools are buttons under the chart, ruler lines move only by handles in the price gutter; no press-and-hold; one tool at a time.
- `pcMeasure`, `pcRuler*`, `chartFlipNavHtml` in docs/index.html; ticket gains a "Chart" stop basis only after "Use in trade ticket".
- Testing gotcha: a synthetic tap within ~100 ms of a touch slide gets no click from Chromium (fling suppression); wait ~450 ms.
- Reviewer round: fixed drag-after-typing jump, open "I took it" confirm keeping old numbers, pull-to-refresh stuck after a handle drag, chart stop outliving its session, redraws while typing, double-tap Mark, Undo on the last chart. Left as is: a page scroll that starts on a handle moves that line (the handle is the drag area).
Next: owner feedback on feel; remaining ideas under SPRINT CHART-QOL.
