# RS lab round 5: hill climbing for 3R+ (2026-12-17)

Owner ask: "Keep hill climbing for more than 3R. Also I don't only limit myself to one position per
name cause lots can be managed independently."

Same trade table as round 4 (`knowledge/rs-lab-round4-2026-12.md`; `r4_build.py`): Top 30 RS, U&R
entries bought at the close, stop = that day's low, 9/21EMA rising, stop ≤ 1 ATR, R after 0.02 ATR
slippage a side, max hold 120, "both" market unless stated. **Counting changed:** same-day duplicate
setups are merged, but a new entry while an earlier one in the same stock is open counts as its own
trade (the owner manages them independently). 49% of 6/6 + 2-tiebreak trades are such re-entries.

Scripts and outputs: `knowledge/picks-sources/r5_base.py`, `r5_hill.py` + `r5_hill2.py` (beam search),
`r5_wf.py` (first walk-forward, superseded) and `r5_wf2.py` (walk-forward, every year gets a rule), `r5_exit.py`,
`r5_mgmt.py` (exit re-simulation on the 10-year bars), `r5_years.py` (per-year rows), `r5_gate.py` (equity-curve
gate), each with `*_out.txt`. `r5_hill.py` alone has no saved output; its rule's names are in `r5_hill_names_out.txt`.

## Headline

1. **Over 3R exists across 2018–26 as a whole, but 2020 supplies most of it.** 6/6 + 2 tiebreaks, independent
   entries: **+4.86R/trade** (429 trades), 2017–21 +11.62, 2022–26 **+1.79**. 2020 alone: 80 trades at
   +19.7R. Without 2020: +1.46R. Every simple rule tested sits at +1.1 to +1.5R without 2020.
2. **Machine hill climbing doesn't survive walk-forward.** A beam search over ~60 features (score =
   mean R without the best year) found "price ≤ $20.72 and up ≥ 239% in 120 sessions": +7.75R on 170
   trades in-sample (CELH, CLOV, AMPX, AXSM, WULF, APLD, QBTS, RIOT; 60 of the trades in 2025). With
   each trade capped at 20R and no ticker over 8% of trades, the best in-sample rules were +4.70R
   ("both") and +6.41R ("any"). Walk-forward (`r5_wf2_out.txt`: search on years before Y, rule applied
   to Y, constraints scaled to the training years): the picked rules made **−0.19R/trade over 2021–26
   (270 trades) vs +1.58R for plain 6/6 on the same years (428 trades)**. Same result as round 4's
   free feature search.
3. **The best exit cuts losers, it doesn't add R.** "Sell on a close under the 21EMA until the trade
   has reached +5R, then under the 50SMA": +4.89R (same as the 50SMA exit's +4.86R), win rate 24.9%
   vs 22.8%, worst year −0.66R vs −0.96R. Breakeven at +1R costs ~1R/trade (+3.81R). A 250-session
   hold instead of 120 costs a little (+4.71R). The plain 21EMA exit: +2.35R, positive in 8 of 9 years.
4. **An equity-curve gate (skip trades while the last N closed trades average below 0) is noise.**
   The skipped trades did as well as or better than the kept ones in most variants (e.g. last 20 of
   the 6/6 + tiebreak list: kept +4.22R, skipped +5.93R).

**Answer to "more than 3R":** on ten years, yes (+4.9R). In 2022–26 the best rule here, 6/6 + 2
tiebreaks, made +1.79R to +1.82R a trade depending on the exit; nothing that held a walk-forward did better. The edge is the tail: 3 of 4 trades lose
(median −1.03R) and 11% make 10R+.

## Numbers

6/6 + 2 tiebreaks, "both" market, independent entries (`r5_mgmt_out.txt`):

| Exit | Trades | R/trade | Win % | Halves | Without 2020 | Cap 20R | Years + | Worst year |
|---|---|---|---|---|---|---|---|---|
| close < 50SMA | 429 | +4.86 | 22.8 | +11.62 / +1.79 | +1.46 | +1.64 | 6/9 | −0.96 |
| close < 21EMA | 429 | +2.35 | 28.4 | +4.30 / +1.46 | +1.25 | +1.63 | 8/9 | −0.66 |
| 21EMA until +5R, then 50SMA | 429 | **+4.89** | 24.9 | +11.66 / +1.82 | +1.49 | +1.66 | 6/9 | −0.66 |
| same, breakeven stop at +1R | 429 | +3.81 | 18.4 | +8.52 / +1.67 | +1.34 | +1.32 | 5/9 | −0.52 |
| 9EMA until +5R, then 50SMA | 429 | +3.87 | 29.6 | +8.51 / +1.75 | +1.45 | +1.32 | 6/9 | −0.56 |
| 50SMA, hold up to 250 | 429 | +4.68 | 22.8 | +11.15 / +1.75 | +1.42 | +1.64 | 6/9 | −0.96 |

By year (21EMA → 50SMA at +5R): 2018 −0.50 (7), 2019 +0.08 (23), **2020 +19.74 (80)**, 2021 −0.64 (24),
2022 −0.66 (4), 2023 +5.01 (48), 2024 +1.08 (91), 2025 +2.06 (74), 2026 +0.60 (78) (`r5_years_out.txt`).

Plain 6/6 with the same switch exit: +3.69R (577), without 2020 +1.16R. Score ≥ 5: +1.70R (2,197).

Walk-forward of the beam search (`r5_wf2_out.txt`; train = years before Y, rule applied to Y), rule's
trades vs plain 6/6 the same year (same exit): 2020 +0.26 (72) vs +5.64; 2021 −1.12 (5) vs −0.79; 2022
−0.88 (135) vs −0.98 (6); 2023 +0.85 (75) vs +3.64; 2024 no trades vs +2.50; 2025 +0.03 (46) vs +1.29;
2026 +0.78 (9) vs +0.69. Pooled 2021–26: −0.19R (270) vs +1.58R (428). (A first version, `r5_wf_out.txt`,
found no rule in 2021–23 and pooled those years' unfiltered trades into "+0.07R"; that number
described the wrong thing and is superseded.)

## What changes

Nothing in the app. Candidate for the owner's judgment, tracked as `TOP-RS-EXIT-SWITCH` (SPRINT): a
Top RS exit preset "21EMA close until +5R, then 50SMA close". It matched the 50SMA exit's R with
smaller losing years.

## Lessons (for the next round)

- Score a search on "mean without the best year", capped at 20R, with a per-ticker cap; anything less
  finds 2020 or crypto miners.
- A search is only worth reporting after a walk-forward. Two searches (round 4, round 5) failed it;
  the hand-picked, explainable rules held.

## 20SMA stand-in (TOP-RS-EXIT-SWITCH build, 2026-12-18)

The positions engine reads Finviz's SMA20/SMA50 and has no 21EMA, so the shipped exit uses the
20SMA. Same trades (6/6 + 2 tiebreaks, both-tape, independent entries, n 429):

| Exit | R/trade | Win % | Halves | Ex-2020 | Worst year |
|---|---|---|---|---|---|
| 50SMA close | +4.86 | 22.8 | +11.62 / +1.79 | +1.46 | −0.96 |
| 21EMA until +5R, then 50SMA | +4.89 | 24.9 | +11.66 / +1.82 | +1.49 | −0.66 |
| **20SMA until +5R, then 50SMA** | +4.80 | 27.3 | +11.23 / +1.88 | +1.55 | −0.66 |
| 20SMA close | +2.47 | 31.2 | +4.27 / +1.66 | +1.48 | −0.66 |

The switch flips when the intraday high first reaches entry + 5R (stop checked first, same bar).
Plain 6/6 (577): 20SMA→50SMA at +5R +3.64R vs 21EMA version +3.69R.

Rerun: `cd <scratchpad with r4_trades.pkl and bars10y/> && PYTHONPATH=knowledge/picks-sources:scripts
python3 knowledge/picks-sources/r5_exit20.py` (inputs built by `exits.py` then `r4_build.py`).
Check figure: 6/6 tb>=2 `s20>s50@5R` exp +4.80. Output: `knowledge/picks-sources/r5_exit20_out.txt`.
Ledger rows 86–87. Engine preset `TOP_RS_SWITCH_PRESET` mirrors the study (initial stop only, no
trail, breakeven, trims or one-day-crash exit); the study capped holds at 120 sessions, the engine does not.
