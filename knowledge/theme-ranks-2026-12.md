# Theme ranks and the radar basket index (THEME-RANKS, 2026-12-14)

## Why

Finviz ranks sectors and industries (the whole app is built on those ranks), but it publishes no
performance table for its 40 **themes**. The radar (`scripts/theme_radar.py`) already prices every
theme's $1B+ members daily and stores an equal-weight basket index (`idx`, 130 sessions). Ranking
themes by that index gives the app's core read, "which group is climbing the table", for themes.

## Bug found on the way: one bad bar swung a whole basket

The index compounded the **mean** daily return of the members. Yahoo's daily chart sometimes has:

- **Unadjusted reverse splits.** SPWR closed 0.097 on 2026-11-17 and 4.19 on 11-18 (×43). With
  the mean, the 63-stock *Energy - Renewable* basket rose +67% that day; its 1-month return read
  **+47.2%** while the median member was **−12.5%**.
- **Stale quotes that then jump.** AGXI sat at 9.50 with zero volume for weeks, then moved
  +129%. *Electrical Equipment & Parts* read **+45.5%** for the week to 2026-12-07; Finviz said
  −1.8% and the median basket −2.4%. On 2026-12-11 its 1-month basket read +29% (rank #1 of 121)
  while Finviz said −12.5%.

Other themes whose 1-month return changed by more than 3pp (as of 2026-12-11): Quantum Computing
+19.4 → −2.8, Healthy Food & Nutrition +12.3 → −2.7, Biometrics +9.9 → +2.2, Internet of Things
−3.6 → +5.6, Autonomous Systems −16.3 → −8.2, and 9 more by 3–6pp.

**Fix:** compound the **median** member's daily move (radar schema 3). No other radar field changes.

## Check against Finviz (industries, the only baskets Finviz also reports)

Weekly return of our top-40 basket vs Finviz `perf_week` (cap-weighted, all members), 12 dates
every 5 sessions back from 2026-12-11, 136 industries, about 1,400 pairs:

| Index | corr | rank corr | median abs err (pp) | p99 (pp) | max (pp) |
|---|---|---|---|---|---|
| mean (old) | 0.835 | 0.877 | 0.96 | 8.6 | 47.3 |
| median (new) | 0.856 | 0.883 | 0.89 | 8.4 | 39.8 |

The largest remaining gaps are all on 2026-11-30, a date where Finviz's own week numbers look off
(SPY's 11-30 row was a Dec 1 pre-market scrape, see BENCH-1130) — e.g. Medical Distribution
Finviz +42.4% vs ours +2.6%. Per-date rank agreement median 0.86 either way: equal-weight vs
cap-weight is a real difference, so our ranks are "the typical stock", not Finviz's number.

## Limits (say these when reading the ranks)

- Today's member lists for the whole window (survivorship, as for breadth and radar).
- Stocks in 4+ themes count only in their 2 home themes (`THEME_MAX_SHARED`, `THEME_HOME_N`; THEME-HOME 2026-12-18; before, they were removed).
- Per-name radar flags (⚡/★) can still fire on a split artifact for that one name; the index
  can't. Not fixed here (one name's count, not a basket's direction). Tracked: RADAR-BAD-BARS.

## How it was measured

Bars: `python scripts/theme_radar.py --bars-cache DIR --dry-run` (2,306 symbols, 334 s, no rate
limits). Script: basket index both ways over the same members, compared with
`data/industries/snapshots.csv` `perf_week` on the same dates. Research only; the app shows the
ranks as facts, no verdict.
