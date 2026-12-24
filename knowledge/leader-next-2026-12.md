# Leader greens, next steps: account sim, dynamic risk sizing, fundamentals, chart models, tsfresh (LEADER-NEXT, 2026-12-24)

Five follow-on studies to `knowledge/leader-greens-2026-12.md` (the long-only flip of the leader-tops study), run on
2026-12-24 in the quant-3 channel and brought into the repo the same day so nothing lives only in a chat folder (rules
13 and 18). The sixth follow-on, the **leader-health score** (`score/`), is in PR #720 (`knowledge/leader_greens/score/REPORT.md`
and § The leader-health score of `knowledge/leader-greens-2026-12.md` on that branch; scripts `scripts/leader_greens/score/`);
it is linked here, not repeated, and two of the studies below read its trade table.

Research only. Every definition, threshold, mapping, split, model choice and tuning below is **ours** unless it is
marked **owner**. The owner's rules used:
- **owner:** he risks less than 0.5% of the account per trade, at most; never 1% (his words, 2026-12-21). Every account
  sim here caps risk at 0.5%.
- **owner:** the U&R stop is 0.1 ATR under the entry day's low (his briefs since 2026-12-07); he also asked for the
  prior-day low as a stop option (2026-12-24).
- **owner (his idea under test in § 2, his words as quoted in the sizing brief):** "not every trade needs to be 0.5% risk,
  maybe some can be 0.2% or 0.3% ... based on RS score, different features, checks that we have championed in Lab tab,
  market conditions, last ten trades, last twenty trades, current week batting avg, which type of entries are working
  better".
- **owner (rule 16):** evaluation metrics and success criteria are "very very important"; what we test are "only
  heuristics of what appears on charts"; no "no edge" verdict from narrow criteria. So every study used the 8 metric
  families of `knowledge/leader_greens/BRIEF_COMMON.md` and ends with a coverage table.

Survivorship, stated once: the panel is today's 2,308 radar names (2016-12-19 → 2026-12-18), so leaders that broke and
died are missing. Read gaps between variants, not CAGR levels.

Full study reports (copied unchanged): `knowledge/leader_greens/next/<study>/REPORT.md`. Result tables beside them.
Scripts: `scripts/leader_greens/next/<study>/`. The brief every study got: `knowledge/leader_greens/BRIEF_COMMON.md` and
`knowledge/leader_greens/next/BRIEF_NEXT.md`.
Setup-ledger rows 247–260; alpha-register and findings-index rows; sprint tasks LEADER-NEXT-LAB, SIZING-CARD-CHECKS,
EARNINGS-REACTION-LINE.

## Headline

1. **Account sim (§ 1).** At the owner's 0.5% cap, buying the first honest U&R after a leader's 15% break only when 3+ of
   the 4 green flags are on made **38.8% CAGR, −39% max drawdown, Sharpe 1.05** (Jan 2018 – Dec 18 2026, $100k), against
   27.4% / −34% / 0.86 for every break and 17.6% / −36% / 0.79 for QQQ buy and hold. Ahead of all breaks in 8 of 9 years.
   The profit is the tail: in every 0.5% account the 10 best trades made more than all the profit.
2. **Risk per trade is a capacity knob (§ 1, § 2).** With a 0.1 ATR stop the 25% position cap, not the risk budget, sets
   most sizes. Halving risk to 0.25% *raised* all-breaks CAGR to 32.9% and cut the drawdown to −26%.
3. **Dynamic sizing (§ 2), the owner's idea: one rule family clearly works, the rest is matched by a lower flat risk.**
   Size by stop width on the break lists (stop ≤ 0.7 ATR → 0.5%, wider → 0.1%): **51.1% CAGR, −33% DD, MAR 1.53** vs flat
   0.5% 27.4% / −34% / 0.81; beats the flat run at the same average risk by +0.40 MAR (2022–26 +0.10), 100th percentile of
   200 shuffles, 9 of 9 years. Trade level: stop ≤ 0.7 ATR +0.91R (n 3,583) vs −0.35R (1,403). Flattered by daily bars
   (the fill day's low is known at its close). On the Lab's Top 30 list: **size up only when 65%+ of RS 90 leaders are above
   their 50-day** (32.3% CAGR vs 19.9%, MAR 0.64 vs 0.36, 2022–26 1.05 vs 0.53) and **by the 6-point checklist** (MAR
   0.54, 2022–26 0.90). Hot hand / cold hand, week batting average and entry-type momentum: no stable direction.
4. **Fundamentals (§ 3), EPS only (SEC blocked).** EPS features add no ranking lift over price in a model (AUC 0.811 vs
   0.819 price-only on 2x leaders). Through entries they add a little: the strongest earnings-linked read is the
   market's reaction, **earnings-day volume in the top fifth: +0.10R on an honest entry within RS × ATR% strata
   (emergence, both halves +), +0.14R among RS 90+ names** (the study's own +0.31R is on a hindsight fill; recheck added
   here). Losing-money companies made the most 2x runs (6.8% vs 1.2%), an era effect.
5. **Chart models (§ 4) and tsfresh (§ 5) don't beat our hand features.** Picture CNN AUC 0.56 vs hand 0.76 on new highs;
   the 1D sequence CNN (0.73) and tsfresh's 1,500 generic features (0.74) rebuild our five main hand features. Their
   "blend gains" match a blend of the hand model with its own other seeds (RS 90: 0.772 control vs 0.767 tsfresh blend),
   so they are noise averaging. **On breaks the 4-point green-flag count beats every model**, 340 hand features, chart
   nets and 1,500 tsfresh features included (new high in 120: AUC 0.61 vs 0.54–0.55).

## Shared data and definitions

| Item | Definition | Ours / owner |
|---|---|---|
| Panel | split-adjusted Yahoo daily bars, 2,308 of today's radar names incl. SPY/QQQ, 2016-12-19 → 2026-12-18; `vix.parquet` (^VIX close); today's Finviz industry / theme members | ours (survivorship: today's names) |
| Liquid | 50-day $ volume ≥ $20M and price ≥ $5 (`lg_core.liq`) | ours |
| RS rating | the app's 1–99 rating: weighted 63/126/189/252-session return 2/1/1/1, ranked across panel names (`lg_core`) | app's definition |
| 15% leader break | liquid RS ≥ 90 leader closes 15% under its high since an RS ≥ 90 52-week closing high (within 126 sessions) | ours (option 1) |
| Green flags G1–G4 | close > 10% over the 200SMA; 126-session return ≥ 30%; break-day volume < 2x the 50-day average; industry peers' median RS ≥ 75 | ours (the tops study's red flags flipped at its thresholds) |
| E5 entry ("p" fill) | first day within 40 sessions after the break that trades under the prior day's low and back up to it; filled at the prior low | ours (honest fill from option 5 / issue #710) |
| Stop | 0.1 ATR under the fill day's low | **owner** |
| Exits | 50SMA close (main); 60-session time exit; 3-ATR chandelier on closes; 21EMA close; breakeven after +1R | ours |
| Slippage | 0.02 ATR a side | ours (repo standard `SLIPPAGE_ATR`) |
| Look-ahead | every feature and fact read at the decision close (or the prior close for sizing); outcomes from later bars | ours |
| Halves | 2017–21 / 2022–26 (2018–21 / 2022–26 in the account sims) | ours |
| Tape | QQQ above / below its 200SMA | ours |

## § 1 Account sim of the leader-break U&R entries (`portfolio/`)

**Question.** The leader-greens study scored trades one at a time. Does the edge survive an account with the owner's risk
cap, a position cap, no margin and a full book?

**Concept.** Every time a top-RS leader closes 15% off its high, check the four green flags; with three or more on, place
the U&R order at the prior-day low with the owner's 0.1 ATR stop, size it at 0.5% of equity at risk, hold until a close
under the 50SMA. Rank same-day signals by flag count, then RS.

**Why it might make money (our hypothesis).** The flags pick breaks that are more often shakeouts than tops (new high in
120 sessions 65–72% vs 37–48% with 0–1 flags). The U&R entry risks a small fraction of an ATR, so most trades lose about
1R quickly, but a resuming leader can run for months and the 50SMA exit lets it. With a full book the account holds only a
few names, so spending that room on the better half of breaks matters more than any single trade.

**Evals.** CAGR, max drawdown, worst month, % months up, Sharpe / Sortino, worst losing streak, exposure and open risk over
time, trades taken / skipped / trimmed, positions, top-5 / top-10 share of profit, profit without the top 10, by year, vs
QQQ and vs the same rules on every break; 11 variants (risk 0.25 / 0.4 / 0.5%, three exits, 100 / 200% gross, open-risk
caps 3 / 5 / 8% read two ways, position cap 25 / 10%).

**Account rules (ours except the risk cap).** $100k on 2018-01-02 → 2026-12-18; size = risk × prior-close equity / (fill −
stop + slippage); position ≤ 25% of equity; gross ≤ 100% (200% variant, 6%/yr on borrowed cash); open-risk cap 5% as the
sum of open positions' initial risk ("init", main) or the literal mark-to-market distance to the stop ("mtm"); a trade
that breaks a cap is trimmed to fit and skipped if what fits is < 1% of equity in value or < 0.05% in risk; one position
per ticker; capacity checked against positions open at the start of the day; uninvested cash earns 0. Trades: the score
study's `trades_e5_15.parquet` (4,986 signals, PR #720).

### Results (main: 0.5% risk, 50SMA exit, 25% position cap, no margin, 5% open-risk cap)

| Variant | CAGR | max DD | worst month | months + | Sharpe / Sortino | taken / skipped | avg / max positions | avg exposure | top 10 trades' share of P&L |
|---|---|---|---|---|---|---|---|---|---|
| All 15% breaks (baseline) | 27.4% | −33.9% | −18.5% | 55% | 0.86 / 1.14 | 2,152 / 2,754 | 3.9 / 11 | 62% | 124% |
| **3+ green flags** | **38.8%** | −39.2% | −17.4% | 59% | **1.05 / 1.39** | 1,243 / 1,218 | 3.0 / 10 | 51% | 117% |
| 4 green flags | 15.5% | −36.1% | −19.9% | 45% | 0.74 / 0.78 | 485 / 236 | 1.4 / 10 | 24% | 131% |
| Leader health +3 (PR #720 score) | 16.6% | −30.1% | −17.2% | 42% | 0.74 / 0.75 | 327 / 159 | 1.4 / 11 | 24% | 131% |
| Leader health +2/+3 | 25.1% | −43.1% | −18.5% | 53% | 0.81 / 1.09 | 1,006 / 967 | 3.3 / 11 | 51% | 141% |
| QQQ buy and hold | 17.6% | −35.6% | −13.6% | | 0.79 | | | 100% | |

Variants (CAGR / max DD / Sharpe):

| Variant | All breaks | 3+ flags | 4 flags | LH +3 | LH +2/+3 |
|---|---|---|---|---|---|
| main | 27.4 / −34 / 0.86 | 38.8 / −39 / 1.05 | 15.5 / −36 / 0.74 | 16.6 / −30 / 0.74 | 25.1 / −43 / 0.81 |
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

**Years (3+ flags / all breaks / QQQ):** 2018 +4 / −8 / −3%; 2019 +13 / +16 / +38; 2020 +142 / +116 / +48; 2021 +51 / +40
/ +27; 2022 +7 / +2 / −33; 2023 +53 / +53 / +54; 2024 +2 / 0 / +25; 2025 +56 / +48 / +20; 2026 (to Dec 18) +68 / +19 /
+10. Behind QQQ in 2019 and 2024, tied in 2023, flat in 2022 when QQQ fell 33%.

**What failed or is soft.** Without its 10 best trades the 3+-flag account loses money (−$0.31M on $1.78M of profit; one
trade, AXTI +134R, made $0.80M). With the time exit or the chandelier it is no better than all breaks; at 0.25% risk it
ties all breaks (33.2% vs 32.9%). The strict filters (4 flags, LH +3) make better trades but too few: 24% average exposure.
The literal mark-to-market open-risk rule blocks new trades once winners run (13.5% CAGR). One path only: no bootstrap
over start dates or tie-break order. LH sets use a score chosen on the same sample.

**Coverage.**

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| Account return | CAGR, final equity, by year | 3+ flags 38.8%, 8/9 years ≥ all breaks | no |
| Risk | max DD, worst month, worst streak, Sharpe / Sortino, % months up | Sharpe 1.13 (all breaks, 0.25%) | no |
| Capacity | taken / skipped / trimmed, positions, exposure, open risk | ~50% of signals skipped at 0.5% | measured |
| Tail dependence | top-5 / top-10 share, profit ex top 10 | > 100% at 0.5%; 77–95% at 0.25% | flagged |
| Benchmarks | QQQ buy and hold; same rules on all breaks | +21 CAGR points over QQQ (3+ flags) | no |
| Exits / leverage / caps | 50SMA, time, chandelier; 100 / 200% gross; heat 3 / 5 / 8% init and mtm; 25 / 10% cap | | no |

## § 2 Dynamic risk per trade, tested in the account (`sizing/`)

**Question (owner's idea).** Should risk per trade vary between a floor and the 0.5% cap, by trade quality, Lab checks,
market conditions, the strategy's or the account's own recent results, or entry type?

**Design (ours).** Three lists: (a) `brk_all` every 15% break, E5 (4,986 signals); (b) `brk_g3` its 3+ green-flag rows
(2,521); (c) `lab30` the app Lab's Top 30 RS U&R rows from `data/research/lab_trades.json` (rk1 ≤ 30, every market; bought at
the entry day's close, stop at its low ≤ 1 ATR, exit first close under the 50SMA or 120 sessions; 9,140 of 9,141 rows
mapped; the sim's R equals the Lab's `r` by construction). The account is § 1's, unchanged (reproduced exactly). Rule:
tier 0..1 → risk = floor + tier × (0.5% − floor), floor 0.2% (`f20`) or 0.1% (`f10`); **never above 0.5% (owner)**. Each
threshold run both ways (`+` more risk when the fact is true, `inv` the opposite). Seven families: signal quality (green
count, LH score, RS, RS rank, rank in industry, correlation with SPY, stop width, Lab checks), market (QQQ vs 200SMA,
the Lab's QQQ twin, breadth two ways, VIX), strategy stream (last 10 / 20 closed signals), own journal (last 10 / 20 / 50 /
100 trades, week batting average, losing streak, drawdown from 20-day high and from peak), entry-type momentum (Lab list),
learned (walk-forward LightGBM P(R ≥ 3), trained each year on signals whose exit came earlier; terciles / quintiles), and
combos (mean tier of the 2018–21 winners). 855 account runs.

**Selection and checks (ours).** Each rule's setting picked on its 2018–21 MAR (CAGR / max DD); 2022–26 reported as is.
**Matched flat:** flat MAR interpolated at the rule's average asked risk (flat frontier 0.1–0.5%), because a lower average
risk alone helps this capacity-bound book. 200-shuffle test (the rule's own tiers permuted across signals, full account
each time). Drop the 3 best signals. Two Monte Carlos (trade-order resample; 6-month blocks of monthly returns), P(DD ≥
30% / 50%). Tail weight: the 10R+ signals' asked risk ÷ the average.

### Results: the 2018–21 picks and their flat baselines

| Rule (list) | CAGR | max DD | MAR | 2022–26 MAR | vs matched flat (all / 2022–26) | shuffle pct | drop top 3 |
|---|---|---|---|---|---|---|---|
| flat 0.5% (all breaks) | 27.4% | −34% | 0.81 | 0.66 | baseline | | 23.0% CAGR |
| flat 0.2% (all breaks) | 32.0% | −25% | 1.30 | 1.27 | | | |
| **stop ≤ 0.7 ATR → 0.5%, wider → 0.1% (all breaks)** | **51.1%** | −33% | **1.53** | 1.21 | +0.40 / +0.10 | 100th (2022–26 99th) | 46.1% CAGR |
| stop width (3+ greens) | 47.4% | −35% | 1.36 | 0.96 | | | |
| flat 0.5% (3+ greens) | 38.8% | −39% | 0.99 | 0.88 | baseline | | MAR 0.58 |
| combo: stop width + VIX > 25 press + stream + journal, f10 (all breaks) | 43.3% | −25% | **1.71** | 1.48 | +0.24 (2022–26) | 100th | MAR 1.54 vs 0.62 |
| same combo without stop width | | | 1.26 | | −0.02 | | |
| learned LightGBM terciles, f10 (all breaks) | 48.1% | −32% | 1.48 | 1.46 | +0.50 (2022–26) | 100th | |
| learned (3+ greens) | 42.1% | −29% | 1.44 | 1.36 | +0.57 (2022–26) | | |
| learned without stop width (all breaks; 3+ greens; Lab) | | | 0.93 (all breaks) | 0.77 (3+ greens) | −0.21 / −0.04 / −0.15 (2022–26) | | |
| 3+ greens: 0.2% when equity 8%+ under its 20-day high | 38.6% | −31% | 1.24 | 1.05 | +0.18 | 99–100th | MAR 0.82 vs 0.58 |
| flat 0.5% (Lab Top 30) | 19.9% | −56% | 0.36 | 0.53 | baseline | | |
| **Lab: leaders above 50SMA ≥ 65% → 0.5%, else 0.2%** | **32.3%** | −51% | **0.64** | **1.05** | +0.54 (2022–26) | 100th | MAR 0.64 |
| **Lab: checklist ≥ 5 of 6 → 0.5%, else 0.1%** | 30.4% | −57% | 0.54 | 0.90 | +0.34 (2022–26) | 95th | not run |

Halves (2018–21 / 2022–26 MAR): stop width 3.04 / 1.21 (all breaks), 3.04 / 0.96 (3+ greens); combo 2.50 / 1.42; learned
2.27 / 1.46; Lab breadth 0.52 / 1.05; Lab checklist 0.73 / 0.90; 3+ greens throttle 1.66 / 1.05. Flat 0.5%: 1.07 / 0.66,
1.53 / 0.88, 0.43 / 0.53. Years: stop width (all breaks) beat flat 0.5% in all 9 years; combo every year positive (2018
+22%, 2022 +16%, 2024 +11%) vs flat 0.5% −8%, +2%, 0%. Share of every setting that beat matched flat in 2022–26: all
breaks signal 14%, market 16%, stream 28%, journal 12%, learned 31%, combo 88%; 3+ greens 26 / 27 / 38 / 49 / 25 / 75%;
Lab 46 / 46 / 31 / 25 / 25 / 100%, entry type 29%.

Trade level (`signal_splits.csv`): all breaks stop ≤ 0.7 ATR +0.91R (3,583) vs −0.35R (1,403); ≤ 0.3 ATR +1.91R vs +0.04R;
both halves. RS rank ≤ 20 +1.22R vs +0.43R; LH +3 +1.29R vs +0.47R (yet pressing them fails in the account: their size is
already capped). Lab list: stop ≤ 0.5 ATR +0.33R vs +0.62R (no stop-width edge when the stop is known at entry).

Tail weight (10R+ signals' asked risk ÷ average): every rule that cut it lost CAGR vs flat 0.5% (drawdown-from-peak press
0.72, 24.5% CAGR on 3+ greens); the winners pressed it (stop width 1.22, learned 1.33, Lab checklist 1.31).

### The case for each finding (pitch, ours)

**Stop-width sizing on the break lists.** *Concept:* full 0.5% when the fill day's stop sits within 0.7 ATR of the fill,
0.1% when the undercut went deep. *Why it might make money:* a shallow undercut that snaps back to the prior low is a clean
shakeout, sellers absorbed fast, and the close stop turns a resuming leader into many R; a deep undercut is real supply.
In this account a tight-stop trade's size is set by the 25% cap anyway, so the rule mostly shrinks wide-stop trades and
frees gross exposure for the next signal, while putting 1.22x the average risk on the 10R+ winners. *Evals:* above; weak
spot: the fill day's full low is known only at its close on daily bars (the study's hourly recheck of the stop ≤ 0.5 ATR
cell kept +1.36R of +1.63R with the width known at the fill), and the 2022–26 gain over matched flat is small (+0.10 MAR)
next to 2018–21.

**The combo (best risk-adjusted account).** *Concept:* average the stop-width tier with three "press when washed out"
tiers (VIX > 25, the list's last 20 signals winning under 10%, the account's last 100 trades averaging under 0R). *Why:*
leader breaks bought in fear, after the strategy has been losing, are the ones that resume. *Evals:* MAR 1.71, worst 12
months −10%, every year positive; but without stop width the combo is matched −0.02, so the washed-out parts alone add
nothing beyond a lower average risk.

**A learned rule finds stop width and nothing else.** A model given 40 entry-time facts sizes well (MAR 1.48, 2022–26
matched +0.50) only while stop width is among its inputs. That is the test: no other entry-time fact sizes these lists
better than chance once average risk is matched.

**Lab Top 30: breadth and the checklist.** *Concept:* (a) full size when at least 65% of liquid RS ≥ 90 names close above
their 50SMA, else 0.2%; (b) full size at 5–6 of 6 Lab checks, else 0.1%. *Why:* (a) Top 30 U&R losses cluster when leaders
roll over together; (b) the checklist already separates the tail-makers (6/6 + 2 tiebreaks +3.94R vs +0.24R), so sizing by
it presses the trades that make the tail (count-weighted R +0.28 vs risk-weighted +0.86). *Evals:* above. Odd part of (a):
per signal in 2022–26 the weak-breadth trades were better (+0.64R vs +0.48R); the account gain came from being small when
losses cluster, not from better trades. The break lists picked the opposite direction (press when breadth is weak),
consistent with a pullback strategy. Both keep the Lab list's −50%+ drawdowns and 1,000+ days underwater.

**Hot hand / cold hand and entry-type momentum.** No stable direction across lists and halves; only 11–41% of journal
settings beat matched flat. Pitfall for any journal read on the Lab list: the "last 10 closed" trades are mostly quick
stop-outs because winners close late (last-10 win rate averages 6% vs 12% overall). Entry-type momentum: best +0.11 matched
overall, −0.17 in 2022–26; the per-signal split flips sign between halves.

**Coverage.**

| Family | Measured | Best result (2022–26 vs matched flat) | Flat? |
|---|---|---|---|
| Signal quality | 272 runs + per-signal splits | stop width +0.10 (all breaks); Lab checklist +0.34 | no |
| Market | 136 runs | Lab breadth ≥ 65% +0.54 | no on Lab; mixed on breaks |
| Strategy stream | 96 runs | +0.04 to +0.19 | mostly flat |
| Own journal | 228 runs | 3+ greens 20-day throttle +0.18 | weak, direction unstable |
| Entry-type momentum | 24 runs (Lab) | −0.17 | flat |
| Learned | 48 runs | +0.50 / +0.57 with stop width; ≤ 0 without | = stop width |
| Combos | 24 runs | +0.24 (all breaks) | no (carried by stop width) |
| Account metrics | CAGR, max DD, MAR, Sharpe, Sortino, worst month / 12 months, underwater, % months up, by year | | |
| Robustness | 2018–21 pick → 2022–26, matched flat, 200 shuffles, drop top 3, two Monte Carlos, tail weight | | |

**Gaps.** Stop width uses the fill day's full low (needs the hourly rerun before it is a live sizing rule); survivorship;
no commissions or liquidity cap; one same-day ordering; 2018–21 selection holds 2020; shuffles permute across years, not
within; the matched-flat line is not smooth (all breaks 2022–26 flat MAR 0.1% 1.64, 0.2% 1.27, 0.3% 0.90, 0.5% 0.66), so
±0.1 matched gaps are inside its noise; Lab "#1 in industry" uses today's Finviz members and our RS.

## § 3 Fundamentals: do IBD-style earnings add lift over price? (`fund/`)

**Question.** The owner's model-book ideal is IBD / O'Neil leaders. Do point-in-time earnings (CAN SLIM's C and A, and
fund buying, I) add anything to what our price features already see?

**The data wall first.** `www.sec.gov` and `data.sec.gov` are blocked by this environment's network settings (so edgartools
and the free XBRL / 13F data sets could not be used). There is no point-in-time sales history (Yahoo gives ~5 quarters) and
no point-in-time fund ownership. **Fund buying ("I") is not tested at all; sales growth is not tested.** What we had:
Yahoo's earnings calendar (`yf.Ticker(t).get_earnings_dates(limit=100)`), point in time by report date, for 2,255 of 2,306
tickers (138,454 quarterly reports, 124,306 with a year-ago base, back to 1998). Coverage at the events: 92% of breaks, 95%
of emergence weeks, 91% of top-RS weeks have YoY EPS growth.

**Definitions (ours).** A report becomes usable on the first panel session strictly after its local report date (one
session late for pre-market reports; conservative); a quarter older than 200 days counts as missing. Reported EPS is
Yahoo's (mostly street-adjusted, split-adjusted, rounded to cents). 28 features (YoY growth latest / prior / two back,
acceleration, quarters of acceleration, ≥ 25% flags, turnaround, loss, TTM growth, TTM E/P, EPS change / price, surprise
latest / prior / 4-quarter average, consecutive beats, estimate-implied growth, history length, days since report) plus
earnings-reaction features (two-day reaction %, vs QQQ, gap, first-session volume / 50-day average, prior and 4-quarter
average reaction). Rules: R1 g ≥ 25% & accelerating; R2 g ≥ 25% two quarters; R3 g ≥ 25% & a beat; R4 R1 + TTM ≥ 25%; R5
2–3 quarters accelerating; R6 beat ≥ 10% & up reaction; R7 EPS ≤ 0; R8 g < 0; R9 gap ≥ 5% on 2x volume within 30 days.
Samples: (1) option 1's 15% breaks (4,989; E5 R); (2) option 2's emergence weeks (248,996; RS 40–89, fresh); (3) every
liquid RS ≥ 90 stock-week, every 5th session from 2018 (55,351, `build_top.py`). Models: LightGBM (300 trees, lr 0.03, 15
leaves), walk-forward by year, same folds and rows for price-only vs price + EPS, purge by label horizon. Controls: within
RS-tercile × per-date ATR% quintile strata; within quintiles of the price-only walk-forward score; halves, tapes, years.

**Fill caveat found while bringing this into the repo (ours, 2026-12-24).** The emergence and top-RS R reads use option 2's
E1, which is the **hindsight** daily U&R fill (close back above the prior low, filled at the prior low;
`scripts/leader_greens/opt2/fastsim.find_entries`). The leader-greens review showed that fill flatters R, so the E1 *levels*
below (+1.3 to +1.7R) are too high; rule-vs-complement gaps share the fill. The 15% breaks use the honest E5 "p" fill. We
reran the strata comparison on option 2's honest **E3 prior-day-high break** (fill max(open, prior high), owner stop, 50SMA
exit): `scripts/leader_greens/next/fund/followup_honest_fill.py` → `knowledge/leader_greens/next/fund/strata_honest_e3.csv`.

### Results

Model level (family 7), walk-forward AUC, price-only vs price + EPS (+ reaction):

| Sample, label | n | price only | + EPS | bootstrap Δ (90% CI) |
|---|---|---|---|---|
| emergence, 2x model-book leader | 196,445 | 0.819 | 0.811 | −0.008 (−0.013 to −0.003) |
| top-RS, 2x in 252 sessions | 37,825 | 0.623 | 0.617 | |
| break, new high in 120 | 3,431–4,176 | 0.550 | 0.550 | |
| break, final top (250) | | 0.539 | 0.544 | (−0.002 to +0.012) |
| break, RS 90 at +63 | | 0.806 | 0.803 | |
| EPS features + RS rating only, 2x leader | | 0.664 (raw RS alone 0.662) | | |

Excess-return regression (126 sessions vs QQQ, per-date IC): emergence flat (difference IC −0.000); top-RS +0.014 → +0.033
(t 3.8; difference t 4.5), mostly 2021, strongest as a "don't buy" screen (bottom decile +1.54R vs +1.16R).

Through entries (owner stop, 50SMA close exit, 0.02 ATR slippage):

| sample (entry) | group | n | mean R | win | 10R+ | 2017–21 | 2022–26 |
|---|---|---|---|---|---|---|---|
| emergence (E1, hindsight fill) | R1 g ≥ 25 & accel | 39,849 | +1.40 | 32.5% | 5.2% | +1.48 | +1.34 |
| | complement | 138,014 | +1.32 | 32.5% | 5.1% | +1.49 | +1.24 |
| | no fundamentals | 7,992 | +1.00 | 31.9% | 4.9% | +0.84 | +1.09 |
| emergence (E1) | R6 beat ≥ 10 & up reaction | 46,416 | +1.46 | 30.3% | 5.7% | +1.51 | +1.43 |
| emergence (E1) | R7 losing money | 9,190 | +1.67 | 30.8% | 5.4% | +2.15 | +1.35 |
| top-RS (E1) | R1 | 15,127 | +1.58 | 28.0% | 4.8% | +1.21 | +1.79 |
| | complement | 23,205 | +1.45 | 27.9% | 5.6% | +1.62 | +1.34 |
| top-RS (E1) | R7 losing money | 8,546 | +1.67 | 30.5% | 5.5% | +2.37 | +1.25 |
| break (E5, honest) | R3 g ≥ 25 & beat | 2,377 | +0.69 | 35.5% | 2.2% | +0.66 | +0.70 |
| | complement | 2,196 | +0.50 | 34.7% | 1.9% | +0.70 | +0.39 |
| break (E5) | R1 | 1,750 | +0.51 | 34.9% | 2.2% | +0.42 | +0.57 |
| | complement | 2,823 | +0.65 | 35.3% | 2.0% | +0.83 | +0.55 |
| break (E5) | R7 losing money | 978 | +0.96 | 24.5% | 3.1% | +1.50 | +0.63 |
| | complement | 3,595 | +0.50 | 38.0% | 1.8% | +0.44 | +0.54 |

Within RS × ATR% strata, rule minus complement in R (the study's E1 / E5 read, and our honest-fill recheck):

| sample | rule | study (E1 hindsight; breaks E5) | halves | **honest recheck (E3 PDH break; breaks E5)** | halves | n on / off (recheck trades) |
|---|---|---|---|---|---|---|
| emergence | earnings-day volume top vs bottom fifth (per date) | +0.31 | +0.41 / +0.25 | **+0.10** | +0.22 / +0.03 | 46,642 / 45,294 |
| emergence | R1 g ≥ 25 & accel | +0.07 | +0.01 / +0.10 | +0.06 | +0.07 / +0.04 | 51,807 / 179,149 |
| emergence | R6 beat ≥ 10 & up reaction | +0.16 | +0.03 / +0.22 | +0.09 | +0.08 / +0.09 | 60,477 / 170,479 |
| emergence | surprise top vs bottom fifth | +0.17 | +0.26 / +0.11 | +0.09 | +0.17 / +0.04 | 45,837 / 45,452 |
| emergence | R7 losing money | +0.34 | +0.84 / +0.03 | +0.21 | +0.47 / +0.04 | 11,544 / 219,412 |
| top-RS | earnings-day volume top vs bottom fifth | +0.01 | −0.10 / +0.13 | **+0.14** | +0.03 / +0.21 | 9,995 / 9,332 |
| top-RS | R1 g ≥ 25 & accel | +0.10 | −0.46 / +0.43 | −0.03 | −0.18 / +0.08 | 19,552 / 29,804 |
| top-RS | R6 beat ≥ 10 & up reaction | −0.21 | −0.09 / −0.26 | −0.13 | −0.17 / −0.10 | 21,368 / 27,988 |
| top-RS | R7 losing money | +0.27 | +1.04 / −0.19 | +0.18 | +0.86 / −0.26 | 10,974 / 38,382 |
| 15% breaks | R3 g ≥ 25 & beat | +0.20 | +0.05 / +0.31 | +0.20 (same E5) | +0.05 / +0.31 | 2,377 / 2,196 |
| 15% breaks | earnings-day volume top vs bottom fifth (per year) | +0.21 | −0.93 / +0.74 | +0.21 (same) | −0.93 / +0.74 | 915 / 889 |
| 15% breaks | surprise top vs bottom fifth | +0.56 | +0.62 / +0.51 | +0.56 (same) | +0.62 / +0.51 | 867 / 881 |
| 15% breaks | R1 g ≥ 25 & accel | −0.17 | −0.37 / −0.00 | −0.17 (same) | −0.37 / −0.00 | 1,750 / 2,823 |

(Study column = `strata.csv`; the recheck reproduced its 15% break rows exactly, which checks the script.) Reading: on an honest entry the earnings-day volume read keeps its sign in both halves on emergence and among
RS 90+ names (+0.10 to +0.14R; smaller than the study's +0.31R on emergence, larger than its +0.01R among RS 90+ names,
where the hindsight fill had hidden it); EPS growth + acceleration keeps a small +0.06R on emergence and is flat among
RS 90+ names; R6 (big beat + up reaction) flips negative among RS 90+ names.

Other reads (study, E1 unless marked): inside option 2's own flag, R1 +1.86R (4,041) vs +1.56R (10,233), by half +1.60 vs
+2.11 (2017–21) and +1.95 vs +1.38 (2022–26); top-RS R1 above the QQQ 200SMA +1.78 vs +1.56, below +0.80 vs +1.05.
Losing money: emergence 2x-leader rate 6.8% vs 1.2% (+3.4 points inside strata), by-year R gap +0.28, +1.32, +2.03, −0.26,
−0.08, −0.58, −0.49, +1.47, −0.01 (2017–2025); at the break nh120 64% vs 56%, leg2x 37% vs 15%, final250 23% vs 30%, below
the QQQ 200SMA −0.10R vs +0.60R. Missing EPS is not random: break events without EPS growth E5 +0.10R vs +0.60R with it
(new listings, recent IPOs, foreign filers: more tail, worse U&R).

### The case for each finding (pitch, ours)

**Earnings-day volume (the market's reaction).** *Concept:* first-session volume after the report vs its 50-day average,
top fifth vs bottom fifth on the same date. *Why it might make money:* a heavy-volume reaction is the footprint of
institutions repositioning on the news, the closest price-data proxy for "fund buying"; big funds can't finish in a day, so
heavy first-day volume predicts more buying later and the stock comes back to be bought. *Evals:* the best univariate
earnings-timed feature (RS-controlled AUC 0.598 for the 2x leader; per-date IC with 126-session excess +0.030, t 6.0); 8 of
9 years ahead, ahead inside all 5 price-score quintiles (+0.03 to +0.53R, E1); on an honest entry +0.10R (emergence) and
+0.14R (top-RS) within strata, both halves positive. Weak spot: small, and at the 15% break it flips by half.

**EPS ≥ 25% and accelerating.** *Concept:* the plain IBD screen. *Why:* accelerating growth forces estimate revisions over
several quarters, which brings slow, persistent institutional buyers. *Evals:* model AUC flat; through entries a small,
steady tilt on emergence (+0.06R honest, +0.07R study, 7 of 9 years); fails at the break (−0.17R); among RS 90+ names it
helped only after 2022. Context, not a gate.

**EPS ≥ 25% and a beat, at the break.** +0.69R vs +0.50R on E5 (the honest fill), higher under every stop in the menu (day
low +1.49 vs +1.19; 7% +0.12 vs 0.00; 1 ATR +0.10 vs +0.02; 60-session time exit +1.02 vs +0.68), +0.20R within strata, 6 of
9 years; but 2017–21 only +0.05.

**Losing money and the 2x run (surprise).** The biggest re-ratings came from companies with EPS ≤ 0, the opposite of IBD's
rule: the market prices future earnings in story stocks. It pays only when risk appetite is high (2019–20, 2025) and hurts
in down tapes; gating on "must have earnings" would have cut the 2019–21 tail.

**Model-level: price already holds what EPS says.** No ranking lift anywhere (AUC flat to −0.016); the top of the list
improves a little (lift@10 +0.08 to +0.24) but its R does not. Exception: among RS 90+ names EPS adds a small 6-month
excess-return signal (IC +0.02 to +0.03, t 4), best as a "don't buy" screen and in the 2021 unwind.

**Coverage.**

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| 1 path | nh60 / nh120 / nh250 by rule and quintile | break R7 nh120 64% vs 56% | small, not flat |
| 2 R through entries | E5 (break), E1 / E3 (others), stop menu, exits, halves, tapes, years, strata, price-score quintiles; honest E3 recheck | reaction volume +0.10 / +0.14R honest strata | not flat (small) |
| 3 distribution | 2x legs, MFE 252, 10R+ share, max | losing money 2x 6.8% vs 1.2% | not flat (era-bound) |
| 4 time / opportunity | 126-session excess vs QQQ, IC, regression | top-RS regression IC +0.033 vs +0.014 | not flat (top-RS) |
| 5 leadership | leader63 / RS 90 in 63 | R2 leader63 13.5% vs 8.0% (emergence) | price already has it |
| 6 trader side | flag × rule, cost of filtering | gating on EPS drops the 2019–21 tail | measured |
| 7 ranking | AUC, AUC in RS bins, lift, precision@k, Brier, calibration, bootstrap | lift@10 +0.08 to +0.24 | flat-to-down on AUC |
| 8 rule | no "no edge": families 2, 4, 5 show small real edges | | |

**Gaps.** Fund buying and sales growth (SEC blocked; allowing `www.sec.gov` and `data.sec.gov` would give XBRL companyfacts /
frames with filing dates and the quarterly 13F data sets: no paid data needed); estimate revisions over time; peer EPS
strength; the 10% break depth; rule 15 floors (noise line, drop top 1 / top 3) not run on the reaction-volume read.

## § 4 Chart-image and sequence models vs hand features (`chart/`)

**Question.** Our features are "only heuristics of what appears on charts" (owner, rule 16). Does a model that reads the
chart itself find what our ~140–340 hand features miss?

**Data and design (ours).** Generic set: every 5th session from row 260, liquid, app RS ≥ 80, not SPY / QQQ: 118,023
stock-days (96,896 in the 2020–26 test years). Labels: new 252-session closing high within 60 sessions (`y_nh60`); +2 ATR
before −1 ATR in 20 (`y_race`); RS ≥ 90 at +63; 60-session return rank; R of the first honest U&R of the prior-day low
within 20 sessions, **filled at that day's close** (issue #710's honest fill), full stop × exit menu. Event sets: option 1's
15% and 10% breaks (E5 R). Inputs (decision at t's close): `img120` 2 × 64 × 120 picture (OHLC bars on a log scale
normalised to the window, volume panel, 21EMA / 50SMA / 200SMA channel); `img250` 250 sessions as 125 two-day bars plus an RS
line channel; `seq120` the same 120 bars as 12 numeric channels (returns in mean-range units, range, volume vs 50-day,
distance to the MAs, position in range, RS line not range-normalised, mask). Models: 2D CNN (20k parameters), 1D CNN (39k),
multitask heads, AdamW, one-cycle LR 2e-3; images 15,000 training rows a block, ≤ 3 epochs; sequences 30,000 rows, ≤ 4
epochs; seeds img120 × 3, img250 × 2, seq120 × 3. Walk-forward blocks 2020–21, 2022–23, 2024–25, 2026, each trained on rows
with t ≤ block start − 63. Hand baselines: LightGBM on 141 hand features (all rows, and a 15k-row "cap" for equal data);
events: LightGBM on ~340 event features, yearly walk-forward; the green-flag count. Blends: per-date rank mean, 50/50.
CPU only, shared 4-core box.

### Results

Ranking, generic set, test 2020–26 (n 92,543):

| target (base) | score | AUC | lift@10% | top 10 a day | Brier | per-date IC |
|---|---|---|---|---|---|---|
| new high in 60 (68.6%) | hand (all rows) | 0.755 | 1.33x | 93.1% | 0.185 | 0.43 |
| | hand, 15k rows | 0.751 | 1.34x | 93.1% | 0.186 | 0.42 |
| | sequence-120 (3 seeds) | 0.726 (0.704–0.731) | 1.31x | 91.4% | 0.185 | 0.40 |
| | image-120 (3 seeds) | 0.558 (0.532–0.577) | 1.11x | 82.3% | 0.214 | 0.19 |
| | image-250 + RS (2 seeds) | 0.533 | 0.97x | 80.2% | 0.216 | 0.17 |
| | blend sequence + hand | 0.757 | 1.34x | 93.1% | | 0.43 |
| | blend image + hand | 0.720 | 1.32x | 92.5% | | 0.37 |
| RS ≥ 90 at +63 (30.7%) | hand | 0.758 | 2.55x | 89.1% | 0.172 | 0.43 |
| | sequence-120 | 0.724 | 2.42x | 88.8% | 0.181 | 0.40 |
| | image-250 + RS | 0.674 | 2.07x | 72.1% | 0.200 | 0.29 |
| | image-120 | 0.579 | 1.48x | 55.2% | 0.209 | 0.15 |
| | blend sequence + hand | 0.772 | 2.59x | 90.4% | | 0.44 |
| +2 / −1 ATR race (34.4%) | hand / sequence / image / blend | 0.516 / 0.501 / 0.498 / 0.513 | ~1.0x | | | ~0.01 |
| 60-day return top fifth (24.9%) | hand / sequence / image-120 / image-250 | 0.520 / 0.499 / 0.482 / 0.463 | | | | 0.031 / 0.024 / 0.000 / −0.011 |

The image is below the hand model in all 7 years; the sequence in 6 of 7. Both tapes keep the gap.

Through entries (return-rank head, per-date fifths, honest U&R, owner stop, 50SMA exit, deduped):

| score | Q5 R (n) | Q1 R (n) | Q5 win / avg win / avg loss | Q5 PF | 2020–21 Q5 / Q1 | 2022–26 Q5 / Q1 |
|---|---|---|---|---|---|---|
| hand | **+0.266** (16,223) | +0.022 (15,906) | 23.9% / +4.30 / −1.00 | 1.35 | +0.175 / +0.127 | +0.296 / −0.012 |
| blend image + hand | +0.248 (16,402) | +0.033 | 21.8% / +4.82 / −1.03 | 1.31 | +0.039 / +0.213 | +0.315 / −0.026 |
| image-120 | +0.192 (16,445) | +0.109 (16,136) | 20.0% / +5.12 / −1.04 | 1.23 | −0.033 / +0.341 | +0.265 / +0.031 |
| sequence-120 | +0.166 (15,886) | +0.104 (15,500) | 21.6% / +4.52 / −1.03 | 1.21 | +0.086 / +0.276 | +0.193 / +0.049 |
| image-250 | +0.001 (16,932) | +0.145 (16,664) | | | +0.121 / +0.185 | −0.037 / +0.132 |

Median R −1.0 everywhere (tight stop, long tail). One 733R trade sits in every top fifth (−0.045R without it; order holds).
Stop menu Q5 − Q1, hand: +0.24 owner stop, +0.48 prior-day low, +0.27 day low, +0.14 swing low, +0.16 7%, +0.22 1 ATR, +0.13 2
ATR. Up tape: hand + image blend +0.373 vs +0.085R; down tape every fifth loses.

Events (15% breaks, test 2020–26, n 4,216), AUC:

| label (base) | green count | event LightGBM (340) | sequence | image-120 | image-250 |
|---|---|---|---|---|---|
| new high in 60 (43.3%) | **0.619** | 0.592 | 0.579 | 0.512 | 0.454 |
| new high in 120 (59.8%) | **0.610** | 0.552 | 0.553 | 0.514 | 0.471 |
| not a final top 250 (73.2%) | **0.619** | 0.548 | 0.525 | 0.501 | 0.468 |
| 2x leg in 250 (22.0%) | **0.638** | 0.621 | 0.555 | 0.487 | 0.369 |
| RS ≥ 90 at +63 (36.7%) | 0.711 | **0.805** | 0.618 | 0.516 | 0.355 |

E5 R by per-year fifth: green count +0.24 / +0.20 / +0.36 / +0.80 / **+1.20R** (2020–21 top +2.11, 2022–26 +0.86); image-120
not monotone (+0.34 / +0.92 / +0.48 / +0.33 / +0.74). Inside each green-count level the image adds nothing (AUC 0.43–0.53).

Inside the models: the sequence score is 79% explained by our hand features (RS-line drawdown, % from the 52-week high);
image-120 42%; the part no hand feature explains has no skill (residual AUC 0.47–0.51 on every label). The image model
likes a flat base with flat MAs and a push to the range high at the right edge, weights the MA channel most (36%), and its
top charts rose +8.4% vs +2.7% in its 2025 test year, but over 2020–26 that head's IC is about 0.

### The case for each finding (pitch, ours)

**A chart reader does not beat our hand features at this size.** *Concept:* give a small neural net the chart itself, as a
picture or as raw bars, and let it learn what matters the way a trader's eye does. *Why it might make money:* if the edge
lives in shapes we haven't named (base texture, volume dry-up, hugging the 21EMA), a chart reader would find uncrowded
information. *Evals:* above; the picture throws away absolute scale (how far from the high, how volatile), which is what our
best features measure; the same bars as numbers do far better (0.73 vs 0.56). Weak spot of the test itself: ~13–25k charts
a block, 3–4 epochs on a shared CPU. It shows nothing easy is left, not that a ResNet-scale model on every session with a
GPU would fail.

**The sequence model rediscovers our features.** Rank correlation 0.80 with the hand model; its blend reached 0.772 on RS
90, but § 5's seed control shows the hand model blended with its own other seeds reaches the same 0.772, so the gain is
noise averaging, not new information.

**The green-flag count beats every model on breaks.** A 4-point count of slow, robust facts can't overfit 4–7k events;
340-feature models and chart nets can. Caveat: the flag thresholds came from the tops study on all years, so the count is
not a clean walk-forward (the models are).

**"Will it make a new high" is not "is it a good trade".** The top fifth by new-high odds hits a high 91% of the time but
earns about 0R vs +0.11R for the bottom fifth: calm names near highs pay small R. The chart models learned the same trap.

**Coverage.**

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| 1 path | new high 60 (generic), races, events new high 60 / 120, not-final | hand / blend 0.755–0.757; greens 0.61–0.62 on breaks | no (hand, sequence); image weak |
| 2 R through entries | honest U&R, 9 stops × 4 exits + BE, fifths, halves, years, tape; events E5 | hand Q5 +0.266R vs +0.022R; greens Q5 +1.20R vs +0.24R | no; image unstable |
| 3 distribution | win, avg win / loss, median, p10 / p90, 5R+ / 10R+, max, PF; 2x leg | hand Q5 PF 1.35; greens 2x AUC 0.638 | image flat |
| 4 time / opportunity | 60-day return and excess vs QQQ by fifth | hand / sequence +1.7 points | image flat |
| 5 leadership | RS ≥ 90 at +63 | blend 0.772 (= seed control) | no |
| 6 trader side | entries per fifth | equal | no separate cost table |
| 7 ranking | AUC, lift, top 10, Brier, IC, years, tape, seeds, correlation, stack | see tables | image calibrated worse |
| 8 rule | no "no edge": weak positive path skill, unstable R edge | | |

**Gaps.** Bigger nets, more charts (every session, the whole universe, RS < 80), GPU, pre-training; weekly / intraday
charts; a group or QQQ chart beside the stock; a picture with an absolute price axis; option 2 emergence events; a direct R
target; no account sim.

## § 5 tsfresh's generic time-series features vs our hand features (`tsfresh/`)

**Question (the owner's "cast a wide net").** Does an automatic, generic feature factory (autocorrelation, entropy, FFT,
change quantiles, trend fits, peaks, energy by chunk …) find anything our hand features and the chart models miss?

**Design (ours).** Rows: the chart study's generic set, every 2nd sample date (every 10th session): 59,162 rows (46–48k in
2020–26 test years), whole cross-section per date kept; events: every 15% and 10% break. Series ending at t: log return;
close vs the window's closing high; volume vs its 50-day average; range / prior ATR14; RS line = close / SPY (log; the chart
study used QQQ). Windows: last 120 and last 60 sessions. A curated subset of tsfresh 0.22 `EfficientFCParameters`: 75
values per series per window = **1,500 features a row** (slow model-fit calculators dropped; change_quantiles,
agg_linear_trend, fft_coefficient, cwt thinned; list `CURATED` in `tsf_build.py`); `tsf_build.py check` proves 750 of 750
columns equal `tsfresh.extract_features`. Feature selection **inside training folds only** with tsfresh's
`calculate_relevance_table` (FDR 0.05, Benjamini–Yekutieli; keep the 300 smallest p). Same folds as the chart study.
LightGBM with the chart study's parameters. **Control (new): the hand model with other random seeds, averaged** — any
"blend gain" must beat it. Two residual tests: simple (per-date OLS on the hand score) and strict (score rank minus a
leave-one-block-out LightGBM prediction of it from the 141 hand features).

### Results

Ranking, generic, test 2020–26:

| label (base) | hand | tsfresh only | hand + tsfresh | blend hand + tsfresh | **control: hand + hand seeds** | hand_full + 1D-CNN |
|---|---|---|---|---|---|---|
| new high in 60 (68.7%) | 0.761 | 0.743 | 0.762 | 0.759 | 0.760 | |
| RS ≥ 90 at +63 (30.8%) | 0.757 | 0.722 | 0.757 | 0.767 | **0.772** | 0.772 |
| race (33.6%) | 0.510 | 0.506 | 0.503 | | | |
| 60-day return top fifth (25.1%) | 0.523 | 0.503 | 0.517 | | | |

Hand + tsfresh within 0.003 of hand in every year 2020–26; tsfresh alone trails hand in 6 of 7 years (new high) and 7 of 7
(RS 90). Hand features explain 77% / 61% / 4% of the tsfresh score (new high / RS 90 / return rank).

Residuals: strict residual AUC 0.516 (new high) / 0.515 (RS 90) vs control 0.495 / 0.486 and 1D-CNN 0.508 / 0.514. The
simple residual (0.57) is an artifact: the no-information control also scores 0.55–0.56 on it.

Through entries (return-rank head, per-date fifths, owner stop, 50SMA exit):

| score | Q5 R (n) | Q1 R | PF Q5 | 2020–21 Q5 / Q1 | 2022–26 Q5 / Q1 | up tape Q5 / Q1 | down tape Q5 / Q1 |
|---|---|---|---|---|---|---|---|
| hand (same rows) | +0.204 (9,331) | +0.025 | 1.27 | +0.228 / +0.149 | +0.197 / −0.015 | +0.297 / +0.103 | −0.168 / −0.280 |
| tsfresh only | +0.321 (9,338) | +0.065 | 1.42 | +0.107 / +0.212 | +0.391 / +0.017 | +0.466 / +0.167 | −0.251 / −0.332 |
| hand_full (all history) | +0.319 (9,316) | −0.000 | 1.42 | +0.179 / +0.089 | +0.365 / −0.029 | +0.444 / +0.097 | −0.181 / −0.375 |
| control: hand_full + hand seeds | +0.366 | −0.026 | 1.48 | | | | |
| strict residual of tsfresh | +0.310 (9,348) | +0.037 | | spread +0.04 | spread +0.35 | spread +0.33 | spread +0.04 |

Year spreads (Q5 − Q1) of the strict residual, 2020–26: +0.10, −0.03, +0.10, −0.16, +0.28, **+1.70**, −0.23; without the
biggest trade +0.20R. Stop menu: tsfresh's spread is never better than the hand model's or the control's under any stop
(prior-day low +0.42 vs +0.71 vs +0.88).

Events (15% breaks, test 2020–26): new high in 60 AUC green count 0.618, tsfresh 0.582, event LightGBM 0.592, hand + tsfresh
0.580; not-a-final-top 0.617 vs 0.508 (tsfresh found **0** relevant features in the 2020 and 2021 training years) vs 0.548.
E5 R top fifth: green count +1.05R vs bottom +0.28R; greens blended with tsfresh +1.24R vs +0.18R, but only in 2020–21
(2022–26 +0.95R vs +0.97R for greens alone).

### The case for each finding (pitch, ours)

**A generic feature factory doesn't beat our hand set, and adding it changes nothing.** *Concept:* 75 standard statistics
over five series, 1,500 numbers a stock-day, selected in training years only. *Why it might make money:* a blind library
might find a rhythm or asymmetry no trader names. *Evals:* tsfresh is predictive on its own (0.72–0.78) but collapses onto
about five hand features: RS-line drawdown, days since the high, distance above the MAs, volatility, the 126-day return.

**Blend gains are noise averaging; bag the hand model first.** The hand model blended with its own other seeds matches or
beats every "new model" blend (RS 90 0.772) and has the best R spread of all (+0.39R owner stop, +0.88R prior-day low).
Cheapest ranking gain here: 3–5 seeds of the hand model. Every future blend claim should carry this control.

**One weak lead: a return / volume "echo".** tsfresh's return-rank head leans on 5- and 8-day return autocorrelation,
up/down asymmetry and whether heavy-volume days keep building; none correlates above 0.10 with any hand feature. *Why it
might pay:* steady accumulation (an order worked over days) would show as echoing returns. *Evals:* strict residual
+0.31R vs +0.04R, but 4 of 7 years and +1.70R of it in 2025; +0.04R in 2020–21 and in the down tape. A lead, not an edge.

**On breaks, the 4-point green count beats 1,500 features.** As in § 4.

**Coverage.**

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| 1 path | new high 60, race, events new high 60 / 120, not-final | tsfresh 0.743 alone; + hand = hand | flat as an addition |
| 2 R through entries | honest U&R, stop × exit menu, fifths, halves, years, tape, ex-max; events E5 | strict residual +0.31R vs +0.04R | 2025-heavy; never beats hand or control |
| 3 distribution | win, avg win / loss, median, 5R+ / 10R+, max, PF; 2x leg | tsfresh 2x-leg head on breaks 10R+ 4.2%, PF 2.53 | volatile names |
| 4 time / opportunity | 60-day return and excess by fifth; 120-day excess on breaks | none better than hand | flat |
| 5 leadership | RS ≥ 90 at +63 | = hand | flat as an addition |
| 6 trader side | entries per fifth | equal | no cost table |
| 7 ranking | AUC, lift, top 10, Brier, ECE, IC, years, halves, tape, two residuals, seed control, stack | | flat as an addition |
| 8 rule | no "no edge": real skill alone, one weak new read | | |

**Gaps.** Full `EfficientFCParameters` (dropped Langevin, Friedrich, ADF, AR …) and `ComprehensiveFCParameters`; every 5th
session; OBV / accumulation, gaps, group and index series, weekly bars, 250-session windows; option 2 events; the echo reads
as hand features with a seed control.

## Gaps and walls (all five studies)

- **Network:** `www.sec.gov`, `data.sec.gov` (so edgartools and the SEC XBRL / 13F data sets) and `huggingface.co` (so
  Google's TimesFM weights) are blocked in this sandbox; the owner's suggestions to try them could not be carried out here.
  No GPU credentials (Colab or other) are available to the sandbox, so the chart models ran on a shared 4-core CPU.
- **Survivorship:** today's 2,308 names; the account CAGRs are upper bounds; comparisons between variants share the bias.
- **Daily-bar fills:** the break lists' stop width and the U&R fill day are read from the full daily bar (the study's hourly
  walk found daily U&R R ~15–30% above an hourly walk); the fundamentals study's emergence / top-RS E1 is the hindsight fill
  (rechecked here on E3).
- **Not run anywhere here:** rule 15 floors on the fundamentals and tsfresh reads (noise line, drop top 1 / top 3); a
  bootstrap over start dates in the account sims; commissions and liquidity caps on position size.
- **Inputs that can't be refetched byte for byte:** the Yahoo earnings-calendar cache (2,306 files): per-file sha256 in
  `knowledge/leader_greens/next/fund/raw_earnings_SHA256.txt`; every derived input's sha256 in
  `knowledge/leader_greens/next/INPUTS_SHA256.txt`. The Lab trade file the sizing study read is the repo's
  `data/research/lab_trades.json`, sha256 `b649206f0bc5aa56a4b96d4ed79af4af8d1ca5b85f3b733b4bc23aea95591d40` (last changed in
  commit b2b4f64f, 2026-12-23). Where the frozen copies of large inputs live is the owner's open question on PR #718
  (rule 18); until then they stay in the channel folder `/mnt/project-files/leader-greens/`.

## Who ran what

- The five studies: five subagents of the quant-3 channel's main session (2026-12-24), each briefed with
  `knowledge/leader_greens/BRIEF_COMMON.md`, `knowledge/leader_greens/next/BRIEF_NEXT.md` and a one-paragraph task (account
  sim at 0.5% risk; the owner's dynamic-sizing idea; IBD-style fundamentals; chart-image model vs hand features; tsfresh
  wide net). The model and effort level are not recorded in the reports. The sizing study reused the portfolio study's
  account code unchanged; tsfresh reused the chart study's rows, folds and hand models.
- This repo copy (a documentation subagent, Claude Opus 5.5, 2026-12-24): copied every script, made the data location an
  env var (`LG_ROOT`), and re-checked from the repo copy against the channel's outputs: `portfolio/sim_portfolio.py` (all 55
  rows of `portfolio_results.csv` identical), `sizing/tables.py` (`tables.md`, `results_all.csv`, `chosen.csv`,
  `years.csv`, `shuffle.csv` identical), `chart/tape.py` (`res_tape.csv` identical). It added
  `fund/followup_honest_fill.py` (the E3 recheck in § 3; its 15% break rows reproduce `strata.csv`). It did not rerun the
  model training (chart, tsfresh, fundamentals walk-forward) or the 855 sizing runs (~30 min).

## Files

| Path | What |
|---|---|
| `scripts/leader_greens/next/portfolio/sim_portfolio.py` | account sim, 5 sets × 11 variants + QQQ → `portfolio_results.csv/json`, `curves/` (~1 min) |
| `scripts/leader_greens/next/sizing/prep_sizing.py` | the three lists with every entry-time fact → `trades_<set>.parquet`, `market_daily.parquet` (~3 min) |
| `scripts/leader_greens/next/sizing/sizing_lib.py` | the account (same rules as `sim_portfolio.py`) with a per-trade risk |
| `scripts/leader_greens/next/sizing/sim_sizing.py` | 855 rule runs, 2018–21 picks, matched flat, shuffles, drop top 3, Monte Carlo (`SETS`, `N_SHUF` env; ~15 min a list) |
| `scripts/leader_greens/next/sizing/tables.py` | merges the per-set outputs → `results_all.csv`, `chosen.csv`, `years.csv`, `shuffle.csv`, `summary.json`; prints `tables.md` |
| `scripts/leader_greens/next/sizing/signal_splits.py` | per-signal tiers by half → `signal_splits.csv` |
| `scripts/leader_greens/next/fund/fetch_earnings.py` | Yahoo earnings calendar per ticker, cached in `raw/` (workers; ~1 request/s total) |
| `scripts/leader_greens/next/fund/build_fund.py` | quarters + 28 point-in-time features → `quarters.parquet` |
| `scripts/leader_greens/next/fund/fundlib.py` | point-in-time attach, metrics |
| `scripts/leader_greens/next/fund/build_top.py` | the top-RS sample (option 2's builder) → `top/events.parquet` |
| `scripts/leader_greens/next/fund/eval_opt1.py` / `eval_opt2.py` / `eval_xs.py` | breaks; emergence (`--sample=top` for top-RS); excess-return regression |
| `scripts/leader_greens/next/fund/followup_strata.py` / `followup_years.py` / `followup_resid.py` | strata, years, price-score quintiles |
| `scripts/leader_greens/next/fund/followup_honest_fill.py` | **new here:** the strata on the honest E3 entry → `strata_honest_e3.csv` |
| `scripts/leader_greens/next/chart/build_data.py` | windows, labels, hand features (~10 min; windows ~1.2 GB in `$LG_SCRATCH/chartdata`) |
| `scripts/leader_greens/next/chart/chart_model.py` | CNNs (`--variant img120|img250|seq120 --seeds ...`) |
| `scripts/leader_greens/next/chart/hand_models.py` / `analyze.py` / `explain.py` / `saliency.py` / `tape.py` / `fastsim.py` | hand baselines; every comparison; what hand features explain; saliency pictures; tape split; numba R simulator (copy of option 2's) |
| `scripts/leader_greens/next/tsfresh/tsf_build.py` / `tsf_model.py` / `tsf_analyze.py` / `tsf_resid_years.py` | features (~45 min, 2 processes); models; every metric family; residual by year |
| `knowledge/leader_greens/next/<study>/` | each REPORT.md and its small result tables (csv / json); chart saliency summary pictures |
| `knowledge/leader_greens/next/INPUTS_SHA256.txt`, `fund/raw_earnings_SHA256.txt` | sha256 of every large input |

Not committed (size): parquet inputs and predictions, the chart windows (`.npy`, ~1.2 GB), model weights, tsfresh feature
files (471 MB), the per-day equity curves (`portfolio/curves/`, `sizing/curves/`, `sizing/equity_curves.csv`, ~27 MB),
the raw earnings cache (12 MB). All are rebuilt by the scripts.

## Rerun

Python 3.13 with pandas 3.0, numpy 2.5, scipy, lightgbm 4.7, scikit-learn, pyarrow, numba, yfinance, torch (CPU), tsfresh
0.22, Pillow (not in `requirements*.txt`; the channel sandbox had them preinstalled). From the repo root:

1. **Data root.** `export LG_ROOT=/mnt/project-files/leader-greens` (or any folder; the next/ scripts read it; the older
   `scripts/leader_greens/*.py` hard-code that path, so the simplest is to use it or symlink it). Create
   `$LG_ROOT/code` as a symlink to the repo's `scripts/leader_greens` (the older scripts import from there).
2. **Panel.** Fetch the 10-year bar cache from the `research-data` branch (`knowledge/findings-index.md` § Data), convert
   with `scripts/leader_greens/build_panel.py` (it writes `/home/user/panel`; move to `$LG_ROOT/panel/`), add
   `vix.parquet` (yfinance ^VIX close) and today's `data/themes/industry_members.json` / `theme_members.json`. Compare with
   `knowledge/leader_greens/next/INPUTS_SHA256.txt`.
3. **Option 1 and 2 events** (`knowledge/leader-greens-2026-12.md` § Rerun): `build_opt1.py`, `addon_opt1_fills.py` →
   `$LG_ROOT/opt1/events_{15,10}b.parquet`; `opt2/build_opt2.py` → `$LG_ROOT/opt2/events.parquet` (~15 min).
4. **Leader-health score (PR #720).** `scripts/leader_greens/score/build_states.py` → `$LG_ROOT/next/score/trades_e5_15.parquet`,
   `score_at_break.parquet` (see that PR's Rerun).
5. **§ 1 account sim:** `python3 -I scripts/leader_greens/next/portfolio/sim_portfolio.py` (~1 min). Check: 3+ flags main
   CAGR 0.388, max DD −0.392; all breaks 0.274 / −0.339; QQQ 0.176.
6. **§ 2 sizing:** `python3 -I scripts/leader_greens/next/sizing/prep_sizing.py` (~3 min; reads `data/research/lab_trades.json`,
   sha256 above), then `SETS=brk_all,brk_g3 python3 -I scripts/leader_greens/next/sizing/sim_sizing.py` (~18 min) and
   `SETS=lab30 python3 -I scripts/leader_greens/next/sizing/sim_sizing.py` (~15 min), then
   `python3 -I scripts/leader_greens/next/sizing/tables.py > $LG_ROOT/next/sizing/tables.md` and `signal_splits.py`. Check:
   all-breaks stop width ≤ 0.7 ATR f10 CAGR 51.1%, MAR 1.53; flat 0.5% 27.4% / 0.81.
7. **§ 3 fundamentals:** `fetch_earnings.py 0 4` … `3 4` in parallel (cached; Yahoo's calendar changes, so a refetch is
   close, not identical: compare `raw_earnings_SHA256.txt`), `build_fund.py`, `eval_opt1.py`, `eval_opt2.py`,
   `build_top.py`, `eval_opt2.py --sample=top`, `followup_strata.py`, `followup_years.py`, `followup_resid.py`,
   `eval_xs.py opt2`, `eval_xs.py top`, `followup_honest_fill.py` (all `python3 -I scripts/leader_greens/next/fund/<name>`).
   Check: emergence R1 n 39,849, mean R +1.398; honest E3 reaction-volume strata +0.10.
8. **§ 4 chart:** `build_data.py` (~10 min), `hand_models.py` (~5 min), `chart_model.py --variant img120 --seeds 0,1,2`,
   `--variant img250 --seeds 0,1`, `--variant seq120 --seeds 0,1,2` (CPU: tens of minutes each), `analyze.py`,
   `explain.py`, `saliency.py img120`, `saliency.py img250`, `tape.py`. Check: hand nh60 AUC 0.755, image-120 0.558.
9. **§ 5 tsfresh:** `tsf_build.py all` (~45 min; `tsf_build.py check` first), `tsf_model.py events ev15`, `tsf_model.py bag
   ev15`, the same for `ev10`, `tsf_model.py generic`, `tsf_analyze.py generic`, `tsf_analyze.py events ev15`, `events ev10`,
   `features`, `evfeatures ev15`, `stack`, `tsf_resid_years.py`. Check: hand + tsfresh nh60 AUC 0.762; seed control RS 90
   0.772.

## Where each finding goes

Rule 17 order (size next to the plain list, steps, eras and years, trader sense; footnotes second). The app shows tested
results, never sizing advice (CLAUDE.md § facts, not advice), so the sizing results are shown as tested account results,
not as "size up / down". Floors below = rule 15's (both halves, noise line, drop top 1 / top 3).

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| 3+ green flags as an account's entry list at 0.5% risk | 38.8% CAGR, −39% DD, Sharpe 1.05 vs all breaks 27.4% / −34% / 0.86, QQQ 17.6%; 1,243 trades | 8 of 9 years ahead (passed); profit ex top 10 negative (fails, a tail book; the baseline fails it too); noise not run; one path | Lab (account-sim section beside the leader-greens study); the trade-level result is already headed for the leader health card (PR #720) | not yet |
| Risk per trade sets how many names a 0.1-ATR-stop book holds | all breaks 0.25%: 32.9% CAGR, −26% DD vs 0.5%: 27.4% / −34% | all 5 sets and three exits checked; halves not split | Lab (method fact for any sizing discussion); not a trading-screen item | not yet |
| Size the leader-break U&R by stop width (≤ 0.7 ATR 0.5%, wider 0.1%) | 51.1% CAGR, MAR 1.53 vs flat 0.5% 27.4% / 0.81; trade level +0.91R (3,583) vs −0.35R (1,403) | both halves (passed: MAR 3.04 / 1.21 vs 1.07 / 0.66), shuffle 100th (passed), drop top 3 46% vs 23% (passed), 9/9 years; daily-bar width at the fill (hourly rerun not run) | Lab now; proposed card line on the leader health card's U&R line ("stop width at the fill; tested ≤ 0.7 ATR +0.91R vs −0.35R") after the hourly rerun (SIZING-CARD-CHECKS) | not yet |
| The combo (stop width + VIX + stream + journal) | MAR 1.71, worst 12 months −10% vs flat 0.81; without stop width matched −0.02 | halves, shuffle 100th, drop top 3 passed; carried by stop width | Lab only (no extra edge beyond stop width) | not yet |
| A learned sizing model finds only stop width | with it 2022–26 matched +0.50; without −0.21 / −0.04 / −0.15 | walk-forward by year | Lab only (method fact) | not yet |
| Lab Top 30: full size only when 65%+ of RS 90 leaders are above their 50-day | MAR 0.64 vs 0.36, 2022–26 1.05 vs 0.53 (matched +0.54) | both halves (passed), shuffle 100th (passed), drop top 3 MAR 0.64 (passed); per signal the weak-breadth trades were better (+0.64 vs +0.48R) | Lab now; market-wide, so a billboard reading candidate once the cluster read is tested as a sign (SIZING-CARD-CHECKS) | not yet |
| Lab Top 30: full size at 5–6 of 6 checks | MAR 0.54 vs 0.36, 2022–26 0.90 vs 0.53 (matched +0.34) | both halves (passed), shuffle 95th (passed), drop top 3 not run | Lab now; proposed line on the existing checklist card (`topRsChecksTestedText`) after the drop-top-3 run (SIZING-CARD-CHECKS) | not yet |
| 3+ greens: cut to 0.2% at 8%+ under the 20-day equity high | MAR 1.24 vs 0.99, 2022–26 1.05 vs 0.88 | shuffle 99–100th, drop top 3 passed; the same family picks the opposite on all breaks | Lab only (direction unstable across lists) | not yet |
| Hot hand / cold hand, week batting, entry-type momentum | no stable direction; entry type −0.17 matched in 2022–26 | 2018–21 pick → 2022–26 | Lab only (tested, nothing to act on) | not yet |
| Earnings-day volume in the top fifth | honest entry: +0.10R (emergence) and +0.14R (RS 90+) within strata vs the bottom fifth; study (hindsight fill) +0.31R, 8/9 years | both halves positive on both honest samples (passed); noise line and drop top 1 / 3 not run; flips by half at the 15% break | Lab line now; candidate line on the leader / candidate card ("last report's volume N× the 50-day; tested …") after the floors (EARNINGS-REACTION-LINE) | not yet |
| EPS up 25%+ and accelerating | honest entry +0.06R within strata (emergence, +0.07 / +0.04 by half); −0.03R among RS 90+; −0.17R at the 15% break | halves passed on emergence only; noise not run | Lab line; context line on the candidate card, never a gate (EARNINGS-REACTION-LINE) | not yet |
| EPS 25%+ and a beat at the 15% break | +0.69R vs +0.50R (E5), strata +0.20R, every stop in the menu higher | halves +0.05 / +0.31 (weak first half), 6/9 years; noise not run | Lab line; candidate line on the leader health card with the earnings line (EARNINGS-REACTION-LINE) | not yet |
| EPS models add no ranking lift over price | AUC 0.811 vs 0.819 (2x leader), 0.617 vs 0.623, flat at breaks | walk-forward, date-block bootstrap | Lab only | not yet |
| Losing-money companies made the most 2x runs | emergence 2x 6.8% vs 1.2%; honest strata +0.21R, but 2022–26 +0.04 and −0.26R among RS 90+ | eras disagree in sign on RS 90+ (fails) | Lab only (era effect; a reason not to gate on earnings) | not yet |
| Chart-picture model vs hand features | AUC 0.558 vs 0.755 (new high), 0.579 vs 0.758 (RS 90); R spread flips by half | 7/7 years below hand; seeds | Lab only | not yet |
| Sequence CNN and tsfresh rebuild our hand features | sequence 0.726, tsfresh 0.743 vs hand 0.761; 77–79% explained by hand features | strict residual flat (0.51) | Lab only | not yet |
| Blend gains equal a blend of the hand model with its own seeds | RS 90: control 0.772, tsfresh blend 0.767, CNN blend 0.772 | every label, generic and events | Lab only; method rule for future blend claims (bag 3–5 seeds first) | not yet |
| Green-flag count beats 340 features, chart nets and tsfresh on breaks | new high in 120 AUC 0.61 vs 0.54–0.55; E5 top fifth +1.20R vs +0.24R | both depths, both halves at the top; thresholds not walk-forward | leader health card (PR #720) already shows the count; this is extra evidence there | not yet |
| tsfresh return / volume "echo" (unexplained by hand features) | strict residual top fifth +0.31R vs +0.04R | 4/7 years, +1.70R in 2025; +0.04R in 2020–21 and down tape (fails eras) | Lab only; test as two hand features with a seed control (LEADER-NEXT-LAB) | not yet |
| "Likely new high" is not "good trade" | top fifth by new-high odds 91% hit, ~0R vs +0.11R bottom fifth | chart and tsfresh both | Lab only (a warning for any new-high score) | not yet |
