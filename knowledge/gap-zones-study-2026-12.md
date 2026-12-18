# Gap zones (Drendel Gaps) — what they are worth on our lists (DRENDEL-GAPS, 2026-12-18)

**Question (owner, 2026-12-18):** read Nick Drendel's "Drendel Gaps" TradingView indicator, try the
parts that look promising, build what holds up. Judge it the way every setup here is judged: managed
trades in R on the Top RS lists, same markets, same exits as `knowledge/setup-ledger.md`.

**Short answer.**
1. Gaps on their own are **not a better entry** than the ledger's U&R. Buying the gap day, buying a
   fill-and-reclaim of the gap base, or buying a gap "hold" that isn't also a U&R day all earn less than
   plain U&R on the same lists.
2. Gaps are a **useful context read on a U&R day** (Top 30 RS, both market, close < 50SMA exit):

   | U&R day | n | R | Halves | Years + |
   |---|---|---|---|---|
   | Reclaimed a gap zone | 502 | **+1.31** | +1.87/+0.92 | 5/9 |
   | Same, with no unfilled down gap within 3 ATR above | 331 | **+1.83** | +2.16/+1.60 | 5/9 |
   | Low at a gap zone without closing back over it | 633 | **−0.08** | +0.64/−0.73 | 1/9 |
   | No gap near | 3,638 | +0.75 | — | — |
   | All U&R days | 5,436 | +0.65 | — | — |

   The weak "low at a gap zone" group is the steadier finding: it sits below the shuffled noise band
   and is negative in 8 of 9 years. The strong "reclaimed a gap zone" group is just inside that band.
   Adding "no down gap within 3 ATR above" puts it outside the band.
3. The **"gaps are magnets"** claim holds for small gaps only. 83% of up gaps under 0.1 ATR fill within
   20 sessions. Only 22% of gaps over 2 ATR do.
4. The **"filled gaps turn into support or resistance"** claim also depends on size. The first time
   price comes back, it holds without filling 28% of the time overall: 8% for gaps under 0.1 ATR, 97%
   for gaps over 2 ATR.
5. **The Top 20 list is the exception.** On Top 20, "reclaimed a gap zone" days earn less than other
   U&R days (+0.38 vs +0.99, both market). The lift lives in RS ranks 21–30 and beyond. The live list
   keeps 30 (selector v9).

**What shipped (app = facts only):**
- Gap boxes on every Lookup / card price chart.
- A "Gap zones" row in Lookup "This stock".
- A neutral ▭ chip on Picks rows saying how the last session met a gap.
- Guide entry `gap_zones`.
- A Lab section with these study numbers, labelled as research.

## 1. The source and what it says

Page: <https://www.tradingview.com/script/2rEofxO7-Drendel-Gaps/> (protected Pine, so only the text
was read). Concepts it describes, and what happened to each:

| # | Concept in the source | What we did | Status |
|---|---|---|---|
| 1 | Gap = a day whose whole range is above the prior close (up), or below it (down) | `gap_zones()` rule `"close"` | **Built.** The classic "range clears the prior high/low" rule is `rule="high"`; the study uses it as a flag (`full`) only. |
| 2 | Each unfilled gap drawn as a box extending right | Chart boxes `.pc-gap` | **Built** |
| 3 | Partial fills shrink the box | Box = what is left of the zone | **Built.** The box shows the current zone, not the shrink history. |
| 4 | A touch recolours the box: up gap → support (green), down gap → resistance (red) | `role`, touch count in Lookup | **Built.** Untested gaps are grey (the source's base colour isn't stated). |
| 5 | Full fill removes the box | `filled` | **Built** |
| 6 | Lookback Days | `GAP_LOOKBACK_SESSIONS` 126 | **Built.** The source publishes no default. 126 sessions = 6 months; 91% of gaps fill within that. |
| 7 | Gap Limit (how many boxes) | `GAP_MAX_SHOWN` 8, nearest to price first | **Built.** No default in the source. |
| 8 | Today's gap drawn live, dotted | Dashed box while the last bar is still trading (`forming`) | **Built** |
| 9 | Hide leveraged / inverse ETFs (on by default) | — | **Deferred** (DRENDEL-GAPS-ETF). We chart stocks; the repo has no leveraged-ETF list. |
| 10 | Styling options | — | Not needed |
| 11 | Claim: gaps act as magnets | Fill rates by size (§3) | **Tested.** True for small gaps only. |
| 12 | Claim: gaps act as future support / resistance | First-contact hold rate by size (§3); entries (§4) | **Tested.** Hold rate rises with size. As an entry, only useful together with a U&R. |
| — | (ours) Gap-day entry, "gap & go" | `gap_day`, `gap_day_bot` | Tested, **not adopted** (worse than U&R) |
| — | (ours) Fill then close back over the base | `gz_ur` | Tested, **not adopted** |
| — | (ours) Touch the zone, close back over its top | `gz_hold` | Tested. Strong only when it is also a U&R day. **Shipped as a fact.** |
| — | (ours) Unfilled down gap overhead as a ceiling | `res_atr` | Tested. **Shipped as a fact** (within 3 ATR). |
| — | (ours) Minimum gap size | `GAP_MIN_ATR` 0 | Tested by size. **Not adopted**: small gaps carry many of the best reclaims (§4 sizes). |

## 2. Definitions

All rules are in `scripts/drendel_gaps.py` (Python) and `gapZones()` in `docs/index.html` (JS twin).
Parity is checked in `tests/test_drendel_gaps.py` on 4 tickers × 3 cuts × 2 lookbacks.

- **Up gap** at bar i: Low[i] > Close[i−1]. Zone = Close[i−1] .. Low[i].
- **Down gap** at bar i: High[i] < Close[i−1]. Zone = High[i] .. Close[i−1].
- **Touch:** a later bar trades into what is left of the zone without reaching the far edge. The zone
  shrinks to the untouched part.
- **Fill:** a later bar reaches the far edge (the gap's prior close). The zone is removed.
- **Expired:** unfilled after `GAP_LOOKBACK_SESSIONS` (126).
- **Size:** zone height ÷ ATR(14, Wilder) of the bar before the gap.
- **Section G classes** for a U&R day at bar j. Zones are taken as alive at the prior close (bars < j),
  and the first match wins. The live twin is `gap_context()`.
  - **A reclaim:** an up-gap zone where bottom < Low[j] < top and Close[j] > top.
  - **B fill_ur:** Low[j] ≤ the zone's bottom (fills it) and Close[j] > bottom.
  - **C near:** neither A nor B, but Low[j] is within `GAP_NEAR_ATR` (0.25) ATR of an up-gap zone.
  - **D:** no up-gap zone near the low.
  - **Overhead:** the nearest alive down-gap zone bottom above Close[j], in ATR. "≤ 3 ATR" is the bucket.
- **Lists, gate, markets, exits, slippage:** as in `knowledge/setup-ledger.md` § Definitions.
  - Top N RS = N highest radar RS from the session before, pre-filtered and gated.
  - Control = 3% random gated stock-days (seed 7).
  - Markets: "both" = my_up AND (index uptrend or FTD window).
  - Exits: close < 50SMA (default), close < 21EMA, 21EMA → 50SMA after +5R.
  - Slippage: 0.02 ATR per side. Max hold 120.
- **Base filter** (sections B–G): 9 and 21 EMA rising, stop ≤ 1 ATR.
- **Entries:** bought at the close, stop = the day's low.
- **No look-ahead:** list membership and zones are read at the prior close.

## 3. Gap facts (gated universe, 10 years)

163,491 up gaps and 134,112 down gaps. 27% of up gaps also clear the prior high (classic gaps).

**Up gaps by size:**

| Size (ATR) | n | Filled ≤ 20 sessions | Price back in the zone ≤ 20 sessions | First return holds (doesn't fill) |
|---|---|---|---|---|
| ≤ 0.1 | 61,164 | 83% | 85% | 8% |
| 0.1–0.25 | 54,449 | 80% | 84% | 27% |
| 0.25–0.5 | 31,827 | 75% | 83% | 48% |
| 0.5–1 | 11,426 | 65% | 80% | 69% |
| 1–2 | 3,308 | 45% | 73% | 87% |
| > 2 | 1,317 | 22% | 66% | 97% |

Down gaps look the same; see section A of the report.

Fill timing for all up gaps:
- 28% fill the next session.
- 58% fill within 5 sessions.
- 78% fill within 20.
- 91% fill within 126.

## 4. Entries (section B; base filter, close < 50SMA exit, one row per trigger)

| List, market | Gap day (stop = day low) | Gap day (stop = gap base) | gz_hold | gz_ur | Any U&R (ledger) |
|---|---|---|---|---|---|
| Top 20, both | +0.22 (1,331) | +0.45 (1,131) | +0.46 (411) | +0.29 (660) | +0.66 (4,554) |
| Top 30, both | +0.05 (2,108) | +0.24 (1,804) | **+1.02** (656) | +0.15 (1,045) | +0.57 (7,088) |

### gz_hold, Top 30 both

**How it splits** (section E):

| Cut | n | R |
|---|---|---|
| Same day is a ledger U&R | 502 | **+1.31** |
| Not a U&R day | 154 | **+0.08** |
| First touch | 499 | +1.10 |
| Later touches | 157 | +0.78 |
| Gap age 1–5 sessions | 478 | +1.12 |
| Gap age 6–20 sessions | 172 | +0.83 |
| Partial gap | 347 | +1.21 |
| Classic full gap | 309 | +0.81 |
| Gap-day volume ≥ 1.5× | 188 | +0.91 |
| Gap-day volume < 1.5× | 468 | +1.07 |

Gap volume adds nothing. Gaps older than 20 sessions show only 6 trades.

**By gap size** — no floor helps:

| Gap size (ATR) | n | R |
|---|---|---|
| < 0.1 | 62 | +1.84 |
| 0.1–0.25 | 222 | +0.53 |
| 0.25–0.5 | 201 | +0.69 |
| 0.5–1 | 109 | +1.58 |
| ≥ 1 | 62 | +2.08 |

**By exit:**

| Exit | R |
|---|---|
| close < 50SMA | +1.02 |
| 21EMA, then 50SMA after +5R | +1.02 |
| close < 21EMA | +0.66 |

**By stop width (ATR):**

| Stop width (ATR) | n | R |
|---|---|---|
| 0–0.05 | 9 | −2.54 |
| 0.05–0.1 | 28 | +5.20 |
| 0.1–0.25 | 146 | +2.25 |
| 0.25–0.5 | 226 | +0.30 |
| 0.5–1 | 247 | +0.62 |

Check run with stops ≥ 0.1 ATR: +0.89 (619).

**By year:**

| Year | R |
|---|---|
| 2018 | −0.68 |
| 2019 | +0.64 |
| 2020 | +4.93 |
| 2021 | −0.99 |
| 2022 | −0.78 |
| 2023 | +1.39 |
| 2024 | +1.54 |
| 2025 | +1.56 |
| 2026 | −0.56 |

**Biggest winners:**

| Trade | R | Move | Stop |
|---|---|---|---|
| SE 2020-04-28 | +191.6R | 41.7 ATR | 0.20 ATR |
| ELF 2023-01-27 | +124.4R | 12.0 ATR | 0.08 ATR |
| FTAI 2024-06-07 | +115.3R | 23.2 ATR | 0.18 ATR |
| WDC 2025-12-31 | +64.8R | 7.6 ATR | 0.10 ATR |
| MOD 2023-11-16 | +48.4R | 15.1 ATR | 0.29 ATR |

**Adding gap holds to the ledger's any-U&R** (section F, one trade per stock-day) changes nothing:
Top 30 both goes from +0.65 to +0.64. Nearly every good gap hold is already a U&R day.

## 5. Gap context on U&R days (section G, one trade per stock-day)

Columns are R per trade, with n in brackets.

| List, market | All | A reclaim | B fill_ur | C near | D none | Overhead ≤ 3 ATR | A, no overhead |
|---|---|---|---|---|---|---|---|
| Top 20, both | +0.81 (3,503) | +0.38 (307) | +0.59 | +0.34 | +0.99 | +0.49 | +0.20 (203) |
| Top 30, both | +0.65 (5,436) | **+1.31** (502) | +0.32 | **−0.08** | +0.75 | +0.34 | **+1.83** (331) |
| Top 30, any | +0.40 (9,403) | +0.74 (888) | +0.23 | −0.02 | +0.45 | +0.19 | +1.23 (563) |
| Top 50, both | +0.50 (9,408) | +0.86 (869) | +0.21 | +0.53 | +0.49 | +0.47 | +1.04 (570) |
| Control, both | +0.11 (5,150) | +0.61 (546) | −0.02 | −0.24 | +0.12 | −0.00 | +0.85 (266) |

### Top 30 both, checked against noise

The noise band is the 5th–95th percentile of mean R over 500 random same-size subsets of that list's
U&R days.

| Group | R | Noise band | Without 2020 | All U&R without 2020 |
|---|---|---|---|---|
| A reclaim | +1.31 | −0.05 .. +1.43 (**inside**) | +0.58 | +0.26 |
| A, no overhead | +1.83 | −0.17 .. +1.56 (**above**) | +0.93 | +0.26 |
| C near | −0.08 | +0.06 .. +1.30 (**below**) | −0.69 | +0.26 |
| Overhead ≤ 3 ATR | +0.34 | +0.32 .. +1.00 (at the low edge) | −0.10 | +0.26 |

### Top 30 both, more detail

**R by year:**

| Year | A | C | D |
|---|---|---|---|
| 2018 | −0.57 | −0.05 | −0.48 |
| 2019 | +1.10 | −0.49 | +0.70 |
| 2020 | +5.73 | +3.07 | +3.12 |
| 2021 | −0.92 | −0.99 | −0.85 |
| 2022 | −0.68 | −1.23 | −0.36 |
| 2023 | +1.98 | −0.15 | +1.05 |
| 2024 | +2.57 | −0.67 | +0.62 |
| 2025 | +0.57 | −0.98 | +2.17 |
| 2026 | −0.46 | −0.93 | −0.25 |

**10R+ trades:**
- A: 26 trades on 23 dates, 19 symbols.
- D: 153 trades on 130 dates.

A's median stop is 0.45 ATR (2.4% of price).

**Exits for A:**

| Exit | R |
|---|---|
| close < 50SMA | +1.31 |
| 21EMA, then 50SMA after +5R | +1.29 |
| close < 21EMA | +0.84 |

**A's setups:** prior-low U&R 426, 21EMA 38, 9EMA 33, 50SMA 5.

**How to read it:**
- A beats D on Top 30, Top 50 and the control. That is three lists in the same direction, which is
  some support for the idea.
- On Top 20 it reverses. No reason was found; it is reported as is.
- C, the "low at the zone but didn't close back over it" day, is the most consistent result. It is
  the worst class on Top 30 and on the control, and negative in 8 of 9 Top 30 years.
- On Top 50, C is +0.53 against D +0.49, so it is not universal.

## 6. Gaps and limits

- **Survivorship:** members come from today's radar lists, as in every ledger row.
- **2020 carries A's average:** A without 2020 is +0.58 vs +0.26 for all U&R days. A is positive in
  5 of 9 years.
- **Tight stops:** the biggest R comes from stops of 0.1–0.25 ATR. The check run with stops ≥ 0.1 ATR
  still gives +1.18 for A. Under 0.05 ATR (9 trades) it loses. R depends on the 0.02-ATR slippage
  setting.
- **ATR formula:** the study's ATR (`analyze_radar_tails.atr`) differs from the live Wilder ATR. The
  live `gap_context` matched the study's class on 518 of 526 sampled U&R days (40 symbols). All 8
  misses were "near vs none" at the 0.25-ATR edge.
- **Source behaviour not verified:** the source code is protected. Fill on touch-to-the-prior-close,
  the colours, and grey for untested gaps are our reading of the text. They were not checked against
  the original indicator's output.
- **Not tested:**
  - gaps on intraday bars;
  - the down-gap side as a short entry (long-only owner);
  - leveraged-ETF filtering;
  - gap context on the Morning 10:05 read.

## 7. Owner questions this answers (knowledge/owner-question-patterns.md)

- **Exact change:** no engine or selector change. The app shows facts only: chart boxes, the Lookup
  row and the Picks ▭ chip. A gap filter or chip-based sort is not built (DRENDEL-GAPS-FILTER, owner call).
- **Will we know when it fails:**
  - A gap read that throws logs `[warn] gap read failed` in the picks run and leaves the chip off.
  - An old `trend_latest.json` (no `gap_*` keys) shows no chip.
  - The chart boxes come from the same bars as the candles.
- **Size curve:** lists Top 20 / 30 / 50 and a 3% control (§ 5); gap size in 6 bands (§ 3, § 4).
  Top 10 / 100 were not run.
- **Siblings:** groups, themes and ETFs were not run through this harness. Stocks only.
- **Shortfalls:** every U&R day on a list has a gap class (D = none near), so there is no missing-read
  count in the study. Live, a ticker with no trend read (stale or < 63 bars) gets no chip.

## 8. Rerun

```bash
python3 knowledge/picks-sources/fetch10y.py <CACHE>     # ~7 min, 2,308 symbols (Yahoo, cached)
python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR>   # ~90 s on 4 cores
python3 scripts/analyze_gap_zones.py report --out <DIR> > <DIR>/report.txt   # ~2 s
```

The build writes `gap_trades.pkl` (527,492 trades) and `gap_facts.pkl` (1,126,217 gaps).

**Check figure:** section G, `top30 market=both`, class A = **n 502, R +1.31**, halves +1.87/+0.92.

The report sections:
- A: facts
- B: entries
- C: confluence
- D: overhead
- E: gz_hold deep dive
- F: U&R + gap holds
- G: U&R days by gap context, years, noise band

**Live twin check:** `gap_context` vs the section-G classes on 40 random symbols. It is a one-off and
not committed. The method is in § 6 (ATR formula) and can be rebuilt from `classify_uar()` and
`gap_context()`.

**Work split:** the main loop wrote every script and number. No subagent produced results.

**Tests:** `tests/test_drendel_gaps.py` (JS/Python parity, `gap_context`, study helpers) and
`tests/test_trend_read.py` (the `gap_*` keys in `trend_latest.json`).
