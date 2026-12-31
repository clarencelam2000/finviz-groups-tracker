# Do the gap trade's market reads sort every other tested entry? (TURN-EDGES, 2026-12-30)

**Short answer: one of them does, everywhere.** With the Nasdaq 4–15% below its 52-week closing high, the nine other lists on Today → Live edges together made **+0.64R / +0.21R / +0.60R** a trade (2018–26 / 2008–17 / 2002–07), against +0.25R / +0.04R / +0.04R on every other evening. Nine lists in three periods is 27 comparisons, and the zone was ahead in **26**.

- **Under its 200-day, the zone is the difference between making and losing money.** In the zone +0.38R / +0.32R / +0.51R; outside it −0.17R / −0.40R / −0.28R. That is the market of Dec 29: Nasdaq 11.2% below its high, under its 200-day. "Under the 200-day, so it doesn't work" was the wrong reading.
- **Calm stocks (usual day up to 4% of the price) did better on all three lists made from the RS Top 30**, in all three periods: +0.35R / +0.24R / +0.45R against +0.07R / −0.04R / +0.03R for bigger movers.
- **The turn (Nasdaq over a 50-day that still falls) is not a general sign.** It led on all nine lists since 2018 and did nothing for them in 2008–17. It stays a gap-trade sign.

The owner had asked for market conditions, direction and moving averages as filters for the gap trade, and to *"keep going autonomously"*. Taking the same reads to every other tested entry was our next step (`TURN-OTHER-ENTRIES` on the sprint board). The limits (4–15%, 4% of price) were set in the gap studies and not moved.

Three numbers in a row are always 2018–26 / 2008–17 / 2002–07. Companies as they were: $1B+ that evening, delisted ones included as far as our data has them.

## The trades

Found by the nightly code's own rules, entered, stopped and exited by the engine that scores the live record (`edge_board.trade`), one trade per stock and list at a time. The market is read at the close before the fill. Off-list reclaims are bought at the close itself, and the app lists them that evening with that day's QQQ: 7% of them change sides, and on the app's timing they make +0.18 / +0.40 / +0.42R in the zone against +0.02 / −0.05 / +0.13R outside.

| List | Entry | All evenings | In the zone | Outside it | Trades |
|---|---|---|---|---|---|
| RS Top 30 best boxes, undercut | Close back over the undercut line, stop at the low | +0.26 / +0.06 / +0.45 | **+0.65 / +0.14 / +1.08** | +0.01 / 0.00 / −0.01 | 4,081 |
| RS Top 30 best boxes, break | Over the prior day's high | +0.29 / +0.12 / +0.29 | **+0.59 / +0.29 / +0.59** | +0.08 / 0.00 / 0.00 | 4,262 |
| Early leaders | Over the prior day's high | +0.56 / −0.01 / +0.40 | **+0.84 / +0.26 / +1.30** | +0.43 / −0.09 / +0.11 | 10,352 |
| Leader in a 15% pullback, 3+ green flags | Undercut of the prior low | +0.52 / +0.34 / +0.12 | **+0.82 / +0.45 / +0.37** | +0.32 / +0.29 / −0.30 | 3,986 |
| Leader pullback, health +3 | Same | +0.79 / +0.87 / +0.76 | **+1.30** / −0.14 / **+1.06** | +0.56 / **+1.26** / +0.54 | 5,897 |
| Fallen leader back over its 200-day | Break | +0.13 / −0.22 / +0.71 | **+0.55 / −0.15 / +1.26** | −0.11 / −0.24 / +0.36 | 1,875 |
| Broke a 50-day that was resistance | Break | +0.23 / −0.14 / −0.01 | **+0.51 / +0.01 / +0.10** | +0.06 / −0.23 / −0.09 | 5,747 |
| Back over the 30-week | Weekly close | +0.36 / −0.08 / −0.25 | **+0.58 / +0.05 / +0.56** | +0.25 / −0.14 / −0.65 | 3,848 |
| Off-list reclaim | Close back over the 9 or 21EMA | +0.08 / +0.10 / +0.25 | **+0.18 / +0.29 / +0.48** | +0.02 / −0.01 / +0.06 | 19,983 |
| **All nine** | | +0.38 / +0.10 / +0.29 | **+0.64 / +0.21 / +0.60** | +0.25 / +0.04 / +0.04 | 60,031 |
| *Any stock over its 50-day, not traded on a list that day* | Break | −0.13 / −0.04 / +0.06 | +0.01 / +0.18 / +0.31 | −0.18 / −0.11 / −0.09 | 99,037 |

**The lists still earn their place, all together.** They beat a stock on no list by 0.51R, 0.14R and 0.23R on the same dated companies. That is each list with its own entry, stop and exit against one plain break. The three lists traded much like that break (ex-leaders, 50-day breaks, back over the 30-week) were behind it in 2008–17: −0.22R, −0.14R and −0.08R vs −0.04R. The lead then came from the Top 30, the pullbacks and the reclaims.

## How to trade it

| | |
|---|---|
| Market, the evening before | QQQ closed 4–15% below its 52-week closing high |
| Where to look | Any list on Today → Live edges. On the Top 30 lists, calm names (ATR up to 4% of the price) first |
| Entry, stop, exit | Each list's own, as its row says |
| R a trade | +0.64 / +0.21 / +0.60 |
| 10 trades | About 2 to 3 winners averaging +6.2R / +3.8R / +4.7R, the rest around −1R |
| How often | 36% of all their trades since 2018 were on such evenings, 34% and 43% before |

**Why it makes sense (our reading).** A drop of 4–15% shakes out weak holders and makes leadership visible: what still holds up is being bought on purpose. Within 4% of the high everyone already owns the leaders. Past 15%, and especially past 25%, forced selling takes the leaders too. The gain climbs with the drop and then breaks:

| QQQ below its high | Nine lists | On no list |
|---|---|---|
| Within 1% | +0.21 / +0.13 / +0.31 | −0.20 / −0.18 / −0.13 |
| 1–4% | +0.52 / +0.34 / +0.25 | −0.06 / −0.01 / −0.08 |
| **4–8%** | **+0.55 / +0.23 / +0.69** | −0.04 / +0.19 / +0.24 |
| **8–15%** | **+0.77 / +0.18 / +0.51** | +0.09 / +0.17 / +0.44 |
| 15–25% | −0.03 / −0.28 / +1.09 | −0.59 / −0.14 / +1.44 |
| Over 25% | −0.31 / −0.33 / −0.36 | −0.35 / −0.14 / −0.31 |

1–4% was decent too, better than 4–8% in 2008–17. The firm parts are the ends: near the high is thin, and past 25% lost in every period.

## The 200-day question

| QQQ | In the zone | Outside it |
|---|---|---|
| Over its 200-day | +0.71 / +0.11 / +0.67 | +0.36 / +0.22 / +0.33 |
| **Under its 200-day** | **+0.38 / +0.32 / +0.51** | **−0.17 / −0.40 / −0.28** |

Stocks on no list say the same: under the 200-day, −0.05 / +0.33 / +0.57 in the zone and −0.46 / −0.27 / −0.30 outside it. Over the 200-day in 2008–17 the zone was not ahead (+0.11 vs +0.22).

## Calm stocks

| RS Top 30 lists | Calm (ATR up to 4%) | Bigger movers |
|---|---|---|
| Undercuts | +0.52 / +0.20 / +0.65 | +0.21 / −0.06 / +0.19 |
| Breaks | +0.49 / +0.31 / +0.44 | +0.25 / −0.01 / +0.11 |
| Off-list reclaims | +0.31 / +0.23 / +0.41 | +0.02 / −0.05 / −0.04 |
| All three, Nasdaq in the zone | **+0.47 / +0.37 / +0.74** | +0.24 / +0.15 / +0.35 |
| All three, outside it | +0.26 / +0.15 / +0.22 | −0.02 / −0.15 / −0.25 |

Every cut from 3% to 6% put calm ahead in all three periods. Calm led in 17 of 25 years.
**Not on the other six lists.** Since 2018 bigger movers did better there (+0.57R vs +0.35R): a leader coming out of a pullback is supposed to move. Stocks on no list say the same: calm −0.17R vs 0.00R since 2018, but −0.02 vs −0.20R and +0.07 vs −0.07R before. So the app marks calm on the Top 30 lists and the off-list reclaims only.

## Trying to break the zone

| Check | In the zone vs outside |
|---|---|
| Without 2020 | +0.41 vs +0.17 (2018–26) |
| Each side without its best 10 stocks | +0.46 vs +0.10, +0.07 vs −0.07, +0.38 vs −0.10 |
| Each evening counted once | +0.54 vs +0.14, +0.18 vs +0.09, +0.50 vs 0.00 |
| Only the six lists not from the Top 30 | +0.81 vs +0.34, **+0.08 vs +0.11**, +0.66 vs +0.04 |
| Other limits: 3–15, 4–12, 4–18, 5–15, 6–18, 2–12% | Ahead in all three periods, every one |
| Years | Ahead in 17 of the 24 years that had both. Behind in 2006, 2008, 2010, 2012, 2017, 2018 (level) and 2025 |
| Luck: quarters flipped as blocks, three periods together | 0.02% on its own; 0.2% for the best of the six reads tried |

The other five reads by the same luck test, best of six: turn 17%, calm on all lists 13% (on the Top 30 lists 0.04%), over the 200-day 28%, full uptrend 95%, full downtrend 26%.
Full downtrend by the averages: −0.13 / −0.37 / +0.02 against +0.41 / +0.14 / +0.35 on other evenings, the same direction as on the gap trade.

## Where each finding goes

| Finding | Result vs baseline | Bar | Where it goes | Told the owner |
|---|---|---|---|---|
| The zone sorts every list | +0.64 / +0.21 / +0.60R vs +0.25 / +0.04 / +0.04R; 26 of 27 | Passes: three periods, all neighbouring limits, without its best stocks, luck 0.2% | Today → Live edges: one line on top, and on every list its own result in tonight's market; Watchlist → Tested entries; chart rows; Billboard `qqq_zone` | yes |
| Under the 200-day the zone decides | +0.38 / +0.32 / +0.51R vs −0.17 / −0.40 / −0.28R | Passes: three periods, same on no-list stocks | The same line reads both. The old "QQQ is under its 200-day: there +0.03R" lines go from the nine lists | yes |
| Calm on the Top 30 lists | +0.35 / +0.24 / +0.45R vs +0.07 / −0.04 / +0.03R | Passes: 9 of 9, cuts 3–6%, luck 0.04% | Calm names first and marked on the two Top 30 lists of Live edges, and on the off-list reclaims (CALM-RECLAIMS) | yes |
| Each list on companies as they were | +0.38 / +0.10 / +0.29R; no list −0.13 / −0.04 / +0.06R | Replaces a blanket "perhaps double" note | Each list's own dated numbers on Live edges; today's-companies numbers behind "Distances and stops" | yes |
| The turn on other entries | +1.11 / 0.00 / +0.70R vs +0.29 / +0.11 / +0.24R | Fails in 2008–17; luck 17% | Here, Lab | yes |
| Calm on the other six lists | +0.35 / +0.14 / +0.51R vs +0.57 / +0.07 / +0.01R | Fails since 2018 | Here, Lab | yes |

## Surface check

| | |
|---|---|
| Evident? | One line on top of Live edges says which market tonight is and what these lists made in it |
| Pitched? | Every list shows its own result in tonight's market; names keep their trigger, stop and card |
| Better or earlier? | The evening before. On Dec 29 the app said "under its 200-day" on most lists; the fuller read is under it and in the zone |
| Where the stock is? | Lookup's chart rows and Watchlist → Tested entries carry the same numbers; the gap trade's names are now a Leaders switch, a Picks filter, a saved scan with an evening alert, and a mark on Picks rows and watch cards |
| Lives on? | `edge_signals.csv` / `edge_trades.csv` log every signal and result; QQQ's zone can be rebuilt for any date, so the live split needs no new file |
| Delight? | One tap on Today's gap card sets an evening push when a new calm name joins |

## Rerun

```bash
# inputs: the dated panel in $EL, built as in knowledge/live-labels-2026-12.md § Rerun
for w in pub early first; do EL=/tmp/el python3 scripts/analyze_turn_edges.py trades --window $w --out /tmp/te; done     # under 2 minutes each
python3 scripts/analyze_turn_edges.py report --out /tmp/te --save knowledge/turn_edges                                 # seconds
```

Check figure: all nine lists in the zone, 2018–26 = 11,711 trades, +0.636R. `tests/test_turn_edges.py` compares every number in the app with `turn_edges/results.json`. No subagent made any number here.
**From the review:** the baseline first included 4% of trades in stocks a list traded the same day; they are out now. **Gaps.** Rested legs and industry take-offs weren't run (their finders need the Lab's table and dated industry members). The shared feature list wasn't run again: these are the reads round 4 added to it, taken to new entries. Most companies delisted before mid-2024 are missing, so every level leans kind; the order between groups much less.
Entries on daily bars only. The nine lists share stocks, so 27 comparisons are not 27 independent tests; the luck line and the one-vote-per-evening row are the fair ones. All three periods had been read before for the gap trade, so none was unread.
