# $1B+ a day on breakouts: does it hold where it wasn't found? (BIG-VOLUME-BREAKOUT, 2026-12-24)

Follow-up to `rank-volume-study-2026-12.md`, where Top 30 prior-day-high breaks in stocks trading $1B+ a day made +0.69R against +0.05R.

## Headline

1. **No. It is a Top 30 result, not a rule about big stocks.** Same entry on stocks ranked 31-50 or just off the list: **0.00R** ($1B+, 4,859 trades) against −0.03R.
   On the Top 30 it shows on all four breakout entries, but those share most of their days, so they are not four proofs.
2. **Stocks that move with SPY did better, on and off the Top 30.** The fifth most correlated with SPY over 60 sessions beat the rest in all 8 cuts (4 entries, 2 groups of
   stocks), also against the same day's other breakouts. The entries share most of their days (every 20-day-high and base break is also a prior-day-high break), so the
   separate check is on the list against off it. Followed up on ranks 51-100 in `spy-linked-study-2026-12.md`. Top 30 prior-day-high breaks: **+0.61R against −0.02R**. Off it: +0.11 against −0.06R.
3. **A breakout that closes back under your entry: holding to the stop beat selling that close**, −0.14R against −0.34R on the Top 30 (8,981 trades), and on all 8 cuts.
4. **Waiting for the close doesn't beat buying the break.** Per trade the close makes about +0.20R and the break +0.13 to +0.27R, depending on how days that touch both the
   entry and the stop are counted. Over all Top 30 prior-day-high trades the break makes more in total either way (+3,029 to +6,383R against +2,543R).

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
On fresh stock-days they were behind on both the race (33 vs 34%) and new 252-day highs (32 vs 44%). Their win rate was a little higher (25 vs 23%). Not enough to change the verdict.

## Stocks that move with SPY

- `corr60` is the correlation of daily moves with SPY's over 60 sessions, read the evening before, cut into fifths inside each year.
- Least-linked fifth: negative in all 8 cuts (−0.04 to −0.25R). Closest fifth: the best of the five in all 8.
- Since 2022 the gap is positive in all 8 (+0.27 to +1.04R). Before 2022 it is +0.12 to +0.40R on the Top 30 and about zero on three of the four fresh cuts.
- By year against the same day's others: ahead in 5 to 7 of 9. Without its top three stocks the closest fifth still leads in all 8.
- The winners study saw this on Top 30 undercuts and nothing on off-list reclaims, so this supports it for breakouts, not for every entry.
- Why a trader might expect it: a breakout in a stock institutions trade with the index gets carried by the market; a stock moving on its own story depends on that story.
- Next step, done the same day: ranks 51-100, a level instead of a fifth, and together with #1 in industry (`spy-linked-study-2026-12.md`).

## When the breakout closes back under the entry

37% of Top 30 prior-day-high breaks did that without touching the stop. Selling there averages −0.34R; holding with the same stop −0.14R (4.2% still became 5R+).
Holding was better on every entry, on and off the Top 30, over the whole period; since 2022 off the list the two are level on 20-day-high breaks (−0.30 vs −0.32R).
By year it was better in 5 or 6 of 9: most years are close, and the good years pay for it. This fits the day-one finding in `r-expectancy-2026-12.md`.

## Break or close

Top 30, prior-day high, 50-day exit. The close buyer makes +0.22R on every close over the entry (11,719 trades), whatever happened inside the day. The break buyer makes
+0.13R if days that touched both the entry and the stop count as stopped (18% of them), and +0.27R if the low came first wherever that is possible. So per trade it could go
either way, and in total the break is ahead: +3,029 to +6,383R on 23,959 trades against +2,543R. Since 2022 the totals overlap (+424 to +2,509R against +905R).

## Calm stocks

$1B+ Top 30 breaks with ATR % at 0.9 or less of its 50-day average made +1.94R (578) against +0.25R. It didn't carry: +0.04R against the same day's others on fresh $1B+
breaks, and nothing on Top 30 stocks under $1B (+0.06 vs +0.04R).

## Features

All 196 were run where there was data on Top 30 prior-day-high breaks, on all $1B+ ones, and on the $1B+ ones off the list. Three new: `dvol_yr`, `dvol_rank_chg60`, `dvol_new1b`
(sessions of the last year at $1B+). The last one splits Top 30 breaks by +0.54R where plain dollar volume fifths give +0.10R, but not steadily from fifth to fifth: a lead, not tested further. The widest splits are the entry day's own close (`d_*`), which nobody knows when a buy stop fills.

## Limits

- Today's stock lists: names that delisted are missing. Fresh means other stock-days; the same stocks can appear on both sides on different dates.
- The SPY fifths are cut on the whole year's trades, so the cutoff itself wasn't known on the night. The follow-up uses a fixed level.
- NVDA (+531R) and NIO (+478R) made two thirds of the Top 30 $1B+ total. That is the payoff shape, not the reason it fails: the reason is point 1.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| $1B+ a day on breakouts | Top 30 +0.69 vs +0.05R; fresh 0.00 vs −0.03R | Failed: fresh stock-days, eras and same day there | Lab corrected; not on trading screens | 2026-12-24, chat |
| Moves with SPY, on breakouts | +0.61 vs −0.02R; fresh +0.11 vs −0.06R | Passed: all 8 cuts, same day, without top three. Failed: about zero before 2022 on three fresh cuts. Ranks 51-100 and #1 in industry: `spy-linked-study-2026-12.md` | Lab | 2026-12-24, chat |
| Breakout closes back under the entry | Held −0.14R vs sold −0.34R | Passed: 4 entries, on and off the list, both eras on the Top 30. By year 5-6 of 9 | Lab; the app has no rule that sells there | 2026-12-24, chat |
| Wait for the close instead of buying the break | +0.22R a trade vs +0.13 to +0.27R; total +2,543 vs +3,029 to +6,383R | Failed: no better per trade for sure, less in total | Lab line; no change | 2026-12-24, chat |
| Calm $1B+ stocks | +1.94 vs +0.25R | Failed on fresh stock-days | Nothing to show | 2026-12-24, this doc |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --app-list --top 50 --cache /tmp/bars10y --out /tmp/ee_app/top50       # ~5 min
python3 scripts/analyze_big_volume.py --cache /tmp/bars10y --app /tmp/ee_app/top50 --md knowledge/entries_exits/big_volume.md --log   # ~3 min
```

Check figure: Top 30 prior-day-high breaks at $1B+ **+0.69R on 2,202 trades**, as in RANK-VOLUME. No subagent work beyond the pull request review, which caught the first version of the break or close table counting trades the close buyer never takes.
