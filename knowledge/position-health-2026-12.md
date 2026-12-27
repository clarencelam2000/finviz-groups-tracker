# The leader-health score on a stock you hold (POSITIONS-HEALTH, 2026-12-25)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

**In one line:** after a held leader drops 15%, tonight's score sorts which ones get back to a new high, at any distance from the
peak; it hardly sorts returns against SPY, and a one-day change in it means nothing. All choices are **ours**.

The score (−2 to +3, `leader_health.lh_score`) was built on entries. A holder asks another question: is this drop one to sit
through? So this measures, for every session from the 15% drop until a new high or 126 sessions (384,052 of them, 2018–26), whether
a new high came within 120 sessions, and the next 63 sessions against SPY.

## New high within 120 sessions, at the same distance from the peak (the app's table)

| Under the old peak | −2 | −1 | 0 | +1 | +2 | +3 | All |
|---|---|---|---|---|---|---|---|
| within 5% | – | – | 76% | 91% | 89% | 90% | 88% |
| 5–10% | – | 57% | 64% | 76% | 78% | 81% | 74% |
| 10–15% | 43% | 48% | 54% | 64% | 69% | 75% | 60% |
| 15–20% | 31% | 41% | 50% | 58% | 64% | 69% | 49% |
| 20–30% | 22% | 32% | 43% | 50% | 51% | 53% | 34% |
| 30%+ | 12% | 19% | 25% | 28% | 30% | 45% | 17% |

The distance matters by itself (a stock 3% under its peak usually gets there), so the card compares like with like.

**The case for it.** At every distance the share climbs with the score, almost without a break. Overall it goes 18%, 33%, 49%, 56%,
66%, 76%; in 2018–21 it runs from 21% to 82% and in 2022–26 from 17% to 72%; without 2020 and 2025, 15% to 69%; counting only the first
session at each level, 31% to 76%. The score asks whether the damage has spread: the long trend, the group around it, the
50-day. While those stand, a 15% drop in a leader is usually profit-taking inside a run. When the 200-day is gone and RS is
under 80, buyers have left for something else.

**What it doesn't do.** Against SPY over the next 63 sessions it looks good on average (+0.9 points at −2 to +5.9 at +3), but 2020 and
2025 made that: without them it is −0.7 to +0.8, and the typical stock trailed SPY at every level. Getting back to a new high isn't
the same as beating the market on the way. The card says so.

**A one-day change is not an alarm.** Stocks that had just dropped a level made new highs at least as often as those already there
(+2: 69% vs 66%; 0: 52% vs 50%; −2: 28% vs 18%). The card shows the score at the close before, with no claim on the change.

## In an ordinary open trade

On days outside such a drop, RS Top 30 trades sit at +2 or +3 on 99% of days, because they are sold on a close under the 50-day:
nothing to sort. Early leaders' move to the exit climbs with the score (+0.4% at −2 to +5.7% at +3), but without 2020 and 2025 it is flat
(−0.8% to +0.3%, +3 at −1.2%), and high beat low in 4 of 7 years. **Not shown there**; a bare score would be a number with no use.

## Limits

Sessions overlap, stocks that died are missing, and exit rules by score weren't tested. The first version of this page led with the
SPY average; the review of the pull request showed how much two years carried it, and the wording changed before release.

## Rerun

`python3 scripts/leader_greens/position_health.py | tee knowledge/leader_greens/position_health_out.txt` (~1 min; the leader-greens
panel, `LG_ROOT`). Numbers for the app: `knowledge/leader_greens/position_health.json` = `POSITION_HEALTH`.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Health sorts which dropped leaders make a new high | 10–15% under the peak: 75% at +3, 43% at −2, 60% all | climbs at every distance, both halves, without 2020/2025, first session only | Positions card, from the 15% drop to a new high or 126 sessions | this session's report |
| It hardly sorts returns against SPY | +5.9 vs +0.9 points; without 2020/2025 +0.8 vs −0.7 | medians, first session only | Said on the same line | this session's report |
| A one-day change means nothing | +2 after a drop 69%, unchanged 66% | every level | Last score shown, no claim | this session's report |
| In an ordinary open trade the score says little | Top 30: 99% of days at +2 or +3; early leaders flat without 2020/2025 | three entries, by year | Not shown | this session's report |
