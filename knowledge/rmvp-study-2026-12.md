# RMVP pivot-break entries: R-expectancy study (2026-12-15)

Research only. Nothing here goes into the app as a verdict (owner rule: facts, not study
conclusions). The app shows RMVP levels and MA tags on charts as facts; this file records
what happened when the levels were used as entry triggers on our picks.

## What was tested

Setups added to `scripts/analyze_r_expectancy.py` (issue #404 study harness):

| Setup | Trigger | Stop |
|-------|---------|------|
| `rmvp` | nearest **live** RMVP level above the pick-day close (`rmvp_trigger`, bars ≤ pick day only) broken next session, 30m bars | coil low of that level |
| `rmvp_pdl` | same trigger | pick-day low, if below the level |
| `rmvp5` / `rmvp5_pdl` | same, on 5-minute bars (~60 days of Yahoo 5m, 43 dates) | as above |

Levels are `scripts/rmvp.py` (`rmvp_levels`), the owner's locked spec (2026-10-10), verified
against the owner's original `rmvp.py` on 438 cases: 0 mismatches. Exits as in the rest of
the study: `ema21`, `sma50`, `engine`, `ariel`. R after `SLIPPAGE_ATR` 0.02 per side.
Universe: every pick 2026-07 → 2026-12 with cached bars, 96 dates, 22,890 eligible picks;
RMVP setups need a live level above the close, so ~4,700 trades (fill ≈ 44%).

## Results (per-date mean R; ATR column = mean return in ATR units)

| Setup | ema21 exit | engine | ariel |
|-------|-----------:|-------:|------:|
| `pdh` (prior-day high, baseline) | −0.44 | −0.37 | −0.27 |
| `rmvp` | −0.24 | −0.20 | −0.11 |
| `rmvp_pdl` | −0.43 | −0.36 | −0.26 |
| `pdh5` | | | −0.21 |
| `rmvp5` | | | −0.09 |
| `rmvp5_pdl` | | | −0.20 |
| `orh5` | | | −0.25 |
| `uar5_prior_low` (reference) | | | +0.22 |
| `uar5_ema21` (reference) | | +0.29 | +0.75 |

- **`rmvp` looks better than `pdh` in R only because its stop is wider.** 1R ≈ 2.54 ATR
  (coil low is far below). In ATR terms it loses more: −0.65 ATR vs −0.43 for `pdh` (ema21 exit).
- **`rmvp_pdl` ≈ `pdh`.** With the same stop, an RMVP level as the trigger adds nothing over the
  prior-day high on these picks.
- No 10R+ tails in any RMVP variant (one in `rmvp`/engine, "not on 21EMA").

## Slices (`rmvp`, engine / ariel exits)

| Slice | n | dates | engine R | ariel R | ariel ATR | win (engine) |
|-------|--:|------:|---------:|--------:|----------:|-----:|
| all | 4,690 | 96 | −0.20 | −0.11 | −0.31 | 22% |
| level on 21EMA (`ema21_compressed`) | 338 | 86 | −0.08 | −0.05 | −0.09 | 38% |
| not on 21EMA | 4,352 | 96 | −0.20 | −0.11 | −0.33 | 21% |
| pick-day close below 21EMA | 411 | 87 | −0.13 | −0.07 | −0.27 | 35% |
| level ≤ 0.5 ATR above close | 3,379 | 96 | −0.19 | −0.10 | −0.26 | 23% |
| level 0.5–1.5 ATR above | 1,265 | 96 | −0.22 | −0.11 | −0.37 | 20% |
| coil ≤ 2 ATR wide | 1,187 | 96 | −0.26 | −0.15 | −0.23 | 24% |
| coil > 2 ATR wide | 3,503 | 96 | −0.18 | −0.09 | −0.34 | 22% |
| age ≤ 5 bars | 4,140 | 96 | −0.20 | −0.11 | −0.32 | 23% |
| age > 5 bars | 550 | 94 | −0.17 | −0.09 | −0.24 | 20% |

`rmvp5` "on 21EMA", ariel: n = 179 over 40 dates, per-date −0.05R, pooled +0.02R, +0.09 ATR,
win 37%. The tutorial's best case (a coil compressed on the 21EMA) is the least-bad slice in
every cut, but not positive per date. Distance, coil width and age are flat.

## Reading it

- On **our picks** (momentum names already up big, picked after the close), breaking an RMVP
  level the next session behaves like breaking the prior-day high: negative expectancy with
  the study's exits. The undercut-and-rally setups (`uar5_ema21`) remain the best entries in
  the study by a wide margin.
- This does not test RMVP the way the tutorial uses it: hand-picked names in a leading theme,
  often the first pivot after a catalyst gap ("U-turn"). Neither the catalyst-gap condition nor
  theme leadership was isolated here (tracked as RMVP-PICKS / RMVP-SCAN in SPRINT).
- Window is short (96 dates for 30m, 43 for 5m) and the period mixes regimes; slice n for
  "on 21EMA" is small. Per-date means are used so busy days don't dominate.

## Reproduce

```bash
python3 scripts/analyze_r_expectancy.py --no-fetch      # uses exports/r_expectancy/ cache
# slices: join exports/r_expectancy/r_trades.csv (setup rmvp/rmvp5) with rmvp.rmvp_levels()
# on bars up to the pick date; ema21_compressed, (level - close)/ATR, (level - coil_low)/ATR, age
```
