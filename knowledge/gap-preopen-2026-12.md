# Can the gap trade's names be known before the open? (GAP-PREOPEN, 2026-12-30)

**Short answer: mostly, yes, and five minutes late is still on time.** A stock trading over its prior day's high at 9:20 New York time opened over it **69%** of the time, and **81%** when it was half a percent or more over.
Paying the 9:35 price instead of the open cost **0.02R** more on average, and nothing for the typical trade.

The gap trade is bought at the open, stop at the prior low. The app named the stocks the evening before, but which of them would really open over was only visible to someone watching at 9:30. So the 🔔 on Today's gap card now sends two
more pushes: at 9:20 the names already over their prior high, at 9:35 the names that opened over it. No owner words asked for this study; it is our next step on `GAP-NEAR-PUSH`.

**What this sample can and can't say.** 154 of tonight's stronger stocks (RS 90+, $20M+ a day, over their 50-day), 45 sessions, Oct 26 to Dec 29, 2026: Yahoo keeps 5-minute bars with pre-market for about 60 days. Each number compares
a stock with itself minutes apart, so the short and mostly weak stretch matters less than it would for returns. It says nothing about whether the trade pays; that is `gap-filters-2026-12.md`.

## Before the open

| Price read at | Over the prior high | Opened over it | When 0.5%+ over | Share of all opens over it caught |
|---|---|---|---|---|
| 8:00 | 830 | 66% | 77% | 47% |
| 9:00 | 930 | 70% | 80% | 56% |
| 9:15 | 979 | 70% | 81% | 59% |
| **9:20** | 984 | **69%** | **81%** | **59%** |
| 9:25 | 993 | 70% | 80% | 60% |

Waiting from 9:00 to 9:25 adds almost nothing, so 9:20 is late enough to be right and early enough to place an order. Calm stocks (ATR up to 4% of price): 64%, or 75% when half a percent over, 49% caught; bigger movers 72%, 83%, 64%.
First half of the days 74%, second half 66%. The four in ten it misses are why there is a second push at 9:35.

## At 9:35 instead of the open

| Opens over the prior high | Trades | Average extra paid, in R | Typical | Middle 80% | Stopped by 9:35 | Back under the prior high by 9:35 |
|---|---|---|---|---|---|---|
| All | 1,159 | +0.02R | 0.00R | −0.29 to +0.32R | 0.5% | 22% |
| Calm | 415 | +0.04R | +0.02R | −0.30 to +0.35R | 0.7% | 22% |
| Bigger movers | 744 | +0.01R | 0.00R | −0.29 to +0.30R | 0.4% | 22% |

R = the open to the prior low. Both halves agree (+0.02, +0.02R). Against the calm names' +0.99R a trade in the zone, that is small. The logic: on these leaders the first five minutes go either way about equally, so there is no rush premium to lose.
Not tested: whether being back under the prior high at 9:35 says anything about the trade. Sixty days of bars can't answer it.

## Where each finding goes

| Finding | Result vs baseline | Bar | Where it goes | Told the owner |
|---|---|---|---|---|
| A 9:20 price over the high mostly becomes an open over it | 69%, 81% when 0.5%+ over | A mechanical fact, not a trading result | 9:20 push; Guide, Gap trade | yes |
| 9:35 costs almost nothing | +0.02R on average, 0.00R typical | Same | 9:35 push; one sentence on Today's gap card | yes |

## Surface check

| | |
|---|---|
| Evident? | The bell on Today's gap card says what it sends: evening, before and at the open (no clock times: the owner's phone is on Pacific time) |
| Pitched? | Each push names the stock, its price, the prior high it is over and the prior low (the tested stop) |
| Better or earlier? | Ten minutes before the open instead of after it |
| Where the stock is? | The push opens Today, on the gap card; live prices are on Watchlist → Picks live |
| Lives on? | `gap_checks.csv` and the `gp` edge log every name and trade already; the worker logs each push's counts |
| Delight? | The app is closed and the phone still tells you what is about to open over |

## Rerun

```bash
python3 scripts/analyze_premarket_open.py --cache /tmp/pre5     # about 155 Yahoo calls, one a second; prints and writes knowledge/gap_preopen/results.json
```

Check figure (2026-12-30): `reads.all["9:20"]` 984 over, 0.693 opened over; `at_935.all` n 1159, mean 0.019. Yahoo drops old days, so a later run reads other sessions. TXG failed to load and is left out.
Definitions: pre-market price = the last finished 5-minute bar's close by that minute; open = the 9:30 bar's open; days next to a missing session and stocks with a split are dropped. **Gaps:** tonight's leaders, not the lists of those evenings; no slippage in either price.
