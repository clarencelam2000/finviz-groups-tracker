## 2026-12-14 — Lookup themes, card rank lines, Picks ⚡ wave chip (owner yes on backlog ideas)

**Status:** PR open (owner tier), safe to close once it merges. #541 and #542 merged by owner request.

**Landed (one PR, no CSV change):**
- **LOOKUP-THEMES:** Lookup lists the stock's Finviz themes (smallest first, each theme's % above the
  21EMA, tap → Radar). Owner asked "why ≤ 5?": it was an unmeasured guess in the backlog note. Data
  (953 $1B+ theme stocks): 594 in 1, 187 in 2, 81 in 3, 44 in 4, then a tail to 21 (MSFT 18, NVDA 17).
  Built with no hiding: ≤ 3 open, more behind "In N Finviz themes", 3 = `THEME_MAX_SHARED` (theme
  breadth already drops 4+-theme stocks; the block says so). Guard test keeps the two equal.
- **CARD-RANK-SPARK:** small rank line on Movers (chosen rank over the window) and Momentum (month rank,
  21 sessions; week rank zigzagged at 56 px) cards. Captions added.
- **THEME-RADAR-PICKS (chip only):** "⚡ wave M/D" on Picks rows whose Industry started a new burst wave
  in the last 5 radar sessions. No chip today (only Airlines has a fresh wave; no Airlines picks).
- Release folded into 2026.12.14.9, sw v147.

**Checks:** full suite 1,906 passed (Streamlit lookback deselected); local smoke all clear.

**Next:** LOOKUP-CHART-LIVE (iPhone), RANK-CHART-RADAR-STUDY, a Focus input for the wave (needs owner yes).
