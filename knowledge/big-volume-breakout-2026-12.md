# $1B+ a day on breakouts: does it hold where it wasn't found? (BIG-VOLUME-BREAKOUT, 2026-12-24)

Follow-up to `rank-volume-study-2026-12.md`, where Top 30 prior-day-high breaks in stocks trading $1B+ a day made +0.69R against +0.05R.

## Headline

1. **No. It is a Top 30 result, not a rule about big stocks.** Same entry on stocks ranked 31-50 or just off the list: **0.00R** ($1B+, 4,859 trades) against −0.03R.
   On the Top 30 it shows on all four breakout entries, but those share most of their days, so they are not four proofs.
2. **Stocks that move with SPY did better on every breakout, on and off the Top 30.** The fifth most correlated with SPY over 60 sessions beat the rest in all 8 cuts
   (4 entries, 2 groups of stocks), and beat the same day's other breakouts in all 8. Top 30 prior-day-high breaks: **+0.61R against −0.02R**. Off it: +0.11 against −0.06R.
3. **A breakout that closes back under your entry: holding to the stop beat selling that close**, −0.14R against −0.34R on the Top 30 (8,981 trades), and on all 8 cuts.
4. **Buying the break and waiting for the close come out about even.** Waiting looked better by 0.07R, but that was our counting of days that touch both the entry and the stop.

Tables: `entries_exits/big_volume.md`. The app's current exits, 2018-26, facts read the evening before. "Fresh" = the stock-days off the Top 30: ranked 31-50, or in the
top 50 within 25 sessions. The bar was written in the script before the first run; sections H to K were added after it, so they are leads.

## The bar, line by line

| Written before the run | Result |
|---|---|
| Beats the rest on two of the three other entries | Yes on the Top 30: 20-day high +0.71 vs +0.06R, base +0.64 vs +0.08R, coil +0.42 vs −0.02R. No on fresh stock-days (+0.02 to +0.11R apart) |
| Beats the rest on prior-day-high breaks ranked 31-50 | +0.22 vs −0.01R, but level with the same day's others (0.00R, 4 of 8 years) |
| Same sign before 2022 and since on fresh stock-days | **No:** +0.22 / −0.05R |
| Ahead of the same day's other breakouts | Top 30 yes (+0.52R, 5 of 8 years); fresh **no** (−0.02R) |
| Ahead without its top three stocks | Top 30 yes (+0.18 vs −0.03R); fresh **no** (−0.16 vs −0.06R) |

The dose says the same: on the Top 30 $500M-1B made +0.14R and $1-2B +0.80R, a jump rather than a climb; on fresh stock-days $1-2B made −0.12R.
Beyond R (table D): on the Top 30 the $1B+ breaks reached +2 ATR before −1 ATR 37% of the time against 35%, and stayed in the RS top 50 after 65 sessions 37% against 31%.
On fresh stock-days they were behind on both the race (33 vs 34%) and new 252-day highs (32 vs 44%). So no measure rescues it off the list.

## Stocks that move with SPY

- `corr60` is the correlation of daily moves with SPY's over 60 sessions, read the evening before, cut into fifths inside each year.
- Least-linked fifth: negative in all 8 cuts (−0.04 to −0.25R). Closest fifth: the best of the five in all 8.
- Since 2022 the gap is positive in all 8 (+0.27 to +1.04R). Before 2022 it is +0.12 to +0.40R on the Top 30 and about zero on three of the four fresh cuts.
- By year against the same day's others: ahead in 5 to 7 of 9. Without its top three stocks the closest fifth still leads in all 8.
- The winners study saw this on Top 30 undercuts and nothing on off-list reclaims, so this supports it for breakouts, not for every entry.
- Why a trader might expect it: a breakout in a stock institutions trade with the index gets carried by the market; a stock moving on its own story depends on that story.
- Not done: an outside check on ranks 51-100, a level instead of a fifth, and whether it adds to #1 in industry.

## When the breakout closes back under the entry

37% of Top 30 prior-day-high breaks did that without touching the stop. Selling there averages −0.34R; holding with the same stop −0.14R (4.2% still became 5R+).
Holding was better on every entry, on and off the Top 30, over the whole period; since 2022 off the list the two are level on 20-day-high breaks (−0.30 vs −0.32R).
By year it was better in 5 or 6 of 9: most years are close, and the good years pay for it. This fits the day-one finding in `r-expectancy-2026-12.md`.

## Break or close

Per trade with the 50-day exit: every break +0.13R, closes that held +0.20R (Top 30, prior-day high). But 18% of break days also touched the stop, and daily bars can't say
which came first. The table counts them as stopped. If the low came first instead, it is +0.25R against +0.25R, on half as many trades. The truth sits between, so
waiting costs little and proves nothing. 30-minute bars could settle it for recent months only.

## Calm stocks

$1B+ Top 30 breaks with ATR % at 0.9 or less of its 50-day average made +1.94R (578) against +0.25R. It didn't carry: +0.04R against the same day's others on fresh $1B+
breaks, and nothing on Top 30 stocks under $1B (+0.06 vs +0.04R).

## Features

All 194 were run on Top 30 prior-day-high breaks, on all $1B+ ones, and on the $1B+ ones off the list. Three new: `dvol_yr`, `dvol_rank_chg60`, `dvol_new1b`; none adds anything to
plain dollar volume. The widest splits are the entry day's own close (`d_*`), which nobody knows when a buy stop fills.

## Limits

- Today's stock lists: names that delisted are missing. Fresh means other stock-days; the same stocks can appear on both sides on different dates.
- NVDA (+531R) and NIO (+478R) made two thirds of the Top 30 $1B+ total. That is the payoff shape, not the reason it fails: the reason is point 1.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| $1B+ a day on breakouts | Top 30 +0.69 vs +0.05R; fresh 0.00 vs −0.03R | Failed: fresh stock-days, eras and same day there | Lab corrected; not on trading screens | 2026-12-24, chat |
| Moves with SPY, on breakouts | +0.61 vs −0.02R; fresh +0.11 vs −0.06R | Passed: all 8 cuts, same day, without top three. Failed: about zero before 2022 on three fresh cuts. Not run: ranks 51-100, with #1 in industry | Lab; sprint SPY-LINKED | 2026-12-24, chat |
| Breakout closes back under the entry | Held −0.14R vs sold −0.34R | Passed: 4 entries, on and off the list, both eras on the Top 30. By year 5-6 of 9 | Lab; the app has no rule that sells there | 2026-12-24, chat |
| Wait for the close instead of buying the break | +0.20 vs +0.13R, or +0.25 vs +0.25R | Not settled: depends on the order inside the day | Lab line with that caveat; no change | 2026-12-24, chat |
| Calm $1B+ stocks | +1.94 vs +0.25R | Failed on fresh stock-days | Nothing to show | 2026-12-24, this doc |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --app-list --top 50 --cache /tmp/bars10y --out /tmp/ee_app/top50       # ~5 min
python3 scripts/analyze_big_volume.py --cache /tmp/bars10y --app /tmp/ee_app/top50 --md knowledge/entries_exits/big_volume.md --log   # ~3 min
```

Check figure: Top 30 prior-day-high breaks at $1B+ **+0.69R on 2,202 trades**, as in RANK-VOLUME. No subagent work beyond the pull request review.
