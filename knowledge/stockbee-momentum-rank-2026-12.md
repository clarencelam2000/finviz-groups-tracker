# Stockbee momentum ranking vs Top 20 RS (STOCKBEE-MOMRANK, 2026-12-19)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Research only. Nothing here goes into app copy as a verdict (root CLAUDE.md § The app shows facts).
Code: `scripts/analyze_momentum_rank.py` (trade table + list results), `scripts/analyze_momentum_rank_cuts.py`
(overlap, bins, years, months, stops, exits, flags), `scripts/analyze_momentum_rank_stack.py` (checks on the
stack). Tests: `tests/test_momentum_rank.py`. Outputs: `knowledge/stockbee/*_out.txt`,
`knowledge/stockbee/momrank_results.json`.

## Headline

**Three findings.** Same entries, stops, exits and market states as the setup ledger (any U&R, EMA9 &
EMA21 rising, stop ≤ 1 ATR, exit on a close under the 50SMA):

1. **Stacked on Top 20 RS, C/SMA40 splits the list.** Top 20 RS names that are also top 20 by
   close ÷ 40-day average: +1.18R vs +0.26R for the rest of the list. One position per stock: +0.56R
   vs +0.16R. Its 71 trades of 10R+ came on 67 dates in 36 stocks; by R summed, AXTI, RIOT, NIO, TSLA
   and MRNA give most of it, as five stocks do for Top 20 RS itself. Strong when QQQ is above its
   50-day (+2.14R) and weak when QQQ is not in a stage 2 uptrend (−0.21R).
2. **What the stack really selects is a big first leg (§ 5, added 2026-12-20).** Inside Top 20 RS, a
   name whose 40-day high is at least 1.9x its 40-day low (a 90%+ leg, the size of Bonde's high tight
   flag) made +2.29R; stack names without that leg made −0.13R. Add Bonde's triage, in our terms
   (rested 3+ sessions since the 10-day high, and no single day making 60%+ of the 40-day move):
   **+3.27R over 522 trades, both halves (+5.17 / +2.16), 7 of 9 years.** His "keep the cleanest,
   tightest flags near the high" reading, scored literally, does worse than its mirror.
3. **The 120-day ranking over Stockbee's own wider universe beats RS ranked the same way.** Top 20
   by C/SMA120 among names with close ≥ $3 and 100k shares, then our gate: +1.14R, 8 of 9 years
   positive. Top 20 by RS ranked in the same set, then gated: +0.76R, 5 of 9 years.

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
R came from, not a reason to drop a list: Top 20 RS itself gets 85% of its R from five stocks. The
"R without them" column is kept for the record only; the tail counts (how many 10R+ trades, on how
many dates, in how many stocks) are the read the agreement asks for and are in every table of
`knowledge/stockbee/stack_out.txt` and `triage_out.txt`.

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

### 5. Bonde's chart triage (STOCKBEE-TRIAGE, 2026-12-20)

Owner ask: "Throw away vertical spikes, messy charts, and buyouts; keep the 1–2 cleanest flags/bases on a
focused breakout watchlist. Bonde tries to do this. Is that something we can do too?" The quoted line and
the video examples are the handoff's summary of the video, not the owner's rules. Script:
`scripts/analyze_momentum_rank_triage.py`; output `knowledge/stockbee/triage_out.txt`.

**What I measured** (each at the prior close): biggest one-day gain in 10 sessions and its share of the
10-day move (spike); largest one-day gain's share of the 40-day log move (`spike40`, the event-gap read);
efficiency ratio and R² over 40 sessions, big down days (messy); 5-day range, ATR5/ATR50 (pin); 40-day
high ÷ 40-day low (`leg40`, the first leg); sessions since the 10-day high (`since_hi10`), the flag's
range in ATR and its depth from that high (flag). Every feature binned in five lists, winners (10R+) vs
stop-outs compared, points stacked with leave-one-out, by year and by market.

**Bonde's examples (`triage_video_out.txt`).** Six of the nine tickers have Yahoo bars (BTAI, IMAB and COMM
don't). The screen's prices match the 2025-08-11 close (ABVX $69.00). The three rules below call all six the
way the video does:

| Ticker | Video's call | leg40 | Sessions since 10-day high | Biggest day's share of 40-day move | Rules say |
|---|---|---|---|---|---|
| VSAT | HTF coiling, his watchlist pick | 2.50 | 3 | 0.33 | pass (but 5.6 ATR over the 50SMA: our gate drops it) |
| ABVX | buyout / event pin, skip | 13.27 | 7 | 0.84 | fail: event gap |
| MP | parabolic, short traders' list | 2.91 | 0 | 0.45 | fail: not rested |
| SUPX, MPU, SY | 120-day leaders building bases | 3.29 / 5.77 / 6.83 | 8 / 9 / 8 | 0.34 / 0.32 / 0.22 | pass |

**What the 10 years say, inside Top 20 RS (U&R, 50SMA exit, any market):**

| Bonde's rule (handoff wording) | Measured as | Result |
|---|---|---|
| Throw away vertical spikes | Biggest day in 10 sessions; gap in 10 sessions | **Wrong way for our entries.** Biggest day ≥ 11.6%: +1.60R; gap ≥ 5.4%: +1.79R; smallest fifth ≈ +0.04 to +0.11R. A catalyst day is where the runners start. |
| ... (the vertical *moment*) | Sessions since the 10-day high | **Right.** 0–2 sessions: +0.16R; 3: +0.64R; 4–5: +1.08R; 6–9: +0.84R. Don't buy the vertical day; wait for rest. |
| Throw away messy charts | Efficiency ratio over 40 sessions | **Right, as a step.** Top fifth (≥ 0.31): +1.40R, both halves +1.40/+1.40; the rest +0.10 to +0.33R. Adds nothing once leg and rest are in (leave-one-out). |
| Throw away buyouts | 5-day range < 2%; ATR5/ATR50 | **Our gate already does it.** A pinned stock's ATR collapses, so it sits > 4 ATR over the 50SMA and the gate drops it (the flag never fires after the gate, § 4). |
| (ABVX tell: big 20/40-day, flat 10-day) | One day ≥ 60% of the 40-day move | **Right.** Among big-leg rested names: event gap +0.79R (132) vs +3.27R (522). |
| Keep the cleanest, tightest flags near the high | Score: straight path + tight flag (ATR) + near the 10-day high + no spike | **Wrong for our entries.** Cleanest 2 a day +0.26R vs messiest 2 +0.89R. Tight flags (≤ 1.2 ATR) +0.02R, near the high (within 3%) −0.09R: U&R entries need a pullback. |
| (the first leg itself) | 40-day high ≥ 1.9x 40-day low | **The strongest single cut.** +2.29R (1,205 trades), 6/9 years; 1.7x +1.64, 2.2x +2.96, 2.5x +3.15: a smooth curve, not a knife edge. |

**The tuned triage** (thresholds picked at the steps in the bins, openly, working agreement § 9):
big leg (`leg40` ≥ 1.9), rested (`since_hi10` ≥ 3), no event gap (`spike40` < 0.6).

| Cut (U&R, 50SMA exit, any market) | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | Halves | Yrs + | 10R+ trades / dates / stocks |
|---|---|---|---|---|---|---|---|---|---|
| Top 20 RS (control) | 6,332 | +0.48 | 12.2 | 12.8 | −1.23 | 3.7% | +0.62 / +0.38 | 5/9 | 234 / 199 / 86 |
| Top 20 RS & big leg | 1,205 | +2.29 | 14.7 | 22.5 | −1.20 | 6.9% | +4.42 / +1.27 | 6/9 | 83 / – / 32 |
| Top 20 RS & big leg & rested | 654 | +2.77 | 16.2 | 23.3 | −1.21 | 7.2% | +4.98 / +1.56 | 7/9 | 47 / – / 24 |
| **Top 20 RS & big leg & rested & no event gap** | **522** | **+3.27** | 17.2 | 24.8 | −1.22 | 7.3% | **+5.17 / +2.16** | **7/9** | 38 / – / 21 |
| same, market "both" | 379 | +3.53 | 16.4 | 27.8 | −1.21 | 7.1% | +6.77 / +1.47 | 4/9 | |
| Stack (§ 2) & big leg | 649 | +2.94 | | | | | +4.62 / +1.99 | 4/9 | 49 / – / 21 |
| Stack & **no** big leg | 866 | −0.13 | 12.5 | 7.9 | −1.27 | 2.5% | −0.33 / +0.10 | 2/9 | 22 / – / 18 |
| His universe (C/SMA40 top 20, c ≥ 3, 100k shares, no gate) & the triage | 1,465 | +1.84 | 14.0 | 20.6 | −1.21 | 5.2% | +2.54 / +1.41 | 6/9 | 76 / – / 48 |
| Flag breakout (buy the 5-session high, stop = flag low), Top 20 RS, big leg & rested | 326 | +1.07 | 34.7 | 4.8 | −0.92 | 4.6% | +1.72 / +0.72 | 5/9 | stop median 1.74 ATR |
| Flag breakout, all Top 20 RS | 5,717 | +0.23 | 30.3 | 2.7 | −0.82 | 1.5% | +0.31 / +0.17 | 5/9 | stop median 2.25 ATR (12% of price) |

Checks (Top 20 RS & big leg & rested; `triage_out.txt` § 7): stop ≥ 0.1 ATR +2.93R; exit on a close under
the 21EMA +0.98R (the 50SMA exit keeps the runners, as everywhere in the ledger); one position per stock
(big leg alone) +1.11R vs +0.24R for all Top 20 RS. By year (with no event gap): 2018 +1.99 (5), 2019
+4.28 (14), 2020 +9.47 (101), 2021 −0.47 (72), 2022 +0.43 (29), 2023 −1.22 (28), 2024 +0.66 (77), 2025
+6.03 (104), 2026 +0.61 (92). By R summed (big leg & rested), AXTI, NIO, RIOT, TSLA and AXSM give 86%;
in Bonde's wider universe the five best give 55%.

**Keep 1–2 a day.** Rank the rested names on the list by `leg40` at the prior close and keep the top N:
Top 20 RS top 1 +2.56R (523 trades, 6/9 years), top 2 +1.98R (994), top 5 +1.02R. Stack top 1 +3.51R
(364, both halves +3.48/+3.54). His universe top 1 +1.88R (615, 8/9 years).

**Does the triage replace our extension gate?** No. Bonde's lists without our gate do worse (C/SMA40 top
20 in our pre-filter: gated +0.67R, not gated −0.05R), and even triaged HTF names do better gated
(his universe: +2.96R gated vs +1.60R not gated; > 4 ATR over the 50SMA +0.92R). VSAT, his pick, is one
he'd buy on the flag breakout, which our U&R entries don't do.

**Winners vs stop-outs (medians, `triage_out.txt` § 3):** in the stack the 10R+ trades had a bigger leg
(2.20 vs 1.76), a bigger biggest day (13% vs 10%), a bigger gap (6.6% vs 3.9%), a deeper flag (−9.1% vs
−7.3%) and one more session of rest (3 vs 2); tightness in ATR was the same (2.17 vs 2.17).

**Today (2026-12-18 close, `--today`):** no Top 20 RS name passes all three. ATEX has rested 9 sessions
with no event gap, but its leg is 1.76x; PANW, ETON and HNGE are at or near their 10-day high.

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
- **Triage (§ 5), owner's call:** the app could show the three facts the triage reads, as facts: the
  40-day leg (e.g. "leg ×2.3"), sessions since the 10-day high ("rest 4d") and an event-gap mark, on
  Top RS Picks rows and Leaders → Stocks. That needs three radar fields (`leg40`, `since_hi10`,
  `spike40` in `scripts/theme_radar.py` MOM_FIELDS, schema 8) and a chip like the M40 chip. Measured
  effect if read as a filter: row 111, +3.27R vs +0.48R for all Top 20 RS. Not built: it is a second
  app change on top of PR #617, so it waits for the owner.

## Deferred, dropped, not tested

| Item | Status | Why |
|---|---|---|
| Parabolic short list (top of C/SMA10) | Dropped | Owner is long only (swing-style rulings). |
| Negative-momentum shorts (bottom 25–30) | Dropped | Long only. |
| High tight flag / pullback setups on the 10–40 day lists | Tested 2026-12-20 (§ 5) | The HTF leg as a filter on U&R entries is the strongest cut in this study. A flag-breakout entry (our rule: buy the 5-session flag high, stop at the flag low) scored +0.2 to +0.4R alone and +1.07R on big-leg names: its stop is wide (median 1.7–4 ATR). |
| Cup & handle / VCP on the 120-day list | Deferred | Visual patterns; the app's RMVP coil is the closest tool and has its own study. |
| Intraday 5–15 minute re-ranking | Deferred | The app ranks at the close; swing entries here are U&R at the close. |
| Exact TC2000 "US Common Stocks" universe | Not possible | We rank the radar universe ($1B+ industry/theme members). |
| Dividend vs split adjustment | Not material | Yahoo closes are split-adjusted (`yahoo_splits`); dividends ignored as in every R study here. |
| > 120-day momentum excluded | Agreed, untested | RS rating already blends 189/252-day returns; not re-litigated. |
| The same rank on industries, themes and ETFs | Not run | Group-level C/SMA40 would be a new group measure for `analyze_group_ev.py`; SPRINT STOCKBEE-HTF lists it as the next round. |
| SPY/QQQ vs 200 and 21, stage 2 vs 4 tape cuts | Done 2026-12-20 (§ 5, Method check) | `stack_out.txt` § Tape. |
| 10R+ winners vs stop-outs inside the stack, leave-one-out | Done 2026-12-20 (§ 5) | `triage_out.txt` § 3 and § 7. |
| Dollar-volume floor toggle | Moot | Our $15M/day floor is far above his 100k shares. |

## Limits

- Survivorship: today's member lists for 10 years (same bias in every row and the control).
- The stack is small (≈1–3 names a day) and its average rides 2020 and 2025, like Top 20 RS. Its
  10R+ trades are spread over 67 dates and 36 stocks. Weak years: 2021, 2022, 2023 (also for the
  big-leg triage: 2023 −1.22R).
- Every trigger counts (re-entries are trades, rule 6); one-position-per-stock is in § 3.
- Tight U&R stops make R depend on the 0.02-ATR slippage charge (stop-width table in § 3).

## Rerun

```bash
python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee --prefetch   # ~10 min fetch + ~3 min build
python3 scripts/analyze_momentum_rank_cuts.py --trades knowledge/stockbee/momrank_trades.pkl > knowledge/stockbee/cuts_out.txt
python3 scripts/analyze_momentum_rank_stack.py --trades knowledge/stockbee/momrank_trades.pkl --bars-cache /tmp/bars10y > knowledge/stockbee/stack_out.txt
python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee > knowledge/stockbee/triage_out.txt   # ~2 min, writes triage_trades.pkl
python3 scripts/analyze_momentum_rank_triage.py --video > knowledge/stockbee/triage_video_out.txt   # needs network for 3 small caps
python3 scripts/analyze_momentum_rank_triage.py --today                                              # newest session
python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee --today      # newest session
```
The trade pickles (~125 MB and ~28 MB) are not committed; copies sit in the project files folder
(`stockbee/momrank/`). Check figures: `rs20` any-market row n 6,332, +0.483; stack (`rs20 & C/SMA40
rank <= 20`) n 1,515, +1.183; triage `rs20 / U&R / s50` n 6,332, +0.48 and `big leg & rested, no
event gap` (rs20) n 522, +3.27.

Who ran what: every number here was produced by the main session's scripts above. A reviewer
subagent read PR #616 and PR #617 once each (review comments on the PRs) and its findings were
fixed and rerun by the main session; it produced no numbers.
