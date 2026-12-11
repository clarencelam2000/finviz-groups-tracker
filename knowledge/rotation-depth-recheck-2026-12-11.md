# Rotation depth and regime gradient re-check (2026-12-11)

SPRINT: EMRG-4 (gradient), EMRG-19 (rotation depth), TAPE-1 (tape split fix).
Research only. Nothing in `picks_config.py` changed.

## Headline

Ranking groups by `regime_short_long` still works: the top 10 beat the average industry
group by **+1.25pp over 10 sessions** across 103 dates (+0.59 chop, +1.92 trend).
Rotation's last 4 slots (regime ranks 11–14) are still its weakest part: **+0.34pp**, and
negative in chop (−0.17). That matches the 2026-12-02 read (+0.97 trend / −0.34 chop), now
on about twice the dates. November is the one month where the top of the ranking did worse
than the bottom.

## What changed in the harness (TAPE-1)

`efficiency_series` counted SPY **rows**, not sessions. SPY has no row for 2026-11-04 →
11-19 (12 sessions, the ETF quote-parser outage in
`knowledge/investigations/etf-quote-multi-table-2026-11.md`), so the "10-session" window
on 11-20 → 12-03 reached back ~22 sessions. It now takes the industry snapshot dates as the
calendar (`sessions=`), and a window with a missing SPY day is NaN.

Effect on the tape split: 9 dates (11-20 → 12-03) lose their chop/trend label, 1 date
flips. Every `--compare` number below uses the fixed split. `analyze_r_expectancy.tape_labels`
uses the same calendar.

## Rotation depth: excess return by regime-rank band

Excess vs the day's average industry group, log-compounded, one vote per date.
103 dates at 10 sessions (108 at 5); tape split is the median SPY 10-day efficiency ratio
over 87 labelled dates (43 chop / 44 trend).

| set | 10s all | chop | trend | hit | 5s all |
|---|---|---|---|---|---|
| ranks 1–5 | **+1.31** | +0.67 | +2.22 | 53% | +0.58 |
| ranks 6–10 | **+1.23** | +0.54 | +1.68 | 64% | +0.58 |
| ranks 11–14 | +0.34 | −0.17 | +0.95 | 50% | +0.12 |
| ranks 15–20 | +0.32 | +0.24 | −0.07 | 54% | +0.25 |
| ranks 21–28 | +0.31 | +0.12 | +0.40 | 56% | +0.32 |
| ranks 29–40 | +0.44 | +0.24 | +0.44 | 52% | +0.18 |
| `rotation` (deployed, 14) | +0.98 | +0.37 | +1.63 | 63% | +0.44 |
| `top10_regime` | +1.25 | +0.59 | +1.92 | 65% | +0.57 |
| `emerging` gate | −0.63 | −1.05 | −0.07 | 46% | −0.18 |
| `leaders` | −0.89 | +0.12 | −1.01 | 48% | −0.30 |
| `accel` | −1.02 | −0.58 | −1.19 | 41% | −0.50 |
| `top10_momentum` | −1.94 | −1.34 | −1.97 | 42% | −0.93 |

Example: on a typical day the group at regime rank 3 beat the average group by ~1.3pp over
the next 10 sessions; the group at rank 12 by ~0.3pp, and in a choppy tape it lagged.

Reading: the edge sits in the top 10. Ranks 11–40 are a flat ~+0.3pp plateau, no better
than ranks 29–40, so slots 11–14 behave like "somewhat above average", not like rotation.
Per the working agreement this is a scheduling question (positive in trend, slightly
negative in chop), not a deletion one. ~100 overlapping-window dates; don't size on the
0.9pp gap between bands.

## Gradient (EMRG-4): deciles over all ~144 groups

Mean excess by `regime_short_long` decile (1 = lowest, 10 = highest), 10 sessions forward:

| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|
| all (103 dates) | −1.05 | −0.54 | −0.36 | +0.12 | +0.12 | +0.02 | +0.26 | +0.30 | +0.36 | **+0.94** |
| first half | −0.34 | −0.19 | −0.55 | +0.05 | −0.06 | −0.44 | −0.08 | +0.40 | +0.27 | +1.05 |
| second half | −1.85 | −0.94 | −0.13 | +0.19 | +0.33 | +0.55 | +0.64 | +0.19 | +0.46 | +0.81 |

Shape: a rough staircase with the two ends doing the work (bottom 30% lag, top 10% lead,
the middle is flat). Same sign at both ends in both halves. In the EMRG-4 menu this is
"staircase": the variable is right and a top-N cut is a dial, not an arbitrary threshold.

By month the shape is not stable:

| month | d1 | d10 | shape |
|---|---|---|---|
| 2026-06 | −2.54 | +1.82 | staircase |
| 2026-07 | −0.12 | −0.07 | flat |
| 2026-08 | +0.55 | +1.85 | top only |
| 2026-09 | +0.94 | −0.96 | inverted |
| 2026-10 | −4.55 | +2.90 | steep staircase |
| 2026-11 (to ~11-24) | −1.40 | −0.82 | inverted at the top |

So the ranking pays in some months and reverses in others (September, November). That is
the owner's regime-dependence hypothesis showing up directly; the SPY efficiency-ratio
split does not capture it well (rotation is positive in both its halves), so a better tape
label is still EMRG-1's job.

## Decisions this could inform (none taken)

- **Rotation 14 → 10** would have scored ~+0.27pp better at 10 sessions over this sample
  (top10 +1.25 vs rotation +0.98). Same direction as the 2026-12-02 check. Within noise on
  overlapping windows. Cutting the slots just means 4 fewer groups (and their stocks) per
  day; moving them to another bucket would be worse, since leaders, accel and emerging all
  score below ranks 11–14. Not a clear win either way.
- Nothing here argues for a regime floor; the cut is top-N.

## Reproduce

```bash
python3 scripts/analyze_signals.py --compare --horizons 5,10
```
The rank bands and deciles were ad-hoc rules on top of `compare_rules` /
`compute_gradient(bins=10)` in a scratch script (bands = `iloc[a:b]` of the day sorted by
`regime_short_long` desc).
