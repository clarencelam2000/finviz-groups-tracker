# RMVP pivots and MA tags: 10-year tuning study (2026-12-15)

Research only. Nothing here is shown in the app as a verdict (root CLAUDE.md § facts, not advice).
Scripts: `scripts/rmvp_causal.py` (bar-by-bar RMVP), `scripts/analyze_rmvp_params.py` (the study),
`tests/test_rmvp_causal.py`. Follow-up to `knowledge/rmvp-study-2026-12.md` (picks-only, 6 months).

## Question

The owner's RMVP pivots and MA tags (locked Oct 2026, ported in PR #562) went onto every price
chart. Do their parameters hold up as entries, would any other value do better, and does the chart
mark the days the owner actually trades?

## Answer

1. **RMVP levels: keep the locked spec.** Buying the break of an RMVP level is no better than
   buying a random prior-day-high break. That holds over 10 years, both ticker halves, both SPY
   regimes, and every swept parameter. No parameter value beat locked by more than noise; tighter
   coils scored slightly worse. Changing a constant would only move the lines without changing
   what they are worth.
2. **MA tags: the locked rule missed the owner's own setup.** A tag needed the day's Low to stay
   at or above the MA. The owner's best measured setup (`uar5_ema21`: buy the intraday cross back
   over the 21EMA, stop = session low) happens on days that trade *under* the 21EMA. Of 1,370 such
   trades in the picks R-study, 777 entry days (57%) traded under the 21EMA and closed above, and
   the locked rule marked **2** of all 1,370. **Changed (MA-TAG-UNDERCUT):** the app's tag allows
   the Low under the MA (the upper bound, MA + 0.25 ATR, is kept). `ma_tag_events(rule="locked")`
   keeps the original for research.
3. **The 0.25–1.0 ATR "unproven" depth band does not sort outcomes**, so the chart no longer
   weights glyphs by it. Touch-from-above tags are faint, undercut tags and U&R are solid.

## Method

- **Universe:** about 2,074 tickers = today's `industry_members.json` (largest $1B+ names per
  Finviz industry), Yahoo daily bars 2016-12 → 2026-12, cleaned by `yahoo_splits.cleaned(trim=True)`.
  **Survivorship-biased:** every ticker is one that survived to Dec 2026 at $1B+. That flatters
  long entries in absolute terms; it should not change *relative* comparisons (RMVP vs random
  PDH, one parameter vs another), which is what this study is for.
- **Tradeable bar:** close ≥ $3, ATR > 0, volume > 0. Needed after bad Yahoo history (IVT 417
  rows, CLSK 2018, BWLP) produced R of ±10^4–10^7.
- **No look-ahead:** `CausalRMVP.levels(t)` equals `rmvp.rmvp_levels(bars[:t+1])` at every bar
  (parity test on 5 parameter sets) and is about 0.44 s per 2,500-bar ticker.
- **Entries:**
  - `rmvp`: on a bar where the nearest live level sits above the close, buy the next bar's break
    of the level (gap = open). Stops: `coil` (coil low − 0.1 ATR) or `tdl` (that day's low − 0.1
    ATR, the same stop a PDH break uses). One trade per coil.
  - `pdh_pair`: the PDH break on **every** bar resting under a live level, whether or not the
    level filled.
  - `pdh_rand` / `close_rand`: random 3% of tradeable bars (seed 7): PDH break, or buy the close
    with stop = low − 0.1 ATR. These are the baselines.
  - `ma_*`: `spec` = the locked tag rule, `app` = the new chart rule, `close` = any close back
    above the MA after ≥ 1 close below (the daily version of the owner's reclaim), `dip` = any
    bar with Low < MA < Close. Entry at that close (`close`) or the next bar's break of its high
    (`brk`).
- **Exits:** `analyze_r_expectancy.manage`, `ariel` and `engine` rules, max 252 bars, R after
  `SLIPPAGE_ATR` 0.02 per side. Tables below show Ariel / engine R per trade.
- **Checks:** discovery vs holdout = crc32 parity of the ticker; chronological halves (worse
  half shown); years positive out of 10; trend slice = close > 50SMA > 200SMA; SPY regime = SPY
  close > rising 50SMA.

## Bias caught along the way

The first `pdh_pair` scored a PDH break only on days the RMVP level also filled the next day.
That showed a fake "+0.05 to +0.11R coil edge". Scored on every resting day, PDH in coil context
is −0.122 vs −0.111 for random PDH: no edge.

## RMVP results (trend slice, R per trade, Ariel)

| Entry | n | R | worse half | disc / hold | yrs+ |
|---|---|---|---|---|---|
| random PDH (3% of trend bars) | 22,001 | −0.111 | −0.112 | −0.117 / −0.105 | 1/10 |
| random buy-at-close | 42,439 | −0.059 | −0.077 | −0.073 / −0.045 | 2/10 |
| PDH while resting under a level | 365,921 | −0.122 | −0.125 | −0.127 / −0.118 | 0/10 |
| RMVP break, day-low stop | 161,819 | −0.110 | −0.112 | −0.115 / −0.105 | 1/10 |
| RMVP break, coil-low stop | 164,823 | −0.024 | −0.025 | −0.028 / −0.019 | 3/10 |

The coil-low stop looks better only in R: it is wider, so each R unit is bigger and the same
price move is fewer R. In ATR it is about −0.02, the same as the day-low version. Near the
52-week high and in SPY-up tapes it is slightly *worse*; SPY-not-up is slightly less bad. No
slice is positive.

### Parameter sweep (trend slice, Ariel R)

Each row changes one locked constant. Coil = coil-low stop, day = day-low stop; ATR = return in ATR.

| Config (change from locked) | stop | n | R | worse half | disc / hold | ATR | yrs+ |
|---|---|---|---|---|---|---|---|
| **locked** | coil | 164,823 | −0.024 | −0.025 | −0.028 / −0.019 | −0.02 | 3/10 |
| **locked** | day | 161,819 | −0.110 | −0.112 | −0.115 / −0.105 | −0.06 | 1/10 |
| tight 2.5 (gauge < 2.5) | coil | 113,168 | −0.033 | −0.037 | −0.042 / −0.024 | −0.02 | 1/10 |
| tight 2.5 | day | 111,270 | −0.109 | −0.112 | −0.120 / −0.098 | −0.06 | 1/10 |
| tight 2.0 | coil | 58,872 | −0.047 | −0.048 | −0.058 / −0.036 | −0.03 | 1/10 |
| tight 2.0 | day | 58,019 | −0.108 | −0.109 | −0.124 / −0.093 | −0.06 | 1/10 |
| tight 3.5 | coil | 198,309 | −0.020 | −0.024 | −0.024 / −0.016 | −0.01 | 2/10 |
| tight 3.5 | day | 194,598 | −0.105 | −0.106 | −0.111 / −0.100 | −0.05 | 1/10 |
| min run 4 bars | coil | 159,668 | −0.024 | −0.027 | −0.027 / −0.020 | −0.02 | 3/10 |
| min run 4 | day | 156,708 | −0.113 | −0.113 | −0.120 / −0.106 | −0.06 | 1/10 |
| min run 5 | coil | 154,942 | −0.022 | −0.026 | −0.026 / −0.019 | −0.02 | 2/10 |
| min run 5 | day | 152,060 | −0.113 | −0.113 | −0.118 / −0.107 | −0.06 | 1/10 |
| min run 2 | coil | 170,976 | −0.028 | −0.031 | −0.034 / −0.022 | −0.02 | 2/10 |
| min run 2 | day | 167,973 | −0.108 | −0.109 | −0.117 / −0.099 | −0.06 | 1/10 |
| bar max 1.5 ADR | coil | 133,121 | −0.031 | −0.032 | −0.039 / −0.022 | −0.02 | 1/10 |
| bar max 1.5 | day | 130,733 | −0.110 | −0.113 | −0.122 / −0.098 | −0.06 | 1/10 |
| up-freeze 1.0 ADR | coil | 164,588 | −0.024 | −0.025 | −0.028 / −0.019 | −0.02 | 3/10 |
| up-freeze 1.0 | day | 161,595 | −0.110 | −0.112 | −0.115 / −0.104 | −0.06 | 1/10 |
| up-freeze 2.5 ADR | coil | 165,067 | −0.024 | −0.025 | −0.028 / −0.019 | −0.02 | 3/10 |
| up-freeze 2.5 | day | 162,048 | −0.110 | −0.112 | −0.115 / −0.105 | −0.06 | 1/10 |
| down-freeze 0.5 ADR | coil | 162,666 | −0.024 | −0.025 | −0.029 / −0.019 | −0.02 | 2/10 |
| down-freeze 0.5 | day | 159,683 | −0.110 | −0.112 | −0.116 / −0.105 | −0.06 | 1/10 |
| down-freeze 2.0 ADR | coil | 168,501 | −0.023 | −0.025 | −0.027 / −0.019 | −0.02 | 3/10 |
| down-freeze 2.0 | day | 165,464 | −0.109 | −0.111 | −0.114 / −0.103 | −0.06 | 1/10 |
| no width cap | coil | 174,096 | −0.023 | −0.024 | −0.028 / −0.018 | −0.02 | 1/10 |
| no width cap | day | 170,871 | −0.110 | −0.113 | −0.117 / −0.104 | −0.06 | 1/10 |
| max bars 20 | coil | 107,198 | −0.025 | −0.025 | −0.030 / −0.020 | −0.02 | 2/10 |
| max bars 20 | day | 105,290 | −0.109 | −0.114 | −0.117 / −0.102 | −0.06 | 1/10 |
| 1 level shown | coil | 161,888 | −0.024 | −0.026 | −0.029 / −0.020 | −0.02 | 1/10 |
| 1 level | day | 158,938 | −0.111 | −0.113 | −0.116 / −0.106 | −0.06 | 1/10 |
| 4 levels shown | coil | 165,233 | −0.023 | −0.025 | −0.028 / −0.019 | −0.02 | 3/10 |
| 4 levels | day | 162,217 | −0.109 | −0.112 | −0.115 / −0.104 | −0.06 | 1/10 |

Every variant lands within ±0.025R of locked and none is positive in any slice. Tighter coils
(gauge 2.0/2.5, bar max 1.5) are slightly worse with the coil stop; looser ones (3.5, no width
cap) are a hair better but inside the discovery/holdout gap. Freeze distances and level counts
change almost nothing. **Kept locked.**

## MA tag results (trend slice, R per trade, Ariel / engine)

| Rule | Entry | R | Notes |
|---|---|---|---|
| random buy-at-close | close | −0.059 / −0.014 | baseline |
| locked 21EMA tag | close | −0.026 / −0.012 | ≈ baseline |
| locked 50SMA tag | close | +0.001 / +0.026 | |
| locked 21EMA U&R | close | +0.006 / +0.040 | n 8.7k |
| locked 50SMA U&R | close | +0.026 / +0.049 | |
| close back above 21EMA after ≥1 close below | close | +0.007 / +0.027 | n 98k; + in both ticker halves, worse half ≈ 0, 6–8 of 10 years |
| close back above 50SMA after ≥1 close below | close | +0.006 / +0.026 | |
| Low < 21EMA < Close (any day) | close | −0.016 / +0.010 | n 220k |
| Low < 50SMA < Close (any day) | close | −0.011 / +0.022 | n 152k |

**The app rule, split by whether the day traded under the MA** (close entry, trend slice):

| MA | event | traded under? | n | Ariel R | engine R | worse half (Ariel / engine) | yrs+ |
|---|---|---|---|---|---|---|---|
| 21EMA | tag | no (locked tag) | 130,657 | −0.026 | −0.012 | −0.051 / −0.047 | 4/10 |
| 21EMA | tag | yes (new) | 135,194 | −0.028 | −0.000 | −0.037 / −0.005 | 3/10 |
| 21EMA | U&R | no (locked U&R) | 8,706 | +0.006 | +0.040 | −0.023 / −0.002 | 7/10 |
| 21EMA | U&R | yes (new) | 84,378 | +0.006 | +0.023 | +0.000 / +0.020 | 6/10 |
| 50SMA | tag | no | 78,965 | +0.001 | +0.026 | −0.006 / +0.021 | 4/10 |
| 50SMA | tag | yes (new) | 83,597 | −0.022 | +0.014 | −0.026 / +0.012 | 4/10 |
| 50SMA | U&R | no | 6,871 | +0.026 | +0.049 | +0.004 / +0.024 | 7/10 |
| 50SMA | U&R | yes (new) | 68,215 | +0.004 | +0.023 | −0.002 / +0.021 | 5/10 |

The new undercut events score like the locked ones they sit beside (U&R ≈ U&R, tag ≈ tag), with
about 10× as many U&R events. All sit about +0.03–0.06R above a random close. That is a small
daily-bar difference, not a case for any verdict in the app: the change is about marking the
owner's setup day, not about a measured edge.

**Depth of the undercut** (close-reclaim, ATR below the MA): < 0.25 ATR is best in R (21EMA
+0.041 / +0.060, 50SMA +0.079 / +0.094) because the stop is tighter; 0.25–1.0 is no better than
deeper. In ATR return the depth bands are flat. The owner's "unproven 0.25–1.0" band does not
separate outcomes, so the chart dropped the band weighting.

**What daily bars cannot show:** the owner's edge is intraday (`uar5_ema21` +0.75R per date with
Ariel exits, but +0.057 ATR, because the session-low stop is tiny). Daily-close versions are near
zero. So the daily numbers above say "reclaims beat a random close by ~0.04–0.07R"; they cannot
measure the intraday entry the chart now points to.

## How often the chart marks something (per ticker-year)

| | 21EMA | 50SMA |
|---|---|---|
| locked tags | 14.3 | 7.9 |
| locked U&R | 1.2 | 0.8 |
| close-reclaims (any) | 15.2 | 8.5 |
| undercut-and-hold days from above (new with the app rule) | 15.6 | 8.3 |

The app rule roughly doubles the triangles (about 23 on a 6-month chart for a choppy name).
Legend buttons hide either overlay.

## What changed in the app

- MA-TAG-UNDERCUT: tag = Low ≤ MA + 0.25 ATR and Close > MA (Low may be under the MA). U&R depth
  and pierce low include the reclaim bar's own low when it is under. Scrub text: "21EMA undercut ·
  X ATR under, closed above". Touch tags 0.6 opacity; undercut tags and U&R solid. Removed
  `MA_TAG_PIERCE`.
- RMVP-CHART-RANGE: frozen levels from a coil before the chart window no longer widen the y-range.
- RMVP constants: unchanged.

## Open / low confidence

- Dropping the lower bound is my reading of the owner's tag spec, not a value they set. The
  owner's Pine comments say the gap-up-above-the-zone exclusion is deliberate; nothing in the spec
  says a day trading under the MA was meant to be excluded, and the owner trades exactly that day.
- Survivorship (see Method). Relative comparisons only.
- Chart clutter roughly doubles. If it reads as noise, fading undercut tags too is a one-line
  change.
