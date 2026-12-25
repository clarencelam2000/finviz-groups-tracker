# Leader follow-ups from the owner's Dec 25 doc comments (first pass)

**Superseded 2026-12-25 by `entry-proofs-2026-12.md`** for the entries after a break, the U&R open, group bases, sizing and the ex-leader sort: read that doc's verdicts, not the first-pass figures below. The basket section is replaced by `early-leaders-hold-2026-12.md`.

**Status: first pass, ours.** Each result below was run once, on 2026-12-25, in answer to the owner's comments on the two leader write-ups (the leader green-flag study and the leader health follow-up). None has had the halves, noise or drop-top-3 checks yet. They are recorded here so nothing is lost; the owner's ask (2026-12-25): *"Please get in front and track everything that should be tracked and ensure that nothing is forgotten. Again, hidden alpha is no alpha"*. Each has a row in `alpha-register.md` or a sprint line under **LEADER-FOLLOWUPS** in `.session/SPRINT.md`.

Data: the leader study's 10-year Yahoo panel and its 4,989 leader 15% breaks (`leader-greens-2026-12.md`), and its hourly bars for 331 Top 30 names, 2024-26. Owner stop = 0.1 ATR under the entry day's low. Scripts: `scripts/leader_greens/followups/`.

## Entries after a leader's 15% break (`entries.py`, `ex.py`)

His question: which entries after a break do better, and are we testing too close to the break day? Every entry he named, on all 4,989 breaks, in days 1-20 and in days 21-120. Owner stop, 50-day exit. R a trade:

| Entry | Days 1-20 | Days 21-120 |
|---|---|---|
| Higher low, then a prior-day-high break | +0.49R | +0.58R (both halves positive) |
| Plain prior-day-high break | +0.28R | +0.56R |
| Half the drawdown won back (close over the midpoint) | +0.03R | +0.32R (halves +0.30 / +0.33) |
| 50-day reclaim | +0.03R | +0.20R |
| 21EMA reclaim | +0.10R | +0.10R |
| 9EMA over 21EMA | +0.03R | +0.10R |
| U&R bought at the close | +0.05R | +0.14R |

- The two prior-day-high rows use a day-low stop that can print after the fill. On the prior-low stop they read +0.14 to +0.20R, still the best. The rest buy the close.
- Above vs under the 50-day at entry, every close-bought entry is better above: U&R +0.26 vs −0.05R, half drawdown +0.21 vs −0.21R, 21EMA reclaim +0.21 vs −0.02R, prior-day-high +0.54 vs +0.15R.
- A 60-session hold on the initial stop beat the 50-day exit on almost every entry (higher-low prior-day-high +0.83R vs +0.58R, days 21-120). 69% of 50-day exits come the next session, because after a break the stock often sits under its 50-day.
- Green flags matter early: by days 21-120 names with 0-2 green flags did as well as 3+.

## U&R open vs the prior low (`gap.py`)

His idea: grade the open's distance above the prior low instead of a yes/no gap filter. 6,765 hourly-walked U&R fills (Top 30, 2024-26, owner stop, 50-day exit):

| Open vs prior low | R | Same-day stop-outs |
|---|---|---|
| Opened under it | +0.89R | |
| 0 to 0.25 ATR above | +1.26R | 21% |
| 0.25 to 0.5 ATR above | +0.82R | 29% |
| 0.5 to 1 ATR above | +0.81R | 29% |
| Over 1 ATR above (207) | +0.79R | |

One list, no halves, not yet on the leader-break trades.

## Group bases (run inline; script not kept)

*(Parked 2026-12-25: the hit counted new all-time highs, which long bases rarely had in reach; on a fair outcome base length shows no pattern. `entry-proofs-2026-12.md` § 5, script `scripts/entry_proofs/group_base.py`.)* 743 group base-high events. Base length separated hits from misses best: after a 3-to-5-month base, 81% made another index high within 63 sessions (+3.8 points excess at 126); after a 16-month-plus base, 10% (+0.7). Prior-year run and extension above the 50 or 200-day showed no clear pattern. Untested idea: how many members are already RS 90 at the break, to catch late runs.

## Sizing and the account (leader follow-up, `leader-next-2026-12.md`)

- Leader breadth: share of liquid RS 90+ names closing above their 50-day. 65%+: risk 0.5%; under 65%: 0.2%. Lab Top 30 2018-26: 32.3% CAGR vs 19.9% flat, MAR 0.64 vs 0.36, 2022-26 MAR 1.05 vs 0.53, beat all 200 shuffles. 65% is a peak (50% and 80% weaker). Not in the app.
- Tape: the 3+ green account made 47.3% a year with QQQ over its 200-day vs 9.1% under; score +3 +1.37R vs +0.03R. Not on the health card.
- Recent-results counts: losers close in 1-2 sessions and winners run for weeks, so "last 10 closed trades" is mostly losers (6% vs 12% win rate). Every hot/cold-hand rule we tested used that count, so its flat result may be a false negative. Fairer counts to rerun: by entry date marked to market, and R at a fixed 10 sessions.
- Pressing the better trades didn't beat flat under our 25% position cap (ours, not his). Rerun with a 35-50% cap, and press with a wider stop instead of more shares.

## Early-leaders list (`basket.py`)

- Equal-weight basket of every flag, held 6 months: about 21.5% a year 2020-26 (four weekly tranches 21.9%, drawdown −37% vs −43%), vs QQQ 18.5% and 11.5% for the same gated names. Survivorship flatters these names most.
- Wider stops on flagged prior-day-high entries hold up: 1 ATR +0.61R vs −0.02R unflagged; 7% +0.56R vs 0.00R.
- Ideas, untested: volatility as a sizing input, a pause after a 21-day spike before buying, the RS line at a high before price as an add to the flag, stacking the flag with group 200-day trend deciles 8-9.

## Second-wave leaders

RS-line recovery from the post-peak low ranks fallen leaders (AUC 0.70 both halves; top vs bottom fifth 2x legs 22% vs 5%, R +0.33 vs −0.17). The fallen-leader card doesn't sort by it.

## Surfacing ideas (ours, from the doc reply of 2026-12-25)

1. Today: "Your edges tonight", one line per live signal with its tested R and n. 2. Early-leaders list with a "days early" counter. 3. Leader-health score on Positions, rescored every close. 4. Alerts: a held name's score drops to −1; a fallen leader reclaims its 200-day; a group breaks out after a short base. 5. A sizing line on every buy: leader breadth, tape and risk tier. 6. Stop-width verdict at the buy price. 7. Themes → Ranks slope deciles with "sweet spot" and "late" tags. 8. Model book: most similar past leader runs at the same stage. 9. Live scoreboard: backtest vs live per edge, monthly. 10. A weekly brief of new early names, turned groups and fired edges. 11. Journal tie-in: R by edge on logged trades. 12. Basket view of the early list since each flag. Our pick to build first: 1, 3, 5 and 9.

## Research next (ours)

Fundamentals from EDGAR filings by filing date (sales growth and its acceleration, smoothness of growth, margins, cash flow, share count, R&D, 13F fund counts), scored as lift over the price-only model and by era, since EPS growth flipped sign between 2017-21 and 2022-26.

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Higher low, then a prior-day-high break, days 21-120 after a break | +0.58R vs +0.49R in days 1-20 | halves positive; noise and drop-top-3 not run | sprint AFTER-BREAK-ENTRIES, then a health-card line | doc reply 2026-12-25 |
| Half the drawdown won back, days 21-120 | +0.32R vs +0.03R | halves +0.30 / +0.33; noise not run | sprint AFTER-BREAK-ENTRIES | doc reply 2026-12-25 |
| Above vs under the 50-day after a break | U&R +0.26 vs −0.05R; half drawdown +0.21 vs −0.21R | none yet | sprint AFTER-BREAK-ENTRIES | doc reply 2026-12-25 |
| 60-session hold vs the 50-day exit after a break | +0.83R vs +0.58R | none yet | sprint AFTER-BREAK-ENTRIES | doc reply 2026-12-25 |
| U&R open 0-0.25 ATR above the prior low | +1.26R vs +0.79 to +0.82R further above | one list, no halves | sprint UAR-OPEN-GRADE | doc reply 2026-12-25 |
| Group base length at a base high | 3-5 months 81% new high vs 16+ months 10% | no halves; script not kept | sprint GROUP-BASE-HIGH | doc reply 2026-12-25 |
| Early-leaders basket / 1 ATR stop | 21.5% a year vs QQQ 18.5%; +0.61R vs −0.02R. **Didn't hold on names as they were; read `early-leaders-hold-2026-12.md`** | survivorship, no costs | done: EARLY-BASKET | doc reply 2026-12-25 |

## Rerun

`scripts/leader_greens/followups/`: `entries.py` and `ex.py` (entries after a break), `gap.py` (open vs prior low), `basket.py` (basket). They read the leader study's data folder `/mnt/project-files/leader-greens/` (opt1 events, opt5 hourly fills, panel), as the other `scripts/leader_greens/` code does (sprint LEADER-GREENS-RERUN). The base-length check was rebuilt as `scripts/entry_proofs/group_base.py`.
