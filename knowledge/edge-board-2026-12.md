# Live edges in one list, and their live record (EDGE-BOARD, 2026-12-25)

**In one line:** every tested edge the radar finds now sits in one list on Today with the price its tested entry hangs on,
and every signal is logged the evening it fires and scored by the same rules that were run over ten years.

The owner (2026-12-24): "hidden alpha (that doesn't prompt me to act or help me make better or earlier decisions) is no
alpha". The edges were on six separate cards, and nothing logged most of them as they fired. All choices below are **ours**.

## What was built

- `scripts/edge_board.py`, nightly right after the radar: tonight's rows, the append-only log, the results, the scoreboard.
- `scripts/edge_board_replay.py`: the **same trade function** and the same one-trade-at-a-time rule over ten years
  (2018–Dec 18, 2026; early leaders from 2020). Writes `knowledge/edge_board/backtest.json`.
- `scripts/edge_board_overlap.py`: do stocks on two lists do better than stocks on one?
- Today → Live edges (`edgeBoardHtml`) and its live record (`edgeScoreHtml`).

## Does the replay give each study's own number?

Every signal counted, as the studies did. R = profit or loss divided by the first risk, after 0.02 ATR of slippage a side.

| Edge | Tested entry and stop | Study | Replay, every signal | Replay, one trade at a time (the live record's yardstick) | Before 2022 / since |
|---|---|---|---|---|---|
| RS Top 30, best boxes: undercut | close back over the line, stop at the day's low | +1.28R (three boxes' average) | +1.28R (2,993) | +0.82R (1,210), 12% won | +0.74 / +0.87 |
| RS Top 30, best boxes: break | prior day's high, stop at the prior low | +0.62R (same) | +0.62R (5,390) | +0.52R (1,299), 19% won | +0.33 / +0.67 |
| Early leaders, 5–6 points | next prior-day-high break, 0.1 ATR under the day's low | +0.99R (weekly sample) | +1.03R (18,097) | +0.74R (5,371), 18% won | +1.05 / +0.63 |
| Leader pullback, 3+ green flags | first dip under a prior low that trades back | +0.80R | +0.80R (2,521) | +0.81R (2,375), 32% won | +1.24 / +0.61 |
| Leader pullback, health +3 | the same dip, next session | +1.09R | +1.12R (8,222) | +0.99R (3,405), 17% won | +1.48 / +0.78 |
| Rested leg | close back over the line, stop at the low | +3.27R (522) | +2.96R (497) | +1.90R (326), 16% won | +3.24 / +1.11 |
| Ex-leader back over the 200-day | next prior-day-high break, prior low | +0.32R | +0.32R (1,071) | +0.32R (1,070), 24% won | +0.76 / +0.13 |
| Off the RS Top 30, coming back | the close back over the average | +0.25R | +0.25R (10,022) | +0.20R (7,408), 23% won | +0.38 / +0.05 |
| Industry take-off, top 3 | next prior-day-high break | −0.12R | −0.12R (687) | −0.12R (686), 16% won | −0.15 / −0.10 |

They agree, so the live log is scored by the rules that made the published numbers. One trade at a time is lower where a
stock stays on a list for days (early leaders, the Top 30 boxes): counting every evening counts the same big winner many
times. An account can only hold it once, so that is the fair yardstick for a live record.

## Why live trades are compared at the same age

These edges lose small and often and win rarely and big: 12–32% won, winners +5R to +18R. In the first weeks the losers
have already been stopped out and the big winners are still small, so a young record always looks poor beside a ten-year
average. The replay keeps each trade's R at 13 ages (0 to 250 sessions after the fill). The scoreboard reads the ten-year
trades at the ages the live trades are now, and draws 4,000 sets of the same size for the "usually" range (the middle 80%).
Under 30 trades it says the record is too young to judge.

## Found along the way

**Industry take-offs are a list, not an entry.** The top three names of an industry that just entered the top 10% by 200-day
trend lost on the next break (−0.12R), on a 1 ATR stop (−0.11R) and at the next open (−0.04R). Bought at the close with a
prior-day-low stop they show +0.81R, but one trade (AXTI, +444R) makes it: −0.44R without the best three. Held 126 sessions
they rose 9.9% against 6.8% for the same industries' other names (`knowledge/edge_board/takeoffs_out.txt`). So the group is worth knowing and the tight-stop entry isn't the way
in. They are logged and scored, and left off the entry list.

**A stock on two lists did better on the pullback and early-leader entries** (a lead, not in the app as a result yet).
`knowledge/edge_board/overlap_out.txt`:

| Entry | On one list | On two or more | Without its best stock | Ahead |
|---|---|---|---|---|
| Early leaders | +1.00R (15,209) | +1.68R (1,315) | +1.08R | 5 of 7 years |
| Leader pullback, health +3 | +1.05R (7,497) | +1.86R (725) | +1.34R | 5 of 9 |
| Leader pullback, 3+ flags | +0.68R (2,414) | +3.56R (107) | +1.43R | 5 of 9 |
| Top 30 best boxes, undercut | +0.98R (2,041) | +1.91R (952) | +1.56R | 5 of 9 |
| Top 30 best boxes, break | +0.64R (3,477) | +0.57R (1,913) | +0.47R | 4 of 9 |
| Off the Top 30, coming back | +0.28R (6,699) | +0.18R (3,323) | +0.13R | 5 of 9 |
| Ex-leader back over the 200-day | +0.36R (954) | +0.02R (117) | −0.11R | 2 of 8 |

Why it could be real: the lists read different things (relative strength, the group, the health of the pullback), and a
stock being bought for more than one reason has more buyers under it on a dip. It helps on dips and early names and does
nothing on breakouts, which are crowded already. What holds it back: the Top 30 undercut gap flips after 2022 (+1.54R on one list,
+1.31R on two), every signal is counted so neighbouring evenings overlap, and the 3+ flag line rests on 107 trades. Today's section
names the stocks that are on more than one list and states no result. Next step: sprint EDGE-OVERLAP.

## The live record

- **Signal log** `data/themes/edge_signals.csv`: date, edge, ticker, tag, close, the price the entry hangs on. Append-only.
  Nightly lists log a name when nothing is waiting or open for that edge; dated signals (a 15% break, a 200-day close, a
  take-off) are caught up to the last stored board.
- **Results** `data/themes/edge_trades.csv`: one row once a signal is over (closed, or its window passed with no entry).
- Live from signals dated Dec 18, 2026, the panel's last day: nothing after it was seen by any study.
- The trade is read from the bars by date, not from logged prices, so a later split can't break it.
- A name whose bars disappear is counted as lost, not dropped.

## Limits

Today's member lists, so stocks that died are missing from the ten years (every number is an upper bound). The early-leader
cuts were fitted on 2018–25. Rested legs come from the Lab's saved trades, and the card's own quiet / heavy split isn't scored apart.
Fills are at the tested price with 0.02 ATR of slippage; a real fill on a gap can be worse.

## Rerun

```
python3 scripts/edge_board_replay.py                                             # ~30 s on 4 cores; needs the leader-greens panel (LG_ROOT)
python3 scripts/edge_board_overlap.py | tee knowledge/edge_board/overlap_out.txt   # ~30 s
python3 scripts/edge_board_takeoffs.py | tee knowledge/edge_board/takeoffs_out.txt   # ~10 s
python3 scripts/edge_board.py --bars-cache /tmp/bars2y --dry-run                 # tonight's board, nothing written
python3 -m pytest tests/test_edge_board.py tests/test_pwa_edge_board.py
```
Data: `/mnt/project-files/leader-greens/` in the quant-3 channel; how to refetch it is in `knowledge/findings-index.md` § Data.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Checks | Where it goes | Told the owner |
|---|---|---|---|---|
| All tested edges in one list with entry prices | each edge's own numbers | replay equals each study | Today → Live edges | this session's report |
| Live results beside the backtest at the same age | 10-year replay, one trade at a time | engine tests against both study engines | Today → Live edges → Live record | this session's report |
| Industry take-off names lose on tight-stop entries | −0.12R; +0.81R at the close is one trade | four entries tried | Scoreboard line, not on the entry list; already on Themes → Ranks | this session's report |
| Stocks on two lists did better on dips and early names | +1.68R vs +1.00R, +1.86R vs +1.05R | both halves on early leaders and health +3; without the best stock; not run: one trade at a time, dose, an account | Names shown on Today with no result; sprint EDGE-OVERLAP | this session's report |
