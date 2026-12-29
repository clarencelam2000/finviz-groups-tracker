# Do the nightly Picks buckets earn their place? (PICKS-FROM-LISTS, 2026-12-29)

**No. Since 2018 the stocks in the industry buckets did about the same as any liquid radar stock bought the same night (−0.02R a trade). The tested lists beat the
same night's stocks by +0.17R to +0.42R.** The six months of real Picks agree on the buckets (−0.03R) and are too short and too weak a market to rank the tested lists.

Owner, 2026-12-29: "I'm using that tab less and less and only for the watchlist nowadays instead of the legacy stuff in Picks / Mornings"; the lists there "were
from my initial experiment MVP version of the app".

## How it was measured
- **One trade for every list**, so only the list differs: over the prior day's high within 5 sessions of being listed, stop at that day's low, out on a close
  under the 50-day; a day touching entry and stop counts as stopped; 0.02 ATR slippage a side. Stock above its 50-day at the signal.
- **Every listed night is a signal.** "Same night" = the list's R less the average of all radar stocks ($20M+ a day) signalled that night. This is the fair comparison.
- "One at a time" = one open trade per stock and list, as an account would hold it. Each list's trades then fall on different nights, so it is a yardstick for the R, not for the gap. A
  first version compared those and made Picks look 0.17R worse than the market in 2026; the reviewer caught it, and it was the counting.
- **Rebuilt buckets, 2018–26:** the selector's rules on industry returns rebuilt from prices (`analyze_picks_sources.proxy_selection`: rotation 14, leaders 7,
  all green 4 industries), stocks within 20% of their 52-week closing high. Finviz's own group numbers only start in June 2026.
- **Real Picks:** `data/picks/history`, 2026-06-25 to 2026-12-22, 102 nights, by the bucket that picked each stock.

## 2018 to 2026
| List | Signals | R a trade | Same night's stocks | 2018-21 / 2022-26 | Years ahead of any stock | One at a time | Stocks a night |
|---|---|---|---|---|---|---|---|
| Back over the 30-week, RS 75+ | 1,877 | **+0.56R** | **+0.42** | +0.87 / +0.39 | 7 of 9 | +0.56R | 1 new |
| Ex-leader over its 200-day | 855 | **+0.35R** | **+0.38** | +0.71 / +0.19 | 4 of 9 | +0.35R | 1 new in 2 nights |
| Broke a resisting 50-day, RS 60+ | 3,039 | **+0.34R** | **+0.27** | +0.42 / +0.29 | 8 of 9 | +0.32R | 1 new |
| Top 30 by RS | 64,375 | **+0.11R** | **+0.17** | +0.20 / +0.04 | 6 of 9 | +0.18R | 30 |
| RS 90+ | 219,369 | +0.03R | +0.09 | +0.05 / +0.01 | 7 of 9 | +0.08R | 125 |
| Any radar stock | 1,539,370 | −0.07R | | −0.03 / −0.10 | | +0.01R | 1,320 |
| … within 20% of its high | 1,218,905 | −0.08R | 0.00 | −0.06 / −0.10 | 4 of 9 | 0.00R | 834 |
| Industry buckets, all three | 261,648 | **−0.13R** | **−0.02** | −0.18 / −0.09 | 3 of 9 | −0.04R | 146 |
| … rotation | 99,905 | −0.09R | +0.01 | −0.13 / −0.06 | 4 of 9 | −0.07R | 61 |
| … leaders | 104,565 | −0.17R | −0.07 | −0.26 / −0.13 | 2 of 9 | −0.07R | 54 |
| … all green | 58,315 | −0.15R | −0.05 | −0.21 / −0.12 | 3 of 9 | −0.08R | 29 |
| … all three, RS 90+ only | 61,686 | −0.07R | +0.02 | −0.11 / −0.06 | 5 of 9 | +0.03R | 30 |

Ex-leaders read +0.35R here and +0.25R (1,077 trades) on their card: this trade waits 5 sessions, not 20, and needs a close above the 50-day.

## The real Picks, June 25 to December 22, 2026
| List | Signals | R a trade | Same night's stocks | Won |
|---|---|---|---|---|
| All picks | 16,921 | −0.54R | −0.03 | 13% |
| Focus list, first 100 | 6,823 | −0.50R | −0.01 | 14% |
| leaders | 10,111 | −0.55R | −0.02 | 12% |
| accel | 3,393 | −0.57R | −0.07 | 11% |
| emerging | 3,096 | −0.58R | −0.05 | 13% |
| all_green | 2,903 | −0.65R | −0.14 | 11% |
| rs_new_high | 2,214 | −0.51R | +0.02 | 12% |
| rotation (since Dec 2) | 917 | −0.11R | +0.16 | 35% |
| top_rs (since Dec 16) | 72 | −0.27R | −0.28 | 29% |
| *Any radar stock* | 83,124 | −0.50R | | 15% |
| *Top 30 by RS* | 2,847 | −0.51R | −0.02 | 13% |
| *Broke a resisting 50-day* | 225 | −0.43R | +0.02 | 13% |
| *Back over the 30-week* | 85 | −0.29R | +0.15 | 21% |
| *Ex-leader over its 200-day* | 68 | −0.48R | +0.07 | 21% |

- Breakouts failed across the board, whatever the list. The case for the tested lists rests on the nine years.
- rotation and top_rs have only a few weeks, with many trades still open at the last price. Rotation's start is the best of the real buckets; its nine years are level with any stock.
- The Focus score sorted very little: −0.50R for its first 100, −0.54R for all picks.
- 119 picked tickers (3% of rows) had no saved prices and are left out.

## Why it makes sense
- **An industry's strength says little about the stock.** The buckets take every large stock in a chosen industry, so most names are along for the ride, and by the time an
  industry ranks at the top on 1 to 6 months many are far from a fresh entry.
- **The tested lists name a stock on the day something changed**: an average that had held it down gave way, or a leader's correction ended. That is where a stop can be close
  and the move is still ahead.
- Strength inside the buckets isn't enough either: their RS 90+ names were +0.02R better than the same night's stocks, RS 90+ anywhere +0.09R.

## Limits
- Today's stocks only, so every R reads too high; the gap between lists is the read.
- The tested lists were found on these same ten years, the buckets weren't. The Top 30 by RS is the fairest rival, being a plain rule, and it is ahead as well.
- The buckets were built to say where money is moving, and this only tests them as places to buy. Rotation as an industry read is a separate question.
- The rebuilt buckets are close to the selector, not the selector itself. On the six real months they lost about the same: −0.56R rebuilt, −0.54R real.

## Rerun
```
python3 scripts/analyze_picks_buckets.py real DIR     # ~1 minute; DIR = 10-year Yahoo charts, built as in weekly-character-study-2026-12.md § Rerun
python3 scripts/analyze_picks_buckets.py long DIR     # ~2 minutes
```
Check figures: `long` prints Top 30 RS 64,375 signals at +0.11R; `real` prints all picks 16,921 at −0.54R. The reviewer's own rerun of every signal gave the same.

## Where each finding goes
| Finding | Result | Verdict | Where in the app | Told the owner |
|---|---|---|---|---|
| Industry buckets as a place to buy | −0.02R against the same night's stocks (2018–26); real Picks −0.03R | no better than any stock | moved to Legacy → Old picks (owner yes 2026-12-29); nothing else reads them | chat 2026-12-29 |
| Tested lists with the same trade | +0.17R to +0.42R better than the same night's stocks | ahead in both halves | Picks is now built from them (selector v10); also on Today, Tested entries, Leaders, Lookup | chat 2026-12-29 |
| Focus score | first 100 −0.50R vs all picks −0.54R | sorts nothing here, six months only | none | chat 2026-12-29 |
