## 2026-12-31 — Panels open on top of charts (LAYER-ORDER)

**Status:** PR open (app change: owner-tier merge).

- Owner: ◎ Everything on a chart did nothing until the chart was closed. Cause: fixed z-index (sheet 40, flipper 50, full-screen chart 56).
- Now the last one opened is on top (`raiseLayer`, `LAYER_IDS`; `docs/CLAUDE.md` § Layers). Back / Esc close the top one; leaving for a tab closes the charts.
- Also fixed: toasts under full-screen chart and Guide; chart handles over the header; a drag inside the sheet, search, flipper or intro triggered pull-to-refresh; Guide from a full-screen chart closed the chart.
- Sheets 85vh/88vh → 75dvh/80dvh.
- Full-screen chart got its own ◎ (hidden during replay and study trades).
