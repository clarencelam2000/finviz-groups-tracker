## 2026-12-14 — Participation on the Lookup rank chart and Movers/Momentum cards

**Status:** PR open (owner tier), safe to close once it merges. #543 merged by the owner.

**Landed (one PR, no CSV change, display only):** owner asked to "integrate participation data and
metrics into what you've been working on".
- **RANK-CHART-PART:** under the Lookup week-rank chart, a panel of % of the group's largest stocks
  above the 21EMA (`breadth_recent.json`; sectors member-weighted across their industries), fixed
  0–100, dashed 30/70 thrust lines, ▲ on thrust days (industries only). Tap reads it, drag shows
  "above 21EMA a% → z%". Same x axis as the rank line, so rank vs breadth reads at a glance
  (e.g. Technology week rank #4 with only 29% of its stocks above the 21EMA).
- **CARD-PART:** Movers and Momentum card sublines add "NN% >21EMA" (loads the breadth file once).
- `LOOKUP_THEMES_OPEN` stays a literal 3: `PART_THEME_MAX_SHARED` is declared later in the IIFE
  (TDZ); a test keeps them equal.
- Release folded into 2026.12.14.10, sw v148. Guide `rank_chart` rewritten (380/420 chars).

**Next:** LOOKUP-CHART-LIVE (iPhone), RANK-CHART-RADAR-STUDY, a Focus input for the wave (needs owner yes).
