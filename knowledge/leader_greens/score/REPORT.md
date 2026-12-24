# Task A: one calibrated leader-health score (leader-greens next/score, 2026-12-24)

Research only. Every definition, threshold and tuning here is **ours** unless marked **owner**. Owner rules used: the
U&R stop 0.1 ATR under the entry day's low. Survivorship: today's 2,308 radar names only (rates lean high), stated once.

**Correction (2026-12-24, after review: full-window labels).** The first run set a label to 1 as soon as the event came
(a new high, a 2x leg) but to 0 only once its whole window had passed, so rows near the end of the data kept their hits
and dropped their misses: new-high and 2x-leg rates read high and final-top rates low. Every label is now read only on
rows with its whole window of bars after them, hit or miss (`analyze_score.full_window`, the same rule as
`card_numbers.py`; `build_states.py` now writes the labels that way and a `rem` column). Numbers below are the rerun's;
the main moves (old → new): pullback +3 final top 13.1% → 16.7%, at the break 12.2% → 17.9%; all pullback sessions new
high 43.1% → 42.2%, final 41.8% → 44.4%; all breaks new high 58.1% → 57.1%, final 28.3% → 31.6% (now equal to the
green-flag card's 57.1% / 31.6%); pullback AUC 0.725 → 0.722, the carried 4-green count 0.56 → 0.55; break AUC 0.610 →
0.606 vs 0.612 → 0.607. R is unchanged (it never depended on the labels). The 10R+ column of the EV table is also
corrected to `card_table.json`'s `share_10r` (the first write-up's column did not match the file).

## Headline

**The leader-health score (LH), five inputs, range −2..+3, same rules at the break and on every later session:**
+1 close ≥ 10% above the 200SMA · +1 industry peers' median RS ≥ 75 · +1 close above the 50SMA ·
−1 close below the 200SMA · −1 RS rating below 80.

1. **During the pullback (the new value).** 384,052 session-rows from 4,989 15% breaks (2018–26). New high within 120
   sessions: LH −2 18% → −1 33% → 0 49% → +1 56% → +2 66% → +3 76% (base 42%); final top (no new high in 250) 64% → 17%;
   still RS ≥ 90 three months on 5% → 45%. AUC 0.722 (halves 0.717 / 0.725, every year 0.71–0.76 walk-forward). The
   4-green count carried from the break: AUC 0.55, top-vs-bottom gap 19 points vs LH's 57.
   Next-session E5 U&R (owner stop, 50SMA exit), each trade once: LH +3 **+1.09R** (n 7,940, win 15%, avg win +13.2R,
   10R+ 4.7%, halves +1.26 / +1.02, +0.74R with the top 3 trades dropped) vs LH −2 +0.35R (n 51,746); base +0.57R.
2. **At the break it ties the 4-green count on new highs and wins on everything else.** New high ≤ 120 AUC 0.606 vs
   0.607; 2x leg 0.679 vs 0.649; RS ≥ 90 at +63 0.750 vs 0.717; final250 0.583 vs 0.590 (greens4 slightly better).
   Top level: LH +3 (n 523) new high 72%, final 18%, 2x leg 37%, E5 **+1.29R** (halves +0.88 / +1.44, 10R+ 4.8%,
   +0.72R without the top 3) vs greens4 = 4 (n 748) 70% / 19% / 33% / +0.96R. Bottom: LH −2 (n 357) 30% new highs,
   49% final, 4% 2x legs.
3. **It matches or beats the LightGBM ceiling.** Walk-forward LightGBM on 700+ features at the break: new-high AUC 0.549
   vs LH 0.600 on the same rows (LH wins; the model overfits 4k events); RS ≥ 90 at +63 0.801 vs 0.745 (model wins);
   2x leg 0.626 vs 0.669 (LH wins). During the pullback (42 state features): new high 0.711 vs LH 0.720; final top
   0.634 vs LH 0.676. Five readable inputs carry the model's ranking.
4. **Calibration is good during the pullback and weak at the break.** Walk-forward by year (isotonic on the level,
   purged by the label horizon): pullback new high ≤ 120 Brier 0.217 vs 0.254 base-rate (skill +15%), slope 0.76,
   reliability per level within 0–4 points (−2: 18% predicted / 19% seen … +3: 79% / 76%); final top skill +10%;
   RS ≥ 90 at +63 skill +15%, slope 1.00. At the break: new-high skill +4%, slope 0.31 (over-spread across years);
   only RS ≥ 90 at +63 calibrates well there (skill +18%, slope 0.91).
5. **Weak spot: the R edge of the top level is an up-tape fact.** With QQQ under its 200SMA, LH +3 during the pullback
   read +0.03R (n 1,690) vs +1.37R above; the path ranking holds in both tapes (AUC 0.708 / 0.721).

**Verdict: the combined score beats the 4-green-flag count.** During the pullback clearly (AUC 0.722 vs 0.55, R spread
+0.74R vs −0.03R, calibration skill +15% vs 0%). At the break it is a tie on the new-high rate and better on legs,
leadership and the top level's R (+1.29R vs +0.96R). The card can show LH everywhere and the green count beside it at
the break.

## Concept, why it might make money, evals (for the owner)

**Finding 1: LH during the pullback.**
CONCEPT: Once a leader has broken 15%, re-read its health every night from five facts you can see on the chart: is it
still well above the 200-day, is its industry still strong, has it got back over the 50-day, has it lost the 200-day,
has its RS slipped under 80. Add the points. The score moves as the pullback evolves, so a name that broke badly but
reclaims its 50-day with its group strong climbs, and one that broke on a good-looking day but then loses the 200-day
sinks.
WHY IT MIGHT MAKE MONEY: A leader's pullback ends one of two ways: institutions defend it (it holds the long average,
reclaims the 50-day, keeps relative strength and its group keeps bid) or they distribute it (it loses the 200-day, its
RS decays, the group rolls). Those are the footprints of the two outcomes, and they show up during the pullback, not
only on the break day. So the state on any given night says more than the break-day snapshot (AUC 0.72 vs 0.55). For
a U&R trader the money comes from the tail: at +3 only 15% of next-day U&R trades win, but the winners average +13R,
because a healthy leader that resumes runs for months while the 50SMA exit keeps you in.
EVALS: path (new high 120/250, final250, quant-2 final), leadership (RS ≥ 90 at +63), 2x legs, E5 R with every EV note,
by half and year, regimes, walk-forward calibration, a LightGBM ceiling, notch tests. Every input points the same way
alone and in both halves on the path labels; the dose curve is monotone on new highs and final tops at both moments;
every threshold moved a notch either side (200SMA distance 5/15%, peers 70/80, the 50SMA ±2%, the 200SMA ±2%, RS 75/85)
keeps the sign, the monotone dose and AUC within 0.005. What failed: the 2x-leg label barely ranks in the pullback (14%
→ 25%, walk-forward AUC 0.43 after calibration); R top-minus-bottom is negative in 2022 (−0.95R), 2024 (−0.51R) and
2026 (−0.26R); the top level's R edge disappears in a down tape.

**Finding 2: LH at the break.**
CONCEPT: The same five rules on the break day. It swaps two of the green flags (6-month return, break-day volume) for
two facts about where price sits (above the 50-day, RS still ≥ 80).
WHY IT MIGHT MAKE MONEY: A 15% break that still sits above the 50-day and keeps RS ≥ 80 is a fast, shallow shakeout
inside a strong trend, the kind O'Neil-style leaders show several times per run; one that already lost the 50-day and its
RS is a slower erosion. The volume flag's information is mostly about how fast the break came, which the 50-day position
also carries.
EVALS: as above. New-high ranking is a tie with the green count (0.606 vs 0.607); LH ranks 2x legs (0.679 vs 0.649) and
RS persistence (0.750 vs 0.717) better and its top level makes +1.29R vs +0.96R. What failed: E5 R by level at the break
is not monotone below the top (−2 +0.43, −1 +0.23, 0 +0.34, +1 +0.43, +2 +0.67, +3 +1.29R): the bottom level's U&R
trades win often (45%) on small moves; LH top-minus-bottom R is negative in 2019, 2021 and 2022; calibration across years
is weak at the break (slope 0.31); at the 10% depth the top level's R (+0.69R, n 1,360) is not above level +2 (+0.82R).
Adding a heavy-volume penalty (−1 if the break-day volume ≥ 2x) lifts the break AUC to 0.616 (computed before the full-window fix) and the top level to
+2.09R (n 234 next-day trades), but hurts the pullback R at the top level, so it is left out of the main score.

**Finding 3: five inputs ≈ the machine.**
CONCEPT: LightGBM with every feature (577 event columns + the 160-feature library at the break; 42 state features in the
pullback), walk-forward by year, as the best-case ranking.
WHY IT MATTERS: if a model on everything did much better, the card would be leaving money on the table. It doesn't.
EVALS: break new high 0.549 (model) vs 0.600 (LH); pullback new high 0.711 vs 0.720; final top 0.634 vs 0.676. The model
wins on RS persistence at the break (0.80 vs 0.75, 2.3x top-decile lift). So a model could add a leadership-persistence
read; the score is enough for resume-vs-top.

## Method (all ours unless marked)

- Events: opt1's 15% break of a top-RS leader (liquid, RS ≥ 90 at a 252 closing high, then a close 15% under the highest
  close since, within 126 sessions), 4,989 events 2018–26; the 10% depth (6,816) as a check.
- State rows (`build_states.py`): every session from the break (day 0) to +126, while no close has exceeded the prior
  peak. Inputs at each close only. Post-break confirmations from the quant-2 study, built daily and tested as inputs:
  failed 50-day retest, 10 straight closes under the 50SMA, 7%+ week on 2x volume (sticky since the peak), close under the
  200SMA, RS < 80; greens: close over the 50SMA and the 21EMA, RS line (close/SPY) at a 252-day high since the break,
  close within 5% of the peak.
- Labels from each row: new high within 120 / 250, final250, quant-2 final (no new high in 252 and a close ≤ 65% of the
  peak), 2x leg (high ≥ 2x the row's close within 250), RS ≥ 90 63 sessions later.
- R: E5 = the U&R of the prior-day low filled at the prior low on a day that trades under and back to it (opt1's honest
  "p" fill), owner stop 0.1 ATR under that day's low, 50SMA close exit (60-session exit as a variant), 0.02 ATR a side.
  At the break: the first E5 fill within 40 sessions (reproduces opt1's E5 column exactly: max difference 0.0).
  During the pullback: the fill on the next session only (tonight's score, tomorrow's order), so each trade appears once.
- Choosing the score: candidates of 4–8 inputs from the per-input table (`inputs_onoff.csv`), keeping inputs that point
  the same way alone and in both halves on new high ≤ 120 and final250 and do not flip R; picked for the pullback AUC with
  a monotone dose and the fewest inputs. Picked on the full sample (not out of sample); the notch tests, halves and
  walk-forward calibration are the checks. Dropped inputs and why: the sticky failed-retest and 10-closes flags fire on
  75–85% of pullback rows and flip sign on R; the 7% heavy week points the wrong way on R; P4 (within 5% of the peak)
  is strong on the path but flips R in 2022–26; break-day G2/G3/G4 lose their R signal later in the pullback (G3 −0.56R
  in 2022–26).
- Calibration: isotonic of each label on the level, trained on rows whose label window closed before the test year,
  tested 2019–26 year by year; Brier vs the training base rate, reliability by level, logistic calibration slope.
- LightGBM: 300 trees, 15 leaves, walk-forward by year with the same purge (pullback training rows every 3rd session).

## Full EV notes (main R reads)

| Moment | LH | n trades | mean | median | win | avg win | avg loss | 10R+ | max | −top1 / −top3 | halves | years + |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| break 15% | −2 | 357 | +0.43 | −0.36 | 45% | +2.35 | −1.14 | 0.6% | 35 | 0.34 / 0.27 | 0.08 / 0.71 | 7/9 |
| | −1 | 656 | +0.23 | −0.51 | 41% | +1.99 | −1.01 | 0.6% | 15 | 0.21 / 0.18 | 0.09 / 0.34 | 7/9 |
| | 0 | 614 | +0.34 | −0.41 | 42% | +2.22 | −1.02 | 1.1% | 39 | 0.28 / 0.21 | 0.49 / 0.24 | 7/9 |
| | +1 | 1,291 | +0.43 | −0.38 | 41% | +2.44 | −0.95 | 1.2% | 116 | 0.34 / 0.27 | 0.42 / 0.44 | 9/9 |
| | +2 | 1,545 | +0.67 | −1.00 | 25% | +5.79 | −1.05 | 3.0% | 230 | 0.52 / 0.40 | 1.41 / 0.27 | 6/9 |
| | +3 | 523 | **+1.29** | −1.00 | 23% | +9.01 | −1.03 | 4.8% | 134 | 1.04 / 0.72 | 0.88 / 1.44 | 6/9 |
| pullback 15% | −2 | 51,746 | +0.35 | −0.40 | 42% | +2.19 | −0.97 | 0.7% | 136 | 0.35 / 0.34 | 0.40 / 0.33 | 9/9 |
| | −1 | 29,524 | +0.57 | −1.00 | 32% | +4.09 | −1.05 | 2.2% | 1,183 | 0.53 / 0.49 | 0.61 / 0.54 | 8/9 |
| | 0 | 22,679 | +0.56 | −1.00 | 28% | +4.85 | −1.08 | 2.8% | 523 | 0.54 / 0.51 | 0.67 / 0.49 | 7/9 |
| | +1 | 26,541 | +0.57 | −1.00 | 32% | +3.91 | −1.03 | 2.2% | 723 | 0.54 / 0.50 | 0.69 / 0.50 | 8/9 |
| | +2 | 24,827 | +0.90 | −1.00 | 21% | +8.57 | −1.09 | 3.8% | 1,306 | 0.85 / 0.78 | 1.15 / 0.77 | 7/9 |
| | +3 | 7,940 | **+1.09** | −1.00 | 15% | +13.17 | −1.12 | 4.7% | 1,351 | 0.92 / 0.74 | 1.26 / 1.02 | 6/9 |

(The 1,000R+ maxima are trades whose 0.1 ATR stop sat a few cents under the fill; long tails kept, per rule.)
The 60-session time exit on the same trades: break +3 +1.63R, pullback +3 +0.88R (`card_table.json`, R_t60_exit_mean).
By days since the break (pullback, `levels_LH_pull15_by_day.csv`): the score's new-high split holds at every age (+3:
77% / 78% / 69% in sessions 1–20 / 21–60 / 61–126; −2: 29% / 22% / 14%); late +2/+3 rows make the best R (+2.06 / +2.32R
after session 60).

## Halves, years, tape

- New-high AUC by half: break 0.619 / 0.598, pullback 0.717 / 0.725. Walk-forward AUC every year: pullback 0.71–0.76;
  break 0.51 (2026, partial) to 0.68.
- Top-minus-bottom new-high gap positive every year at both moments (break +22 to +65 points; pullback +49 to +66).
- R top-minus-bottom by year: break + in 6 of 9 (2019 −1.33, 2021 −0.32, 2022 −1.00R); pullback + in 6 of 9 (2022 −0.95,
  2024 −0.51, 2026 −0.26R).
- Tape (`regimes.csv`): QQQ above / below its 200SMA, pullback AUC 0.721 / 0.708, LH +3 R +1.37 / +0.03R. VIX > 20 vs
  ≤ 20 (ours): AUC 0.727 / 0.719, R +1.00 / +1.15R at +3. Leader-count tape (liquid RS ≥ 90 names at a 252 high, 10-day
  mean, above / below its trailing-year median): break AUC 0.633 / 0.579, LH +3 R +1.59 / +0.73R.
- 10% depth check: pullback AUC 0.727, new high 19% → 78% across levels; break 0.587 (green count 0.585).

## Card and code

- `card_table.json`: per level, at the break and during the pullback, 15% and 10% depth: n rows / events, every label's
  rate with the base rate beside it, E5 R (mean, median, win, avg win, avg loss, 10R+, max, without top 1 / 3, years
  positive, by year, halves), the 60-session exit mean, the walk-forward calibrated probability per level (15% depth), and
  each input as a code-ready rule.
- `score_rules.py`: `leader_health(o, h, l, c, v, rs, peer_med_rs, spy_close=None, depth=0.15)` for one ticker's arrays
  returns, for the last bar, whether it is in an active pullback, days since the break, peak, the four green flags at the
  break and their count, the LH inputs and score, and the info-only confirmations. It finds the break with the same rule as
  `build_opt1.find_events`, causally. Self-check (`python3 -I score_rules.py`): **20 / 20 sampled rows reproduced** (5 break
  days, 15 later sessions; score, green count and day all match).

## Coverage

| Family | Measured | Best result | Flat? |
|---|---|---|---|
| 1 Path | new high 120 / 250, final250, quant-2 final, by level and day | pullback 18% → 76% new highs, final 64% → 17% | no |
| 2 R through entries | E5 owner stop, 50SMA and 60-session exits, every row and break | +3: +1.29R break, +1.09R pullback | no |
| 3 Distribution | median, win, avg win/loss, 10R+, max, drop top 1/3, 2x legs | +3 avg win +13.2R, 10R+ 4.7% pullback / 4.8% break; 2x 4% → 37% at break | no |
| 4 Time / opportunity | days-since-break split; (opt1 has days to new high) | split holds at all ages | partial (no excess-vs-QQQ per level here) |
| 5 Leadership | RS ≥ 90 at +63 | 5% → 63% (break), 5% → 45% (pullback), best-calibrated label | no |
| 6 Trader side | next-session entries per level; cost of a wrong read in R | −2 rows still +0.35R (U&R stops cap the damage) | partial |
| 7 Ranking quality | AUC, lift, Brier, reliability, slope, walk-forward, LightGBM, regimes | pullback AUC 0.722, skill +15% | no |
| 8 Rule | no "no edge" claimed | | |

## Gaps

- The score was picked on the full sample; only its level rates are fitted walk-forward. A fresh out-of-sample period
  (live tally) is the real test.
- Pullback rows of one event are correlated (the ~4,989 events, not 384k rows, are the independent units); AUCs are fine,
  standard errors would need clustering (not computed).
- Daily-bar R: the fill day can't stop out and the stop uses the full day's low; the study's hourly review found daily
  U&R reads ~15–30% high. No stop-width-known-at-fill filter here.
- Survivorship; peers are today's Finviz members; no excess-vs-QQQ by level; 2x-leg label weak in the pullback.

## Surprises

1. The machine can't beat five rules at the break (0.549 vs 0.603 new-high AUC): with 4k events and 700 features the
   model overfits; the readable score is the better tool, not only the friendlier one.
2. The break-day snapshot goes stale fast: the 4-green count read at the break and carried through the pullback ranks
   new highs at only 0.55 AUC, and its top level's R (+0.42R) is no better than its bottom's (+0.45R). Re-reading the
   chart nightly is where the information is.
3. The "obvious" red confirmations (failed 50-day retest, 10 closes under the 50-day) are poor nightly inputs once
   sticky: they fire on 75–85% of pullback days and their U&R trades read better, not worse (+0.17 to +0.26R). They
   mark *that* a pullback went deep, which the 200SMA and RS inputs already carry.

Rerun: `python3 -I build_states.py && python3 -I analyze_score.py && python3 -I score_rules.py` (about 15 min).
