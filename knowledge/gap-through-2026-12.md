# Opening over the prior day's high (GAP-THROUGH, 2026-12-29)

> **Corrected 2026-12-30 on companies as they were (`live-labels-2026-12.md`):** +0.12R over all opens, not +0.25R, and not at every gap size. What decides it is the distance from the 50-day: within 2 ATR +0.22R (+0.26R in 2008–17),
> further above +0.05R (−0.01R). The app shows those numbers. The tables below are today's companies.

**Short answer.** The app used to say of a stock that opened over the prior day's high: "Gapped through, don't chase: entry here has poor R vs the planned stop." On the Top 30 by RS since 2018
that isn't what happened. Bought at the open with the stop at the prior day's low, those trades made **+0.25R** each (6,456 trades), and made money at **every gap size**, +0.18R to +0.40R. The label
and the sentence are gone. The study does **not** show that gaps beat breaks during the day: those made +0.14R to +0.33R, depending on something daily bars can't tell us.

Owner's words that started it: "gapped through don't chase" "isn't really true or a cut and dry line and goes into blanket statement territory that I dislike".

## What was run

- **Trades:** the 20,822 prior-day-high breaks already saved in `knowledge/entries_exits/top30_trades.csv.gz` (Top 30 by the prior close's RS, 2018–26). Entry at the open when it opened over the high,
  else at the high. Stop at the prior day's low, 0.02 ATR a side for slippage, no floor on the stop width. A wide gap's bigger risk is therefore already in its R.
- **Split:** where the stock opened against the prior high, in ATRs, in round steps picked before looking.
- **Exits:** the first close back under the 50-day (the numbers in the app), and the app's own exits. Both agree on the gaps.
- **Full tables:** `knowledge/entries_exits/gap_through.md` (Top 30, Top 10, both exits, years, the entry day's close).

## Results (Top 30, 50-day exit)

| Where it opened | Trades | R a trade | Win % | Avg win | Avg loss | 10R+ | Stop, ATR | 2018–21 | 2022–26 |
|---|---|---|---|---|---|---|---|---|---|
| Broke it during the day | 14,366 | +0.14 to +0.33 | 17 | +5.9 | −1.03 | 2.7% | 0.84 | +0.23 | +0.07 |
| 0–0.1 ATR over | 2,478 | +0.21 | 20 | +5.3 | −1.03 | 2.7% | 0.86 | +0.20 | +0.22 |
| 0.1–0.25 | 2,054 | +0.30 | 21 | +5.4 | −1.02 | 3.2% | 1.00 | +0.48 | +0.17 |
| 0.25–0.5 | 1,241 | +0.21 | 22 | +4.6 | −1.00 | 3.2% | 1.20 | +0.39 | +0.11 |
| 0.5–1 | 444 | +0.40 | 26 | +4.3 | −0.99 | 3.2% | 1.51 | +0.89 | +0.16 |
| 1+ ATR over | 239 | +0.18 | 34 | +2.1 | −0.84 | 1.3% | 2.53 | +0.22 | +0.15 |
| **All that opened over** | 6,456 | **+0.25** | 21 | +4.9 | −1.01 | 2.9% | 1.04 | +0.36 | +0.17 |

(The other columns in the first row count a day that touched both the entry and the stop as stopped.)

**Why the comparison with breaks during the day stays open.** On 20% of those breaks the same day also touched the prior day's low, and daily bars don't say which came first. Counted as stopped,
the group makes +0.14R; the other order, +0.33R. The truth is between. A stock bought at the open has no such doubt: its low always came after. On the Top 10 by RS the gaps made +0.34R against
+0.36R to +0.59R. So "gaps are poor R" is wrong, and "gaps are better" isn't shown.

**By year** (app exits): opened over was ahead of the lower count for breaks during the day in 8 of 9 years, and lost in 2018, 2021, 2022 and 2026, the same years the others lost.

**The concept.** A gap over the high is demand that couldn't wait. It costs a wider stop (1.04 ATR against 0.84), and it pays that back by failing less: the bigger the gap, the more often the day
still closed over the prior high (51%, 60%, 67%, 80%, 91% from the smallest gap to the largest, 50% for breaks during the day). At an ATR or more the winners are smaller in R
(+2.1R against about +5R) because the stop is so far away, but more of them win (34%).

**One limit:** the list is built from companies that still trade today, which lifts every row.

## What changed in the app

- "Gapped through" is now "Opened over", in the same green as "Over prior high"; "chase risk", "caution" and "ok to act" are gone. The owner's own 0.6 / 1.0 ATR colours stay.
- Watchlist → Picks live: an open row of a stock that opened over its high shows the tested numbers, both sides (`GAP_TESTED`).
- One number in the app was mixed before release (0.38 from the app's exits beside 50-day numbers); all are the 50-day exit.

## Follow-ups (2026-12-30)

**Live record (GAP-LIVE-EDGE).** The trade is now one of Live edges (`gp` in `edge_board.py`): every Top 30 name within 4 ATR of its 50-day waits for the next open, and one that opens over the prior high is
bought there. Under the board's rule of one trade a stock at a time, the ten-year replay made **+0.31R over 2,692 trades**, 23% won, +0.32R in 2018–21 and +0.30R in 2022–26; it lost in 2021, 2022 and 2026.
Every signal counted, the replay makes +0.27R on the same 6,456 trades (the table above says +0.25R: the board exits on the first close under the 50-day and charges slippage slightly differently).
The study dropped names over 4 ATR above the 50-day before taking 30; the live list drops them after, so it is a little shorter.

**Which came first on the unclear days (GAP-ORDER), a small note.** 5-minute bars since September 11, 2026: 127 of 499 breaks during the day touched both prices, 101 could be read. 50 hit the stop after the break,
49 dipped first and then broke out, 2 did both in one bar. So about half and half, which puts breaks during the day somewhere inside the range above, not at either end. The owner (2026-12-30): *"just treat as a small
finding and pls do not use these three months as some big datapoint or jump to conclusions"*. It is one weak market, so no R is quoted from it and nothing in the app changed.

## Rerun

```bash
python3 scripts/analyze_gap_through.py --cache exports/gap_through --fetch     # Yahoo daily bars, about 10 minutes
python3 scripts/analyze_gap_through.py --cache exports/gap_through --md knowledge/entries_exits/gap_through.md
python3 scripts/edge_board_replay.py --only gp exports/gap_through               # the edge on today's companies; overwrites the dated yardstick, so run --dated-gaps after it
git fetch origin bars:refs/remotes/origin/bars && python3 scripts/analyze_gap_order.py --cache exports/gap_through
```

Check figure (first line of the output): matched 20,822 of 20,822 trades; opened over the high 6,456, +0.247R; broke it in the day 14,366, +0.099R (app exits). No subagent was used.
Not run: a market split, hourly bars, lists other than the Top 30 and Top 10.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Opening over the prior high isn't poor R | +0.25R, +0.18 to +0.40R at every size; breaks during the day +0.14 to +0.33R | Passed: both eras, both exits, each size. Not run: market split, other lists | Picks live, an open row that opened over (`GAP_TESTED`) | 2026-12-29, chat |
| The bigger the gap, the more often the day closes over the prior high | 51% to 91%, steps up at each size; 50% for breaks during the day | Passed: climbs in every step. Close minus entry is about zero, so it isn't a day trade | This doc; the R line above already carries the decision | 2026-12-29, chat |
| Gaps against breaks during the day | +0.25R against +0.14 to +0.33R | Open: 20% of the day breaks have an unknown order; about half stopped first on 101 of them (Sep–Dec 2026, small) | This doc only | 2026-12-30, chat |
