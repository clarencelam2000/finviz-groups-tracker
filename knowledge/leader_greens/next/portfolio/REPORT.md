# Task B: account sim of the leader-break U&R entries (leader-greens next/portfolio, 2026-12-24)

> **Erratum (review, 2026-12-24; this report is otherwise the study's unchanged text).** Every account here sizes shares
> on the stop 0.1 ATR under the E5 fill day's full low, known only at that day's close. Sized on a width known at the fill
> (fixed 0.5 / 1.0 ATR, or a 0.5 ATR plan trimmed to 0.5% risk at the close), 3+ greens makes 10.7–14.1% CAGR and all
> breaks 1.0–8.0% (QQQ 17.6%, price only). The open-risk count after a trim was also fixed (all 55 rows unchanged). One
> position per ticker skips the owner's adds on re-triggers (80 / 60 signals). Details: `knowledge/leader-next-2026-12.md`
> § 1 and `sizing/review/review.md`.

Research only. **Owner rule:** risk less than 0.5% of the account per trade, at most, never 1% (his words) — run as the
0.5% cap, plus 0.25% and 0.4%; and his U&R stop 0.1 ATR under the entry day's low. **Every other constraint is ours.**
Survivorship flatters every number here: today's 2,308 names only, so the leaders that broke and died are missing, and
that is exactly the population a break-buyer is exposed to. Read the gaps between variants, not the CAGR levels.

## Headline (Jan 2018 – Dec 18 2026, $100k start, 0.5% risk, 50SMA exit, 25% position cap, no margin, 5% open-risk cap)

| Variant | CAGR | max DD | worst month | months + | Sharpe / Sortino | trades taken / skipped | avg / max positions | avg exposure | top 10 trades' share of P&L |
|---|---|---|---|---|---|---|---|---|---|
| All 15% breaks | 27.4% | −33.9% | −18.5% | 55% | 0.86 / 1.14 | 2,152 / 2,754 | 3.9 / 11 | 62% | 124% |
| **3+ green flags** | **38.8%** | −39.2% | −17.4% | 59% | **1.05 / 1.39** | 1,243 / 1,218 | 3.0 / 10 | 51% | 117% |
| 4 green flags | 15.5% | −36.1% | −19.9% | 45% | 0.74 / 0.78 | 485 / 236 | 1.4 / 10 | 24% | 131% |
| Leader health +3 (Task A) | 16.6% | −30.1% | −17.2% | 42% | 0.74 / 0.75 | 327 / 159 | 1.4 / 11 | 24% | 131% |
| Leader health +2/+3 | 25.1% | −43.1% | −18.5% | 53% | 0.81 / 1.09 | 1,006 / 967 | 3.3 / 11 | 51% | 141% |
| QQQ buy and hold | 17.6% | −35.6% | −13.6% | | 0.79 | | | 100% | |

1. **3+ green flags is the best account: 38.8% CAGR vs 27.4% for every break and 17.6% for QQQ, with a similar drawdown
   (−39% vs −34% / −36%) and the best Sharpe (1.05).** It beat all breaks in 8 of 9 years (not 2019). The filter's value is mostly
   capacity: the account is full half the time, so dropping the weaker breaks frees room for the better ones.
2. **Stricter filters (4 flags, LH +3) make better trades but too few of them:** 24% average exposure, 15–17% CAGR.
   Per dollar invested they do well (LH +3 has the shallowest drawdown, −30%), but the account sits in cash.
3. **The gains are the tail.** In every 0.5% variant the top 10 trades made more than all the profit (the other
   1,000–2,000 trades together lost money). One trade (AXTI, +134R, 2025–26) made $0.80M of the 3+-flag account's
   $1.78M. That is how a 0.1-ATR-stop U&R book makes money (win rate 30%), and it is also why one missing or extra
   tail trade moves CAGR by many points.
4. **Lower risk per trade did not cost return here.** All breaks at 0.25%: 32.9% CAGR, −26.2% max DD, Sharpe 1.13,
   2,889 trades, profit without the top 10 still +$268k; vs 27.4% / −33.9% at 0.5%. The binding limit is the 25%
   position cap and 100% gross, not the risk budget: the stop is so tight that a 0.5% risk wants a 50–150% position, so
   at 0.5% each trade fills a quarter of the book and four trades fill it. At 0.25% the book holds 5 names on average
   (max 20) and catches more tails.
5. **Margin (200% gross) lifts the 3+-flag CAGR to 50.5% with a −52% drawdown; the brief's literal open-risk rule
   (mark-to-market distance to the stop ≤ 5%) cuts it to 13.5%** because a winner's distance from its original stop
   grows past the cap and blocks new trades.

## Concept, why it might make money, evals (for the owner)

**Finding 1: 3+ green flags as the account's entry list.**
CONCEPT: Every time a top-RS leader closes 15% off its high, check the four green flags; if three or more are on, place
the U&R order of the prior-day low with his 0.1 ATR stop, size it at 0.5% of equity at risk, hold until a close under
the 50SMA. Rank same-day signals by the flag count then RS.
WHY IT MIGHT MAKE MONEY: The flags pick breaks that are more often shakeouts than tops (new high in 120 sessions 65–72%
vs 37–48% with 0–1 flags, opt1). The U&R entry risks a small fraction of an ATR, so most trades lose about 1R quickly,
but a resuming leader can run for months; the 50SMA exit lets it. With a full book the account can only hold a few
names, so spending that room on the better half of breaks matters more than on any single trade.
EVALS: CAGR, max DD, worst month, % months up, Sharpe/Sortino, worst losing streak (20 trades), exposure and open risk
over time (`curves/`), trades taken / skipped / trimmed, positions, top-5 / top-10 share, by year, vs QQQ and vs the same
rules on all breaks. By year (3+ flags / all breaks / QQQ): 2018 +4% / −8% / −3%; 2019 +13 / +16 / +38; 2020 +142 / +116
/ +48; 2021 +51 / +40 / +27; 2022 +7 / +2 / −33; 2023 +53 / +53 / +54; 2024 +2 / 0 / +25; 2025 +56 / +48 / +20; 2026 (to
Dec 18) +68 / +19 / +10. It lagged QQQ in 2019 and 2024, tied it in 2023 and was flat in 2022 (when QQQ fell 33%). What failed: without its
10 best trades the account loses money (−$0.31M on $1.78M of profit); with the time exit or chandelier it is no better
than all breaks; at 0.25% risk it ties all breaks (33.2% vs 32.9%).

**Finding 2: risk per trade vs capacity.**
CONCEPT: Same rules at 0.25%, 0.4% and 0.5% risk (all within his "less than 0.5%").
WHY IT MATTERS: With a 0.1 ATR stop the position size that a 0.5% risk implies is usually larger than any sane position
cap, so the cap, not the risk, sets the size; the realised risk per trade averaged 0.38–0.40%, not 0.5%. Going to 0.25%
makes each trade smaller and lets the book hold more of them, which is what a tail-driven strategy wants.
EVALS: all breaks 0.25 / 0.4 / 0.5%: CAGR 32.9 / 36.2 / 27.4%, max DD −26 / −32 / −34%, Sharpe 1.13 / 1.06 / 0.86. For
3+ flags 33.2 / 35.9 / 38.8%, DD −34 / −36 / −39%. A 10% position cap (instead of 25%) cuts every variant to 8–18% CAGR:
the stop is tight enough that a 10% position risks only ~0.1–0.2%.

**Finding 3: the combined leader-health score in the account.**
CONCEPT: Task A's LH score at the break as the filter (LH +3 only; LH +2 or +3).
WHY IT MIGHT MAKE MONEY: LH +3 breaks resume most often and make the most R per trade (+1.29R, opt1 base +0.56R).
EVALS: LH +3 16.6% CAGR, −30% DD (the shallowest of all), but only 327 trades in 9 years and 24% exposure. LH +2/+3 25.1%,
−43%, below 3+ green flags. At the account level the green-flag filter wins because it keeps more trades (1,243) with a
better average than all breaks; LH is the better nightly read during a pullback (Task A), not a better break filter here.

## Method (ours unless marked)

- Trades (`../score/build_states.py` → `../score/trades_e5_15.parquet`, 4,986): for each 15% leader break, the first
  E5 fill within 40 sessions (opt1's honest "p" fill: a day that trades under the prior low and back up to it, filled at
  the prior low; identical to opt1's E5 column). Stop 0.1 ATR under that day's low (**owner**). Exits: 50SMA close (main),
  60-session time exit, 3-ATR chandelier on closes. Slippage 0.02 ATR a side.
- Account (`sim_portfolio.py`): start $100k on 2018-01-02; size = risk × prior-close equity / (fill − stop + slippage);
  position ≤ 25% of equity; gross ≤ 100% (200% variant, 6%/yr on borrowed cash); open-risk cap 5% (3% / 8%) as the sum of
  open positions' initial risk ("init", main) or the brief's literal reading, mark-to-market distance to the stop ("mtm");
  a trade that would break a cap is trimmed to fit and skipped if what fits is < 1% of equity in value or < 0.05% in risk;
  one position per ticker; same-day signals ranked by green-flag count then prior-close RS (LH score first for the LH
  sets); capacity checked against positions open at the start of the day; marked at every close; uninvested cash earns 0.
- 110 csv files in `curves/` (equity, exposure, open risk, positions per day; trades per variant). Table:
  `portfolio_results.csv`, `portfolio_results.json` (with by-year returns and the QQQ benchmark).

## Variants (CAGR / max DD / Sharpe)

| Variant | All breaks | 3+ flags | 4 flags | LH +3 | LH +2/+3 |
|---|---|---|---|---|---|
| main (0.5%, 50SMA, 100% gross, 5% init heat, 25% cap) | 27.4 / −34 / 0.86 | 38.8 / −39 / 1.05 | 15.5 / −36 / 0.74 | 16.6 / −30 / 0.74 | 25.1 / −43 / 0.81 |
| risk 0.25% | 32.9 / −26 / 1.13 | 33.2 / −34 / 1.09 | 11.9 / −26 / 0.74 | 10.6 / −23 / 0.65 | 24.4 / −32 / 0.90 |
| risk 0.4% | 36.2 / −32 / 1.06 | 35.9 / −36 / 1.08 | 14.6 / −32 / 0.75 | 14.2 / −28 / 0.71 | 24.5 / −39 / 0.83 |
| 60-session time exit | 35.1 / −35 / 1.00 | 27.6 / −32 / 0.89 | 15.3 / −41 / 0.67 | 19.2 / −30 / 0.81 | 32.6 / −51 / 0.92 |
| 3-ATR chandelier | 30.7 / −45 / 0.92 | 33.7 / −46 / 0.96 | 13.9 / −46 / 0.61 | 18.6 / −37 / 0.76 | 28.4 / −44 / 0.84 |
| 200% gross (margin) | 42.2 / −51 / 0.93 | 50.5 / −52 / 1.06 | 15.6 / −46 / 0.66 | 17.7 / −39 / 0.69 | 36.7 / −56 / 0.86 |
| open-risk cap 3% | 29.3 / −39 / 0.89 | 36.5 / −33 / 1.05 | 15.8 / −35 / 0.77 | 16.7 / −30 / 0.76 | 23.9 / −42 / 0.80 |
| open-risk cap 8% | 26.8 / −34 / 0.84 | 38.9 / −39 / 1.05 | 15.7 / −35 / 0.74 | 16.8 / −29 / 0.74 | 24.8 / −43 / 0.81 |
| literal mtm heat 5% | 15.0 / −27 / 0.72 | 13.5 / −28 / 0.70 | 11.3 / −23 / 0.73 | 12.4 / −22 / 0.78 | 14.9 / −28 / 0.72 |
| literal mtm heat 8% | 18.0 / −29 / 0.76 | 22.7 / −26 / 0.95 | 12.5 / −27 / 0.69 | 12.8 / −23 / 0.71 | 16.7 / −29 / 0.73 |
| position cap 10% | 9.5 / −47 / 0.45 | 18.0 / −40 / 0.69 | 8.3 / −36 / 0.51 | 9.2 / −30 / 0.54 | 13.3 / −43 / 0.56 |

The open-risk cap (initial-risk reading) rarely binds (average open risk 1.1–1.4% of equity, max 4–5%): gross
exposure binds first. Worst losing streaks: 15–21 trades on the 50SMA exit, 45–79 on the time exit (win rate ~10%).

## Coverage

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| Account return | CAGR, final equity, by year | 3+ flags 38.8%, 8/9 years ≥ all breaks | no |
| Risk | max DD, worst month, worst streak, Sharpe/Sortino, % months + | Sharpe 1.13 (all breaks, 0.25%) | no |
| Capacity | taken / skipped / trimmed, positions, exposure, open risk | skips ~50% of signals at 0.5% | — |
| Tail dependence | top-5 / top-10 share, profit ex top 10 | > 100% at 0.5%; 77–95% at 0.25% | flagged |
| Benchmarks | QQQ buy and hold; same rules on all breaks | +21 CAGR points over QQQ (3+ flags) | no |
| Exits / leverage / caps | 50SMA, time, chandelier; 100/200% gross; heat 3/5/8 init and mtm; 25/10% cap | | no |

## Gaps

- Survivorship (biggest), today's industry members, and the daily-bar U&R read (fill day can't stop out; the stop uses
  the full day's low; the study's hourly review found daily U&R R ~15–30% above an hourly walk). Treat the CAGRs as upper
  bounds; the comparisons between variants share these biases.
- No commissions, no borrow limits, no liquidity cap on position size vs the name's dollar volume (all names have $20M+
  daily volume at the break; late in the run positions reach several hundred thousand dollars, not checked against volume).
- One path: a different same-day ranking or a different start date would change which tails get caught. A bootstrap
  over start dates / random tie-breaks was not run.
- The LH sets use Task A's score, which was chosen on the same sample.

## Surprises

1. Halving the risk per trade (0.25%) raised all-breaks CAGR (27% → 33%) and cut the drawdown (−34% → −26%): with a
   0.1 ATR stop, capacity, not risk, is the scarce resource.
2. The strictest filters lose at the account level despite the best per-trade R: 24% average exposure.
3. Every 0.5% account's profit sits entirely in its 10 best trades; one +134R trade made 45% of the best account's gain.

Rerun: `python3 -I ../score/build_states.py && python3 -I ../score/analyze_score.py && python3 -I sim_portfolio.py`.
