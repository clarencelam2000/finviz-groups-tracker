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
  2024 +0.51, 2025 +2.34, 2026 +0.32. Losing years are the chop and bear years. The best 5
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

## Follow-ups (SPRINT)

- ENGINE-20SMA-TAIL: owner decision on the engine's 20SMA trail and two-closes rule.
- TOP-RS-UAR-READ: show on Morning / Picks when a Top RS name triggers U&R of the prior low with
  its 9/21EMA rising and stop ≤ 1 ATR (the Morning read already has prior-low reclaim).
- MARKET-STATE-FACTS: show the FTD state (date, rally low, sessions in) and the owner's uptrend
  test for SPY/QQQ on Today as facts.
- PICKS-SOURCES-RSLP-TAPE: an RSNHBP bucket on QQQ-up / my_up days, if the owner wants it
  alongside Top RS.
