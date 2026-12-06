# R-multiple expectancy by entry setup — pass 1 (2026-12-06, issue #404)

> Research only. Nothing here goes into the app as a verdict (2026-12-05 directive).
> Script: `scripts/analyze_r_expectancy.py`. Re-run: `python3 scripts/analyze_r_expectancy.py`
> (~12 min on first run to fetch Yahoo daily bars, ~90 s from cache).

## Headline

With a fixed exit (the stop, or a daily close below the 21EMA or 50SMA), **no entry setup makes
money per trade on the picks list**. Results run from about 0 to −0.3R per trade. Winners do run
(+2R to +5R average winner), but 40–65% of trades hit the stop and the MA-close exits trigger within
1–3 sessions. So the next lever to measure is management (pass 2, R-EXP-ENGINE), not more entries.

Two things move the number on the prior-day-high entry:

- **RSI(3) at the pick-day close.** Since 2026-09-11 (30-minute bars resolve entry order), 50SMA
  exit: RSI(3) ≥ 70 → **−0.37R** (2,460 trades); RSI(3) < 50 → **−0.05R** (1,095 trades);
  RSI(3) < 30 → −0.02R (403). Same direction with the 21EMA exit (−0.26R vs −0.07R) and on all 89
  dates. About half of all prior-day-high fills come from RSI(3) ≥ 70.
- **Red prior candle does not help.** Red (close below the prior close) −0.30R vs green −0.25R
  (50SMA exit, since 09-11). The owner's prior was that PDH works better after a red day; the data
  so far says no.

The Morning list (Focus top-100) beats the full list by ~0.1 ATR on most setups, still ≤ 0.

## Setup and data

- 29,219 picks rows, 90 dates (2026-06-25 → 2026-12-04), 21,306 unique (date, ticker) with a next
  session. Yahoo daily bars for 1,577 of 1,587 tickers (10 return none: CNTA, CPRX, GTLS, HONIV, I,
  K, N, TMHC, X, Y). Yahoo bars matched picks.csv exactly on spot checks (NVDA 2026-10-07..09).
- 30-minute bars from the `bars` branch: 2026-09-11 → 2026-12-04, 1,393 tickers; 9,453 of the
  21,306 entry sessions have them. 30-minute setups exist only in that window.
- Every entry is the session after the pick only. A re-picked name is re-tested next day.
- Headline = mean over pick dates of that date's mean (no row pooling). Tape = median split of
  SPY's 10-day efficiency ratio (`analyze_signals.efficiency_series`).

## Results (entries on/after 2026-09-11, 38 dates)

`ATR` = average move per trade in ATR(14) (no risk assumption). `R` = per trade on a 0.25-ATR
minimum risk (`MIN_RISK_ATR`). Win = R > 0. Exit columns are the two MA exits.

| Setup | Fill rate | Exit 21EMA: ATR / R / win | Exit 50SMA: ATR / R / win | 1R (median) |
|---|---|---|---|---|
| Prior-day-high break | 48% | −0.19 / −0.20 / 26% | −0.27 / −0.27 / 22% | 0.93 ATR |
| 30m opening-range-high break | 44% | −0.13 / −0.20 / 24% | −0.18 / −0.29 / 21% | 0.59 ATR |
| 30m pivot (V6b) | 73% | −0.06 / −0.21 / 16% | −0.07 / −0.24 / 15% | 0.16 ATR |
| U&R prior low, 30m close | 34%* | −0.06 / −0.10 / 22% | −0.06 / −0.11 / 20% | 0.32 ATR |
| U&R 21EMA, 30m close | 11%* | −0.05 / −0.08 / 15% | −0.07 / −0.14 / 19% | 0.29 ATR |
| U&R 50SMA, 30m close | 6%* | −0.00 / +0.08 / 27% | −0.04 / +0.02 / 12% | 0.30 ATR |
| U&R swing low, 30m close | 6%* | −0.01 / −0.01 / 34% | +0.01 / +0.05 / 28% | 0.29 ATR |
| U&R prior low, daily close | 21% | −0.10 / −0.18 / 15% | −0.09 / −0.14 / 12% | 0.52 ATR |
| U&R 21EMA, daily close | 7% | −0.01 / +0.06 / 21% | −0.08 / −0.05 / 14% | 0.52 ATR |

\* share of entry sessions with 30-minute bars. Prior-day high on all 89 dates (daily bars before
09-11, worst-case same-bar ordering): −0.32R (21EMA exit), −0.34R (50SMA exit).

Thin positives worth watching, not acting on: U&R of the 21EMA bought at the daily close, on the
Morning list, +0.44R / 27% win (264 trades, 38 dates); U&R of the 50SMA / swing low on 30m bars,
+0.02 to +0.23R (170–540 trades).

## Measurement decisions (and why) — read before re-running

1. **No "buy the pick-day close" entry.** The first draft had one; the owner's rule is a
   transactable entry (`knowledge/swing-style-rulings.md`). It also blew up R: the close often sits
   cents above the low, so 1R was tiny (average winner +6.75R).
2. **Same-bar order.** When a bar both fills and touches the stop, it is scored as a stop-out
   (`ambiguous`). On daily bars this hit 19% of prior-day-high fills and moved the 5-session result
   from −0.03R to −0.24R; 30-minute bars cut it to 4% inside their window.
3. **Undercut and rally can't be filled at the level.** Filling at the level while requiring a close
   back above counts only reclaims that held (hindsight). That version showed +0.77R; bought at the
   close it is −0.21R. On 30-minute bars a cross can't be ordered against a deeper low in the same
   bar (filling at the level showed +0.28R; at the bar close −0.10R). The owner buys the cross
   itself, which needs 5-minute bars (R-EXP-5M). So the 30m U&R numbers are a conservative read of
   the owner's entry.
4. **R floor.** U&R stops are often cents under the level (median 0.15 ATR, a quarter under
   0.07 ATR); unfloored R reached ±10,000R. `MIN_RISK_ATR` = 0.25 sizes R as if the stop were at
   least 0.25 ATR away; `atr_ret` needs no floor. Fills at the stop are exact, so tight-stop
   setups (pivot30: 81% of stops under 0.25 ATR) are flattered by ignoring slippage.
5. **ATR from Yahoo, not Finviz.** A few Finviz `ATR` cells are broken (one implied a 275-ATR stop).
6. **Overlap.** A name picked on consecutive days yields overlapping trades; dates, not trades, are
   the effective sample (38 dates in the 30m window).

## Research: other traders' entries (subagent, 2026-12-06)

No primary source was found for Ariel Hernandez or J Law; everything is secondhand (MEDIUM at best).
- **Ariel (Tradezella "Real Simple" playbook, gist.ly summary):** entries usually over prior-day
  high, stop low of day or prior-day low; undercut & rally of a prior low, enter on the reclaim,
  stop at the undercut low; flat-base breakout (tight ranges, 10/20MA tight); delayed high-volume
  close; EP over the first 5-minute high (needs 5m). Management: trim 1/3–1/2 after 3–5 strong days,
  trail on the 10/20MA, cut losers within ~24h. No RSI or ATR-distance filters found.
- **J Law:** pullback into an overlapping-support zone after a high-volume breakout; no mechanical
  trigger, stop below the zone (3–5%). Not testable as stated.
- **Qullamaggie:** opening-range-high breakouts (1m/5m/60m), stop low of day, sell 20–25% after
  3–5 days, trail the 10/20MA. Only the 60m/30m ORH is approximable here.
- **Oliver Kell / Minervini:** snippet-level only (wedge pop / EMA crossback; VCP pivot, 7–8% max
  loss). Not used.
- Neither the red-candle PDH gate nor an RSI(3) filter appears in any of these sources; both are
  the owner's own ideas.

## Next

- **R-EXP-ENGINE** — replay the owner's real management (`advance.js`: trims, +1R breakeven, MA exits).
- **R-EXP-ARIEL** — Ariel-style trims + MA trail as a third pass.
- **R-EXP-5M** — 5-minute bars to score the U&R cross and 5-minute ORH close as actually traded.
- **R-EXP-SCOREBOARD** — `ticker_scores.csv` + a facts-only chip, only once something shows an edge.
