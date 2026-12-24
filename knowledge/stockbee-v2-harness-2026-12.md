# Stockbee v2 addendum and the metrics harness, run on our data (STOCKBEE-V2, 2026-12-20)

**Start here.** Two handoff files the owner shared on 2026-12-20 (both made by another AI): a v2 of the
Stockbee quant addendum, and a strategy-agnostic "evaluation metrics harness". The harness is now the repo's
standard (`knowledge/eval-metrics-harness.md`, `scripts/eval_harness.py`). This study runs every test both
files ask for.

Owner's words (2026-12-20, 17:58 UTC): *"did you test and try and apply everything from the addendum file I
previously shared you? Also I have two new files - please take a look - test, evaluate, apply, put into
motion, do everything from these two files please. Separately I think the eval metrics harness metrics and
info must be added into and committed and saved into our codebase so we apply and use these in future as
well"*.

The files are quoted material: their tests were run; their claims weren't taken as findings.

Script: `scripts/analyze_stockbee_v2.py`. Output: `knowledge/stockbee_v2/v2_out.txt`, `v2_results.json`.
Ledger rows 127–131 (source [k]). Run by the main thread loop; no subagents.

## Headline

1. **The rested leg holds up under every harness test.** Row 126 (rested leg + quiet volume + QQQ above its
   200-day, all 228 trades): **+6.76R** at the v2's 3:55 PM / closing-auction fill (close + 10 bps), +6.59R at
   the next open. Its E-ratio rises from 1.40 on day 1 to 1.81 on day 20, and it beat QQQ over the hold by
   +24.4% on average (median −3.5%: the usual long tail). In the v2's $100M+ dollar-volume universe alone
   (127 trades): +6.91R at the study fill, +7.23R at close + 10 bps (below $100M: +5.93R, 101; each side is
   carried by a different half of the years, § F).
2. **Don't use a buy-stop over the trigger day's high for it.** That entry made **+4.60R** (129 trades, fills
   57%) against +6.47R at the trigger close. It pays more and gets stopped at the same low.
3. **The day after tells you a lot, but selling early costs more than it saves.** When the next session
   traded above the trigger day's high, row 126 made **+11.0R** (129). When it didn't, **+0.57R** (99; 6% won).
   Selling those at the next close made −0.71R each and took the setup to +5.92R from +6.47R: three of them
   ran to 25R, 43R and 99R.
4. **Stockbee's ranking alone, at fixed horizons, is about zero against SPY** in the $100M+ universe: top 30
   by C/AVGC_10/20/40 made −0.01% / +0.02% / +0.06% over 10 sessions (C/AVGC_120 +0.30%). Top 30 by our RS
   rating made **+0.74%**, and a 10-day-hold portfolio of it compounded +24.5% a year vs
   QQQ's +17.8% (with a deeper fall, −46% vs −36%). Same order as the earlier study (RS beat every Stockbee key).
5. **None of the v2's 16 OHLCV features predicts 10-day returns inside the momentum cohort** (top 50 by
   C/AVGC_20). The largest rank IC was −0.015 (ma20) and the largest positive +0.013 (the v2's "meaningful"
   range starts at +0.03), and none reached a Newey–West t of 2. Six kept the same IC sign in both halves
   (er10, vnm20, off_hi20, ext10, clv, ma20) but all at that small size. That includes the two the v2 says to test
   first, range contraction and volume dry-up. **Volume dry-up only works inside the rested leg** (+5.93R vs
   +0.78R), not as a general sort key: the setup is what gives it meaning.
6. **The v2's consolidation map and "don't chase" warning didn't show up.** Its 3–5 day flags and 2–4 week
   flags lagged their own cohort (−0.24% and −0.41% vs −0.06% over 10 days). The most extended fifth of the
   short-term list did no worse than the rest (−0.05% vs +0.01%), so there's no "don't chase" warning to add.

## Did we test everything in the first addendum?

Mostly, in PR #616 (`knowledge/rested-leg-robustness-2026-12.md`, `rested-leg-features-2026-12.md`,
`stockbee-momentum-rank-2026-12.md`). Four things weren't, and all but one are now:

| First addendum item | Before today | Now |
|---|---|---|
| One list, longs and parabolic shorts told apart by eye | Long side only (the app is long-only) | v2 confirms long-only; the parabolic read is tested as a "don't chase" warning (§ E) |
| Ratios are a sort key, never a threshold | Tested as top-N lists, row 97+ | Same lists through the full harness (§ A) |
| The nine video tickers | 6 of 9 checked (BTAI, IMAB, COMM have no Yahoo bars), `triage_video_out.txt` | Unchanged |
| 10-day decay during a flag, and its two traps | Used to design the rested-leg label | **New:** the traps measured (§ D) |
| Horizon-to-consolidation map | Not tested | **New:** § D |
| ATR-scaled momentum, CLV, contraction, dry-up, up/down volume, RVOL, median $ volume | All built, `rested-leg-robustness` § "The addendum's features" | Re-run as fixed-horizon quintiles in the $100M+ cohort (§ B) |
| Kaufman efficiency ratio, return ÷ volatility, upper-base hold, buyout-pin range | ER 40 and off-the-20-day-high existed; the rest didn't | **New:** er10, er20, retvol20, base_hold, atr5_pct (§ B, § E) |
| Cohort percentiles instead of fixed cut-offs | Built (6 reads); didn't help | Every § B test is a within-day percentile |
| Forward 5/10/20-day dispersion by quantile | Not done (we used managed R) | **New:** § B |
| Next-open fills | Done, row 124 | Plus close + 10 bps and the buy-stop (§ A, § F) |
| Survivorship-free data | Not done | Still not done. The v2 accepts the bias for a $100M+ universe; ours (today's member lists over 10 years) is bigger, see Limits |

## Definitions

- **Universe (v2):** median 20-day close × volume ≥ $100M and close ≥ $3, from the radar's ~2,300 member
  stocks (10 years of Yahoo daily bars from the shared cache). Lists of 30 a day; the feature cohort is the
  top 50 by C/AVGC_20.
- **Fixed-horizon trades (§ A–E):** buy the close of day t + 10 bps, sell the close of t+h − 10 bps.
  Excess = minus SPY over the same sessions (also minus QQQ and minus the median of the stock's industry).
  β from the prior 120 sessions.
- **Rested-leg trades (§ F):** the ledger's rows 111 / 122 / 126 unchanged (U&R of prior low / EMA9 / EMA10 /
  EMA21 / SMA50, stop = the trigger day's low ≤ 1 ATR, exit on a close below the 50SMA, 0.02 ATR slippage a
  side). C+10 bps swaps that slippage for 10 bps a side. Next open: row 124's rule. **Buy-stop:** enter at
  max(next open, trigger day's high) + 10 bps if the next day reaches the high, same stop, same exit price
  as the close trade (a next-day stop-out already ends that trade on the next day at the study's stop fill,
  so it carries over).
- **Feature definitions** are in the script's docstring (contr, vdu, er10/er20, clv, clv5, vnm20, retvol20,
  updn20, rvol, off_hi20, base_hold, atr5_pct, avg10, ext10, ma20).
- **Regimes:** bull = QQQ above a rising 200-day; bear = below a falling one; chop = the rest.
  Halves 2017–21 / 2022–26.
- **The pass bar in § B** (|Newey–West t| ≥ 2 on the 10-day IC, same IC sign and same Q5−Q1 sign in both
  halves) is used to sort features, not to veto anything (see the harness doc § 5).

## A. Stockbee's lists and Top RS through the full harness

**These are buy-at-close reads** (every name on the list, bought at the close, held h sessions). Working
agreement rule 10 tests a list through entries; § F is the main read, and the earlier study
(`stockbee-momentum-rank-2026-12.md`, ledger rows 97+) has these lists through entries in R. This section is
the v2's extra view.

Top 30 a day, $100M+ universe, close + 10 bps. 10-day numbers unless named.

| List | 10d excess vs SPY (NW t) | vs industry | 20d vs SPY | E-ratio d10 / d20 | +2/−1 ATR | 10-day-hold portfolio, CAGR / max DD |
|---|---|---|---|---|---|---|
| C/AVGC_10 | −0.01% (−0.0) | +0.20% | +0.16% | 1.12 / 1.19 | 34% | +8.1% / −42% |
| C/AVGC_20 | +0.02% (0.1) | +0.31% | +0.12% | 1.12 / 1.18 | 34% | +9.2% / −45% |
| C/AVGC_40 | +0.06% (0.2) | +0.35% | +0.12% | 1.10 / 1.17 | 33% | +11.8% / −50% |
| C/AVGC_120 | +0.30% (0.9) | +0.54% | +0.75% | 1.13 / 1.23 | 34% | +15.8% / −52% |
| **RS rating** | **+0.74% (2.0)** | **+0.93%** | **+1.60%** | 1.17 / 1.28 | 35% | **+24.5% / −46%** |
| Whole universe (control) | −0.21% (−3.0) | −0.05% | −0.24% | 1.07 / 1.10 | 35% | +10.8% / −39% |

QQQ over the same span: +17.8% a year, max drawdown −36%. The portfolio holds each name 10 sessions at
equal weight and pays 10 bps on each side of every trade it actually makes. The per-trade "excess" figures
carry 20 bps of round-trip cost and the SPY side carries none, so read each list against the whole-universe
control (−0.21%) rather than against zero. Every list's median 10-day excess is below zero:
the averages come from the right tail. The short-term Stockbee lists lose in chop (C/AVGC_10 −1.61%,
NW t −3.8); RS made +1.44% in chop and nothing in a falling market. Entry cuts move little: Top RS +1.23% raw
at the close, +1.25% at the next open, +1.02% with a buy-stop over the day's high (fills 52%). Squat rate
(closing below the entry day's low within 5 sessions): 47–53% for every list. Operations: the Stockbee
lists turn over 11–38% of their names a day; RS 8%.

## B. The v2's features, one at a time, inside the cohort

Top 50 by C/AVGC_20 a day (114,700 name-days; −0.06% 10-day excess, E-ratio 1.08). Full five-bucket tables
are in `v2_out.txt`.

| Feature | 10d shape | Q5 − Q1 | Rank IC 10d | IC_IR | NW t | Halves IC |
|---|---|---|---|---|---|---|
| contr (range contraction) | mixed | +0.25% | +0.006 | 0.03 | 0.8 | −0.002 / +0.013 |
| vdu (volume dry-up) | mixed | +0.28% | +0.009 | 0.05 | 1.3 | +0.002 / +0.016 |
| er10 / er20 (efficiency) | mixed / falling | −0.26% / −0.29% | +0.012 / −0.003 | 0.06 / −0.01 | 1.4 / −0.3 | +0.012 / +0.012; −0.013 / +0.005 |
| clv / clv5 | peak Q2 / mixed | −0.14% / −0.18% | −0.006 / +0.004 | −0.03 / 0.02 | −1.4 / 0.6 | −0.009 / −0.003; −0.008 / +0.015 |
| vnm20 (ATR-scaled) | mixed | −0.40% | +0.013 | 0.06 | 1.2 | +0.010 / +0.015 |
| retvol20 | falling | −0.15% | −0.003 | −0.01 | −0.3 | −0.014 / +0.007 |
| updn20, rvol | mixed | +0.24% each | +0.007 / +0.006 | 0.04 / 0.03 | 0.9 / 1.0 | −0.000 / +0.013; −0.001 / +0.012 |
| off_hi20 | falling | −0.68% | +0.011 | 0.05 | 1.1 | +0.004 / +0.018 |
| base_hold | mixed | −0.22% | +0.003 | 0.01 | 0.3 | +0.013 / −0.006 |
| atr5_pct (range ÷ price) | rising | +0.91% | −0.014 | −0.05 | −1.1 | −0.000 / −0.025 |
| avg10 | mixed | +0.17% | −0.005 | −0.02 | −0.6 | −0.000 / −0.008 |
| ext10 | mixed | −0.23% | +0.012 | 0.06 | 1.4 | +0.006 / +0.018 |
| ma20 (the cohort's own sort key) | mixed | +0.67% | −0.015 | −0.08 | −1.8 | −0.005 / −0.023 |

None passes. A few bucket means move (the widest-range fifth, Q5 of atr5_pct, +0.53% vs −0.38%), but the
rank IC disagrees in sign: the mean is carried by a few big winners in the wild names, while most of them
do worse. The 3 × 3 contr × vdu grid has its best cell where both are **highest** (wide range, heavy volume,
+0.18%), the opposite of the v2's tight-and-quiet idea, and its tight-and-quiet cell is −0.15%.

**Why the dry-up still matters for the rested leg:** inside the rested-leg label it separates +5.93R (252)
from +0.78R (270), and its cut-off held when picked blind year by year (row 123). Across the whole momentum
cohort at fixed horizons it does nothing. The difference is the setup: a big leg, then a rest, then a U&R
entry with a tight stop and a long hold. A quiet rest after a big leg means something; a quiet week in a
random momentum name doesn't.

## C. 2D grid

Only contr × vdu was run (nothing passed 1D, so there was no second pair). Cells are mean 10-day excess and
name-days: tight & quiet (T1/T1) −0.15% (24,167); wide & heavy (T3/T3) +0.18% (28,019); the off-diagonal
corners are small and negative. The two features move together (most names sit on the diagonal), so they
mostly measure one thing.

## D. The v2's horizon-to-consolidation map and its traps

Defined with within-day cohort percentiles (no fixed cut-offs, as the v2 asks).

| Group | Name-days | 10d excess (median) | 20d | E-ratio d10 |
|---|---|---|---|---|
| Cohort | 114,700 | −0.06% (−0.56%) | — | 1.08 |
| 3–5 day tight flag (avg10 top half, 5-day range bottom third) | 10,087 | −0.24% (−0.43%) | −0.45% | 1.03 |
| 2–4 week flag (avg10 bottom third, close top half vs the 20-day high) | 13,968 | −0.41% (−0.53%) | −0.62% | 1.01 |
| Trap 1: low avg10 alone | 36,704 | −0.08% | −0.19% | 1.06 |
| Trap 2: avg10 < 1.0 | 6,354 | +0.14% | −0.21% | 1.07 |
| … within 5% of the 20-day high | 1,718 | −0.37% | −0.79% | 1.01 |
| … more than 15% off the 20-day high (breakdowns) | 1,003 | +1.27% (median **−3.46%**) | +0.42% | 1.34 |
| avg120 top 50 | 114,700 | +0.14% | +0.37% | 1.09 |
| 1–3 month base inside it (avg10, avg20, contr bottom third) | 11,938 | +0.25% | +0.36% | 1.13 |

The flags the map calls "longs" lag their own list at fixed horizons. The breakdowns trap is a real trap in
the typical case (median −3.5%), and its average is a few violent rebounds. The 1–3 month base is the only
group ahead of its list, by a little, mostly in 2017–21 (+0.50% / +0.07%). None of this changes the app: the
rested leg already covers the case where a pause pays, through a managed trade.

## E. Buyout pins and "don't chase"

- **Pin read** (5-day range in the cohort's bottom 5%): 4,588 name-days, −0.37% over 10 days, with a much
  narrower spread (sd 5.5% vs 12.3%). The tightest include ROG in Nov 2021 and KDP in Apr 2018, both during
  announced mergers. It finds pins, but they're rare in a $100M+ list and cost little. The earlier study's
  `buyout_pin` flag already covers this; no new app filter.
- **"Don't chase"** (v2 Part 1 item 1, long side only): in the top 30 by C/AVGC_10, the most extended fifth
  (close − SMA10 in ATR) made −0.05% over 10 days vs +0.01% for the rest, with the same MAE (−1.75 vs −1.71
  ATR). Exhaustion bars (close in the bottom half of the bar on the list's top-fifth volume) made +0.14%. The
  extended-and-exhausted overlap was +0.56%, mostly 2017–21. **No warning to add.**

## F. The rested leg through the harness

| | Row 111 (label) | Row 122 (+ quiet volume) | Row 126 (+ QQQ > 200SMA) | Row 126, $100M+ | Row 126, < $100M |
|---|---|---|---|---|---|
| Trades | 522 | 252 | 228 | 127 | 101 |
| R per trade (study fill) | +3.27 | +5.93 | +6.47 | +6.91 | +5.93 |
| Median R / win rate | −1.04 / 17% | −1.04 / 19% | −1.04 / 19% | −1.05 / 20% | −1.04 / 18% |
| Profit factor / tail ratio | 4.2 / 3.6 | 6.9 / 8.5 | 7.5 / 9.2 | 7.9 / 11.7 | 7.0 / 5.0 |
| Return over the hold − QQQ (mean / median) | +13.8% / −3.5% | +22.4% / −3.5% | +24.4% / −3.5% | +20.6% / −3.6% | +29.3% / −3.3% |
| Beta-adjusted alpha (mean) | +13.8% | +22.3% | +24.6% | +20.8% | +29.4% |
| E-ratio d1 / d5 / d10 / d20 | 1.19 / 1.55 / 1.73 / 1.77 | 1.29 / 1.51 / 1.64 / 1.79 | 1.40 / 1.53 / 1.67 / 1.81 | 1.44 / 1.76 / 1.77 / 1.87 | 1.35 / 1.27 / 1.54 / 1.74 |
| +2 ATR before −1 ATR (20 sessions) | 38% | 38% | 38% | 43% | 33% |
| Closed below the trigger day's low within 5 sessions | 50% | 53% | 53% | 50% | 57% |
| Sortino (per trade) | 2.61 | 4.70 | 5.13 | 5.58 | 4.59 |
| Summed-R max drawdown / Ulcer | −111.8R / 36.7R | −50.1R / 16.4R | −62.5R / 20.0R | −52.2R / 19.1R | −24.9R / 10.2R |
| Trades a month / sessions with none | 5.2 / 81% | 2.5 / 89% | 2.2 / 91% | 1.3 / 95% | 1.0 / 95% |
| Most open at once | 18 | 12 | 12 | 11 | 8 |

**The universe split swaps halves.** Row 126 in $100M+ names made +15.91R in 2017–21 and +1.06R in
2022–26; below $100M it was +0.50R and +11.70R. The two together are steady (+8.06 / +5.19); each alone is
carried by one half. So the $100M+ result doesn't argue for a liquidity floor in the app, and the app keeps
the radar's own floor.

Entry cuts (R per trade, trades):

| | Study fill | Close + 10 bps | Next open | Buy-stop over the trigger day's high |
|---|---|---|---|---|
| Row 111 | +3.27 (522) | +3.42 (522) | +3.36 (473) | +2.57 (297) |
| Row 122 | +5.93 (252) | +6.19 (252) | +6.12 (226) | +4.36 (139) |
| Row 126 | +6.47 (228) | +6.76 (228) | +6.59 (206) | +4.60 (129) |
| Row 126, $100M+ | +6.91 (127) | +7.23 (127) | +7.63 (110) | +4.85 (75) |

**The same trades, two entries.** On the 129 row-126 trades where the next session broke the trigger day's
high, buying the trigger close made **+11.0R** a trade; the buy-stop over that high made **+4.60R** on the
same trades. The buy-stop pays up and keeps the same stop at the trigger day's low, so each trade carries
more risk for the same move. The card's "about 30% less R" compares the buy-stop with every trade bought at
the close (+4.60R vs +6.47R), the choice a trader faces before knowing the next day.

The day after the trigger (row 126): next session above the trigger day's high **+11.01R (129)**; not above
it **+0.57R (99, 6% won)**. Selling the second group at the next close: −0.71R each, setup +5.92R vs +6.47R.
Same pattern for rows 111 and 122 and both universes (`v2_out.txt` § F).

**Both entry facts belong to quiet rests.** On heavy volume (row 111 without the dry-up, 270 trades, +0.78R at
the close) a buy-stop did a little better (+0.99R, 158 fills), and the ones that didn't clear the trigger
day's high lost −0.68R (4% won), with no 25–99R runners (the biggest heavy winner was 65R). With QQQ below
its 200-day the quiet set is only 24 trades. So the card shows the buy-stop and next-session lines only for a
quiet rest with QQQ above its 200-day.

The fixed ATR brackets (+2/−1 hit 38%, bracket R small) show what the harness's races can't: the edge isn't
in the first 20 sessions' path, it's in the few trades held for months (winners' median hold 52 sessions,
outcomes doc). A target would cut it off.

## What changed in the app (this PR)

- The rested-leg card adds two facts, only for a quiet rest with QQQ above its 200-day: a buy-stop over the
  trigger day's high tested worse (about a quarter less R), and how the next session split the results.
- Lab tab: a new section "Stockbee v2 and the metrics harness" with § A, § B and § F.
- Nothing from § D or § E: neither found something to show.

## Limits

- Today's member lists over 10 years (survivorship), larger than the v2's accepted case; same for every
  study here.
- The bps slippage is the v2's middle (10); the study fill (0.02 ATR) is close to it on these names.
- The buy-stop and day-after tests reuse the study's exit price (backed out of its R), so a buy-stop trade
  that would have been stopped later on a different day isn't modelled; the stop is the same low, so this
  is small.
- § B uses fixed horizons (a pp view). The working agreement's rule 8 still makes managed R the main read for
  any entry; that's why § F decides the app changes, not § B.

- Review fix (2026-12-21): § B no longer uses |NW t| ≥ 2 to choose which features go on to § C (harness § 5,
  rule 4: the t is shown, not a gate); § F's R sets now carry halves, years and the losing streak via
  `distribution(years=, dates=)`; % return sets no longer get R tail fields. Headline numbers don't change;
  § C may gain a pair. The committed outputs predate this fix until the script is rerun (SPRINT STOCKBEE-V2-RERUN).

## Rerun

```
git fetch origin research-data:refs/remotes/origin/research-data && git archive origin/research-data bars10y | tar x -C /tmp && cat /tmp/bars10y/bars10y.tar.gz.part-* | tar xz -C /tmp   # frozen copy in the repo (knowledge/findings-index.md § Data); same file as the quant channel's cache
# or, from the quant channel folder: tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp          # -> /tmp/bars10y; no fetching
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg > knowledge/rested_leg/rl_out.txt      # the longest step; writes rl_trades.pkl
python3 scripts/analyze_stockbee_v2.py --bars-cache /tmp/bars10y --label knowledge/rested_leg/rl_trades.pkl \
    --json knowledge/stockbee_v2/v2_results.json > knowledge/stockbee_v2/v2_out.txt
```

To skip the rebuild, use `stockbee/momrank/rl_trades.pkl` in the project files folder (the pickle is not
committed). The study step takes about 6 minutes on 4 cores. Check figure: § F row 126 reads n 228, +6.47R (study fill), +6.76R (C + 10 bps).
