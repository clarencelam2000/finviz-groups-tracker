# Cold replication review: PR 711 (LEADER-GREENS), option 1 and the model-book list

Reviewer: outside replication subagent, 2026-12-24. Everything is under `/mnt/project-files/leader-greens/review/replication/`:
`code/` holds the copied study scripts with output paths changed (the library-feature step is skipped), plus
`build_model_book_fixed.py`. `opt1/` holds the rerun outputs, and the `*.log` files are the run logs.
`indep/` holds the reviewer's own code: `indep_events.py`, `bug_checks.py` (+ `.txt`), `hourly_opt1.py` (+ `.txt`)
and `headline_check.py`. `model_book_fixed/` holds the corrected panel list. Nothing was pushed or posted.

## Findings, by severity

### 1. BLOCKER for the model-book list: every name listed after March 2017 gets no runs (651 of 2,308 tickers)
- `build_model_book.zigzag_legs` seeds the leg with `i0 = nanargmin(c[:60])`. If the first 60 panel rows are all NaN
  (the stock listed later), it falls back to `i0 = 0`, so `c[i0]` is NaN. After that every comparison with NaN is False,
  so the zigzag never moves and produces no leg.
- Evidence: PLTR ($6 → $209), APP ($9 → $734), HOOD ($6.9 → $152) and SNDK ($3.7 → $292) are all in the panel and have
  0 rows in `model_book.csv`. The same goes for NET, SE, ASTS, FUTU, CRWD-era IPOs and others.
- Fix (one line, in `code/build_model_book_fixed.py`): start from the first finite close,
  `f0 = first valid index; i0 = f0 + nanargmin(c[f0:f0+60])`.
- Effect, panel only: 2,161 → 2,965 runs (+804 runs on 397 tickers); core 569 → 711 (+142). The new core runs include
  SNDK +7,783%, APP +5,385%, SE +3,323%, PLTR +1,977%, ASTS +1,820% and NET +1,386%.
- The doc's "2,372 runs / 655 core" is therefore wrong. Reran without classics, it becomes 2,965 + 211 classics ≈ 3,176
  runs and ≈ 797 core.
- No other leader_greens script uses `zigzag_legs` (grep), so options 1–5 are not affected.

### 2. CHANGES A HEADLINE NUMBER (size): the E5 "p" fill and the stop-width filter use the whole day's low
- In the daily E5 trade, the stop is 0.1 ATR under the fill day's full low, and `sim2` checks stops only from k+1.
  - On 72% of E5 fills (3,607 of 4,986) the stock opened above the prior low. On those days the fill happens on the way
    down, and part of the low can print after it.
  - So the daily trade can never be stopped out on the fill day.
  - The "stop ≤ 0.5 ATR" filter (undercut depth ≤ 0.4 ATR) is known only at the close, so it is a look-ahead selection.
- Hourly check on option 1's own events. I used opt5's hourly cache and its `walk()`: undercut first, then reclaim, stop
  0.1 ATR under the low so far, same-day stop-outs counted. It covers 1,041 E5 fills, 2024-02 → 2026-12:
  - **All E5:** daily-p +0.76R vs hourly +0.66R per event. Fill rate 78.6%; 20.8% of fills stop out the same day.
    Close, so the "p" calibration holds for the average.
  - **3+ flags and daily stop ≤ 0.5 ATR (the +1.63R claim's cell):** daily-p +1.98R vs hourly +1.68R per event.
    With the filter applied on the HOURLY stop width (what a trader can actually know), n 462, **+1.36R**.
    So in 2024–26 the headline cell is overstated by about 15–30%: still strongly positive, but not +1.63R as stated.
  - **Resting limit-order bound:** fill at the level on the way down, a fixed stop 0.5 ATR under it fixed at the fill,
    no ex-post filter. 3+ flags make +0.24R; flags 0 → 4 run −0.04 / −0.03 / −0.10 / +0.17 / +0.41R. This is a floor for
    a trader using a resting limit order instead of a buy-stop after the undercut. The flag ordering survives.
- Fix: state the stop rule as "buy back through the prior low after an undercut; stop 0.1 ATR under the low so far".
  Report the +1.63R as a daily-bar upper figure, with the hourly 2024–26 figure (+1.36R on the hourly filter) beside it.
  Apply the same caveat to the "stop ≤ 0.5 ATR: +1.26R vs −0.23R" line and to the 0.1–0.25 ATR bucket (+2.40R).
  That bucket is where the denominator is smallest and the selection matters most.
- E6 (prior-day-high break) also puts its stop under the full day's low, which can print after the fill. That needs the
  same caveat (option 5's hourly PDH figure is the honest one).

### 3. MINOR: E6 row in the entry table doesn't match the code output
- The doc gives avg win +3.84, avg loss −1.03, 10R+ 2.2% and max 231.
- The rerun gives +2.73 / −0.92 / 1.6% / 125. Mean +0.28, n, halves +0.38 / +0.23 and years 7/9 all match.
- The doc row looks copied from another variant. Fix: refill it from `g.dist(E.E6_R_st_01atr_daylow_x_s50)`.
- Smaller gaps: the E0 / E2 cells left blank have values (E0 aw +2.97 / al −1.25 / 10R+ 1.4%, years 1/9; E2 years 4/9).
  The tape split n is 4,111 / 878 events (875 with an E5 fill); fine.

### 4. MINOR: censoring of the new-high labels
- `nh{hz}` = 1 if a new high came within hz sessions even when fewer than hz sessions remain. A miss in that window is
  NaN, so recent events count hits but not misses.
- Strict (fwd_avail ≥ 120): 4 flags 0.718 → 0.704, 3 flags 0.645 → 0.633, 0 flags 0.371 → 0.369, base 0.581 → 0.571.
- Fix: use `rem >= hz` for both outcomes. The direction and the gap are unchanged.

### 5. MINOR: survivorship and today's industry membership
- Already disclosed. G4 (peers' median RS) uses today's Finviz members for 2018 events, and the RS rank uses today's
  2,308 names.
- No fix possible with this data. Keep the disclosure next to the G4 numbers, not only in the data section.

### 6. FINE: event definition, features, outcome windows
- Features read rows ≤ t (no `shift(-k)`, centred windows or bfill in `lg_features.py` / `build_opt1.py`). RS is a
  cross-sectional rank per date.
- Outcomes use rows > t. Entries start at t+1. Gaps through the stop fill at the open. Slippage of 0.02 ATR a side goes
  into both the PnL and the risk.
- Open trades at the data end: 4 of 4,986, marked to the last close. Negligible.

## Task 1: reran option 1 (`build_opt1.py` without library features → `addon_opt1_fills.py` → `opt1_green_flags.py`)

- **Rerun vs the study's files:** my `events_15b.parquet` is identical to the study's (4,989 × 577; all 568 numeric
  columns equal). Event counts 6,816 / 4,989 / 3,751 match.
- **Check figure:** 15%, 4 greens: n 748, nh120 0.718, E5 R +0.956. **Matched.**
- **Base rates (15%):** all matched.
  - New high in 20 / 60 / 120 / 250: 17.5 / 41.1 / 58.1 / 71.7%.
  - Final top 28.3%; half back 64.4%; race 2:1 37.4%; RS ≥ 90 at +63 35.5%; 2x leg 20.3%.
  - Median 120-session excess vs QQQ −5.3%.
- **Entry table:**
  - E0: −0.04, halves +0.16 / −0.15. Matched.
  - E2: +0.07, n 4,710. Matched.
  - E5: +0.557, median −1.00, win 35%, aw +3.54, al −1.02, 10R+ 2.0%, max 230, halves +0.68 / +0.49, 9/9. Matched.
  - E6: mean, halves and years matched; distribution cells differ (finding 3).
  - E1: +1.38, win 49%, max 297. Matched.
- **E5 exits:** t60 +0.83, chandelier +0.76, 50SMA +0.56, 21EMA +0.38. Matched.
  - Day-low stop +1.25; median stop 0.47 ATR. Matched.
  - Exit reasons: stop 52% (−1.18R), MA 47% (+2.46R), median hold 1. Matched.
  - Tape: +0.57 / +0.49. Matched.
- **Stop width:** 0.1–0.25 +2.40 (1,020, 10R+ 4.9%); 0.25–0.5 +0.54 (1,611); 0.5–1 −0.14 (1,756); 1+ −0.49 (599).
  ≤ 0.5 +1.26 vs > 0.5 −0.23. **Matched** (but see finding 2).
- **Green-flag table:** every cell matched.
  - n, nh120, final, 2x, RS90@63, days to new high, xs vs leaders, E5 R and halves for 0–4 flags.
  - Each flag on vs off (G1–G4). Six flags: 72% / 13%. 10% depth: 78% vs 46%.
- **"3+ flags and stop ≤ 0.5 ATR: +1.63R, n 1,346, halves +2.39 / +1.31, 9/9 years, 10R+ 4.2%":** code output matched
  exactly (+1.630, 1,346, +2.386 / +1.307, 9/9, 0.042). The figure is overstated by the stop look-ahead (finding 2).

## Task 2: independent re-derivation (`indep/indep_events.py`, own code from the doc's definitions)

- **15% leader-break events:** 4,989 on 1,453 tickers, 2018-01-12 → 2026-12-18. Exactly the doc's count.
- **nh120 by green flags 0–4:** 0.371 / 0.478 / 0.560 / 0.645 / 0.718, n 368 / 1,039 / 1,060 / 1,774 / 748.
  Exactly the study's numbers.
- Own code throughout: RS from the 2/1/1/1 returns, my own ranks, liquidity, 200SMA, volume ratio, peer median.
- The same censoring convention as the study gives these figures; strict censoring is in finding 4.

## Task 4: model-book spot check (panel prices)

- **Checked runs:** NVDA ×5, MU ×4, SMCI ×3, DELL ×3, ANF ×4, CELH ×4, VST ×3, HPE ×1.
  - Every listed start / peak price equals the panel close on that date.
  - Every peak is the segment's maximum, and gains recompute exactly.
  - No one-day jump over 2.5x. MU's largest one-day move in 2025–26 is +19%, so MU $64.7 → $1,213.6 (+1,775%) is
    consistent with the panel. Whether the Yahoo cache is right at those 2026 levels can't be checked here.
- **Data issues:**
  - (a) PLTR, APP, HOOD and SNDK are missing (finding 1).
  - (b) NVDA's 2017-03-06 start is not the segment low. Seeding from the first 60 rows picks an early low, then the
    later-dated min is lower. Minor.
  - (c) The 35% zigzag merges multi-year runs into one leg: SMCI 2020-03 → 2024-03 is one run of +7,335% with 30 bases;
    LLY 2016–26; VST 2020–24. This is already noted as a gap. Worth fixing before the app shows it, because the gain column
    reads as one trade.
  - (d) Tiny runs pass the filter, e.g. SMCI 2025-02-03 → 02-19 (+124% in 12 sessions, no 52-week high date).
    A minimum leg length (e.g. 20 sessions) would drop them.
