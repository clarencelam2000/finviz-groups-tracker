# Two entries, three exits, on the Lab's lists (LAB-LIVE-2, 2026-12-23)

**Short answer.** On every list that makes money, buying the undercut and rally (U&R) made more R than buying the prior-day-high break,
mostly two to three times as much. The stocks moved about as far either way; the break's stop is about twice as wide (0.87 vs 0.46 ATR), so
the same move is fewer R. Over the full span the 50SMA exit beat the 21EMA and "sell all when QQQ loses its 50SMA" on every list
but QQQ overheated. Since 2022 that lead is gone on the 6/6 list: the three exits are about even.

## Why
The Lab's past trades (PR #676) all used one entry (U&R) and one exit (close under the 50SMA), even where a study had tested others.
The app now carries both entries and three exits, so this compares them on one
set of rules. A button can use its own study's rule instead: the rested-leg break has no EMA rule there (as its study), the overheated U&R
needs a prior-low undercut, and headline, market and checklist count one position per stock.

## Method
- **Lists:** Top 30 RS by the prior session (rested leg: Top 20 by the same day, as its study), then each finding's rule (`COMPARE` in
  `scripts/lab_trades.py`). 0 to 4 ATR above the 50SMA, 9 and 21EMA rising, both entries. Feb 2018 to Dec 2026.
- **U&R:** the low undercuts the prior low, 9/10/21EMA or 50SMA, the close is back above; bought at the close, stop at the low, ≤ 1 ATR.
- **Break:** bought at the prior day's high, or the open when it gaps over; stop at the prior day's low, no cap. A low through the
  stop on the entry day counts as stopped.
- **Exits:** the stop, else a close under the 50SMA / the 21EMA / the stock's or QQQ's 50SMA; 120 sessions at most; 0.02 ATR slippage a side.
- Every trade counts (one stock can be held more than once). "Move ATR" is the average result in ATRs, whatever the stop.

| List | Entry | Sold under | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | 2018-21 / 2022 on | Years up | Move ATR | Stop ATR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Whole list, any market | U&R | 50SMA | 9,766 | +0.35 | 12 | 12.5 | -1.25 | 3.5% | +0.39 / +0.32 | 5/9 | +0.2 | 0.46 |
| Whole list, any market | U&R | 21EMA | 9,778 | +0.15 | 17 | 6.8 | -1.21 | 3.4% | +0.19 / +0.13 | 4/9 |  | 0.46 |
| Whole list, any market | U&R | 50SMA or QQQ's | 9,806 | +0.22 | 25 | 4.5 | -1.20 | 2.7% | +0.31 / +0.15 | 5/9 |  | 0.46 |
| Whole list, any market | Prior-day-high break | 50SMA | 13,785 | +0.09 | 16 | 5.9 | -1.05 | 2.8% | +0.29 / -0.06 | 5/9 | +0.1 | 0.87 |
| Whole list, any market | Prior-day-high break | 21EMA | 13,811 | +0.01 | 21 | 3.8 | -1.00 | 1.9% | +0.15 / -0.10 | 4/9 |  | 0.87 |
| Whole list, any market | Prior-day-high break | 50SMA or QQQ's | 13,858 | +0.07 | 27 | 2.8 | -0.96 | 1.8% | +0.19 / -0.02 | 6/9 |  | 0.87 |
| Whole list, market both | U&R | 50SMA | 5,687 | +0.59 | 11 | 15.1 | -1.26 | 4.0% | +0.76 / +0.44 | 5/9 | +0.3 | 0.45 |
| Whole list, market both | U&R | 21EMA | 5,690 | +0.29 | 17 | 7.9 | -1.23 | 3.9% | +0.37 / +0.21 | 6/9 |  | 0.45 |
| Whole list, market both | U&R | 50SMA or QQQ's | 5,690 | +0.43 | 16 | 9.1 | -1.25 | 4.0% | +0.56 / +0.31 | 6/9 |  | 0.45 |
| Whole list, market both | Prior-day-high break | 50SMA | 8,120 | +0.21 | 17 | 6.6 | -1.06 | 3.1% | +0.36 / +0.07 | 5/9 | +0.2 | 0.86 |
| Whole list, market both | Prior-day-high break | 21EMA | 8,124 | +0.09 | 21 | 4.3 | -1.01 | 2.3% | +0.21 / -0.01 | 4/9 |  | 0.86 |
| Whole list, market both | Prior-day-high break | 50SMA or QQQ's | 8,124 | +0.18 | 22 | 4.6 | -1.03 | 2.8% | +0.30 / +0.08 | 5/9 |  | 0.86 |
| 6/6, market both | U&R | 50SMA | 583 | +3.55 | 19 | 23.8 | -1.22 | 8.7% | +8.30 / +1.35 | 6/9 | +1.4 | 0.47 |
| 6/6, market both | U&R | 21EMA | 583 | +1.81 | 25 | 10.7 | -1.19 | 8.7% | +3.09 / +1.22 | 7/9 |  | 0.47 |
| 6/6, market both | U&R | 50SMA or QQQ's | 583 | +2.58 | 23 | 14.9 | -1.20 | 8.2% | +4.87 / +1.52 | 6/9 |  | 0.47 |
| 6/6, market both | Prior-day-high break | 50SMA | 1,012 | +1.42 | 26 | 8.4 | -1.05 | 6.8% | +3.04 / +0.58 | 5/9 | +1.3 | 0.88 |
| 6/6, market both | Prior-day-high break | 21EMA | 1,013 | +1.07 | 30 | 5.9 | -0.99 | 6.1% | +1.83 / +0.67 | 6/9 |  | 0.88 |
| 6/6, market both | Prior-day-high break | 50SMA or QQQ's | 1,013 | +1.13 | 30 | 6.2 | -1.03 | 6.1% | +1.97 / +0.69 | 6/9 |  | 0.88 |
| 6/6 + 2 tiebreaks, market both | U&R | 50SMA | 431 | +4.78 | 23 | 25.3 | -1.18 | 11.1% | +11.40 / +1.67 | 6/9 | +1.9 | 0.49 |
| 6/6 + 2 tiebreaks, market both | U&R | 21EMA | 431 | +2.29 | 29 | 10.8 | -1.16 | 10.9% | +4.35 / +1.32 | 7/9 |  | 0.49 |
| 6/6 + 2 tiebreaks, market both | U&R | 50SMA or QQQ's | 431 | +3.39 | 27 | 15.5 | -1.17 | 10.2% | +6.80 / +1.78 | 7/9 |  | 0.49 |
| 6/6 + 2 tiebreaks, market both | Prior-day-high break | 50SMA | 885 | +1.59 | 28 | 8.4 | -1.05 | 7.2% | +3.40 / +0.67 | 5/9 | +1.5 | 0.90 |
| 6/6 + 2 tiebreaks, market both | Prior-day-high break | 21EMA | 886 | +1.17 | 32 | 5.8 | -0.99 | 6.2% | +1.94 / +0.78 | 5/9 |  | 0.90 |
| 6/6 + 2 tiebreaks, market both | Prior-day-high break | 50SMA or QQQ's | 886 | +1.25 | 31 | 6.2 | -1.02 | 6.5% | +2.20 / +0.77 | 6/9 |  | 0.90 |
| Rested leg | U&R | 50SMA | 527 | +3.14 | 17 | 25.1 | -1.21 | 6.8% | +5.11 / +2.01 | 7/9 | +1.4 | 0.44 |
| Rested leg | U&R | 21EMA | 528 | +1.15 | 20 | 10.3 | -1.18 | 7.2% | +2.15 / +0.58 | 7/9 |  | 0.44 |
| Rested leg | U&R | 50SMA or QQQ's | 530 | +1.11 | 25 | 8.1 | -1.19 | 4.5% | +2.82 / +0.14 | 6/9 |  | 0.45 |
| Rested leg | Prior-day-high break | 50SMA | 683 | +1.29 | 23 | 9.0 | -1.04 | 5.3% | +2.43 / +0.60 | 5/9 | +1.1 | 0.82 |
| Rested leg | Prior-day-high break | 21EMA | 685 | +0.57 | 26 | 5.0 | -0.98 | 3.2% | +1.17 / +0.21 | 6/9 |  | 0.82 |
| Rested leg | Prior-day-high break | 50SMA or QQQ's | 687 | +0.63 | 29 | 4.5 | -0.99 | 4.1% | +1.28 / +0.25 | 5/9 |  | 0.82 |
| QQQ overheated | U&R | 50SMA | 235 | -0.28 | 10 | 7.9 | -1.17 | 3.0% | -0.32 / -0.14 | 1/4 | -0.1 | 0.47 |
| QQQ overheated | U&R | 21EMA | 235 | +0.14 | 17 | 6.5 | -1.13 | 4.3% | +0.29 / -0.28 | 2/4 |  | 0.47 |
| QQQ overheated | U&R | 50SMA or QQQ's | 235 | +0.39 | 15 | 8.9 | -1.15 | 4.7% | +0.64 / -0.33 | 2/4 |  | 0.47 |
| QQQ overheated | Prior-day-high break | 50SMA | 347 | -0.58 | 10 | 3.9 | -1.06 | 0.9% | -0.70 / -0.18 | 0/4 | -0.6 | 0.87 |
| QQQ overheated | Prior-day-high break | 21EMA | 347 | -0.34 | 17 | 3.0 | -1.02 | 0.9% | -0.29 / -0.49 | 1/4 |  | 0.87 |
| QQQ overheated | Prior-day-high break | 50SMA or QQQ's | 347 | -0.18 | 16 | 4.3 | -1.04 | 2.3% | -0.09 / -0.51 | 1/4 |  | 0.87 |
| Top 10 industry, SPY uptrend | U&R | 50SMA | 1,222 | +0.23 | 9 | 14.8 | -1.28 | 3.3% | +0.16 / +0.29 | 4/9 | +0.2 | 0.44 |
| Top 10 industry, SPY uptrend | U&R | 21EMA | 1,222 | +0.01 | 14 | 7.9 | -1.27 | 3.2% | -0.18 / +0.17 | 4/9 |  | 0.44 |
| Top 10 industry, SPY uptrend | U&R | 50SMA or QQQ's | 1,222 | +0.16 | 15 | 7.9 | -1.26 | 3.8% | +0.05 / +0.26 | 5/9 |  | 0.44 |
| Top 10 industry, SPY uptrend | Prior-day-high break | 50SMA | 1,959 | +0.15 | 15 | 7.1 | -1.06 | 2.7% | +0.12 / +0.17 | 4/9 | +0.2 | 0.90 |
| Top 10 industry, SPY uptrend | Prior-day-high break | 21EMA | 1,960 | -0.01 | 19 | 4.4 | -1.01 | 2.1% | -0.04 / +0.02 | 4/9 |  | 0.90 |
| Top 10 industry, SPY uptrend | Prior-day-high break | 50SMA or QQQ's | 1,960 | +0.06 | 19 | 4.7 | -1.03 | 2.6% | +0.07 / +0.05 | 5/9 |  | 0.90 |
| Any industry, SPY uptrend | U&R | 50SMA | 5,854 | +0.54 | 11 | 14.6 | -1.25 | 3.8% | +0.57 / +0.51 | 5/9 | +0.3 | 0.45 |
| Any industry, SPY uptrend | U&R | 21EMA | 5,859 | +0.26 | 17 | 7.7 | -1.21 | 3.7% | +0.24 / +0.28 | 5/9 |  | 0.45 |
| Any industry, SPY uptrend | U&R | 50SMA or QQQ's | 5,859 | +0.36 | 16 | 8.5 | -1.23 | 3.8% | +0.42 / +0.30 | 6/9 |  | 0.45 |
| Any industry, SPY uptrend | Prior-day-high break | 50SMA | 8,003 | +0.18 | 16 | 6.5 | -1.06 | 2.9% | +0.29 / +0.08 | 5/9 | +0.2 | 0.87 |
| Any industry, SPY uptrend | Prior-day-high break | 21EMA | 8,008 | +0.06 | 21 | 4.2 | -1.00 | 2.2% | +0.14 / -0.00 | 5/9 |  | 0.87 |
| Any industry, SPY uptrend | Prior-day-high break | 50SMA or QQQ's | 8,008 | +0.13 | 21 | 4.5 | -1.03 | 2.6% | +0.21 / +0.05 | 6/9 |  | 0.87 |

## Reading it
1. **U&R over the break, in R:** 6/6 list +3.55R vs +1.42R; rested leg +3.14R vs +1.29R; whole list with the market on +0.59R vs +0.21R. Both
   halves agree on each. In ATRs the two are close (6/6: +1.4 vs +1.3), so the gap is the stop, not the stock.
2. **What the break has going for it:** more trades (1,012 vs 583 on 6/6), wins more often (26% vs 19%) and losses nearer −1R.
3. **Exits:** over the full span the 50SMA leads in R; the 21EMA about halves it and wins a little more often. On the 6/6 list that lead
   comes from 2018-21 (U&R +8.30R vs +3.09R); since 2022 it is +1.35R (50SMA), +1.22R (21EMA), +1.52R (with QQQ's). Studies `chase3r` (+4.86 / +2.35R) and
   `overlay` (+0.61 / +0.29R) said the same on their own rows.
4. **QQQ overheated:** over the full span, the one list where the 50SMA is the worst exit, for both entries. U&R −0.28R to 50SMA, +0.39R when also sold on
   QQQ's 50SMA. Since 2022 it reverses: the 50SMA lost
   least on both (U&R −0.14R vs −0.28R and −0.33R). 235 trades in 4 calendar years: not a rule.
5. **Strong industries inside the Top RS list add nothing:** top 10 industry +0.23R vs +0.54R for any industry (SPY uptrend, U&R), and the
   break +0.15R vs +0.18R. The group studies' edge was over all liquid stocks; this list has already picked the leaders.

## Limits
- Today's members only: delisted names are missing, which flatters early years.
- The checklist and tiebreaks were tuned on U&Rs, so the break is at a disadvantage on those two lists; the untuned whole list and the
  rested leg show the same order.
- Much of the average comes from few trades: 6/6 U&Rs made +8.30R in 2018-21 and +1.35R since.
- The studies that include 2017 hold more trades (this table needs a year of prices first). QQQ overheated: 1,112 breaks at
  −0.57R there, 442 at −0.65R here without the EMA rule.
- Daily bars can't order a break and its stop within a day. Not run: noise shuffles, stop-width table, account-level drawdown.

## Rerun
Inputs are committed: `data/research/lab_trades.json`, `lab_live.json`, `lab_pdh.json`, `lab_pdh_live.json` (rebuild: `scripts/lab_trades.py` docstring).
```bash
python3 scripts/lab_trades.py compare   # the table; check figure: 6/6, market both, U&R, 50SMA = 583 trades, +3.55R
python3 scripts/lab_trades.py check     # every Lab line, published next to rebuilt
```
Newer trades are added nightly, so counts drift up. All numbers by the main session.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Undercut and rally beats the prior-day-high break in R, because its stop is half as wide | 6/6 list +3.55R (583) vs +1.42R (1,012); move +1.4 vs +1.3 ATR | Passed: both halves, all profitable lists. Not run: noise | Lab: the entry buttons on each finding | 2026-12-23, chat |
| Selling under the 50SMA beats the 21EMA and the QQQ rule | 6/6 list +3.55R vs +1.81R and +2.58R | Passed: U&R on the whole list and rested leg, both halves. Failed: 6/6 list and whole-list breaks since 2022, about even. Not run: noise | Lab: the exit buttons | 2026-12-23, chat |
| With QQQ overheated, quicker exits did better | U&R −0.28R to +0.39R (235) | Failed: reverses since 2022, 4 years only | Ledger only; SPRINT OVERHEAT-EXIT | 2026-12-23, chat |
| A strong industry adds nothing inside the Top RS list | +0.23R (1,222) vs +0.54R (5,854) | Passed: U&R, both halves. Mixed: breaks (+0.17R vs +0.08R since 2022). Not run: noise | Lab note on the two group findings | 2026-12-23, chat |
