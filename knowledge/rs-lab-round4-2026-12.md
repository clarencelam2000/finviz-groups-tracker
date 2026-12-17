# RS lab round 4: the halves gap, more names, tiebreaks inside 6/6 (2026-12-17)

Same method as round 3 (`knowledge/rs-lab-round3-2026-12.md`): 10 years of Yahoo daily bars for the
radar universe (~1,600 symbols with full history), U&R entries (prior low / 9EMA / 10EMA / 21EMA /
50SMA) bought at the close, stop = that day's low, 9 and 21 EMA rising, stop ≤ 1 ATR, exit = first
close under the 50SMA, R after 0.02 ATR slippage a side, max hold 120. The "both" market =
`my_up` AND `up_or_ftd` (definitions in `knowledge/setup-ledger.md` § Definitions).

Scripts and outputs: `knowledge/picks-sources/r4_build.py` (trade table, top 100 by RS),
`r4lib.py` (dedupe, one position per stock, checklist), `r4_topn.py`, `r4_feat.py`, `r4_tb.py`,
`r4_wf.py`, `r4_wf2.py`, `r4_seg.py`, `r4_surv.py`, `halves.py`, each with a `*_out.txt`.

## Headline

1. **Round 3's +3.31R for 6/6 double-counted trades.** The same stock often gave two setups on
   one day (9EMA and 10EMA U&R) and new entries while a position was still open. Counting one
   position per stock at a time, 6/6 in the "both" market is **+2.64R** (240 positions),
   halves **+4.37 / +1.81**. Still the best list we have; the honest number is lower.
2. **The halves gap is 2020.** 6/6 trades in 2020 averaged +14.3R (TSLA Apr +106R, RIOT Dec
   +76R to +159R over several entries, NIO Jun–Aug +74R to +172R). Without 2020, 6/6 positions
   are +1.48R, halves −0.25 / +1.86. 2018, 2021 and 2022 were losing years for every version of
   the list. Capping each trade at 20R, 6/6 is +1.75R with halves +2.12 / +1.59: most of the gap
   is a handful of 2020 trades.
3. **More names: top 30 costs almost nothing, top 50+ dilutes.** Position-level R/trade in the
   "both" market: top 20 +0.48, top 30 +0.46, top 40 +0.47, top 50 +0.38, top 100 +0.28. Ranks
   21–30 alone are +0.23. Almost no name outside the top 30 has RS ≥ 98, so the checklist's 6/6
   set barely grows past 30 (240 at top 20, 273 at top 30, 276 at top 50).
4. **Four tiebreaks separate 6/6 from 6/6.** Inside 6/6 ("both", top 30): RS 99, stop ≥ 3.4%,
   trend-template streak < 47 sessions, market-wide template count up over 10 sessions (each a
   point). 6/6 with 2+ tiebreak points: **+3.40R** (217 positions, halves +5.63 / +2.48; +2.07R
   without 2020). 6/6 with 0–1 points: 25 positions at −1.31R, 93 at +0.97R.
5. **Walk-forward, with care.** With the four tiebreaks fixed and their cutoffs re-learned each
   year from earlier years only (2020–26), "2+ points" averaged +1.50R vs −0.63R for "0–1"
   (score ≥ 5 positions), and "0–1" lost in 6 of 7 test years. A free search over ~50 features
   per year **failed** out of sample (kept +0.57R vs dropped +1.51R). So: the four tiebreaks
   hold year by year, but they were picked looking at all 10 years. Medium confidence.
6. **The checklist only works in the "both" market.** 6/6 positions: both +2.52R (273),
   FTD only +1.07R (25), my_up only −0.80R (48), neither −0.37R (98). The whole list in FTD only: −0.36R.

## 1. Duplicate counting

| Count | 6/6, top 20, both | n | R/trade | Halves |
|---|---|---|---|---|
| Round 3 (every setup, every day) | trades | 860 | +3.31 | +7.48 / +1.28 |
| Same-day setups merged | trades | 524 | +3.95 | +8.53 / +1.56 |
| One open position per stock | positions | 240 | **+2.64** | +4.37 / +1.81 |

"One open position per stock": after an entry, the next entry in that stock is counted only after
the first position's exit day. This is how the owner would trade it. Every later number here is
position-level.

## 2. What the 2017–21 vs 2022–26 gap is made of

6/6 trades by year (round-3 trade table, before dedupe): 2018 −0.91, 2019 −0.10, **2020 +14.29
(152 trades, +2,171R summed)**, 2021 −0.67, 2022 −0.96, 2023 +4.0, 2024 +1.22, 2025 +1.38, 2026
−0.24. The median trade is −1.04R in every year; the mean comes from the tail.

- Median hold of the 10R+ winners: 114 sessions in 2017–21 vs 64.5 in 2022–26. 2020's winners ran
  the full 120-session cap.
- Survivorship (`r4_surv.py`): members are today's lists, so early years hold only stocks that
  survived. The median member still lagged SPY in most years (share beating SPY 47%, 42%, 45%,
  41%, 40% for 2017–21; 53%, 37%, 34%, 40% for 2022–25), so the bias isn't large on the median.
  It would show in the tail (the 10R+ names), which this check can't measure. Treat early-year
  tails as somewhat flattering.

## 3. Top N

Position-level, base rule, "both" market (`r4_topn_out.txt`):

| RS rank | Positions | R/trade | 10R+ | Halves |
|---|---|---|---|---|
| 1–20 | 1,622 | +0.48 | 4.1% | +0.42 / +0.53 |
| 1–30 | 2,529 | +0.46 | 3.7% | +0.28 / +0.61 |
| 1–40 | 3,364 | +0.47 | 3.8% | +0.49 / +0.45 |
| 1–50 | 4,247 | +0.38 | 3.8% | +0.37 / +0.39 |
| 1–100 | 8,715 | +0.28 | 3.5% | +0.26 / +0.30 |
| 21–30 only | 1,259 | +0.23 | 2.9% | +0.02 / +0.41 |
| 31–40 only | 1,335 | +0.11 | 3.4% | +0.38 / −0.13 |
| 41–50 only | 1,451 | +0.17 | 3.9% | +0.09 / +0.24 |

Checklist score ≥ 5: top 20 +1.33R (838), top 30 +1.14R (1,073), top 50 +1.05R (1,395).
RS ≥ 98 share by rank: 68% of ranks 1–20, 7% of 21–30, ~0% beyond. The list's rank here is among
stocks above the 50SMA with ≥ $20M/day and within 25% of the 52-week high, not the radar's raw
rank, so "top 30" in the app is roughly this study's top 30–40.

## 4. Tiebreaks inside 6/6

Quintile scan of ~50 features on score ≥ 5 positions (`r4_feat_out.txt`). Kept where the effect
held in both halves and the reason makes sense:

| Tiebreak (1 point each) | 6/6 yes | 6/6 no |
|---|---|---|
| RS rating 99 | +3.88 (94) | +2.17 (214) |
| Trend-template streak < 47 sessions (not a months-old leader) | +3.04 (222) | **−0.11 (79)** |
| Market template count up > 0.5 pt over 10 sessions | +3.92 (178) | +1.54 (163) |
| Stop ≥ 3.4% of price | +2.53 (165) | +3.34 (197) |

Stop ≥ 3.4% hurt inside 6/6 but helped inside 5/6 (+1.35 vs +0.59); it stays because the
walk-forward kept it, but it's the weakest of the four.

Score ladder (checklist + tiebreak points), "both", top 30, positions:

| Checklist | Tiebreaks | Positions | R/trade | Halves |
|---|---|---|---|---|
| 6 | 4 | 31 | +5.70 | — |
| 6 | 3 | 117 | +3.74 | — / +0.74 |
| 6 | 2 | 153 | +4.18 | +6.92 / +2.59 |
| 6 | 1 | 93 | +0.97 | −0.34 / +1.63 |
| 6 | 0 | 25 | −1.31 | — |
| 5 | 4 | 70 | +2.48 | — / +3.45 |
| 5 | 2 | 467 | +1.46 | +2.47 / +0.88 |
| 5 | 1 | 332 | +0.32 | +0.15 / +0.44 |
| 5 | 0 | 90 | −0.56 | −0.77 / −0.30 |

(Subsets are deduped separately, so row counts don't add up to the 6/6 total.)

Per year, score ≥ 5 with 2+ tiebreaks vs 0–1 (mean R): 2018 −0.06 / −0.98, 2019 +2.88 / −0.22,
2020 +6.01 / −0.86, **2021 −1.26 / −0.66**, 2022 −0.62 / −1.12, 2023 +0.85 / −0.23, 2024 +1.46 /
−0.93, 2025 +3.96 / +1.70, 2026 +0.33 / −0.58. Better in 8 of 9 years.

**Over 2R / 3R:** 6/6 + 2 tiebreaks is +3.40R (+2.07R without 2020, +1.75R capped at 20R). That's
over 2R on every cut, but on ~20–45 positions a year. Each year's median is still −1.03R: 3 of 4
positions lose. The edge is the 10R+ tail (11.5% of positions).

## 5. Market segments (for the reminders)

All positions, top 30, base rule, any checklist score (`r4_seg_out.txt`):

| Segment | All | Score ≥ 5 | 6/6 |
|---|---|---|---|
| both (my_up and up/FTD) | +0.46 (2,529) | +1.14 (1,073) | +2.52 (273) |
| FTD only (FTD window, no uptrend) | **−0.36** (621) | −0.02 (174) | +1.07 (25) |
| uptrend only (not above the 50SMA) | −0.12 (127) | +1.57 (39) | −0.33 (8) |
| my_up only | +0.11 (490) | +0.38 (193) | −0.80 (48) |
| neither | +0.12 (1,307) | +0.10 (416) | −0.37 (98) |
| Webster trouble, both indexes | +0.47 (541), halves +1.70 / −0.54 | +0.63 (135) | — |

FTD only is the worst segment for the whole list, negative in both halves (−0.23 / −0.45). (An earlier draft lumped uptrend-only days into it: −0.31R, 740.)
Webster trouble on both indexes was fine in 2017–21 and negative in 2022–26.

## 6. Real examples (6/6, "both", best per year)

- 2019: TWLO Jan 22 +19.0R (77 days). 2020: TSLA Apr 21 +106R, RIOT Dec 9 +76R, NIO Jun 25 +74R.
- 2023: VRT Nov 6 +47.5R, SMCI May 10 +38.9R. 2024: MSTR Feb 23 +47.6R, SMCI Jan 17 +45.2R.
- 2025: LITE Dec 3 +37.0R, IREN Sep 5 +25.1R, RGTI Sep 11 +24.4R. 2026: MU Apr 13 +25.6R, WDC Apr 9
  +21.8R, SNDK Apr 17 +19.1R.
- 2018, 2021, 2022: the best 6/6 position each year was ≤ +1.5R (TWLO +1.1R, ENPH +1.5R, FSLR
  −0.6R).

## What changes

- Top RS: **30 slots** (was 20), since ranks 21–30 dilute almost nothing and the checklist does
  the sorting. `TOP_RS_SLOTS` 30, `TOP_RS_REQUEST` 45, `TOP_RS_PAGE_CAP` 3.
- The four tiebreaks appear as facts in the expanded Top RS checklist (owner ask: a Focus score
  that separates 6/6 from 6/6). Tracked as `TOP-RS-TIEBREAKS`.
- Market reminders (owner ask) show the segment as a fact; the segment table above goes in the
  Lab tab.

## Open

- Survivorship in the tail: needs historical member lists (not available free).
- Free feature search failed walk-forward: don't add more tiebreaks from this table without a
  walk-forward test.
