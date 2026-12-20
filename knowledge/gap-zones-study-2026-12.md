# Gap zones (Drendel gaps): rules from the owner's spec, tested on our lists (DRENDEL-GAPS, 2026-12-18)

**Question (owner, 2026-12-18):** build Nick Drendel's unfilled-gap rules as the owner's spec writes
them, test every idea in the two spec files, ship what holds up. Judge it like every setup here:
managed trades in R on the Top RS lists, same markets and exits as `knowledge/setup-ledger.md`.

**History.** The first version of this PR (same day) ported the TradingView page text of Drendel's
indicator. It shrank and filled gaps on intraday lows and highs. The owner's spec says the opposite:
only daily closes shrink or close a gap, and an intraday undercut that closes back over the gap's base
keeps it alive. The engine was rewritten to the spec (model `close`, the default and what the app
draws). The first port is kept as model `wick` for comparison in this study only.

## Short answer

Top 30 RS, both market, U&R days (prior low / 9EMA / 21EMA / 50SMA), 9 & 21 EMA rising, stop ≤ 1 ATR,
sell on a close under the 50SMA. R per trade (n).

| U&R day, by how its low met an up gap alive at the prior close | n | R | Halves | Years + |
|---|---|---|---|---|
| **Tested a gap: low into the zone, close back above it** | 751 | **+1.13** | +1.23 / +1.05 | 5/9 |
| Same, no unfilled down gap within 3 ATR above | 385 | +1.43 | | |
| Undercut the gap's base, closed back above the whole zone | 725 | +0.32 | +0.40 / +0.25 | 5/9 |
| Undercut the base, closed back inside the zone | 152 | −0.49 | | 2/9 |
| **Low near a zone (within 0.25 ATR), no test** | 841 | **−0.16** | +0.29 / −0.58 | 2/9 |
| No up gap near | 2,649 | +0.86 | | 6/9 |
| All U&R days | 5,436 | +0.65 | +0.77 / +0.55 | 5/9 |

1. **The gap test is the useful read, and it holds on three of four lists.** Low into the zone and a
   close back above it beats the list's other U&R days on Top 30 (+1.13 vs +0.65), Top 50 (+1.03 vs
   +0.50) and the random control (+0.53 vs +0.11, 7/9 years), in both halves each. **Top 20 is the
   exception again** (+0.40 vs +0.81), as in the first version. On Top 30 it sits just inside the
   shuffled-noise band (+0.11 .. +1.27); without 2020 it is +0.65 vs +0.26 for all U&R days.
2. **"Low near a zone, no test" is the steadiest result:** below the noise band (+0.18 .. +1.21),
   positive in 2 of 9 years, and below the list's baseline on Top 30, Top 50 and the control.
3. **The spec's undercut & reclaim of the gap base (secondary spec's long trigger) is not better than a
   plain U&R.** Closing back over the whole zone +0.32; closing back inside it −0.49. As a standalone
   entry (any day, not only U&R days): −0.30 / +0.26.
4. **Buy the first or second test, not the third.** On Top 30, R falls with each earlier test of the
   zone: first +1.41, second +1.11, third or later +0.54 (Top 50: +1.44 / +0.80 / +0.35). This matches
   the secondary spec's "each test raises the odds of a breakdown" as an entry-quality fact. The
   control list (+0.40 / +0.03 / +1.31) and Top 20 do not show it.
5. **Gap days, pattern tags and regime filters add nothing reliable** (§ 4). The one mild exception is
   the Wedge Pop gap day: +0.20R vs −0.01R for all gap days, 7/9 years, gated universe
   (negative on the control list and on Top 30 in both markets).
6. **Selling on the first new down gap hurts.** Close-under-50SMA exit +0.65; same plus "sell the close
   of any new down-gap day" +0.13. It cuts the winners.
7. **Both gap models agree.** The TradingView-text (wick) model gives the same picture: test +1.21
   (n 532), near −0.06, undercut-over-zone +0.44. So the result doesn't hinge on the close-vs-wick
   choice; the spec's model finds about 40% more tests.

**Shipped (app = facts only):** gap boxes on every chart using the spec's rules; the scrub read names
each gap's life (open / closed in N days, tests, shrinks) and what that day's close did to older gaps;
Lookup "Gap zones" row; Picks ▭ chip (ur / test / inside / lost / near, earlier tests, overhead down gap);
Guide entry; Lab section. **Not shipped:** any gap filter, sort or Focus input (owner call,
DRENDEL-GAPS-FILTER).

## Sources

- **Spec 1 (owner):** "Unfilled Gaps Engineering Specification", distilled from Nick Drendel, *The
  Secret Weapon Traders Ignore: Mastering Unfilled Gaps* (YouTube `7vH0iWBJVIQ`). Gap geometry, the
  close-only state machine, pattern tags, data model.
- **Spec 2 (owner, context):** "Drendel Gap Indicator Engineering Specification", distilled from
  Deepvue, *The Drendel Gap Indicator: Spotting Market Pain for Profit* (`IpmL6qei1bE`). Display,
  universe filters, regime rules, execution, sizing.
- **First version only:** the TradingView page of the "Drendel Gaps" indicator (protected Pine; text
  only). Kept as model `wick`.

## 1. Coverage: every concept in the two specs

Status: **Built** (in code / app), **Tested** (number in this doc), **Not tested** (why), **N/A**.

### Spec 1 (Mastering Unfilled Gaps)

| § | Concept | What we did | Result |
|---|---|---|---|
| 1 | Gaps as the Street caught off guard | Background | N/A |
| 1, 4 | Closing prices govern state changes | `gap_zones(model="close")`, JS `gapZones()` | **Built** (default) |
| 1 | Speed of fill = trend strength | U&R days after a down gap closed within 2 sessions (last 10) | **Tested:** +0.67 vs +0.65, ex-2020 −0.08. No edge |
| 1 | Gap stacking / first opposing gap | U&R days with 2+ newest active gaps up, or newest gap down; zero unfilled down gaps | **Tested:** +0.64 / +0.61 / +0.70 vs +0.65 on Top 30. Control: up-stack +0.19, down-newest −0.09, zero-down +0.30 vs +0.11 (mild, control only) |
| 2 | Geometry: up = Low > prior Close, zone [prior close, Low]; down mirrors | `gap_zones` | **Built** |
| 2, 4 | Any strict separation counts; overlap doesn't | Strict `>` / `<`, `GAP_MIN_ATR` 0 | **Built** |
| 3A | UNFILLED_GAP_UP → SUPPORT_GAP on Low ≤ top and Close ≥ base | `state`, `touches` | **Built** |
| 3A | Wick test (close ≥ top): no shrink, test +1 | | **Built** |
| 3A | Close inside: top = close, shrink +1 | `shrinks` | **Built** |
| 3A | Anchor never moves; intraday undercut doesn't kill | | **Built** |
| 3A | Close < base → CLOSED, `closed_date`, `days_to_close` | `filled`, `days_to_close` | **Built** |
| 3B | Down-gap mirror (RESISTANCE_GAP) | | **Built** |
| 3, 4 | Loop all active gaps each bar | Every gap is walked independently | **Built** |
| 5.1 | Wedge Pop gap | `wedge_pop` tag on the gap day (our reading, § 2) | **Tested:** gated universe +0.20 vs −0.01 (7/9 yrs); both market +0.17 vs +0.05. Top 30: n 57, −0.17. Mild, not on our lists |
| 5.2 | Shakeout gap (+ stacking after it) | `shakeout` tag | **Tested:** only 97 cases under our reading, +0.39. Inconclusive |
| 5.3 | Earnings / news gap out of a base | `earn_proxy` (volume ≥ 3×), `earn_base` (+ tight 20-day base, close over its high). No earnings dates in Yahoo | **Tested (proxy):** −0.17 / −0.34. Proxy, low confidence |
| 5.4 | Base gap: support gap tested 2+ times | Test number on every test | **Tested:** § Short answer 4 |
| 6 | Wedge Pop hard rule: cover all shorts | Long-only owner; sizing/advice is not app copy | N/A |
| 6 | Regime by support vs resistance balance | `gap_n_up` / `gap_n_dn` / `gap_stack` facts in `trend_latest.json`; stacking tests above | **Built** (fact) + **Tested** |
| 6 | Distribution warning: shrinking resistance, then a new down gap | Tested as an exit (sell on a new down-gap day) | **Tested:** +0.13 vs +0.65. Hurts as an exit. The full pattern (shrink first) was not isolated |
| 7 | Data model (state, counts, dates, tags) | Python + JS gap objects | **Built** (tags in the study only) |
| 7 | `fast_fill_threshold` 2, `min_base_tests` 2 | `GAP_FAST_FILL` used by the fast-fill test. `GAP_BASE_TESTS` is a constant only: no `base_gap_flag` is computed; the app shows the zone's test count (`gap_tests`) instead | **Built** (fast fill); **Not built** (base-gap flag) |

### Spec 2 (Drendel Gap Indicator)

| § | Concept | What we did | Result |
|---|---|---|---|
| 1 | Compute on daily, show on intraday charts | Daily only; the app has no intraday chart | **Not built** (DRENDEL-GAPS-INTRADAY) |
| 1 | Lookback 500 (1,000 for backtests) | `GAP_LOOKBACK_SESSIONS` 500; charts have 1 year of bars | **Built** |
| 1 | Colours white/grey, green, red | Grey / emerald / red | **Built** |
| 1 | Current-day gap shown | Dashed while forming; its close changes nothing until settled | **Built** |
| 1 | Hide filled gaps | Closed gaps not drawn (scrub read still names them) | **Built** |
| 1 | Alerts on zone edges | No alert system for this | **Not built** |
| 2 | ≥ $300M daily $ volume | Cut on support-gap U&R entries | **Tested:** Top 30 +0.48 vs −0.07 but halves +1.84 / −0.44; control reversed. Not adopted |
| 2 | US-primary, no 24h / foreign ADRs | Our radar universe is US-listed; ADRs not removed | **Not tested** |
| 2 | Leveraged ETFs → use the underlying | We chart stocks; no ETF list | **Not built** (DRENDEL-GAPS-ETF) |
| 2 | ETF gaps for context only | Not separated | **Not tested** |
| 3 | Accumulation regime (stock & SPY over 50 & 200 SMA) → support gaps hold | Close-within-20 rate and entries by regime | **Tested:** 68% vs 64% closed within 20 sessions; entries reversed (+0.71 off-regime vs −0.01, n 251). Not supported |
| 3 | Don't buy pullbacks into earnings gaps | Parent-gap earnings proxy | **Tested (proxy):** +0.34 (n 54) vs +0.09. Not supported, small n |
| 3 | Large gaps = context, small gaps = entries | Gap-day entries by size | **Tested:** ≥ 1 ATR +1.09 (any) but halves −0.04 / +1.73, +0.06 in both markets. Inconclusive |
| 3 | Base-gap decay | § Short answer 4 | **Tested:** supported on Top 30 / 50 |
| 3 | Open-on-low gap | `open_low` tag | **Tested:** +0.06 vs −0.01. No edge |
| 3 | 200-day loss gap (short) | Long-only owner | **Not tested** |
| 4 | U&R of a support gap | `sg_ur` / `sg_ur_above`, class ur | **Tested:** § Short answer 3 |
| 4 | Uppercut & failure of a resistance gap (short) | Long-only | **Not tested** |
| 4 | VWAP / 6/20 confirmation, 5m execution | Needs intraday bars; 5m history only since Sep 2026 | **Not tested** (DRENDEL-GAPS-INTRADAY) |
| 4 | Sizing 3% → 10–15%, stops, trims | Not app copy (facts-only rule); the ledger already studies stops/exits | N/A |
| 4 | ~25% win rate | Ours: 11–15% win rate at this stop | Fact |
| 4 | Trim on stacked warnings / 10-day MA loss | New down gap as an exit tested; 10-day MA not | **Partly tested** |
| 5 | Config defaults | Our constants table (README) | **Built** where used |

## 2. Definitions

All rules in `scripts/drendel_gaps.py` (Python) and `gapZones()` in `docs/index.html`. Parity:
`tests/test_drendel_gaps.py` (4 real tickers × 3 cuts × 2 lookbacks, every field).

- **Up gap** at bar t: Low[t] > Close[t−1]. Zone = Close[t−1] (anchor) .. Low[t].
- **Down gap** at bar t: High[t] < Close[t−1]. Zone = High[t] .. Close[t−1] (anchor).
- On each later bar k, for an up gap:
  - Close[k] < anchor → **closed**.
  - anchor ≤ Close[k] < top → **shrink**: top = Close[k]; counts as a test.
  - Low[k] ≤ top and Close[k] ≥ top → **test** (wick test, zone unchanged).
  - Else nothing.
- Down gaps mirror it. Still open after 500 sessions → dropped.
- **Size** = zone height ÷ ATR(14, Wilder) of bar t−1.
- **U&R day classes** (zones as of the prior close, nearest zone to the low first; live twin
  `gap_context()`; the two agreed on 478 of 478 sampled U&R days, 40 random symbols):
  - **lost:** Close < anchor (and the low reached the zone).
  - **ur:** Low < anchor, Close ≥ anchor (inside the zone); **ur_above:** the same, Close ≥ top.
  - **inside:** Low ≥ anchor, close inside.
  - **test:** anchor ≤ Low ≤ top, Close ≥ top.
  - **near:** none of these, Low within 0.25 ATR of the zone.
  - **none:** no active up gap near.
- **Pattern tags** (our readings; the spec gives words only):
  - Wedge Pop: downtrend = EMA20 below its value 20 sessions earlier or close < 50SMA; higher low =
    lowest low of the last 5 sessions above the lowest of the 25 before; gap-day low above EMA20 and
    close above the highest high of the last 15 sessions.
  - Shakeout: in the 5 sessions before, a close down ≥ 2 ATR in a day (or ≥ 3 ATR over 3) at a
    20-session closing low.
  - Earnings proxy: gap-day volume ≥ 3× its 50-day average. Earnings base: also the prior 20 closes
    within 15% high to low and the close above their highest high.
  - Open on low: open − low ≤ 0.02 ATR.
- **Lists, gate, markets, exits, slippage:** as in `knowledge/setup-ledger.md` § Definitions. Top N RS,
  control = random 3% of gated stock-days (seed 7), both = my_up AND (index uptrend or FTD window),
  0.02 ATR slippage per side, max hold 120. Bought at the close, stop = the day's low.

## 3. Gap facts (gated universe, 10 years, close model)

163,591 up gaps, 134,138 down gaps; 27% of up gaps also clear the prior high.

| Up gaps by size (ATR) | n | Closed ≤ 20 sessions | Tested ≤ 20 | Tested and still open after 20 |
|---|---|---|---|---|
| ≤ 0.1 | 61,208 | 72% | 46% | 26% |
| 0.1–0.25 | 54,483 | 69% | 55% | 27% |
| 0.25–0.5 | 31,846 | 64% | 63% | 31% |
| 0.5–1 | 11,428 | 55% | 69% | 37% |
| 1–2 | 3,309 | 37% | 69% | 53% |
| > 2 | 1,317 | 18% | 65% | 73% |

- Closed on a close: 14% next session, 42% within 5, 67% within 20, 86% within 126, 92% within 500.
  (The wick model "fills" faster: 28% next session, 78% within 20.)
- **Magnet:** small gaps close fast; big ones mostly don't. **Support:** the bigger the gap, the more
  often a tested gap is still open 20 sessions later.
- **Regime:** 68% of up gaps close within 20 sessions when stock and SPY are both over their 50 & 200
  SMA, 64–68% otherwise. The secondary spec's "expect support gaps to hold in accumulation" barely shows.
- **Base-gap decay as a close rate:** 73.2% close within 20 sessions after the 1st test, 70.1% after
  the 6th. Flat. The decay shows up in entry R (§ Short answer 4), not in the close rate.

## 4. Entries (one row per trigger, base filter)

| Top 30, both | n | R | Halves |
|---|---|---|---|
| Gap day, stop = day low | 2,108 | +0.05 | +0.28 / −0.16 |
| Gap day, stop = gap base | 1,804 | +0.24 | +0.38 / +0.11 |
| Support-gap test, close above (`sg_test`) | 1,171 | **+1.01** | +0.67 / +1.27 |
| Close inside the zone (`sg_inside`) | 381 | +1.21 | +2.89 / −0.04 |
| Undercut the base, close back inside (`sg_ur`) | 507 | −0.30 | +0.03 / −0.56 |
| Undercut the base, close above the zone (`sg_ur_above`) | 1,231 | +0.26 | +0.43 / +0.11 |
| Any U&R (ledger) | 5,436 | +0.65 | +0.77 / +0.55 |

`sg_inside` rides on a few huge trades (average loss −2.3R from gap-downs through the stop; halves
+2.89 / −0.04); not a usable read.

Pattern tags on the gap day (gated universe, any market): all gap days −0.01 (97,934); Wedge Pop
+0.20 (7,504, 7/9 yrs); Shakeout +0.39 (97); earnings proxy −0.17 (920); earnings base −0.34 (397);
open on low +0.06 (16,253); 2+ up gaps stacked +0.01; ≥ 1 ATR +1.09 (1,758, halves −0.04 / +1.73).

## 5. Checks

- **Noise band** (Top 30 both, 500 random same-size subsets of these U&R days, 5th–95th pct):
  test +1.13 in +0.11 .. +1.27 (inside, near the top); near −0.16 in +0.18 .. +1.21 (**below**); undercut-inside −0.49 at the bottom edge.
- **Without 2020:** test +0.65, near −0.65, all U&R +0.26.
- **Stops ≥ 0.1 ATR:** test +1.07 (731). Biggest winners: SE 2020-04-28 +191.6R (stop 0.20 ATR,
  41.7 ATR move), AXTI 2025-12-29 +128.7R (0.28 ATR, 39.1 ATR), ELF 2023-01-27 +124.4R (0.08 ATR, 12.0 ATR),
  FTAI 2024-06-07 +115.3R (0.18 ATR, 23.2 ATR).
- **Test by year (Top 30 both):** 2018 −0.73, 2019 +1.01, 2020 +4.07, 2021 −1.00, 2022 −0.76,
  2023 +2.00, 2024 +1.69, 2025 +2.33, 2026 −0.30.
- **Wick vs close model** (Top 30 both U&R days): test +1.21 (532) vs +1.13 (751); near −0.06 vs
  −0.16; ur_above +0.44 vs +0.32; no up gap near +0.75 vs +0.86.

## 6. Decisions, deviations and open items

Choices made in this rewrite (owner may change any):

1. **The first test that closes inside the zone also shrinks it.** The spec lists the first test
   (UNFILLED → SUPPORT) and the shrink rule (SUPPORT state) separately. Its "lowest close since Day 2"
   wording reads as including the first test.
2. **Gaps expire after 500 sessions** (secondary spec's lookback). Spec 1 has no expiry.
3. **A still-trading bar's close changes no gap on the chart**; it can create one (dashed). Spec: state
   changes are daily closes.
4. **Class "ur" vs "ur_above"** split the spec's one U&R into "closed back inside the zone" and
   "closed back above it". The spec doesn't split them; the results differ a lot.
5. **Pattern tags** are our readings (§ 2). The constants are in `analyze_gap_zones.py`
   (`WEDGE_*`, `SHAKEOUT_*`, `EARN_*`, `OPEN_LOW_ATR`). Earnings uses a volume proxy because Yahoo
   gives no earnings dates.
6. **"near"** = within 0.25 ATR (`GAP_NEAR_ATR`), kept from the first version.
7. **The wick model stays in the code** for the study (`--model wick`). The app never uses it.
8. **Chip and Lookup copy** say "test" where the first version said "touch".

Low confidence / up to interpretation: the pattern-tag definitions; the earnings proxy; whether
Drendel's own indicator counts a first-test close inside the zone as a shrink; Top 20's reversal
(no reason found, reported as is); the noise band puts the main "test" result just inside.

Not tested: intraday execution (5m, VWAP, 6/20), shorts, ADR/24h exclusions, ETF context,
alerts, Base Gap breakout as its own entry, the full distribution pattern.

## 7. Owner questions this answers (knowledge/owner-question-patterns.md)

- **Exact change:** no engine or selector change. Facts in the app: chart boxes, scrub read, Lookup
  row, Picks ▭ chip. No filter (DRENDEL-GAPS-FILTER).
- **Failure visibility:** a gap read that throws logs `[warn] gap read failed` in the picks run and
  leaves the chip off; an old `trend_latest.json` shows no chip.
- **Size curve:** Top 20 / 30 / 50 and the control (§ Short answer, § 4); gap size in 6 bands (§ 3).
- **Siblings:** groups, themes and ETFs not run. Stocks only.

## 8. Rerun

```bash
python3 knowledge/picks-sources/fetch10y.py <CACHE>      # ~8 min, 2,308 symbols (Yahoo, cached)
python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR> --model close   # ~90 s, 4 cores
python3 scripts/analyze_gap_zones.py report --out <DIR> > <DIR>/report.txt
python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR2> --model wick   # comparison
```

The close build writes `gap_trades.pkl` (649,765 trades) and `gap_facts.pkl` (1,126,904 gaps).

**Check figure:** section E, `top30 market=both`, class test = **n 751, R +1.13**, halves +1.23 / +1.05.
Wick model: same cell n 532, +1.21; its `sg_test` row (n 656, +1.02) equals the first version's
`gz_hold` row.

Report sections: A facts (sizes, regime, base-gap decay), B entries, C gap-day pattern tags, D
support-gap U&R cuts (test number, earnings proxy, size, $300M, regime, gap balance, exits), E U&R days
by gap class + stacking, fast fill, overhead, noise band, years.

**Work split:** the main loop wrote every script and number; no subagent. Tests:
`tests/test_drendel_gaps.py`, `tests/test_trend_read.py`.
