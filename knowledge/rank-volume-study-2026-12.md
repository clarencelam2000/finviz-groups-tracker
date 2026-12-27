# Industry rank, dollar volume and weekly facts (RANK-VOLUME, 2026-12-24)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Owner asks: "#1 industry mark - curious if you had any data on #2 or 3 etc, like monotonical? Also vs just pure RS rank? Or you mean that within the
99RS, then going by industry mark gives extra boost?" and "check various weekly volume features too? Or weekly features in general".

> **Follow-up (2026-12-24, `big-volume-breakout-2026-12.md`):** $1B+ on breakouts did not hold on stock-days off the Top 30 (0.00 vs −0.03R). Don't use it as a rule.

## Headline

1. **It is a step, not a ladder.** 21EMA undercuts on the Top 30: #1 in its industry **+0.91R**, #2 −0.19, #3 −0.12, #4-5 +0.32, #6-10 −0.87R. #1 is best on all
   five trade sets; #2 to #5 has no order; #6 or lower is worst on the three Top 30 sets.
2. **Yes, it adds to RS, and RS adds to it.** Top 10 of the Top 30 by RS and #1 in its industry: **+1.27R**. Top 10 by RS but not #1: **−0.38R**. #1 but ranked 11-30:
   +0.64R. The other undercuts: +1.25 / 0.00 / +0.21R; prior-day-high breaks: +0.52 / −0.09 / +0.15R. Both together was best before 2022 and since on all three.
3. **High RS alone isn't it.** RS rating 99 but not #1 in its industry: −0.55R on 21EMA undercuts (105 trades), +0.15R on the others, −0.23R on breakouts.
4. **$1B+ a day belongs to breakouts, not to 21EMA undercuts.** Prior-day-high breaks: **+0.69 vs +0.05R** (2,202 trades), ahead in both eras. On 21EMA undercuts
   +1.06 vs +0.25R, but since 2022 the gap is only +0.17R and luck matches it 12% of the time.
5. **Weekly facts: nothing sorts trades on its own.** Three leads, all strongest on stocks that slipped off the list: a very quiet last week, most of
   10 weeks' volume traded in up weeks, and a long time since the 52-week weekly closing high.

Tables: `entries_exits/rank_volume.md`. Trades: the app's own Top 30 (ranked on the last close, ties by dollar volume), 2018-26, the app's current exits. Trades are taken only while
within 4 ATR of the 50-day; places are counted among all 30, as the app does. Undercuts: 21EMA rising, stop within 1 ATR. All facts read the evening before.

## $1B+ a day on breakouts

| | #1 in its industry | Not #1 |
|---|---|---|
| $1B+ a day | +0.94R (1,077) | +0.49R (1,094) |
| Under $1B | +0.23R (9,640) | −0.08R (9,011) |

- A steady climb when stocks are ranked against each other that day, so rising volumes over the years don't explain it: top 400 by dollar volume +0.31R, top 200 +0.39,
  top 100 +0.53, top 50 +0.66R.
- 5R+ winners 9.2% of trades; win 19% against 15%. Capped at 10R it is +0.26R.
- By year: ahead in 6 of 9; behind in 2019 (26 trades), 2021 and 2022. Most R came from NVDA (145 trades) and NIO (55). Without the top one +0.49R; without the top three
  +0.18R, against −0.03R for the rest without its own top three.
- Against the same day's other breakouts: +0.52R, ahead in 5 of 8 years.

## Weekly facts

27 added to the shared library (`feature_library.weekly`), all on finished weeks except two that read the running week. 280 readings (28 facts with dollar volume rank, five
trade sets, two exits): 26 have own luck of 5% or less, chance alone gives about 14. So there is something here, but most single hits are noise.

| Lead | Where | Result | Against it |
|---|---|---|---|
| Quietest fifth by last week's volume vs its 10-week average | Off-list reclaims, 50-day exit | +0.90 vs +0.25R (luck 0.1%) | +0.50 vs +0.19R with the app's exits; reversed on Top 30 21EMA undercuts (+0.09 vs +0.39R) |
| Same | Top 30, other undercuts | +0.75 vs +0.17R (0.3%) | Year by year against the same day's others 6 of 9 |
| Most of 10 weeks' volume in up weeks | Off-list 21EMA undercuts | +1.11 vs +0.23R (2.5%), ahead 8 of 9 years on the same day | Nothing on breakouts |
| Longest since its 52-week weekly closing high | Off-list reclaims, 50-day exit | +0.91 vs +0.22R (0.1%), climbs fifth by fifth | +0.46 vs +0.18R with the app's exits (6.5%); reversed on Top 30 21EMA undercuts |

No effect worth chasing: weeks up in a row, weekly inside bars, tight weekly closes, distance from the 10- and 40-week averages, weekly RSI, tests of the 10-week.

## Correction to REVISIT-LIST

`noise-line-recheck-2026-12.md` quoted $1B+ stocks at +0.60 vs +0.14R "app's exits". That column still had the two-close rule the owner dropped on 2026-12-23. With the live
rules the same trades made +0.90 vs +0.20R (564 and 5,397), and with the undercut rules used here +1.06 vs +0.25R (373). The checks above still leave it unproven there.

## Limits

- The two-way cut (#1 and top 10) was asked by the owner before the run, but on the same Top 30 trades #1 was found on. No fresh set exists: off the list there is no place on it.
- Among the #1s, top 10 vs 11-30 on 21EMA undercuts alone isn't settled: 18% luck, and #1s ranked 21-30 made +1.00R. The other undercuts and breakouts (both under 0.1%) carry it.
  The three share stocks and days.
- The Picks mark also shows on stocks more than 4 ATR over their 50-day; those were not tested.
- First published with places counted only among names within 4 ATR of the 50-day (+1.28R on 959); the review caught it before merge.
- AXTI made the most R in each set (438R of the 21EMA total). Without it top 10 and #1 is +0.68R, +0.91R and +0.35R; without the top three stocks +0.23R, +0.50R and +0.15R.
- Industries are today's Finviz lists; delisted leaders are missing, which flatters #1.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| #1 in industry and top 10 by RS | +1.27R vs +0.15R for the rest (21EMA undercuts) | Passed: three entries, both eras, same day's others, luck 1% or less, one trade per stock a month. Not run: fresh trades | App: the Picks mark says "RS top 10" when both are true | 2026-12-24, chat |
| #2 to #5 in industry | −0.19 / −0.12 / +0.32R vs +0.91R for #1 | No order | Nothing to show; the mark stays on #1 only | 2026-12-24, chat |
| $1B+ a day on breakouts | +0.69 vs +0.05R | Passed: luck, both eras, same day's others, a ladder by rank. Failed: thin without its top three stocks | Lab; next test in SPRINT BIG-VOLUME-BREAKOUT | 2026-12-24, chat |
| $1B+ a day on 21EMA undercuts | +1.06 vs +0.25R | Failed: luck 12%, +0.17R gap since 2022 | Nothing to show | 2026-12-24, chat |
| Weekly volume leads | See the table | Failed: not the same on every set | Feature library | 2026-12-24, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --app-list --cache /tmp/bars10y --out /tmp/ee_app/top30
python3 scripts/analyze_rank_volume.py --cache /tmp/bars10y --app /tmp/ee_app/top30 --md knowledge/entries_exits/rank_volume.md --log   # ~4 min
```

Check figure: Top 30 21EMA undercuts, #1 in industry and top 10 by RS **+1.27R on 726 trades**. No subagent work beyond the pull request review.
