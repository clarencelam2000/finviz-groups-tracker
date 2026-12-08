# R-multiple expectancy by entry setup — passes 1–3 + winners (2026-12-06, issue #404)

> Research only. Nothing here goes into the app as a verdict (2026-12-05 directive).
> Script: `scripts/analyze_r_expectancy.py`. Re-run: `python3 scripts/analyze_r_expectancy.py`
> (~12 min on first run to fetch Yahoo daily bars, ~90 s from cache).

## Pass 1 headline (fixed MA exits)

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

## Round 3 (owner feedback, 2026-12-06): tight stops count, tail counts, in-trade facts

Owner: "Undercut rally stops being a tenth of an ATR wide is a feature not a bug. 40R trades are
what we look for." And: in-trade facts are fair game if they could go in the app later.

### R without the 0.25-ATR floor; slippage instead

The 0.25-ATR risk floor shrank a real 0.1-ATR-stop winner by ~2.5x. It is gone (`MIN_RISK_ATR`
= 0). Without any floor a cents-wide stop gives ±6,000R (U&R prior low, no slippage), which is
not a real result. So R now charges `SLIPPAGE_ATR` = 0.02 ATR per side (6 cents on a $3-ATR
stock): the fill is 0.02 ATR worse and a stop-out exits 0.02 ATR worse.

U&R results depend heavily on that number (Ariel exit, per-date mean R, 38 dates):

| Setup | floor 0.25, no slip (old) | no floor, slip 0.02 (new default) | no floor, slip 0.05 |
|---|---|---|---|
| U&R 21EMA (5m) | +0.35 | **+1.01** | +0.07 |
| U&R prior low (5m) | +0.23 | **+0.57** | −0.14 |
| U&R 50SMA (5m) | +0.28 | **+0.85** | 0.00 |
| U&R swing low (5m) | +0.15 | +0.19 | −0.36 |
| PDH 5m / ORH 5m / pivot30 | −0.07 / −0.03 / −0.08 | −0.11 / −0.11 / −0.34 | −0.18 / −0.21 / −0.58 |

**Re-run on the 5m archive (same day):** the 5m bars feeding the trades are identical to the cache
(checked session by session; the archive's extra sessions are for tickers with no pick in the
window). Yet two back-to-back runs gave U&R 21EMA +1.01 → +1.02, 50SMA +0.85 → +0.84, prior low
+0.57 → **+0.43**, swing low +0.19 → **+0.46**, with trade counts moving ~0.5% (prior low 3,512 →
3,496). The cause is not pinned down (a daily-bar refresh between runs is a guess, unverified;
R-EXP-REPRO). A ~0.5% change in trades moving the average by 0.1–0.3R shows how tail-driven the
per-trade average is; read the tail counts alongside it.

**What we don't know:** the owner's real slippage on these fills. The edge holds at 2 cents per
$1 of ATR and is gone at 5. The fills in the positions store would answer it (R-EXP-SLIPPAGE).

### Tail trades (10R+) are repeatable on U&R, not one-offs

New columns: `tail_n` (trades ≥ `TAIL_R` = 10R) and `tail_dates` (distinct pick dates they came
from). Ariel exit: U&R prior low 145 tail trades from 126 names on 37 of 38 dates; U&R 21EMA 53
from 45 names on 27 dates; U&R 50SMA 31 on 23 dates. PDH 5m has 5. With the floor gone, mean R
is driven by the tail (a rule's top 3 trades are 70–90% of its winning R), so `tail_dates` is
the better "is this repeatable" check than `ex_top3`, which removes exactly the trades wanted
(`ex_top3` was dropped from the scripts for that reason).

### What separates winners, re-run on the new R

Steady in both halves and above the shuffle line, ≥ 60 trades in the best bucket:
- **Tighter stop = better on U&R.** The tightest fifth of stops (under ~0.03 ATR) is the best
  bucket on U&R 21EMA (+3.2R) and prior low (+1.4R). This is partly built in: at 0.02 slippage a
  tight stop multiplies the same move into more R. It is the owner's point, and the most
  slippage-sensitive bucket.
- **21EMA reclaim after a down month.** Perf Month ≤ −1.2% is the best fifth on the 5m U&R 21EMA
  (+3.1R, ex-top-3 +1.0R) and on the 30m version (+1.0R). It held under the old R too.
- **Weaker group on the swing-low and 50SMA reclaims.** Worse group mid-horizon rank and lower group
  momentum are the better buckets.
- The 2-feature rule search still finds nothing above the noise line on U&R 21EMA (noise 10.8R:
  with tail-driven R, random rules reach high means). 22 rules clear it elsewhere, mostly U&R
  prior low; each one is a single try out of 651k.

### In-trade facts: day-1 close (`analyze_r_in_trade.py`, engine exit)

The engine makes no decision at the day-1 close, so the rest of the trade is visible. Trades still
on at the entry-day close, bucketed by that close vs the fill in R:

| Setup | Day-1 close red — final R (below −0.5R / −0.5R to 0) · share of the setup's 10R+ trades | Day-1 close ≥ +3R — final R · share of 10R+ |
|---|---|---|
| U&R prior low | −0.95 / −0.55 · 2% | +8.1 · 91% |
| U&R 21EMA | −1.03 / 0.00 · 6% | +9.2 · 83% |
| U&R swing low | −1.73 / −0.55 · 0% | +7.4 · 87% |
| PDH 5m | −0.71 / −0.28 · 8% | (4 trades) |
| ORH 5m | −0.77 / −0.46 · 11% | (9 trades) |

- A red day-1 close almost never became a 10R+ trade (0–11% of them), so a day-1 red cut (the
  Ariel rule) costs little of the tail. That matches Ariel beating the engine.
- On U&R, 83–91% of 10R+ winners were already ≥ +3R at the day-1 close. With a ~0.1-ATR stop,
  +3R is about a 0.3-ATR close above the fill, so the tail shows itself on day 1.
- Closing in the top third of the day's range on day 1: same direction on every setup.
- Candidate app fact (not built): the day-1 close in R on a held position (R-EXP-DAY1-FACT).

### Why 1-minute bars (and why 5-minute is enough to trade)

1m bars were a one-time check, not a trading need. When a 5m bar both dips under the stop and
crosses back over the level, the 5m data can't say which came first; the study assumes the cross
came first. 1m bars over the 9 days Yahoo still has showed that assumption overstates U&R by about
0.15–0.25R (old R). That calibrates the 5m numbers. Nothing needs 1m going forward, and only 5m is
proposed for archiving (R-EXP-5M-ARCHIVE).

## Passes 2–3, 5m/1m entries, winners and rule search (added 2026-12-06, later the same day)

> Numbers in this section use the old 0.25-ATR risk floor (see Round 3 above for the current R).

Scripts: `analyze_r_expectancy.py` (adds `engine` and `ariel` exits, 5m and 1m entries),
`r_features.py` (joins app features), `search_r_criteria.py --app` (2-feature rule search),
`analyze_r_winners.py` (what separates winners, by quintile). Trades file:
`exports/r_expectancy/r_trades.csv` (gitignored, 227k rows).

### Headline

1. **How you buy the U&R decides the sign.** Bought on the cross back over the level (5m bars),
   every U&R level is positive with both real management styles: 21EMA **+0.35R** (Ariel) /
   +0.21R (engine), 50SMA +0.28 / +0.17, prior low +0.23 / +0.11, swing low +0.15 / +0.17
   (38 dates). Breakout entries stay slightly negative: PDH 5m −0.07 / −0.16, ORH 5m −0.03 / −0.16,
   pivot30 −0.08 / −0.19.
2. **Management matters about as much as the entry.** The Ariel exits (cut on day 1 if red, trim
   1/3 after 2 days, trail the 10SMA) beat the engine on 6 of 7 setups and beat the pass-1 MA exits
   everywhere (PDH: −0.27R → −0.07R).
3. **The money is in a few names.** The top 5% of picks hold 57% of all positive move. The 30
   biggest moves since 09-11 are mostly repeat names (CDNA, COTY, EXPO, PCOR, PGNY, GRAL, MTD),
   picked several days running and won from several entry types, held 25–49 sessions, many still
   open at the end of the data. Being in the right name mattered more than the entry trigger.
4. **Rule-fishing finds mostly noise.** 651,406 two-feature rules were scored. Only 8 beat the
   shuffle line (same search with outcomes shuffled within each date) without relying on their top
   3 trades. The single rules that look best on uar5_ema21 (+2 to +3R) sit *below* that setup's
   noise line (2.38R Ariel, 4.45R engine), so treat them as a theme, not a filter.

### Does the 5m "best order" fill overstate the U&R?

The owner buys the cross. On 5m bars a bar can dip under the session low and recover inside the
bar, so the order is unknown (`order_risk`). Two checks:
- **Worst case** (every `order_risk` fill scored a stop-out, `uar5_*_worst`): 21EMA −0.11R Ariel.
  This is a floor, not a likely outcome.
- **1-minute bars** (Yahoo keeps ~30 days, so 2026-11-23 → 12-04, 9 dates, `uar1_*`): 21EMA +0.20R,
  prior low +0.19 / +0.22. The 5m numbers on the same 9 dates are about 0.15–0.25R higher. So the
  true edge is roughly the 1m number: smaller, still positive. The owner's point ("filling at the
  level is fine") holds for the cross-buy; the 30m-close fill in pass 1 was too conservative.

### What separates winners (steady across both halves, above the shuffle line)

The quintile test (`analyze_r_winners.py`) keeps a feature only when the quintile order
lines up with mean R (Spearman ≥ 0.7, same sign) in both halves and the spread beats the shuffle.
Facts only, preliminary, a few months of data:

- **Pullback beats extension on the 21EMA reclaim.** Stock down over the last month (Finviz
  Perf Month in the bottom quintile, ≤ −1.2%) → +0.80R vs ~0 at the top. Same for our own 20-day
  return. The rule search keeps finding this too (`ret20_pct ≤ −2.6%` in most top uar5_ema21 rules).
- **Weaker group momentum is not a negative.** Low group RS / momentum paired with a stock pullback
  shows up in the top rules; PDH 5m's best industry-RS quintile is the *lowest*.
- **Focus helps on the tight-stop entries.** pivot30: Focus rank 1–24 beats the rest in both
  halves; uar5_ema21's top Focus-score quintile +0.62R.
- **Close to the low of day at 10:05 is better** (Morning `atr_from_lod`, pivot30 and U&R prior
  low). Fill after 10:05 only.
- **Institutional ownership:** top quintile better on uar5_sma50.
- **Sector:** Basic Materials worse on U&R (both halves); Consumer Cyclical better on U&R prior low.
- **`rs_new_high` bucket:** worse on the 21EMA and swing-low U&R (a pullback setup on a name at a
  new RS high is rare and failed here).

### Rules that cleared the noise line and are not carried by 3 trades

| Setup | Exit | Rule | Trades / dates | R / ex-top-3 |
|---|---|---|---|---|
| U&R 50SMA (5m) | engine | closed in the top 15% of the day's range, range ≥ 0.94 ATR | 60 / 21 | +1.58 / +0.69 |
| U&R prior low (5m) | ariel | all-green bucket and any Ariel match | 129 / 26 | +1.59 / +0.39 |
| ORH 5m | ariel | industry month rank up ≥ 34 in 5 days, dollar volume ≤ $55M | 134 / 34 | +1.14 / +0.36 |
| ORH 5m | engine | strong close (CLV ≥ 0.85), Sales Q/Q ≤ 5% | 154 / 33 | +1.24 / +0.35 |

Each is one of 651k tries. Watch them on new data before trusting any.

### Why no capped R now

Pass 1 ranked rules on R capped at +5R so one +100R trade (GMAB, a 0.25-ATR stop and a 26-ATR move)
could not carry a rule. The owner wants the long tail, and capping hid it. Ranking now uses real R,
with two guards instead: `ex_top3` (mean R without the 3 best trades) and `top3_share`. Both
(and the `cap` column) were removed later the same day at the owner's request: nothing ranked on
them, and the worse-half `floor` already stops one monster trade from carrying a rule (it lands in
one half only). `tail_n` / `tail_dates` now show how repeatable a rule's big winners are. The
ex-top-3 figures quoted in this doc are from before that change.

### Data gap found

The picks history has no rows for 2026-10-19 → 10-30 and 11-04 → 11-19 (tracked: R-EXP-PICKS-GAP).
The 5m sample is 38 dates, not ~60.

### 5-minute bars: archived since 2026-12-06

Yahoo serves 5m for ~60 days and 1m for ~30. 5m bars are now archived weekly on the `bars` branch
(`5m/`, ADR-015 amendment), seeded back to 2026-09-11 from the local cache; the study reads them
from there. 1m stays a cache-only, one-time check (`exports/r_expectancy/bars1m/`).

## Pass 1 setup and data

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
4. **R floor (replaced 2026-12-06 by `SLIPPAGE_ATR`, see Round 3).** U&R stops are often cents under the level (median 0.15 ATR, a quarter under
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

## Re-run after the PR #474 review fixes (2026-12-07)

Trades rebuilt with PR #474's code (pick-day High/Low from the Yahoo bar), cache only
(`--no-fetch`); rule search re-run on the same 7 setups × 2 exits with the app features.

- **Split fix barely moves the results.** 15,200 trades got a different fill or stop, almost all
  by rounding (Finviz vs Yahoo cents). 62 moved more than 0.1 ATR. Per-trade R is unchanged to two
  decimals on every 5m setup (U&R 21EMA +1.02, 50SMA +0.84, prior low +0.43, swing low +0.46,
  PDH 5m −0.11, ORH 5m −0.11, Ariel exit).
- **Reproducibility (R-EXP-REPRO): settled.** Two back-to-back `--no-fetch` runs wrote
  byte-identical trade files. The earlier drift came from runs that were allowed to refresh daily
  bars from Yahoo. Use `--no-fetch` when comparing runs.
- **20-shuffle noise line: no 2-feature rule survives.** Rules beating the noise line fell from
  24 (one shuffle, same trades) to **1** of 652,134. The survivor (U&R prior low, engine exit:
  picked ≤ 4 days running and its industry's month rank fell ≥ 3 places in 5 days; 239 trades,
  33 dates) clears by 0.12R (6.07 vs 5.95). With 14 setup/exit pairs, one near-miss at the 95th
  percentile is what chance alone gives. The single-shuffle line itself swung from 10.8R to 7.0R
  on near-identical U&R 21EMA trades between two runs; the 20-run line is 15.5R. Tail-driven R
  lets random filters reach very high averages, so a filter needs far more data than 38 dates to
  show up.
- **What stands:** the U&R setups as a whole (positive on every level, 10R+ trades on 16–37 of
  38 dates), the steady quintile features from the winners study (its own 5-shuffle line,
  unchanged by #474), and the in-trade day-1 findings.
- **Data bug found:** the picks history for 2026-07-16 and 07-17 stores every ticker truncated to
  its first letter ("C" = Canadian Imperial Bank, "O" = Omega Healthcare); 48 rows. Those picks
  were matched to the wrong stock's bars. Both dates are before 09-11, so only the daily-bar
  setups are touched (PICKS-TICKER-TRUNC).

## Owner follow-ups (2026-12-08)

### Day-1 close: definition and examples

**Red day-1 close** = the stock closes the entry day (the session you bought in) below your
fill price. R is measured against your stop: (day-1 close − fill) ÷ (fill − stop, plus 0.02 ATR
slippage). "≥ +3R at the first close" = the entry-day close is at least 3× the stop distance
above the fill. With U&R stops a median 0.10 ATR wide, +3R is often only ~0.3–1 ATR in price.

U&R, engine exit (no day-1 decision, so the whole trade is visible), trades still open at the
entry-day close (2,345): 414 closed red on day 1. Those averaged −0.43R (median −1.0R), 21%
won, and 4 of them became 10R+ trades: 2% of the 197 10R+ trades. Of the 197, 85% were ≥ +3R at
the day-1 close (median +9.1R).

| Ticker, pick date, level | Fill / stop | Day-1 close | Final |
|---|---|---|---|
| EXPO 10-02, 21EMA | 66.94 / 66.92 (2¢ stop) | 68.75 (+0.85 ATR, +27R) | ~94.04 (+12.7 ATR, +408R, 44 days, still open) |
| ROP 10-16, prior low | 378.83 / 378.60 | 383.50 (+0.5 ATR, +11R) | ~463 (+9.1 ATR, +203R, 25 days) |
| GMAB 09-14, prior low | 32.52 / 32.34 | 34.15 (+2.1 ATR, +8R) | ~52.48 (+26 ATR, +102R, 48 days) |
| PGNY 10-16, 21EMA | 26.85 / 26.75 | 27.84 (+1.1 ATR, +8.5R) | ~37.84 (+11.9 ATR, +94R, 34 days, open) |
| VEEV 11-02, 21EMA (red) | 305.41 / 299.02 | 303.21 (−0.3R) | +0.6R, 3 days |
| HP 10-05, 21EMA (red) | 40.06 / 38.93 | 39.61 (−0.4R) | −0.4R, 2 days |
| TDY 09-25, prior low (red) | 611.87 / 605.16 | 610.83 (−0.1R) | −1.0R (stop), 2 days |
| GILD 10-12, 21EMA (red, the exception) | 148.04 / 147.26 | 147.92 (−0.1R) | +21.6R, 29 days |

The largest R values sit on stops of a few cents (EXPO 2¢); the ATR column is the cross-check.

### Management: the four styles compared (5m entries, since 09-11)

| Setup | Exit | R/trade | Win % | Median win | Avg loss | 10R+ |
|---|---|---|---|---|---|---|
| U&R 21EMA | Ariel | **+1.02** | 19% | +3.8R | −1.45R | 54 |
| | engine (`advance.js`) | +0.52 | 19% | +2.3R | −1.56R | 36 |
| | close < 21EMA | +0.54 | 10% | +5.7R | −1.70R | 44 |
| | close < 50SMA | +0.24 | 13% | +3.0R | −1.75R | 31 |
| U&R prior low | Ariel | **+0.43** | 18% | +3.0R | −1.45R | 143 |
| | engine | +0.08 | 15% | +2.7R | −1.44R | 103 |
| U&R 50SMA | Ariel | **+0.84** | 17% | +2.8R | −1.41R | 31 |
| | engine | +0.23 | 15% | +2.2R | −1.36R | 24 |
| PDH 5m | Ariel | −0.11 | 33% | +0.5R | −0.70R | 4 |
| | engine | −0.20 | 25% | +0.6R | −0.70R | 12 |

- Most U&R trades end on day 1 (median hold 1 session: the stop is the day's low, cents away).
  The edge is a minority of trades that run for weeks.
- Ariel wins on the **size** of winners, not how often. A guess that the engine's +1R breakeven
  rule hurts tight stops was checked and is **wrong**: both styles give back about the same share
  of trades that reached +1R (73% vs 71% ended ≤ 0R). Which Ariel rule (day-1 cut, 1/3 trim at
  day 2, 10SMA close trail) drives the difference is untested (R-EXP-MGMT-ABLATE).
- Ariel exits: stop 5,672, 10SMA close 1,517, day-1 cut 1,345. Engine: stop/stop_hit 6,755,
  gap below stop 1,194, close below 50MA 868.

### Market conditions (owner caveat: "UnRs have been working better than breakouts also
because of the market conditions these past couple months")

Agreed, and the data can't rule it out: all 5m results come from one stretch (2026-09-11 →
12-04, 38 dates). Per month (Ariel exit, per-trade R): U&R Sep +0.02, Oct +1.11, Nov +0.60,
Dec +0.56; breakouts Sep −0.23, Oct +0.04, Nov −0.16, Dec −0.10. Split by SPY's 10-day trend
efficiency (trend 15 dates / chop 23): U&R +0.64 / +0.50, breakouts −0.07 / −0.14. Breakouts
did not win in either tape label, but one market period is one sample; this is the 5m archive's
job to answer over time.

### Decisions recorded

- **Slippage measurement dropped** (owner: "I'm not running a HFT or algo trading fund").
  `SLIPPAGE_ATR` stays an assumption (0.02 ATR); results at 0.05 are in Round 3.
- **July truncated tickers are recoverable**, contrary to the first read: the Company column
  survived, and 139 of the 148 truncated (date, company) rows match a company seen with its full
  ticker on other dates (e.g. "Diversified Healthcare Trust" → DHC). 9 need a manual lookup.
  Those two dates stored 75 and 81 rows vs ~229 on 07-15; whether rows were lost to the
  collapsed ticker key is not known. Repair = editing ground-truth rows (owner approval).

## Next

- Done 2026-12-06: R-EXP-ENGINE, R-EXP-ARIEL, R-EXP-5M, R-EXP-1M, R-EXP-FEATURES (above).
- **R-EXP-5M-ARCHIVE** — owner decision: archive 5m bars to the `bars` branch before they expire.
- **R-EXP-PICKS-GAP** — find out why picks history is missing two date ranges.
- **R-EXP-SCOREBOARD** — `ticker_scores.csv` + a facts-only chip, only once something shows an edge.

## Review fixes (2026-12-07)

Three fixes from the PR #472 review. **The numbers above predate them; re-run before quoting
them again (R-EXP-RERUN).**

1. **Pick-day High/Low now come from the Yahoo bar**, not the picks row. Finviz's High/Low
   are as of the pick date, Yahoo bars are split-adjusted as of the fetch, so a split after a
   pick put the `pdh`/`pdh5` trigger and stop, and the `prior_low` U&R level, on the wrong
   price scale. Non-split names move only by vendor differences (cents).
2. **The rule-search noise line pools 20 shuffles** (`NOISE_SHUFFLES`, 95th percentile of each
   run's best floor) instead of one shuffle. "Only 8 rules beat noise" was measured against a
   single draw and may move either way.
3. **Archive workflow:** a failed 5m step no longer blocks committing the 30m bars
   (`continue-on-error` + a later warning step that still fails the job and opens the alert).

Not changed, by design: re-triggers on the same ticker stay separate trades (the owner adds
to positions; see `alpha-study-working-agreement.md` § 6), and tails are never capped (§ 7).

### Update 2026-12-08: July tickers repaired

The 2026-07-16/17 picks rows now carry their real tickers (156 rows, `scripts/repair_truncated_tickers.py`). Results above were computed before the repair, but the 5-minute setups start 2026-09-11 and are unaffected. The daily and 30-minute setups would pick up those two dates' rows on the next run, which is 156 of the history's rows.
