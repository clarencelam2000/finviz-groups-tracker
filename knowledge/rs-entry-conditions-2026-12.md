# RS entry conditions and the engine exit, 10 years (2026-12-17)

Owner asks (2026-12-17): run the position engine's exit over 10 years; tune the market and stock
conditions for buying high-RS, RS-line-high (RSNH) and RS-line-high-before-price (RSNHBP) names;
try the owner's uptrend (price > rising 21EMA > rising 50SMA) and a follow-through day after an
8% drawdown; try 9/21EMA rising + undercut & rally + a stop cap. The owner's position on
tuning: finding the right conditions IS the work. Report both halves and the years so we can see
where a rule works, without using them as a veto.

Same trades as `picks-sources-study-2026-12.md` (1.17M setup triggers, 2017–2026 Yahoo bars, radar
universe, every set gated at the prior close; R after 0.02 ATR slippage per side, uncapped).
Scripts (research, run from the session scratchpad): `knowledge/picks-sources/` — `deep.py`
(sets + trades), `engine10y.py` (engine exit + 9/21EMA flags), `ablate.py` (engine rule
ablation), `tune.py` (grid), `final.py` (year tables). Grid output: `tune_results.csv` (cells with
≥ 1,000 trades, 50SMA and engine exits).

## 1. The engine exit over 10 years

The engine is `worker-positions/src/advance.js`, as ported in `analyze_r_expectancy._manage_engine`:
- Stop raised to breakeven at +1R on the high.
- Trail on the 20SMA until the 50SMA is above entry, then on the 50SMA.
- Exit on two closes below the 20SMA, on a close below the 50SMA, or on a one-day drop of 3+ ATR.
- Sell 10% at each whole ATR level of 7 or more above the 50SMA.

| Set | Exit | Win % | Avg win | Avg loss | 10R+ | R / trade |
|---|---|---|---|---|---|---|
| Every gated stock | 50SMA close | 15.9 | 5.65 | −1.11 | 2.4% | −0.04 |
| Every gated stock | engine | 22.8 | 2.40 | −0.81 | 1.0% | −0.08 |
| Top 20 RS | 50SMA close | 16.3 | 7.15 | −1.09 | 2.9% | +0.25 |
| Top 20 RS | engine | 23.5 | 2.81 | −0.78 | 1.5% | +0.06 |

The engine keeps losses smaller but cuts the average winner by more than half. Ablation on the
Top 20 RS trades (`ablate.py`):

| Engine variant | R / trade | Avg win | Win % |
|---|---|---|---|
| as built | +0.06 | 2.81 | 23.5 |
| no breakeven at +1R | +0.09 | 2.86 | 26.8 |
| no "two closes below 20SMA" | +0.13 | 3.10 | 23.5 |
| no 20SMA trail (50SMA only) | +0.07 | 4.74 | 15.0 |
| neither 20SMA rule | +0.17 | 6.44 | 12.8 |
| trims off / 3-ATR drop off | ≈ same (+0.06) | | |
| plain 50SMA close exit | +0.25 | 7.15 | 16.3 |

The two 20SMA rules cut the tail. The engine is the owner's live management, so any change is
the owner's call (SPRINT ENGINE-20SMA-TAIL).

## 2. Market rules

Each rule is read at the close before entry, on SPY and QQQ:
- **up** (owner): close > rising 21EMA > rising 50SMA. "Rising" means above its value 5 sessions earlier.
- **ftd** (owner): a follow-through day after an 8% drawdown. A close 8%+ under the 252-session
  closing high starts a correction. The FTD is day 4 or later of the rally attempt (the low day
  is day 1), with a close up 1.25%+ on higher volume than the day before. The regime lasts 40
  sessions, or ends sooner on a close under the rally low. A new FTD needs the rally low broken
  or a new 8% correction from a fresh high. SPY: 16 FTDs; QQQ: 26 (2018-10-16, 2020-04-06,
  2022-10-21, 2023-11-10, 2025-04-22, 2026-04-08, ...).
- **my_up** (the rule from the first cut): SPY and QQQ above their 50SMA, or either one
  rebounding (an 8%+ drawdown in the last 60 sessions and now above a rising 21EMA).
- Share of sessions: up_SPY 51%, up_both 44%, ftd_any 30%, up_or_ftd 72%, my_up 68%.

## 3. Best conditions found

**Top 20 RS, undercut & rally of the prior day's low, the stock's 9EMA and 21EMA both rising
(vs 5 sessions earlier), stop ≤ 1 ATR** (50SMA close exit):

| Market | Trades | R / trade | Win % | Avg win | Avg loss | 10R+ | 2017–21 / 2022–26 |
|---|---|---|---|---|---|---|---|
| any | 3,370 | +0.41 | 12.7 | 11.5 | −1.19 | 3.8% | +0.47 / +0.37 |
| up (SPY) | 1,569 | +0.42 | 11.7 | 12.6 | −1.19 | 4.0% | +0.27 / +0.55 |
| up (both) | 1,317 | +0.35 | 11.9 | 11.7 | −1.20 | 4.0% | +0.21 / +0.48 |
| ftd (SPY) | 845 | **+0.75** | 13.8 | 12.9 | −1.20 | 5.2% | +1.44 / +0.34 |
| up or ftd (either) | 2,406 | +0.53 | 12.1 | 13.1 | −1.20 | 4.2% | +0.53 / +0.53 |
| my_up | 2,210 | +0.61 | 12.1 | 13.8 | −1.19 | 4.5% | +0.59 / +0.64 |
| neither up nor ftd | 964 | +0.12 | 14.2 | 7.9 | −1.18 | 2.7% | +0.26 / +0.05 |

`tune_results.csv` keeps cells with ≥ 1,000 trades, so the ftd (SPY) and "neither" rows are not in it; they come from the full run of `tune.py`.

- By year (my_up): 2018 −0.54, 2019 +0.88, 2020 +2.45, 2021 −0.89, 2022 −0.88, 2023 +0.76,
  2024 +0.51, 2025 +2.34, 2026 +0.32. Losing years: 2018 (chop, −6%), 2022 (bear), and 2021, which
  was NOT an index bear (SPY +27%, uptrend 72% of sessions) but a bear in growth leaders (see § 5.6). The best 5
  months give ~90% of the total R: it is a tail-capture edge.
- With the same filters on every gated stock: +0.02. The RS rank is the edge, and the filters
  sharpen it.
- With the engine exit, the best cell is Top 20 RS, U&R prior low, 9/21 rising, stop ≤ 0.75–1
  ATR, QQQ up: +0.42–0.44.
- Top 50 RS: U&R of the 21EMA in an SPY FTD window, +1.12 (1,222 trades, uneven years).
  Any U&R, stop ≤ 0.75 ATR, in an SPY FTD window: +0.59 (5,106 trades, both halves +0.53+).

**RS-line sets** (any U&R, 9/21 rising, stop ≤ 1 ATR, 50SMA exit):

| Set | any | up_QQQ | up_both | up or ftd | my_up |
|---|---|---|---|---|---|
| RSNH before price | −0.05 | +0.67 (516) | +0.07 | −0.14 | +0.57 (1,146; 2017–21 +1.05, 2022–26 +0.08) |
| RSNH | −0.10 | | −0.24 | −0.17 | +0.12 |

RSNHBP pays in some up-market definitions (QQQ up, my_up), not in others, and its recent half is
weak. Top RS with the same entry is stronger in every market rule tested. Every number is in
`tune_results.csv`.

## 4. Martin Luk's math, checked

The best cell above wins 12% of trades, loses −1.19R on average (gaps and slippage push it past
−1R), and wins +13.8R on average. That is the shape the owner described: many small losses,
winners that run. The engine's 20SMA rules turn that shape into a higher win rate with small
winners.

## 5. Round 2 (2026-12-17): owner exits, 9EMA/21EMA entries, % stop cap, engine in full

Owner asks: try trim 10–20% at +3R to +5R, stop to breakeven, sell the rest on the first close
under the 9EMA; only enter when the stop is < 3% away; replace U&R of the prior low with U&R of
the 9EMA and of the 21EMA; try entry × exit combinations; give everything on the engine.
Scripts: `knowledge/picks-sources/exits.py` (154,697 triggers on the RS lists + a 3% random
control, R under 86 exit variants) and `cuts.py`/`cuts2.py`/`cuts3.py`; results in
`grid_entry_exit.csv`, `grid_owner_exit.csv`, `grid_caps.csv`, `grid_both.csv`, `cuts.json`.
Every row is also in `knowledge/setup-ledger.md`.

### 5.1 The owner's trim-then-9EMA exit

Top 20 RS, U&R prior low, 9/21 rising, stop ≤ 1 ATR, up-or-FTD market (2,406 trades):

| Exit | R/trade | Win % | Avg win | Avg loss | 10R+ | Median hold of 10R+ trades |
|---|---|---|---|---|---|---|
| close < 50SMA | **+0.53** | 12.1 | 13.1 | −1.20 | 4.2% | 67 sessions |
| trim 10% at +5R, BE, rest close < 50SMA | +0.49 | 18.1 | 8.2 | −1.21 | 4.0% | |
| trim 10% at +3R, BE, rest close < 50SMA | +0.47 | 24.8 | 5.5 | −1.20 | 3.5% | |
| trim 20% at +3R, BE, rest close < 21EMA | +0.25 | 26.1 | 4.4 | −1.21 | 3.2% | |
| trim 10% at +5R, BE, rest close < 9EMA | +0.12 | 18.5 | 6.0 | −1.21 | 3.1% | |
| **trim 20% at +3R, BE, rest close < 9EMA** (as asked) | **+0.07** | 26.4 | 3.7 | −1.21 | 2.1% | 14 sessions |
| close < 9EMA from day 1 | +0.09 | 22.4 | 4.2 | −1.09 | 2.6% | |

- The trim and the breakeven cost little (+0.53 → +0.47–0.49). **The 9EMA close is what costs**:
  the 102 trades that made 10R+ with the 50SMA exit averaged +30.8R (median +22R) held a median
  67 sessions; the 9EMA exit sold the same trades at +9.8R after a median 14 sessions.
- 26% of trades reach +3R. Every combination of 3/4/5R × 10/20% × (pre-trim exit stop, 50SMA,
  21EMA, 9EMA) × (post-trim exit 9EMA, 21EMA, 50SMA) is in `grid_owner_exit.csv`: with a 9EMA
  remainder all 24 are +0.07 to +0.12; with a 50SMA remainder all 24 are +0.37 to +0.49.
- The 9EMA exit does help one entry: **U&R of the 50SMA** (+0.19 with close < 9EMA vs −0.21 with
  close < 50SMA). A bounce off the 50 that isn't sold early often fails back through it.

### 5.2 Entries: prior low vs 9EMA vs 21EMA (same filters, close < 50SMA exit)

| Entry | any market | up or FTD | my_up AND up-or-FTD | 2017–21 / 2022–26 (up or FTD) |
|---|---|---|---|---|
| U&R prior low | +0.41 (3,370) | +0.53 (2,406) | **+0.66 (2,002)** | +0.53 / +0.53 |
| U&R 9EMA | +0.54 (2,928) | +0.71 (2,001) | +0.87 (1,666) | **+1.41 / +0.09** |
| U&R 10EMA | +0.36 | +0.35 | +0.48 | +0.87 / −0.07 |
| U&R 21EMA | +0.22 (1,439) | +0.15 (925) | +0.32 (740) | +0.35 / −0.02 |
| U&R 50SMA | −0.04 | −0.21 | −0.24 | −0.14 / −0.28 |
| prior-day-high break | +0.12 | +0.22 | +0.30 | +0.52 / −0.06 |

- U&R of the 9EMA has the highest average but most of it is 2020: by year (my_up AND up-or-FTD)
  2018 −0.76, 2019 +0.83, **2020 +7.13**, 2021 −1.00, 2022 −0.97, 2023 −0.13, 2024 +0.05,
  2025 +2.15, 2026 −0.74. U&R of the prior low by year: −0.48, +0.90, +2.54, −0.89, −0.87,
  +0.91, +0.42, +2.14, +0.58. **Prior low is the steadier entry; 9EMA is the bigger-tail one.**
- U&R of the 21EMA is weaker than both at every market rule, with a heavier average loss (−1.29R).

### 5.3 Stop under 3% of price vs under 1 ATR

U&R prior low, 9/21 rising, close < 50SMA:

| Stop rule | any | up or FTD | my_up |
|---|---|---|---|
| none | +0.40 (3,965) | +0.48 (2,789) | +0.56 |
| ≤ 1 ATR | +0.41 (3,370) | **+0.53** (2,406) | **+0.61** |
| ≤ 0.5 ATR | +0.28 | +0.39 | +0.44 |
| < 5% | +0.32 | +0.42 | +0.48 |
| < 3% | +0.34 (1,923) | +0.48 (1,434) | +0.54 |
| < 2% | +0.28 | +0.40 | +0.57 |
| < 3% and ≤ 1 ATR | +0.31 | +0.44 | +0.49 |

- The 3% cap drops 40% of the trades and slightly lowers R per trade. For the 9EMA entry it costs
  more (+0.71 → +0.44) and for the 21EMA entry it turns negative (+0.15 → −0.27): Top RS names are
  volatile (median ATR ≈ 5% of price), so a 3% stop mostly keeps the quiet days, not the good ones.
- The median stop on this rule is 0.48 ATR = 2.6% of price, so most trades already meet 3%.
- R is per unit of risk, so a tighter stop with the same R means a bigger position for the same
  dollar risk. The 3% rule is a sizing comfort, not an edge, on this data.

### 5.4 The engine in full

Top 20 RS, every trigger (31,206 trades; median stop 0.72 ATR = 3.8% of price):

| Engine variant | R/trade | Win % | Avg win | Avg loss | 10R+ | Mean hold | How trades end |
|---|---|---|---|---|---|---|---|
| live engine | +0.07 | 23.1 | 2.9 | −0.78 | 1.5% | 5.1 | stop 33%, breakeven 32%, 20SMA trail 21%, 2 closes < 20SMA 5%, entry-day stop 7% |
| no breakeven | +0.10 | 26.5 | 3.0 | −0.93 | 1.8% | 5.9 | |
| no 2-closes rule | +0.15 | 23.1 | 3.2 | −0.78 | 1.6% | 6.0 | |
| no 20SMA trail | +0.08 | 14.6 | 5.0 | −0.75 | 1.9% | 6.2 | 2-closes rule takes 16% |
| **no 20SMA rules** | **+0.19** | 12.6 | **6.8** | −0.75 | 2.1% | 8.3 | stop 44%, breakeven 35%, 50SMA trail 12% |
| no 20SMA rules, no breakeven | +0.25 | 18.6 | 6.2 | −1.11 | 2.8% | 11.3 | |
| close < 50SMA only | +0.28 | 16.0 | 7.5 | −1.10 | 3.0% | 12.1 | |

Same on the best entry (U&R prior low, 9/21 rising, stop ≤ 1 ATR, up or FTD, 2,406 trades; median
stop 0.48 ATR = 2.6%): live engine +0.26 (avg win 5.7R), no 2-closes +0.37, no 20SMA trail +0.28,
**no 20SMA rules +0.38 (avg win 11.4R)**, also no breakeven +0.51, 50SMA close +0.53.

Where the 6.4–6.8R average win comes from: the engine sells winners on the 20SMA before the
50SMA ever rises above entry. Of the 1,264 Top RS trades that make 5R+ without the 20SMA rules,
the live engine sold 67% on 2 closes below the 20SMA and 28% on the 20SMA trail, after a median
28 sessions instead of 58, for an average +10.6R instead of their full run. The 3-ATR drop and
the trims almost never fire on these trades (< 1%), so they cost nothing.

Breakeven at +1R costs too once the 20SMA rules are gone (+0.38 → +0.51 on the best entry): 36%
of trades end at breakeven, and some of those would have gone on to run. It also cuts the average
loss from −1.21R to −0.84R. It's the owner's rule (NVT, issue #335), so this is a choice, not a fix.

### 5.5 my_up vs up-or-FTD

They agree on 81% of sessions: both true 62%, my_up only 6.5%, up-or-FTD only 9.7%, neither 22%.
Best rule (U&R prior low …) by segment: both true **+0.66 (2,002 trades, halves +0.67 / +0.66)**,
my_up only +0.12 (208), up-or-FTD only −0.12 (404), neither +0.12 (756). So my_up scores higher
because it leaves out the 404 up-or-FTD-only trades. Those are mostly FTD windows and uptrend days
in one index while SPY or QQQ is still under its 50SMA. Using both rules together is the best cut.

### 5.6 2021

SPY +27%, QQQ +27%, SPY in the owner's uptrend 72% of sessions, my_up 77%. The best rule still lost
−0.89R/trade, positive only in May. 2021 was an index uptrend with growth leaders falling under it
(the speculative growth names peaked in February 2021). An index-only market filter can't see
that. Follow-up `MARKET-BREADTH-GATE`: test a gate on the radar's market-wide trend-template count
(the Today leaders count) next to the index rules.

## Follow-ups (SPRINT)

- ENGINE-20SMA-TAIL: owner decision on the engine's 20SMA trail and two-closes rule. Exact change
  options in SPRINT § ENGINE-20SMA-TAIL.
- MARKET-BREADTH-GATE: test a breadth gate (market-wide trend-template count) for years like 2021.
- SETUP-LEDGER-BACKFILL: bring earlier studies into `knowledge/setup-ledger.md`.
- TOP-RS-UAR-READ: show on Morning / Picks when a Top RS name triggers U&R of the prior low with
  its 9/21EMA rising and stop ≤ 1 ATR (the Morning read already has prior-low reclaim).
- MARKET-STATE-FACTS: show the FTD state (date, rally low, sessions in) and the owner's uptrend
  test for SPY/QQQ on Today as facts.
- PICKS-SOURCES-RSLP-TAPE: an RSNHBP bucket on QQQ-up / my_up days, if the owner wants it
  alongside Top RS.
