## 2026-12-14 — Merged #537 (rank chart); radar burst days on the rank chart (RANK-CHART-RADAR)

**Status:** PR open (owner tier), safe to close once it merges; then LOOKUP-CHART-LIVE on a real iPhone.

**Landed:** #537 merged after resolving conflicts with #538 (one 12-14 release entry). Then, in one PR:
- Lookup rank chart, industries only: amber burst-day row from the theme radar, ⚡ + faint line on
  new-wave days, tip "N bursting", drag shows burst days in range, counts line "burst days N/M".
  Pure `rankChartBursts()`; reuses `state.radarData` (Lookup already loads it) or `radarWaves`.
- PART-STUCK: `fetchSide()` puts a 20 s `AbortSignal.timeout` on participation / members / radar loads.
- Release folded into 2026.12.14.8, sw v146. Guide `rank_chart` rewritten to fit the 420-char cap.
- Study `knowledge/rank-chart-radar-waves-2026-12.md` (research only): ⚡ sits on a week-rank spike
  that already happened; week rank then falls back mechanically; month rank is the follow-through line.

**Checks:** full suite 1,893 passed (Streamlit lookback test deselected, sandbox-only). Browser tests
ran here by symlinking `/opt/pw-browsers/chromium_headless_shell-1259` → `-1243` (sandbox only).

**Next:** LOOKUP-CHART-LIVE, RANK-CHART-RADAR-STUDY, LOOKUP-CHART-REUSE (owner taste).
