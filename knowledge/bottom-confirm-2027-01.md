# Confirming a market low after it's in: the bounce is the confirmation (BOTTOM-CONFIRM, 2027-01-01, audited 2027-01-02)

**Short answer.** Once an index has made a pullback low (5%+ under its 252-day closing high), **how far it has come off that low, in ATR, gives the odds that the low holds**. The ladder's order, and roughly its levels, held in every era and in the 2023–26 years that the bottom timer study locked on 2026-12-19 (read at the end). Four US indexes, each low counted once on the first day it reaches the bounce, no close under the low in the next 20 sessions:

| Off the low | Lows held 1985–2022 | Locked 2023–26 | Lows (1985–2022 / locked) |
|---|---|---|---|
| Under 1 ATR | 33% | 28% | 741 / 87 |
| 1–2 ATR | 50% | 56% | 580 / 61 |
| 2–3 ATR | 70% | 67% | 411 / 49 |
| 3–4 ATR | 83% | 83% | 281 / 35 |
| 4+ ATR | 89% | 96% | 172 / 24 |

By day rather than by low (`price_odds.csv`, `price_odds_eras.csv`): 2–3 ATR 75% in 1985–2008 and 72% in 2009–22, 4+ 85% and 92%. None of the other 203 signs added anything to the odds the low holds once the bounce was known, and no combination beat the price path on years it hadn't seen (judged on held odds and index trades; not on his list's trades, rule 16). That repeats the bottom timer's round 2 (`bottom-timer-2026-12.md`: a price rule matched the credit/VIX model), now as confirmation after the low rather than picking the low day.

**On his Top 30 trades (rules audit 2027-01-02, the harness's main read for a market-wide gate).** The ladder is a fact about the index,
not an entry edge on his list: Top 30 trades taken 1–15 sessions after a Nasdaq 100 pullback low made −0.04 / +0.13 / −0.05 / +0.26R at
0–1 / 1–2 / 2–3 / 3–4 ATR off the low, against +0.26R on the other days. At 4+ ATR +0.63R, but only since 2022 (2018–21 −0.03R, 2022–26
+0.95R). **The bad end holds: U&Rs of the prior low within 1 ATR of a fresh Nasdaq 100 low lost −0.43R a trade against +0.31R for all
Top 30 U&Rs** (643 trades; −0.41R and −0.45R by half; positive in 2 of 9 years). Section "On his Top 30 trades" below.

**Corrected in review (PR 797), before the owner was told:** the first run grouped cross-validation folds by pullback, but the four US indexes sell off together, so one selloff sat in both folds. Folds are now grouped by calendar-overlapping selloffs (`calgroups.py`) and everything was rerun; the McClellan and high-yield signs dropped out, the conclusion stands. The locked years were read again for the corrected scores.

Owner's words that started it (2027-01-01): market bottoms, "be creative and try like 300 features and just try a lot of stuff and not be shy and just use our resources and hill climb and have the right evals and metrics and just keep going autonomously".

## The concept

A low is only a low in hindsight. The evening after it, what a trader knows is how far price has run from it and what else moved with it. The hope was that breadth, VIX term structure, credit or leadership would say "this one is real" before price did. What the test shows is that price says it first: every other sign that raised the odds did so because it came with a bigger bounce.

**The first read: confirmation costs R** (by day, 1985–2022; the round 2 review below replaces it with "R follows where the stop sits"). The further off the low, the further away a stop under the low sits. In 1985–2022 buying within 1 ATR of the low made +0.67R a trade though only a third of those lows held; at 4+ ATR, +0.10R. Counted by day, 2023–26 reversed (+0.19R early, +0.41R late); counted once per low (round 2) the early entry stays ahead (+0.46R vs +0.29R at 2–3 ATR and +0.37R at 4+).

## What was run (plan fixed before any result: `knowledge/bottom_confirm/plan.md`, one addendum written before results)

- **Rows:** a pullback starts at a close 5%+ under the 252-day closing high and ends at a new closing high. Candidate low = lowest close so far; a row is a day 1–15 sessions after it, closing above it. 1,930 lows, 15,036 rows.
- **Markets:** S&P 500 (main), Nasdaq-100, Russell 2000, Dow, FTSE, DAX, Nikkei, Hang Seng (Yahoo, 1985–2026); US-only signs on the four US indexes; breadth from a frozen panel of 2,153 stocks listed today (2009 on, flatters crash lows).
- **Counting the ladder (exactly):** bucket by `bounce_atr` (close minus the low's close, ÷ ATR14 at that day) into (0,1], (1,2], (2,3], (3,4], (4,99] (pandas `cut`, right edge included; no row sits exactly on an edge); each low counts once per bucket, at its first row in that bucket (lowest `j`); the period (1985–2022 or locked 2023–26) goes by the **low's date**, not the row's; held 20 = no close under the low's close in the 20 sessions after the row's date. Rows begin where each index's history allows a 252-day high: S&P 500 and Nasdaq 100 1986, Russell 2000 1988, Dow 1992 ("1985" in the tables is the download's start). Script: `price_odds.py` → `price_odds_per_low.csv`.
- **Labels from price only:** held 20 (main), held 40, forward 20 / 60-session return, a trade (buy the close, stop 0.1 ATR14 under the low day's low, out at the stop or after 20 sessions, R on at least 0.5 ATR of risk, 0.02 ATR slippage a side, no cap).
- **Years:** finding 1985–2008 on the S&P; checking 2009–22; signs with under 15 fired lows before 2009 (breadth, VIX3M, HYG) found on 2009–15 pooled US and checked on 2016–22; 2023–26 read once.
- **Each sign alone:** the low is the unit; the first day a sign fires vs lows not yet lit at the same day count and depth tier; range from resampling calendar quarters; false-discovery cut at 10% across all signs; must also lower the log loss of the price-only fit (bounce in ATR, sessions since the low, depth, distance from the 50- and 200-day) in pullback-grouped cross-validation and point the same way in 5 of 8 markets (3 of 4 for US-only signs).
- **Combined:** greedy forward selection with restarts (8 signs, count score), sparse logistic and LightGBM, on the finding years only, scored by log-loss gain over the price-only fit. Nulls: signs shuffled between lows in the same market and decade (20 climbs), random 8-sign sets (200), each low given the signs of the low ten places later (5 climbs).

## Results

- **Passed the sign bar: 11 of 214, and 9 are the bounce** (up 1, 2, 3, 4 ATR; up 3%; above the median bounce and the top quarter in ATR; the Dec 19 price rule; a 2% up day on day 4 or later). Requiring higher volume on that day added nothing.
- **Two non-price signs passed; neither adds beyond the bounce** (locked ranges cross 1; the US indexes share the same breadth and sector values, so 3 of 4 agreeing is weak evidence):

| Sign | Finding years | Checking | Locked 2023–26 |
|---|---|---|---|
| Advancers averaged 65%+ over 5 days (stock panel) | 82% vs 58%, lift 1.42 (68 lows, 2009–15) | 1.59 | 77% vs 58%, 1.34 (0.94–2.04) |
| 5+ of 9 sector SPDRs above their 20-day | 74% vs 55%, 1.34 (1985–2008) | 1.38 | 58% vs 46%, 1.28 (0.87–2.66) |

- **Lowered the odds (mirrored bar), none held in the locked years:** health care beating the S&P since the low (0.56, locked 0.66), copper/gold up over 10 days (0.72, locked 0.79), EM bonds making a higher low (0.54, locked flipped to 1.82), a pullback that began above the 200-day (0.52, no locked lows). Treated as noise.
- **Weak once the bounce is known:** VIX/VIX3M back under 1, a VIX peak over 30 or 40, 90% up-volume days, breadth thrusts, new lows drying up, the McClellan oscillator, credit turning before stocks.
- **Hill climb:** gains of 0.026 (1985–2008) and 0.133 (2009–15) beat the 95th percentile of shuffled signs (0.020, 0.119), random sets (0.002, 0.000) and later-low signs (best 0.007, 0.072) in their own years, then lost to the price-only fit: AUC 0.696 / 0.723 vs 0.753 / 0.779 (2009–22, four indexes / S&P), 0.752 / 0.747 vs 0.769 / 0.792 (locked); modern 0.698 / 0.696 vs 0.717 / 0.772 (2016–22), 0.701 vs 0.783 (locked).
- **Sparse logistic:** fit on 1985–2008 it kept no sign, only the price inputs, and edged the plain price fit by about 0.01 AUC everywhere (a better-regularized price fit). Fit on 2009–15 it kept 16 signs: 0.765 vs 0.717 on the four indexes 2016–22, then lost on the S&P (0.758 vs 0.772) and in the locked years (0.751 vs 0.783). LightGBM lost everywhere. No combined score goes forward; the Top RS list test was conditional on one passing and did not run.
- **Price-only fit:** AUC 0.72–0.78 in the checking years, 0.78 (four indexes) and 0.80 (S&P) in the locked years.

**Not proven:** the locked years hold 7 S&P pullbacks and 31 across the four indexes; breadth is survivor-biased; the study judges whether a low holds, not how far the rally runs; no split by market tape; no win rate or average loss in round 1 (round 2 has them). Entries on the owner's list in managed R: added 2027-01-02, below.

## Round 2 (2027-01-01, plan in the Claude Doc written before results): the trade, more pullbacks, 45 new signs

**The trade at each bounce level** (four US indexes, each low once at its first day in the bucket; buy that close, stop 0.1 ATR under the low, out at the stop or 20 sessions; `trades.json`):

| Off the low | Trades 1985–2022 | Win | Avg win | Avg loss | R a trade | 3R+ | Locked 2023–26 |
|---|---|---|---|---|---|---|---|
| Under 1 ATR | 741 | 30% | +4.4R | −1.0R | +0.64R | 17% | +0.46R (87) |
| 1–2 ATR | 580 | 44% | +1.7R | −1.0R | +0.20R | 5% | +0.49R (61) |
| 2–3 ATR | 411 | 58% | +1.0R | −0.85R | +0.22R | 1% | +0.29R (49) |
| 3–4 ATR | 281 | 61% | +0.7R | −0.7R | +0.17R | 1% | +0.18R (35) |
| 4+ ATR | 172 | 60% | +0.5R | −0.6R | +0.07R | 0% | +0.37R (24) |

Near the low is a 30% hit, high-payoff trade (tight stop); proof buys a ~60% hit rate with small winners. Both eras agree (+0.60R / +0.72R under 1 ATR) and the locked years keep the early entry ahead. A second exit (first close under the 21-day EMA after a close above it, 60 sessions at most) gives the same order (+0.52R / +0.50R, locked +0.41R). A plain "close under the 21-day" exit closed trades the next day (the index starts under it near the low) and was replaced after seeing that. Early entry by VIX at the low (1985–2022): +0.89R under 25, +0.57R 25–35, −0.12R above 35; by depth +0.83R on 5–10% pullbacks vs +0.27R on 20%+. The locked years disagree on the panic split (7 early trades above 35, April 2025: +1.9R): a lean, not a rule.

**More pullbacks, the same ladder** (each low once; before 2023 and locked; `ladder_more.csv`): 3–5% pullbacks on the 8 indexes 31 / 48 / 64 / 81 / 94% (locked 27 / 50 / 65 / 67 / 100%); the 9 sector SPDRs 32 / 49 / 70 / 86 / 91% (29 / 56 / 68 / 78 / 92%); Euro Stoxx, Canada, Australia, Korea, Brazil 30 / 50 / 63 / 79 / 89% (26 / 50 / 67 / 76 / 100%). Rising in every bucket, 2–3 ATR within 7 points of round 1's 70%: passes the plan's bar. About 3,400 more lows.

**45 new signs, and round 1's 200 non-bounce signs again, matched on the bounce bucket as well** (`signs2_table.csv`): none passed on held odds (best q 0.77). On R, 32 added +0.10R in both the finding and checking years, but 11% of random signs through the same matching did too (`signs2_null.csv`), against 13% of real ones: noise. A stricter bar set after seeing that, beating the random 95th percentile (+0.49R) in both periods, left two: VIX making a lower high (flipped to −2.6R in the locked years, dropped) and **financials (XLF) beating the S&P since the low: +0.55R, +0.52R, locked +1.33R (range +0.28 to +2.45R, 60 trades), +1.13R a trade locked** (`signs2_locked.json`). Banks are where credit stress shows first, so it fits. It is the best of 245 with a post-hoc bar and a locked read on 31 pullbacks across four indexes that fall together: a lead. The shape of the bounce (gap share, close location, the dip inside it, down days, speed, volume trend, narrow-range days, retracements), the other markets (world indexes or sectors bounced or bottomed first, credit's own bounce, small caps, semis, equal-weight) and group behaviour (capitulation lows, new lows drying up, leaders near highs, dispersion, early bottoms) added nothing.

## Round 2 review (fresh-context reviewer, 2027-01-01): three corrections

1. **The ladder is mostly distance.** A driftless random walk from each real row (500 paths, the index's own 60-day daily std, `ladder_rw.py`) holds 24 / 46 / 64 / 75 / 84% by bucket against real 33 / 50 / 70 / 83 / 89% (locked 25 / 47 / 66 / 79 / 87% vs 28 / 56 / 67 / 83 / 96%). Real lows hold 4–9 points more than distance alone, in both periods; no sign adds on top. Show the odds beside the random-walk figure.
2. **The early entry's R comes from its tight stop.** Gain a trade in ATR: under 1 ATR +0.49, 2–3 ATR +0.59, 3–4 ATR +0.66 (locked +0.28 vs +0.76 / +0.73 / +1.70). Median risk 1.6% of price vs 6.8% at 4+ ATR, so the same move in ATR is several times the R (rule 7: a tight stop known at entry is the trade, not an error). Shape: 30% win rate, average win +4.4R, 17.8% of trades 3R+, best trade RUT 1997-04-28 +32R on a 0.39% stop, 3.7 early trades per pullback, quarter-cluster range +0.32 to +1.01R; without RUT +0.53R (RUT's pre-2006 highs and lows are the data check). Locked, under 1 ATR (+0.46R) trails 1–2 ATR (+0.49R). "Confirmation costs R" is replaced by: R follows where the stop sits. VIX > 35 early −0.12R comes from 2008–10 and 2020 (+0.10R without); the 7 locked trades are August 2024 and April 2025.
3. **The XLF lead is weaker.** The random-sign null fired iid per row; a fair null shifts the real XLF/SPY series by a year or more (300 runs, `eval2_shiftnull.py`): 95th percentiles +0.77R / +0.67R, and 2.3% of runs beat both real values (about 5 of 225 by chance). The locked +1.33R beats 98.7% of shifted runs but rests on 60 trades (7 on the S&P) and April 2024 gives 33R of 80R (+0.60R without the two best months). About a 30% chance it is real: a tracked lead, not a sign.

Fixed in the text above only where a number was wrong: the 3R+ share is 17.8%, and 32 of 225 signs that could pass is 14%.

## On his Top 30 trades (rules audit 2027-01-02)

Harness § 4, market-wide gate: trades in vs out of the gate on the list the owner trades. `scripts/rules_audit/top30_rereads.py` section B:
the saved Top 30 trades (32,740, 2018-02 to 2026-12, app exits `r_eng_no2c`) tagged with the Nasdaq 100's state at the prior close
(rule 21): the prior close is the previous session in the stock panel's calendar; a trade is "after a low" when this study's `^NDX` rows
hold a row on that date (1–15 sessions after a pullback low, closing above it; if two rows share a date, the one with the larger `j`),
and its bucket is that row's `bounce_atr` in (−1,1], (1,2], (2,3], (3,4], (4,99].

| Nasdaq 100 at the prior close | All trades | R a trade | Win | 10R+ | 2018–21 / 2022–26 | Years + | Prior-day-high breaks | U&R prior low | 21EMA U&R |
|---|---|---|---|---|---|---|---|---|---|
| Not 1–15 sessions after a pullback low | 21,699 | +0.26 | 13.9% | 3.0% | +0.42 / +0.14 | 5/9 | +0.18 (13,296) | +0.39 (5,993) | +0.42 (2,410) |
| 0–1 ATR off the low | 2,610 | −0.04 | 14.0% | 1.9% | −0.14 / +0.04 | 4/9 | +0.03 (1,684) | **−0.43** (643) | +0.49 (283) |
| 1–2 ATR | 3,740 | +0.13 | 15.1% | 2.1% | +0.03 / +0.19 | 4/9 | +0.13 (2,601) | −0.02 (834) | +0.47 (305) |
| 2–3 ATR | 2,231 | −0.05 | 12.8% | 1.7% | −0.24 / +0.09 | 4/9 | −0.02 (1,566) | −0.04 (525) | −0.40 (140) |
| 3–4 ATR | 1,273 | +0.26 | 13.6% | 3.4% | +0.43 / +0.16 | 4/9 | +0.07 (878) | +0.50 (332) | +1.70 (63) |
| 4+ ATR | 1,187 | +0.63 | 13.1% | 4.5% | −0.03 / +0.95 | 5/9 | +0.35 (797) | +1.56 (330) | −0.65 (60) |
| The whole list | 32,740 | +0.21 | 13.9% | 2.8% | +0.27 / +0.17 | 5/9 | +0.14 | +0.31 | +0.40 |

- **By stretch** (each pullback low is one stretch; rule 15). U&Rs of the prior low alone, against the U&R list's +0.31R: under 1 ATR 13 of 71
  stretches ahead, mean of stretch means −0.29R, −0.43R with the best 3 and worst 3 out; 4+ ATR 7 of 14 ahead, +1.54R. All entries, against the
  whole list's +0.21R: under 1 ATR 18 of 76 stretches ahead, mean of stretch means −0.05R, −0.32R with the best 3 and worst 3 out; 4+ ATR 7 of 14 ahead, +0.57R, +0.18R trimmed; 1–2, 2–3 and 3–4 ATR 18 of 56, 10 of 40
  and 6 of 26.
- **50-day close exit** gives the same order (under 1 ATR −0.01R, 4+ ATR +0.74R, other days +0.30R; U&R under 1 ATR −0.38R).
- **What it means (ours).** Right after a fresh index low, a U&R of a leader's prior low is usually an undercut of a low that is still falling:
  the index closes under that low within 20 sessions two times in three (the ladder: 33% of such lows held), and the U&R's stop goes with it. A 4+ ATR bounce helped only in
  2022–26, so it isn't a steady edge. The fresh-low U&R result holds in both halves, most years and most stretches, and changes whether he'd
  take a U&R that evening: it goes to BOTTOM-ODDS as a tested fact beside the odds (the app states results, not "skip").
- **Not run:** MAE and the summed-R drawdown of trades under the gate; the 214 signs on these trades; the dated panel (the Top 30 trades are
  today's companies, rule 20).

## On dated history (rule 20, 2027-01-02)

The fresh-low U&R cut was rerun on the dated $1B+ panel, with the app's own list rule rebuilt on that day's members and the 50-day exit (`investigations/dated-rereads-2027-01.md`). At $1B+, where the plan judges it, it is a partial pass: −0.16R against +0.14R for all U&Rs (650 trades), behind in both halves, 19 of 71 stretches ahead, but a gap of 0.297R against the 0.3R bar set before the run. It holds at $5B+ (−0.30R vs +0.19R, 14 of 71 ahead) and $10B+. Survivorship didn't make it: the names that later left made −0.55R in the cut (152 trades).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| The bounce off a pullback low, in ATR, gives the odds the low holds (mostly distance: +4 to +9 points over a random walk) | lows 2–3 ATR off 70%, 4+ 89% vs under 1 ATR 33% (1985–2022); locked 67% / 96% vs 28% | Passed: both eras, locked years, AUC 0.75–0.80 out of sample. Top 30 trades (2027-01-02): not an entry edge, see the rows below | Task BOTTOM-ODDS (the line on Today's market card) | 2027-01-01, chat |
| Advancers 65%+ over 5 days and 5+ sectors above their 20-day raise the odds | lifts 1.42 and 1.34, locked 1.34 and 1.28 | Passed the sign bar; failed to add beyond the bounce in checking years; locked ranges cross 1 | Task BOTTOM-ODDS, shown as agreeing with the bounce | 2027-01-01, chat |
| Hill-climbed and sparse combinations of 214 signs | AUC 0.70–0.77 vs the price path's 0.72–0.79 | Beat all three nulls in-sample; failed out of sample | Nowhere | 2027-01-01, chat |
| R follows where the stop sits (near the low +0.64R vs 4+ ATR +0.07R, each low once; not better in price) | 1985–2022; locked +0.46R vs +0.37R | Passed on the per-low trade (round 2); the per-day read in round 1 reversed in the locked years | Task BOTTOM-ODDS (the trade line) | 2027-01-01, chat |
| Buying near the low is a 30% hit, +0.64R trade; at 2–3 ATR a 58% hit, +0.22R; in price no better | gain in ATR +0.49 vs +0.59; locked R +0.46 vs +0.49 (1–2 ATR) | Passed: both eras, locked years. Review: the R comes from the tighter stop (median 1.6% vs 6.8% of price); range +0.32 to +1.01R | Task BOTTOM-ODDS (the trade line beside the odds) | 2027-01-01, chat |
| The ladder on 3–5% pullbacks, sector SPDRs and five more world indexes | 2–3 ATR 63–70% in every set | Passed the plan's bar in all three | Task BOTTOM-ODDS (same table) | 2027-01-01, chat |
| Financials beating the S&P since the low add R | +0.55R, +0.52R, locked +1.33R vs matched lows | Fair null: in-sample not special (2.3%); locked beats 98.7% of shifted runs but rests on April 2024; ~30% real | Task BOTTOM-ODDS (Lab lead, tracked) | 2027-01-01, chat |
| 45 new signs (bounce shape, cross-market, group behaviour) matched on the bounce | no held-odds pass; R passes at the random rate | Failed | Nowhere | 2027-01-01, chat |
| U&Rs of the prior low within 1 ATR of a fresh Nasdaq 100 pullback low lose on his Top 30 | −0.43R vs +0.31R for all Top 30 U&Rs (643 trades) | Passed: both halves (−0.41 / −0.45), only 13 of 71 stretches ahead of the U&R list, 50-day exit agrees. Failed: 2 of 9 years positive is the only dissent. Not run: dated panel | Task BOTTOM-ODDS (a tested line beside the odds on Today's market card) | not yet |
| Top 30 trades after a 4+ ATR bounce made more, only since 2022 | +0.63R vs +0.26R on other days; 2018–21 −0.03R, 2022–26 +0.95R | Failed: eras disagree (rule 17); 7 of 14 stretches | Lab only | not yet |
| The bounce off the index low does not lift Top 30 trades at 0–4 ATR | −0.05 to +0.26R vs +0.26R | Passed: all four buckets at or under the other days | Lab only (the ladder stays an index fact) | not yet |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | Not yet. Task BOTTOM-ODDS puts one line on Today's market card during a pullback |
| Pitched, with names and prices? | The index, its low, ATRs off it and the odds beside it, e.g. "S&P 2.4 ATR off its low, 6 sessions ago: lows this far off held 20 sessions 70% of the time" |
| Better or earlier? | Yes: when to move from standing aside to taking setups after a selloff, each evening |
| Where the stock is? | Index-level fact; no stock rows |
| Lives on? | This study, its tables in `knowledge/bottom_confirm/`, and the rerun block |
| Delight? | The two agreeing signs lit or not beside the bounce |

## Who ran what

Claude (Opus 5.5), one thread in the Google AI Pro channel, 2027-01-01 (rounds 1 and 2) and 2027-01-02 (rules audit, Top 30 reread). Fresh-context Claude reviewers on PR 797 round 1 (found the leaky folds; rerun) and round 2 (the three corrections above; the main loop reran each, the shifted-series null adapted from the reviewer's script). A fresh replication reviewer (2027-01-02) rebuilt the ladder from this doc (exact once the period went by the low's date, now written under "Counting the ladder") and the Top 30 fresh-low U&R result (643 trades, −0.434R) exactly. Story for reading: `knowledge/dossiers/market-bottoms.md`.

## Rerun

```bash
W=/tmp/bc; mkdir -p $W/data $W/raw $W/results && cd $W
git -C <repo> fetch origin research-data:refs/remotes/origin/research-data
git -C <repo> archive origin/research-data bottom_timer/data | tar x --strip-components=2 -C data     # yahoo_adj.pkl etc.
cp <repo>/knowledge/bottom_confirm/breadth_panel_2009_2026.parquet data/breadth.parquet              # or rebuild: breadth.py on a daily panel
# raw/extra_yahoo.pkl: yfinance download (auto_adjust) of the symbols listed at the top of build.py's extra fetch (indexes, QQQ, SMH, SPHB, SPLV, MTUM, IWF, IWD, ...)
cp <repo>/scripts/bottom_confirm/*.py . && python3 build.py && python3 price_odds.py && python3 signs.py && python3 climb.py && python3 check.py && python3 holdout.py && python3 trades.py && python3 panel_daily.py && python3 signs2.py && PYTHONPATH=. python3 eval2.py && PYTHONPATH=. python3 eval2_null.py && PYTHONPATH=. python3 eval2_locked.py   # round 2; build_more.py with THR/DMIN/MARKETS/OUT for the extra pullback sets
```
Check figures: `signs_table.csv` 11 rows with pass true; `climb.json` long gain 0.0255; `holdout.json` price-only AUC 0.778 (four indexes).
Round 2 check figures: `trades.json` under 1 ATR 741 trades +0.64R (1985–2022); `ladder_rw.csv` 2–3 ATR random walk 0.64 vs real 0.70. Top 30 reread: `PYTHONPATH=scripts python3 scripts/rules_audit/top30_rereads.py` → `knowledge/rules_audit/top30_rereads.json` `B_bottom_gate_top30.uar["0-1"].mean` −0.4337.
