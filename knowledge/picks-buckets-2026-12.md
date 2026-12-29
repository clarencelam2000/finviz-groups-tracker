# Do the nightly Picks buckets earn their place? (PICKS-FROM-LISTS, 2026-12-29)

**No. Since 2018 the industry buckets made −0.04R a trade, under the +0.01R of any liquid radar stock. The tested lists made +0.18R to +0.56R with the same
trade.** In the six months of real Picks (June to December 2026) every list lost, and Picks lost more: −0.50R a trade against −0.30R for any radar stock.

Owner, 2026-12-29: "I'm using that tab less and less and only for the watchlist nowadays instead of the legacy stuff in Picks / Mornings"; the lists there "were
from my initial experiment MVP version of the app".

## How it was measured
- **One trade for every list**, so only the list differs: over the prior day's high within 5 sessions of being listed, stop at that day's low, out on a close
  under the 50-day; a day touching entry and stop counts as stopped; 0.02 ATR slippage a side. Stock above its 50-day at the signal.
- One open trade per stock and list. Beside each: the same trade in any radar stock that trades $20M+ a day.
- **Rebuilt buckets, 2018–26:** the selector's rules on industry returns rebuilt from prices (`analyze_picks_sources.proxy_selection`: rotation 14, leaders 7,
  all green 4 industries), stocks within 20% of their 52-week closing high. Finviz's own group numbers only start in June 2026.
- **Real Picks:** `data/picks/history`, 2026-06-25 to 2026-12-22, 102 nights, by the bucket that picked each stock.

## 2018 to 2026
| List | Trades | R a trade | Same day's stocks | 2018-21 / 2022-26 | Years ahead of any stock | Stocks a night |
|---|---|---|---|---|---|---|
| Back over the 30-week, RS 75+ | 1,876 | **+0.56R** | +0.42 | +0.87 / +0.39 | 6 of 9 | 1 new |
| Ex-leader over its 200-day | 855 | **+0.35R** | +0.38 | +0.71 / +0.19 | 4 of 9 | under 1 new |
| Broke a resisting 50-day, RS 60+ | 2,986 | **+0.32R** | +0.19 | +0.38 / +0.29 | 6 of 9 | 1 new |
| Top 30 by RS | 6,109 | **+0.18R** | +0.12 | +0.23 / +0.14 | 7 of 9 | 30 |
| RS 90+ | 17,866 | +0.08R | +0.06 | +0.10 / +0.06 | 6 of 9 | 125 |
| Any radar stock | 115,882 | +0.01R | | +0.08 / −0.03 | | 1,320 |
| Industry buckets, all three | 42,702 | **−0.04R** | −0.01 | −0.05 / −0.04 | 3 of 9 | 146 |
| … rotation | 22,226 | −0.07R | −0.04 | −0.06 / −0.08 | 4 of 9 | 61 |
| … leaders | 15,285 | −0.07R | −0.03 | −0.15 / −0.03 | 1 of 9 | 54 |
| … all green | 13,326 | −0.08R | −0.07 | −0.10 / −0.07 | 1 of 9 | 29 |
| … all three, RS 90+ only | 8,800 | +0.03R | +0.06 | +0.01 / +0.05 | 5 of 9 | 30 |

"Same day's stocks" = the list's R less the average of any radar stock signalled that day.

## The real Picks, June 25 to December 22, 2026
| List | Trades | R a trade | Same day's stocks | Won |
|---|---|---|---|---|
| All picks | 3,848 | −0.50R | −0.17 | 15% |
| Focus list, first 100 | 2,180 | −0.48R | −0.17 | 15% |
| leaders | 2,225 | −0.55R | −0.24 | 12% |
| accel | 1,529 | −0.56R | −0.20 | 12% |
| emerging | 1,236 | −0.50R | −0.18 | 15% |
| rs_new_high | 1,195 | −0.53R | −0.15 | 12% |
| all_green | 1,081 | −0.56R | −0.15 | 14% |
| rotation (since Dec 2) | 370 | −0.27R | +0.06 | 29% |
| top_rs (since Dec 16) | 36 | −0.15R | −0.16 | 42% |
| *Any radar stock* | 9,534 | −0.30R | | 20% |
| *Top 30 by RS* | 436 | −0.56R | −0.24 | 15% |
| *Broke a resisting 50-day* | 223 | −0.43R | −0.13 | 13% |
| *Back over the 30-week* | 85 | −0.29R | +0.07 | 21% |
| *Ex-leader over its 200-day* | 68 | −0.48R | −0.08 | 21% |

- **These six months can't tell the lists apart in the tested lists' favour.** Breakouts failed across the board and the strongest stocks lost most. The case rests on the
  nine years, where the tested lists were ahead in both halves.
- rotation and top_rs have only a few weeks, with many trades still open at the last price.
- The Focus score didn't help: its first 100 did as well as all picks.

## Why it makes sense
- **An industry's strength says little about the stock.** The buckets take every large stock in a chosen industry, so most names are along for the ride, and by the time an
  industry ranks at the top on 1 to 6 months many are far from a fresh entry.
- **The tested lists name a stock on the day something changed**: an average that had held it down gave way, or a leader's correction ended. That is where a stop can be close
  and the move is still ahead.
- Strength inside the buckets isn't enough either: their RS 90+ names made +0.03R.

## Limits
- Today's stocks only, so every R reads too high; the gap between lists is the read.
- The tested lists were found on these same ten years, the buckets weren't. The Top 30 by RS is the fairest rival, being a plain rule, and it is ahead as well.
- The buckets were built to say where money is moving, and this only tests them as places to buy. Rotation as an industry read is a separate question.
- The rebuilt buckets are close to the selector, not the selector itself. On the six real months they lost about the same: −0.46R rebuilt, −0.50R real.

## Rerun
```
python3 scripts/analyze_picks_buckets.py real DIR     # ~1 minute; DIR = 10-year Yahoo charts, built as in weekly-character-study-2026-12.md § Rerun
python3 scripts/analyze_picks_buckets.py long DIR     # ~2 minutes
```
Check figures: `long` prints Top 30 RS 6,109 trades at +0.18R; `real` prints all picks 3,848 at −0.50R. No subagent work.

## Where each finding goes
| Finding | Result | Verdict | Where in the app | Told the owner |
|---|---|---|---|---|
| Industry buckets as a place to buy | −0.04R vs +0.01R any stock (2018–26); real Picks −0.50R vs −0.30R | don't earn their place | nothing yet: replacing them changes what is collected each night, the owner's call (PICKS-FROM-LISTS) | chat 2026-12-29 |
| Tested lists with the same trade | +0.18R to +0.56R | ahead in both halves | already on Today, Tested entries, Leaders, Lookup | chat 2026-12-29 |
| Focus score | first 100 −0.48R vs all picks −0.50R | sorts nothing here, six months only | none | chat 2026-12-29 |
