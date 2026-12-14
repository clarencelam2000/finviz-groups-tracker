# Radar wave starts vs group rank (RANK-CHART-RADAR, 2026-12-14)

Quick read done while adding radar burst days to the Lookup week-rank chart. **Research only:
nothing here is shown in the app** (facts-only rule). Few months, one market stretch, today's
member lists used for past days (survivorship), overlapping windows. Treat as a description of
how the two lines move together, not an edge claim.

**Event:** an industry's new burst wave = first day with 3+ members bursting (`RADAR_MIN_NAMES`)
after 20 quiet sessions (`RADAR_QUIET_SESSIONS`), same rule as `radarFacts()`; starts in the
first 20 sessions of `radar_waves.json` dropped. 109 starts on 50 dates (Jul–Dec 2026).
Rank change: + = moved up (rank 1 = best). Baseline (all industry-days) is ~0 at every offset.

| Window (sessions vs the start day) | Week rank mean / median | Month rank mean / median |
|---|---|---|
| 5 before → start | +37.8 / +41 | +19.8 / +11 |
| start → 5 after | −33.1 / −31.5 | +6.4 / +4 |
| start → 10 after | −33.3 / −26.5 | +8.2 / +1.5 |
| start → 20 after | −45.9 / −53 | −3.3 / +1.5 |

Median week rank on the start day: #27 of ~144.

**What this says about reading the chart:**
- A ⚡ almost always sits on top of a week-rank spike that already happened. A burst is a
  3-session +4% move and week rank is a 5-session return, so they are close to the same event.
- Week rank then falls back (a 5-session return rolls off). That fall is mechanical and says
  little on its own; the dashed **month rank** is the line that shows whether the move carried.
- Starts while the group was already in the top quarter (68): month rank +5.9 at 5, +11.2 at 10,
  −8.7 at 20 (means). Starts from the bottom half (16, too few to lean on): +9.8 / −5.4 / +23.9.

Script: inline pandas in the 2026-12-14 session (radar_waves.json × industries/deltas.csv); rerun
idea tracked as RANK-CHART-RADAR-STUDY (later, with point-in-time members, THEME-RADAR-PIT).
