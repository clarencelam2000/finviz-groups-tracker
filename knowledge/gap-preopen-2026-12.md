# Can the gap trade's names be known before the open? (GAP-PREOPEN, 2026-12-30)

**Short answer: mostly, yes, and five minutes late is still on time.** A stock trading over its prior day's high at 9:20 New York time opened over it **70%** of the time, and **81%** when it was half a percent or more over.
For calm names, which the alert sends, it was 64% and 75%. On any day 17% of these stocks opened over their prior high.
Paying the 9:35 price instead of the open cost **0.02R** more on average, and nothing for the typical trade.

The gap trade is bought at the open, stop at the prior low. The app named the stocks the evening before, but which of them would really open over was only visible to someone watching at 9:30. So the 🔔 on Today's gap card now sends two
more pushes: at 9:20 the names already over their prior high, at 9:35 the names that opened over it. No owner words asked for this study; it is our next step on `GAP-NEAR-PUSH`.

**What this sample can and can't say.** 155 of tonight's stronger stocks (RS 90+, $20M+ a day, over their 50-day), 45 sessions, Oct 26 to Dec 29, 2026: Yahoo keeps 5-minute bars with pre-market for about 60 days. Each number compares
a stock with itself minutes apart, so the short and mostly weak stretch matters less than it would for returns. It says nothing about whether the trade pays; that is `gap-filters-2026-12.md`.

## Before the open

| Price read at | Over the prior high | Opened over it | When 0.5%+ over | Share of all opens over it caught |
|---|---|---|---|---|
| 8:00 | 842 | 67% | 77% | 48% |
| 9:00 | 944 | 70% | 81% | 56% |
| 9:15 | 996 | 70% | 82% | 59% |
| **9:20** | 1,002 | **70%** | **81%** | **59%** |
| 9:25 | 1,011 | 70% | 80% | 60% |

Waiting from 9:00 to 9:25 adds almost nothing, so 9:20 is late enough to be right and early enough to place an order. Calm stocks (ATR up to 4% of price): 64%, or 75% when half a percent over, 49% caught; bigger movers 72%, 83%, 65%.
First half of the days 74%, second half 66%. The four in ten it misses are why there is a second push at 9:35.

## At 9:35 instead of the open

| Opens over the prior high | Trades | Average extra paid, in R | Typical | Middle 80% | Stopped by 9:35 | Back under the prior high by 9:35 |
|---|---|---|---|---|---|---|
| All | 1,177 | +0.02R | 0.00R | −0.29 to +0.32R | 0.5% | 22% |
| Calm | 421 | +0.03R | +0.02R | −0.31 to +0.34R | 0.7% | 23% |
| Bigger movers | 756 | +0.01R | 0.00R | −0.28 to +0.31R | 0.4% | 22% |

R = the open to the prior low. Both halves agree (+0.015, +0.025R). Against the calm names' +0.99R a trade in the zone, that is small. The logic: on these leaders the first five minutes go either way about equally, so there is no rush premium to lose.
Not tested: whether being back under the prior high at 9:35 says anything about the trade. Sixty days of bars can't answer it.

## Where each finding goes

| Finding | Result vs baseline | Bar | Where it goes | Told the owner |
|---|---|---|---|---|
| A 9:20 price over the high mostly becomes an open over it | 70%, 81% when 0.5%+ over (calm 64%, 75%); 17% on any day | A mechanical fact, not a trading result | 9:20 push; Guide, Gap trade | yes |
| 9:35 costs almost nothing | +0.02R on average, 0.00R typical (calm +0.03R) | Same | 9:35 push; one sentence on Today's gap card | yes |

## Surface check

| | |
|---|---|
| Evident? | The bell on Today's gap card says what it sends: evening, before and at the open (no clock times: the owner's phone is on Pacific time) |
| Pitched? | Each push names the stock, its price, the prior high it is over and the prior low (the tested stop) |
| Better or earlier? | Ten minutes before the open instead of after it |
| Where the stock is? | The push opens Today, on the gap card; live prices are on Watchlist → Picks live |
| Lives on? | `gap_checks.csv` and the `gp` edge log every name and trade already; the worker logs each push's counts, and a check that fails sends a push saying so |
| Delight? | The app is closed and the phone still tells you what is about to open over |

## Rerun

```bash
python3 scripts/analyze_premarket_open.py --cache /tmp/pre5     # about 155 Yahoo calls, one a second; prints and writes knowledge/gap_preopen/results.json
```

Check figure (2026-12-30): `reads.all["9:20"]` 1,002 over, 0.697 opened over; `at_935.all` n 1,177, mean 0.02. Yahoo drops old days, so a later run reads other sessions. Half days end at 1 pm (`HALF_DAYS`; the review caught after-hours trades leaking into them).
Definitions: pre-market price = the last finished 5-minute bar's close by that minute; open = the 9:30 bar's open; days next to a missing session and stocks with a split are dropped. **Gaps:** tonight's leaders, not the lists of those evenings; no slippage in either price.
