# Live edges in one list, and their live record (EDGE-BOARD, 2026-12-25)

> **2026-12-31:** the yardstick below was on today's companies. `backtest.json` is now rebuilt on companies as they were (`edge_board_replay.py --dated`): early leaders +0.60R, 3+ flags +0.52R, health +3 +0.79R, Top 30 boxes
> +0.26R undercut / +0.29R break, rested legs +0.18R, ex-leaders +0.13R, off-list +0.08R, take-offs +0.18R. See `rest-takeoff-2026-12.md`.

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
| Ex-leader back over the 200-day | next prior-day-high break, prior low | +0.25R (restated 2026-12-29) | +0.25R (1,077) | +0.25R (1,076), 23% won | +0.61 / +0.09 |
| Off the RS Top 30, coming back | the close back over the average | +0.25R | +0.25R (10,022) | +0.20R (7,408), 23% won | +0.38 / +0.05 |
| Industry take-off, top 3 | next prior-day-high break | −0.12R | −0.12R (687) | −0.12R (686), 16% won | −0.15 / −0.10 |

They agree, so the live log is scored by the rules that made the published numbers. One trade at a time is lower where a
stock stays on a list for days (early leaders, the Top 30 boxes, rested legs): counting every evening counts the same big
winner many times. An account can only hold it once, so that is the fair yardstick for a live record. How each one ends, one
trade at a time:

| Edge | Median sessions held | Won | Average winner | Average loser | Reached 10R+ |
|---|---|---|---|---|---|
| RS Top 30, best boxes: undercut | 2 | 12% | +14.35R | −1.08R | 4.1% |
| RS Top 30, best boxes: break | 5 | 19% | +6.39R | −0.89R | 3.3% |
| Early leaders | 2 | 18% | +8.94R | −1.09R | 4.2% |
| Leader pullback, 3+ green flags | 1 | 32% | +4.77R | −1.01R | 2.9% |
| Leader pullback, health +3 | 2 | 17% | +11.58R | −1.12R | 4.7% |
| Rested leg | 2 | 16% | +17.93R | −1.14R | 5.8% |
| Ex-leader back over the 200-day | 4 | 24% | +4.39R | −0.99R | 2.6% |
| Off the RS Top 30, coming back | 2 | 23% | +3.82R | −0.90R | 2.0% |
| Industry take-off, top 3 | 2 | 16% | +5.06R | −1.13R | 2.5% |

## Why live trades are compared with past records of the same length

These edges lose small and often and win rarely and big, so a young record (quick stop-outs, winners still small) looks poor
beside a finished ten-year average. The trades also come in clusters: a good month for leaders is good for all of them. So
the replay starts a fresh live record on every fifth evening of the past, with the same one-trade-at-a-time rule, and reads
its average R after 1 to 500 sessions. The scoreboard shows what records of tonight's length averaged and the range the
middle 80% fell in. Under 30 trades it gives no verdict.

What that range says about patience (R a trade, middle 80% of past records):

| Edge | After 21 sessions | After 89 | After 250 |
|---|---|---|---|
| RS Top 30, best boxes: undercut | −0.97R to +1.60R | −0.75R to +2.51R | −0.65R to +2.27R |
| RS Top 30, best boxes: break | −0.68R to +1.26R | −0.48R to +1.84R | −0.28R to +1.41R |
| Early leaders | −0.64R to +1.35R | −0.53R to +1.64R | −0.38R to +1.68R |
| Leader pullback, 3+ green flags | −0.55R to +2.54R | −0.27R to +2.12R | +0.15R to +1.67R |
| Leader pullback, health +3 | −0.82R to +2.29R | −0.72R to +2.98R | −0.54R to +2.65R |
| Rested leg | −1.17R to +3.09R | −1.11R to +4.36R | −0.82R to +4.45R |
| Ex-leader back over the 200-day | −0.75R to +0.69R | −0.74R to +0.90R | −0.56R to +1.40R |
| Off the RS Top 30, coming back | −0.55R to +0.70R | −0.31R to +0.87R | −0.20R to +0.70R |
| Industry take-off, top 3 | −1.03R to +1.52R | −0.89R to +0.56R | −0.56R to +0.38R |

Even after a year most of these can sit under zero without anything being broken. Only the 3+ green flag pullback was above zero
in nine of ten one-year records. A first version drew random trades instead of whole stretches of time; the PR #725 review
showed it called 51% of the early leaders' own past records "below usual", so it was replaced before release.

## Found along the way

**Industry take-offs are a list, not an entry.** The top three names of an industry that just entered the top 10% by 200-day
trend lost on the next break (−0.12R), on a 1 ATR stop (−0.11R) and at the next open (−0.04R). Bought at the close with a
prior-day-low stop they show +0.81R, but one trade (AXTI, +444R) makes it: −0.44R without the best three. Held 126 sessions
they rose 9.9% against 6.8% for the same industries' other names (`knowledge/edge_board/takeoffs_out.txt`). So the group is worth knowing and the tight-stop entry isn't the way
in. They are logged and scored, and left off the entry list.

**A stock on two lists did better on leader pullbacks** (a lead, not in the app as a result yet). Health +3 holds best: +1.34R
without its best stock against +1.05R on one list. Early leaders mostly don't: +1.68R falls to +1.08R without WDC, against +1.00R.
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
stock being bought for more than one reason has more buyers under it on a dip. It helps on dips and does
nothing on breakouts, which are crowded already. What holds it back: the Top 30 undercut gap flips after 2022 (+1.54R on one list,
+1.31R on two), every signal is counted so neighbouring evenings overlap, and the 3+ flag line rests on 107 trades. Today's section
names the stocks that are on more than one list and states no result. Next step: sprint EDGE-OVERLAP.

## The live record

- **Signal log** `data/themes/edge_signals.csv`: date, edge, ticker, tag, close, the price the entry hangs on. Append-only.
  Nightly lists log a name when nothing is waiting or open for that edge; dated signals (a 15% break, a 200-day close, a
  take-off) are caught up to the last stored board.
- **Results** `data/themes/edge_trades.csv`: one row once a signal is over (closed, or its window passed with no entry).
- Live from Dec 24, 2026, the first evening the list was made; nothing is back-filled.
- Tonight's list isn't limited by the log: a stock back on a list while its earlier live trade is open is shown, marked, and not logged twice.
- The trade is read from the bars by date, not from logged prices, so a later split can't break it.
- A stock with no new bar for 10 sessions (bought out, delisted) is settled at its last close. One whose bars vanish before
  that is counted as lost and the scoreboard says so.

## Limits

Today's member lists, so stocks that died are missing from the ten years (every number is an upper bound). The early-leader
cuts were fitted on 2018–25. Rested legs come from the Lab's saved trades, and the card's own quiet / heavy split isn't scored apart.
Fills are at the tested price with 0.02 ATR of slippage; a real fill on a gap can be worse.

## The R levels read too high (added after the dated-universe check, 2026-12-25)

Every backtest on this board draws on the names in today's radar, so stocks that were leaders then and later sank are missing. The
early-leaders holding study (pull request 727, `knowledge/early-leaders-hold-2026-12.md`) rebuilt the universe as it was on each date
and found plain Top 30 results 1.5 to 2.5 times too high, and early leaders +0.80R where the card says +0.99R. The section says so in
one line, and a live record under its "usual range" is partly this, not only a fading edge. Ranking one edge over another is hit less
than the level. The rerun on dated names is that study's follow-up; when it lands, `backtest.json` is rebuilt from it and the line goes.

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
| Live results beside past records of the same length | 10-year replay, one trade at a time | engine tests against both study engines; range covers 80% of past records by construction | Today → Live edges → Live record | this session's report |
| Industry take-off names lose on tight-stop entries | −0.12R; +0.81R at the close is one trade | four entries tried | Scoreboard line, not on the entry list; already on Themes → Ranks | this session's report |
| Stocks on two lists did better on leader pullbacks | health +3 +1.86R vs +1.05R; +1.34R without its best stock | both halves; early leaders lean on one stock (+1.08R without WDC vs +1.00R); not run: one trade at a time, by number of lists, an account | Names shown on Today with no result; sprint EDGE-OVERLAP | this session's report |

## 2026-12-30: opens over the prior high joined (GAP-LIVE-EDGE)

`gp`: a Top 30 by RS stock within 4 ATR of its 50-day that opens over the prior day's high, bought at that open, stop at the prior day's low (a touch the same day is a loss), out on the first close under the
50-day. Replay from the gap study's own trades: +0.27R on all 6,456, +0.31R on 2,692 taken one at a time (+0.32R / +0.30R by half). Every name on the list waits for it each evening, so those rows are not listed
(`quiet`): a stock appears the evening it opened over, and Watchlist → Picks live shows the opens as they happen. Its `signals` count in `backtest.json` is entries only.
Study: `gap-through-2026-12.md`; since 2026-12-30 the yardstick is on companies as they were, +0.09R over 3,138 trades (near the 50-day +0.22R, far −0.04R; each signal is tagged `near` / `far`, `GAP_NEAR_ATR`): `live-labels-2026-12.md`. Rerun: `EL=/tmp/el python3 scripts/edge_board_replay.py --dated-gaps`.
