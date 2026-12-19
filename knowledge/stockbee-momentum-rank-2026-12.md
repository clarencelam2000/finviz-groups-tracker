# Stockbee momentum ranking vs Top 20 RS (STOCKBEE-MOMRANK, 2026-12-19)

Research only. Nothing here goes into app copy as a verdict (root CLAUDE.md § The app shows facts).
Code: `scripts/analyze_momentum_rank.py` (trade table + list results), `scripts/analyze_momentum_rank_cuts.py`
(overlap, bins, years, months, stops, exits, flags), `scripts/analyze_momentum_rank_stack.py` (checks on the
stack). Tests: `tests/test_momentum_rank.py`. Outputs: `knowledge/stockbee/*_out.txt`,
`knowledge/stockbee/momrank_results.json`.

## Headline

**Two findings, both carried by a few big runs, like every list in this repo.** Same entries, stops,
exits and market states as the setup ledger (any U&R, EMA9 & EMA21 rising, stop ≤ 1 ATR, exit on a
close under the 50SMA):

1. **Stacked on Top 20 RS, C/SMA40 splits the list.** Top 20 RS names that are also top 20 by
   close ÷ 40-day average: +1.18R vs +0.26R for the rest of the list. One position per stock: +0.56R
   vs +0.16R. But 97% of the stack's R came from 5 stocks (AXTI, RIOT, NIO, TSLA, MRNA); without
   them it is +0.04R vs −0.04R for the rest without its own top 5. Positive in 4 of 9 years.
2. **The 120-day ranking over Stockbee's own wider universe beats RS ranked the same way.** Top 20
   by C/SMA120 among names with close ≥ $3 and 100k shares, then our gate: +1.14R, 8 of 9 years
   positive, +0.26R without its 5 best stocks. Top 20 by RS ranked in the same set, then gated:
   +0.76R, 5 of 9 years, −0.01R without its 5 best.

At equal list size after the gate, Stockbee's ranking ties RS (C/SMA120) or loses to it (C/SMA10–40).

| List | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Yrs + | 5 best stocks' share | R without them |
|---|---|---|---|---|---|---|---|---|---|---|
| Top 20 RS (this harness) | 6,332 | +0.48 | 12.2 | 12.8 | −1.23 | 3.7% | +0.62 / +0.38 | 5/9 | 85% | +0.07 |
| **Stack: Top 20 RS ∩ top 20 C/SMA40** | 1,515 | **+1.18** | 13.7 | 16.5 | −1.25 | 4.7% | +1.31 / +1.07 | 4/9 | 97% | +0.04 |
| Rest of Top 20 RS | 4,817 | +0.26 | 11.8 | 11.5 | −1.23 | 3.4% | +0.38 / +0.18 | 5/9 | 116% | −0.04 |
| Top 20 C/SMA40, not in Top 20 RS | 1,887 | +0.25 | 12.9 | 10.6 | −1.28 | 4.7% | +0.35 / +0.17 | 6/9 | — | — |
| **Top 20 C/SMA120, his pre-filter, then gate** | 2,777 | **+1.14** | 13.7 | 16.0 | −1.22 | 5.2% | +1.51 / +0.88 | 8/9 | 78% | +0.26 |
| Top 20 RS, his pre-filter, then gate (control) | 3,285 | +0.76 | 12.3 | 14.9 | −1.23 | 4.1% | +1.28 / +0.41 | 5/9 | 101% | −0.01 |
| Stack, market "both" | 738 | **+2.26** | 14.9 | 22.2 | −1.24 | 6.4% | +3.03 / +1.61 | 5/9 | | |
| Top 20 RS, market "both" | 3,572 | +0.78 | 11.7 | 16.0 | −1.24 | 4.5% | +1.18 / +0.44 | 5/9 | | |
| Random 20 gated names a day (control) | 10,573 | −0.00 | 11.9 | 9.5 | −1.28 | 3.3% | +0.09 / −0.07 | 5/9 | | |

The owner trades for the tail (working agreement rule 7), so the concentration columns are where the
R came from, not a reason to drop a list: Top 20 RS itself gets 85% of its R from five stocks.

C/SMA40 = close ÷ its 40-day simple average, ranked among the same names Top 20 RS ranks (close above
the 50SMA, $15M+/day, within 20% of the 52-week closing high). The stack is about 1–3 names a day
(median 1 on days it has any).

## The video, and how it maps to us

Stockbee (Pradeep Bonde), "How to setup and use momentum ranking" (2025-08-12), as transcribed in a
handoff zip another AI (Gemini) made for the owner. TC2000 scan: US common stocks, close ≥ $3, each of
the 3 prior sessions ≥ 100k shares; columns C/C_n and C/AVGC_n for n = 10, 20, 40, 120 (whiteboard: 10,
20, 30, 60, 120); sort one column at a time and read the top 20–50 charts. Short n (10–40) for high
tight flags and pullbacks, 120 for cup & handle / VCP; nothing past 120 days (mean reversion); the
averaged version preferred because one-day spikes dominate C/C_n; skip flat buyout pins; the bottom of
the list for shorts.

Ours: the radar's RS rating (weighted 3/6/9/12-month returns, 2× on 3 months, percentile 1–99) and
Top 20 RS (selector v7 `top_rs`). Both are "rank the universe on price momentum, read the top". The
differences: his windows are shorter (2–6 months smoothed vs a 12-month weighted return), he ranks
one window at a time, and he has no extension gate. Our list goes through entries (U&R, prior-day
high), never "buy the list".

## Method

`scripts/analyze_momentum_rank.py` docstring has the full definitions. In short:
- 10 years of Yahoo daily bars, 2,305 radar-universe names (today's member lists: survivorship),
  scored 2018-01-31 → 2026-12-18.
- Lists read at the prior close; ranking inside the live `top_rs` pre-filter; every list then ANDed
  with the gate (0 < (close − SMA50)/ATR ≤ 4, $ volume, near high). Lists ranked before the gate
  shrink by different amounts (C/SMA10's top names are mostly > 4 ATR extended), so equal-size
  lists ranked after the gate (`g_*`) are the fair head-to-head.
- Entries: U&R of prior low / EMA9 / EMA10 / EMA21 / SMA50, plus prior-day-high break (by-setup only);
  stock condition EMA9 & EMA21 rising; stop ≤ 1 ATR; exit close < SMA50 (main) or < EMA21; 0.02 ATR
  slippage per side; uncapped; max hold 120. One trade per (stock, day).
- Markets (tune.py's): my_up, up_or_ftd, both.
- Ledger check: `rs20_live` without the one-per-day dedupe reads 10,870 trades, +0.377R (ledger row 44:
  10,799, +0.39; bars fetched two sessions later).

## Results

### 1. Equal-size lists (ranked after the gate), any market

| N/day | RS rating | C/SMA10 | C/SMA20 | C/SMA30 | C/SMA40 | C/SMA60 | C/SMA120 | C/C40 | C/C120 |
|---|---|---|---|---|---|---|---|---|---|
| 5 | +0.87 | +0.17 | +0.30 | +0.61 | +0.78 | +0.78 | +1.01 | +0.87 | +0.88 |
| 10 | +0.51 | +0.06 | +0.29 | +0.42 | +0.39 | +0.43 | +0.58 | +0.50 | +0.57 |
| 20 | +0.42 | +0.13 | +0.17 | +0.24 | +0.16 | +0.21 | +0.27 | +0.18 | +0.35 |
| 30 | +0.31 | +0.08 | +0.13 | +0.15 | +0.10 | +0.14 | +0.22 | +0.07 | +0.33 |

Market "both": N=10 RS +0.76, C/SMA40 +0.56, C/SMA120 +0.77; N=20 RS +0.63, C/SMA40 +0.27, C/SMA120 +0.37.
Our composites (not in the video): mean percentile of C/SMA 30/40/60 at N=10 +0.37; mean of RS and
C/SMA40 percentiles +0.47. Neither beats RS alone.

Reading: **C/SMA120 ties RS at small N; at the live size (20) RS is clearly better. C/SMA10 and
C/SMA20, the video's short-term lists, are weak for pullback entries** (+0.06 to +0.30). C/C_n vs
C/AVGC_n: mixed (C/C120 a bit better than C/SMA120, C/C40 ≈ C/SMA40); the video's "averaged is
better" did not show here.

### 2. The stack: inside Top 20 RS, C/SMA40 rank

Size curve (C/SMA40 rank ≤ k, inside Top 20 RS; any market / both):

| k | Trades | R any | R both | Halves (any) |
|---|---|---|---|---|
| 5 | 408 | +2.04 | +3.08 | +2.01 / +2.06 |
| 10 | 789 | +1.57 | +2.56 | +1.88 / +1.28 |
| 15 | 1,180 | +1.46 | +2.68 | +1.56 / +1.37 |
| **20** | 1,515 | **+1.18** | **+2.26** | +1.31 / +1.07 |
| 30 | 2,093 | +0.92 | +1.69 | +0.83 / +1.00 |
| 50 | 2,997 | +0.68 | +1.14 | +0.67 / +0.70 |
| 100 | 4,184 | +0.67 | +1.06 | +0.79 / +0.58 |
| all Top 20 RS | 6,332 | +0.48 | +0.78 | +0.62 / +0.38 |

A clean dose curve. In rank bins it is a step, not a slope: rank 1–20 +1.18, 21–50 +0.17, 51–100
+0.65, 101–200 +0.32, 201+ −0.07. By C/SMA40 value quintile inside Top 20 RS: +0.16, +0.06, +0.07,
+0.38, **+1.75** (top fifth ≥ 1.21).

Neighbouring windows (rank ≤ 20 inside Top 20 RS, vs the rest of the list): C/SMA10 +0.17 (worse
than the rest's +0.52), C/SMA20 +0.63 / +0.45, **C/SMA30 +1.30 / +0.26, C/SMA40 +1.18 / +0.26, C/SMA60
+1.08 / +0.21**, C/SMA120 +0.78 / +0.15. The 30–60 day band works; it is not a knife-edge on 40.

### 3. Checks on the stack (any market unless said)

| Check | Stack | Rest of Top 20 RS |
|---|---|---|
| Stop ≥ 0.1 ATR | 1,458, +1.28 | 4,649, +0.33 |
| One open position per stock | 830, +0.56 | 2,116, +0.16 (all Top 20 RS 2,566, +0.24) |
| Exit close < EMA21 | +0.27 | Top 20 RS: +0.15 |
| Both lists one session old | 1,925, +1.06 | 4,449, +0.25 |
| Top 20 RS one session old, C/SMA40 rank at the prior close (what the app shows: Picks reads yesterday's radar, the chip today's) | 1,478, +1.27 | 4,896, +0.26 |
| Market my_up | 810, +2.17 | Top 20 RS 3,981, +0.69 |
| Market up_or_ftd | 939, +1.68 | 4,345, +0.58 |
| Neither up nor FTD | 576, +0.38 | 1,987, +0.27 |
| Best 5 months' share of total R | 91% | Top 20 RS: 91% |
| R/trade without the best 5 months | +0.11 | −0.10 |
| 5 best stocks' share of total R | 97% (AXTI 684R, RIOT 487, NIO 257, TSLA 177, MRNA 137) | 116% (NIO, DOCU, VRT, ENPH, SKYW) |
| R/trade without those 5 stocks | +0.04 (1,442 trades) | −0.04 (4,714) |

By year, stack vs rest: 2018 −0.30 / −0.85, 2019 +0.74 / +0.24, 2020 +4.62 / +2.77, 2021 −0.54 / −0.51,
2022 −0.41 / −0.62, 2023 +0.60 / +0.67, 2024 −0.12 / +1.33, 2025 +5.09 / +0.51, 2026 −0.29 / −0.44.
Beats the rest in 6 of 9 years, but is itself positive in only 4 (2019, 2020, 2023, 2025). **2020 (RIOT,
NIO, TSLA) and 2025 (AXTI, HYMC) carry the average.** 2024 is the miss: the rest of Top 20 RS made
+1.33R on SMCI, FTAI and VRT pullbacks, and those names were not top 20 by C/SMA40 on their entry days
(their 40-day run had cooled); the stack's best was ASTS. 2021 and 2022 lose for both (2021: index up,
growth leaders falling). Per-year best stocks: `knowledge/stockbee/stack_out.txt`. **2020 and 2025 carry the average**, the same
tail-capture shape as Top 20 RS itself (best 5 months = 91% of total R for both). Outside those
runs the stack is about even, which is still better than the rest of the list.

Against the round-3 checklist items (inside Top 20 RS, stack vs not): RS ≥ 98 +1.80 / +0.39; $vol ≥
$175M +2.10 / +0.77; ADR ≥ 3% +1.20 / +0.25; stop ≥ 1% of price +1.41 / +0.36; ≥ 0.45 ATR over the
21EMA +1.26 / +0.37. Five of the six items as points (the "fresh" item was not rebuilt): 5 points &
stack +2.99 (383 trades) vs 5 points & not stack +1.25 (731). **The stack adds on top of every
checklist item**; it is not the 21EMA-extension item in disguise (94% of stack trades pass that item,
75% of the rest, and the stack still splits the passing ones +1.26 / +0.37).

What the stack names look like at entry (median, stack / rest): RS 98 / 98, C/SMA40 1.23 / 1.10,
C/SMA120 1.52 / 1.34, 1.29 / 0.82 ATR above the 21EMA, 3.15 / 2.19 ATR above the 50SMA, ADR 6.9% /
5.1%, stop 0.44 / 0.46 ATR (3.1% / 2.4% of price). Same RS; faster recent move, more range.

Exit mix (stack): 86% stopped at the entry-day low (median hold 2 sessions, −1.27R), 13% sold on
the 50SMA close (+10.5R average, median hold 45), 1% hit the 120-session cap (+46R). Its 159 trades
of 10R+ held a median 73 sessions for a median 9.3 ATR move. Biggest: AXTI 2025-11/12 (several
entries, up to +188R on a 0.39-ATR stop = a 77-ATR move), RIOT 2020-12, TSLA 2020-04/05, NIO 2020-06,
SMCI 2023-05.

Stop width (stack): < 0.05 ATR 25 trades −1.78R (gaps through tight stops, the known cost), 0.05–0.1
117 −0.56, 0.1–0.25 597 +0.56, 0.25–0.5 1,262 +0.74, 0.5–1 1,401 +0.79 (8 of 9 years positive).

### 4. Other handoff items

- **Short-term list as the video sorts it** (top 20 by C/SMA10 or C/SMA20, then our gate): +0.08 and
  +0.27; the union of 10/20/40 (`short_term_longs`) +0.37. With his own pre-filter only (c ≥ 3,
  100k shares) and then the gate: C/SMA10 +0.17, C/SMA20 +0.15. These lists are built for high
  tight flags, which our entries don't model (§ Deferred).
- **Buyout-pin flag** (Gemini's numbers: C/SMA20 ≥ 1.25 and 5-day range < 1.5%): fires on 85 stock-days
  in 10 years; on 29 of 44,680 list days of the top 20 by C/SMA20 under his filter only (e.g. ARX
  2026-08, PTC 2026-10, BMBL 2026-10); **never once after our gate**: a pinned stock's ATR collapses,
  so it sits more than 4 ATR above its 50SMA and the existing extension gate (R1) already drops it.
  BMBL and BRZE show today as RS 98 with C/SMA40 ≈ 1.01 and fail the gate.
- **One-day-spike flag** (C/C10 ÷ C/SMA10 ≥ 1.25 and a +25% day): 503 stock-days in 10 years, 10 of
  19,465 C/SMA10 list days (GME 2021-01-29, QUBT/QBTS/RGTI 2024-12). Too rare to matter.
- **Stockbee's own universe filter** (c ≥ 3, 100k shares) vs ours ($1B+ members, $15M/day): on our
  universe it changes little; ranking the wider set then gating gave C/SMA120 top 20 +1.14 and
  C/SMA40 top 20 +1.01 (smaller lists, 2–4 names/day after the gate).

## Today (2026-12-18 close)

Top 20 RS with C/SMA40 rank inside the pre-filter: ATEX (RS rank 1, C/SMA40 rank 20, gate yes) and
PANW (RS rank 19, C/SMA40 rank 18, gate yes) are the stack. NTSK (rank 5), XERS (13) and BB (8) are
top 20 on both but more than 4 ATR above the 50SMA. Full table: `knowledge/stockbee/today_out.txt`.

## What I'd build (and what shipped)

- **App (facts only):** C/SMA40 and its rank as columns/sort on Themes → Leaders and a chip on
  Top RS Picks rows, so the stack is visible without a verdict. See the app PR.
- **Lab tab:** this finding as backtest research.
- **Not shipped, owner's call:** making the stack a Picks bucket or a Focus score input
  (`picks_config.py` / Focus constants are owner tier). Exact options: (a) display order only: sort
  `top_rs` rows by `m40r` inside the bucket (`docs/index.html` Picks sort; changes what you look at
  first, not what's picked or scored); (b) a Focus score-up: a new constant (e.g. `TOP_RS_M40_BONUS`)
  in the Focus score for `top_rs` rows with `m40r` ≤ 20 (threshold-table change, owner tier); (c)
  nothing in Picks, read it on Leaders and the chip. The measured split is § 2 (+1.18R vs +0.26R
  per trade, +0.56R vs +0.16R one position per stock); (a) and (c) change nothing measurable by
  themselves. I'd start with (c) (what PR #617 ships) and revisit (a) after a few weeks of chips.

## Deferred, dropped, not tested

| Item | Status | Why |
|---|---|---|
| Parabolic short list (top of C/SMA10) | Dropped | Owner is long only (swing-style rulings). |
| Negative-momentum shorts (bottom 25–30) | Dropped | Long only. |
| High tight flag / pullback setups on the 10–40 day lists | Deferred | No numbers in the video; our U&R entries are pullbacks, not flag breakouts. A flag-breakout entry (e.g. O'Neil's +90% in 8 weeks, 3–5 week flag ≤ 25% deep) would be our invented rule; worth a round of its own (SPRINT STOCKBEE-HTF). |
| Cup & handle / VCP on the 120-day list | Deferred | Visual patterns; the app's RMVP coil is the closest tool and has its own study. |
| Intraday 5–15 minute re-ranking | Deferred | The app ranks at the close; swing entries here are U&R at the close. |
| Exact TC2000 "US Common Stocks" universe | Not possible | We rank the radar universe ($1B+ industry/theme members). |
| Dividend vs split adjustment | Not material | Yahoo closes are split-adjusted (`yahoo_splits`); dividends ignored as in every R study here. |
| > 120-day momentum excluded | Agreed, untested | RS rating already blends 189/252-day returns; not re-litigated. |
| The same rank on industries, themes and ETFs | Not run | Group-level C/SMA40 would be a new group measure for `analyze_group_ev.py`; SPRINT STOCKBEE-HTF lists it as the next round. |
| SPY/QQQ vs 200 and 21, stage 2 vs 4 tape cuts | Not run | Only my_up / up_or_ftd / both / neither here; the stack is too small (≈1–3 names a day) to split four more ways. |
| 10R+ winners vs stop-outs inside the stack, leave-one-out | Not run | Next round if the owner wants the stack scored. |
| Dollar-volume floor toggle | Moot | Our $15M/day floor is far above his 100k shares. |

## Limits

- Survivorship: today's member lists for 10 years (same bias in every row and the control).
- The stack is small (≈1–3 names a day) and its average rides 2020 and 2025 and five stocks, like Top
  20 RS. Without its five best stocks it is about even (+0.04R).
- Every trigger counts (re-entries are trades, rule 6); one-position-per-stock is in § 3.
- Tight U&R stops make R depend on the 0.02-ATR slippage charge (stop-width table in § 3).

## Rerun

```bash
python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee --prefetch   # ~10 min fetch + ~3 min build
python3 scripts/analyze_momentum_rank_cuts.py --trades knowledge/stockbee/momrank_trades.pkl > knowledge/stockbee/cuts_out.txt
python3 scripts/analyze_momentum_rank_stack.py --trades knowledge/stockbee/momrank_trades.pkl > knowledge/stockbee/stack_out.txt
python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee --today      # newest session
```
The trade pickle (~125 MB) is not committed. Check figures: `rs20` any-market row n 6,332, +0.483;
stack (`rs20 & C/SMA40 rank <= 20`) n 1,515, +1.183. Run by the main loop (Opus 5.5), no subagents.
