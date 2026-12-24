# The two older rule searches, with a fair luck test (NOISE-LINE-FAIR, 2026-12-23)

**The 10-year search had more in it than we said; the picks search didn't.** The old line was the best result any shuffled rule reached, and
small rules swing most, so a big rule with a real edge couldn't pass. With each rule measured against its own shuffles, 20 of 3,693 rules pass
with the 21EMA exit and 38 with the 50-day exit, nearly all versions of three ideas. **The two results on the app's Today card and Picks chip
also hold** under this stricter test.

## 10 years: 1.6M trades entered within 20 sessions of an industry burst

R per trade, 50-day close exit, "others" = the same days' other trades. All trades together make about zero.

| Rule | Trades | R/trade | By half | Others | Luck |
|---|---|---|---|---|---|
| Undercut and rally of the 50-day in an industry with 4+ burst days in 20 sessions | 41,905 | +0.26 | +0.19 / +0.32 | +0.03 | 2% |
| Wide mover (daily range ≥ 4.6%), top 9 in its industry by 1-month return | 152,120 | +0.27 | +0.17 / +0.38 | +0.02 | 2% |
| Wide mover, any undercut and rally | 169,714 | +0.24 | +0.18 / +0.29 | 0.00 | 0% |
| Any undercut and rally | 843,296 | +0.05 | +0.02 / +0.08 | −0.08 | 0% |
| Wide mover, top 5 / top 3 / #1 in its industry | 101,985 / 69,975 / 28,850 | +0.32 / +0.30 / +0.34 | | +0.02 / +0.03 / +0.03 | 5% / 8% / 43% |

- **Wide movers near the top of their industry do better than those lower down** (rank 6 or lower +0.11R), but #1 is no better than 2–5
  (+0.34 vs +0.32R) and alone it is inside luck. This is every liquid stock, not the Top 30 list, and industry rank here is 1-month return, not RS.
- **The money years are 2020 and 2025.** Wide mover and top 5, #2–5 part, by year from 2018: −0.11, +0.42, +1.05, −0.29, −0.53, −0.27, +0.05, +1.66, −0.19.
- **Inside one setup almost nothing passes:** none on 21EMA undercuts, one on 50-day undercuts (range ≥ 3.4% and 4+ burst days, +0.41R on 21,245, luck 3%).

## Our own picks, 2026: 100 setup and exit pairs

Ten pairs have a rule that passes and makes money in both halves; chance gives up to about five, and pairs share trades. Nearly all are breakouts
or RMVP entries lifted from −0.3R to about +0.03R by not being extended above the 21EMA or 50-day: they avoid losers, they don't earn.
One earns: 5-minute 21EMA undercuts no more than 1.2 ATR above the 21EMA that closed off their high the day before, +1.06R on 1,220 of 1,511
trades, but the setup already makes +0.7R and it covers 48 dates. **The old verdict stands: too little data to pick a filter from.**

## What the app already shows

| Result | Gap 2018–26 | Luck, worst of four ways | Gap 2022–26 | Luck |
|---|---|---|---|---|
| Off-list reclaims minus the same day's other off-list stocks, at the close | +0.17R | 1.1% | +0.17R | 3.3% |
| Same, bought at the next open | +0.25R | 0.0% | +0.26R | 0.1% |
| Top 30 21EMA undercuts, #1 in its industry minus the rest | +1.06R | 0.4% | +1.31R | 1.7% |

One comparison each. The #1 feature was found among 165, so its own search's luck figure (`winners-losers-2026-12.md`) is the harder one.

## How it is tested

- A rule's edge in each half = its R per trade minus all trades of that half, divided by how much it moves when results are shuffled. Its score
  is the worse half. Luck = share of shuffled runs in which **any** rule scores as high, so every rule tried is paid for.
- **Repeats count once.** The shuffle flips the sign of whole clusters: each stock and quarter, then each week (picks: stock, then day), and the worse
  luck counts. My first version slid results along the calendar; a stock triggering ten days running then counted ten times, 73 and 94 rules passed,
  and half of the picks pairs did. `luck()` in `analyze_reclaim_watch.py` slides, so read its close calls with care.
- **Limits.** Today's members and industries, so names that died are missing. The two clusterings are run one at a time, not together. 100 shuffles
  on the 10-year table, so luck is read to about 2 points.

## Where each finding goes

| Finding | Passes the bar? | Where it goes | Why | Told the owner |
|---|---|---|---|---|
| 50-day undercut and rally in an industry bursting often, +0.26 vs +0.03R (41,905 trades) | Luck yes (2%); app's exits and Top 30 not run | Ledger 218, SPRINT WIDE-MOVER-CHECK | Needs that run before the app | 2026-12-23 |
| Wide mover in the top 9 of its industry, +0.27 vs +0.02R (152,120 trades) | Luck yes (2%); same gap | Ledger 219, same SPRINT row | Same | 2026-12-23 |
| Picks filters: mostly −0.3R to break-even | No | `knowledge/` only | 48 dates | 2026-12-23 |
| Off-list reclaims and #1 in industry pass the stricter test | Yes | Already on Today and Picks | Confirms them | 2026-12-23 |

## Rerun

```bash
python3 scripts/analyze_radar_stages.py --bars-cache /tmp/bars10y --trades-out /tmp/stages.pkl
python3 scripts/recheck_rule_search.py stages --trades /tmp/stages.pkl --runs 100 --md knowledge/entries_exits/rule_search_stages.md   # ~4 min
python3 scripts/analyze_r_expectancy.py                                                               # picks trades, ~19 min of Yahoo fetches
python3 scripts/recheck_rule_search.py picks --runs 200 --md knowledge/entries_exits/rule_search_picks.md        # ~40 s
python3 scripts/recheck_rule_search.py shipped --cache /tmp/bars10y --trades /tmp/ee_app/top30/trades.pkl --md knowledge/entries_exits/rule_search_shipped.md   # ~20 s
```

The third table's trades come from `analyze_entries_exits.py build --app-list` (`reclaim-study-2026-12.md`). By-year and rank-split figures
are group means of the saved trade table. Check figure: 1,625,347 burst-window trades with the 21EMA exit; the 50-day undercut +0.08R on
93,753. Run in the main loop, no subagent.
