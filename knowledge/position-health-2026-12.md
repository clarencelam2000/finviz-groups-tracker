# The leader-health score on a stock you hold (POSITIONS-HEALTH, 2026-12-25)

**In one line:** once a held leader is 15% off its peak, tonight's score sorts what comes next; a one-day change in it doesn't,
and in an ordinary open trade the score says little. So the Positions card shows it only in a pullback. All choices are **ours**.

The score (−2 to +3, `leader_health.lh_score`) was built on entries. A holder asks another question: is this pullback one to sit
through? So this measures what a holder gets from here: the next 63 sessions against SPY, and a close over the old peak within 120.

## A. Inside a leader's 15% pullback (384,052 sessions, 2018–26)

| Score | New high within 120 | Next 63 sessions vs SPY, average | Typical (median) | 2018–21 / 2022–26 |
|---|---|---|---|---|
| +3 | 76% | +5.9 points | −1.1 | +6.9 / +5.5 |
| +2 | 66% | +3.9 | −2.3 | +7.9 / +1.5 |
| +1 | 56% | +3.7 | −1.2 | +5.1 / +3.0 |
| 0 | 49% | +1.4 | −1.8 | +1.6 / +1.3 |
| −1 | 33% | +1.2 | −1.8 | +1.7 / +0.8 |
| −2 | 18% | +0.9 | −1.5 | +1.7 / +0.5 |

**The case for it.** It climbs at every step, in both halves, and +2/+3 beat −1/−2 in 8 of 9 years (2023 was −0.2). The score
asks whether the damage has spread: the long trend, the group around it, the 50-day. When those still stand, a 15% drop in a
leader is usually profit-taking inside a run. When the 200-day is gone and RS is under 80, buyers have left for something else.

**What to hold against it.** The gap is in the big winners: the typical stock trailed SPY by 1 to 2 points at every level. 2020 and
2025 carry much of it. The new-high rate partly says the obvious (a stock above its 50-day is closer to its peak). Sessions
overlap, and stocks that died are missing.

**A one-day change adds nothing useful.** Stocks that had just dropped to a level did as well or better than ones already there
(+2 after a drop +6.3 points, unchanged +3.7; 0 after a drop +3.1, unchanged +1.1), and ones that had just risen were mixed
(+2 +4.5, +1 +2.2). A drop from +3 to +2 isn't an alarm. The card shows the last close's score and these numbers beside it.

## B. In an ordinary open trade

RS Top 30 trades sit at +2 or +3 on 99% of their days, because the exit is the 50-day, so the score has nothing to sort
(breaks: +3.1% to the exit at +2, +2.5% at +3). Early leaders climb with it (+0.2% at −2 to +7.1% at +3), but high beat low in only 4 of 7
years. The daily change says nothing in either. **Not shown there**; a bare score would be a number with no use.

## Rerun

`python3 scripts/leader_greens/position_health.py | tee knowledge/leader_greens/position_health_out.txt` (~1 min; the leader-greens
panel, `LG_ROOT`). Numbers for the app: `knowledge/leader_greens/position_health.json` = `POSITION_HEALTH`.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Health level sorts a held leader's pullback | +3: +5.9 points vs SPY over 63 sessions, 76% new high; −2: +0.9, 18% | climbs at each level, both halves, 8 of 9 years; medians flat; not run: exit rules by score | Positions card, only in a 15% pullback | this session's report |
| A one-day change in the score adds nothing | after a drop +6.3 vs +3.7 unchanged (at +2) | every level | Same line, shown beside the change | this session's report |
| In an ordinary open trade the score says little | Top 30: +3.1% at +2, +2.5% at +3 | three entries, by year | Not shown | this session's report |
