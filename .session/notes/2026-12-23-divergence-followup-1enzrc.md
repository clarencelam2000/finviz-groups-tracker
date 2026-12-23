## 2026-12-23 — Divergence follow-up study (review of PR #655, owner's chart examples)

Status: PR #678 now contains PR #655 (merged in, with its MACD text corrected). The owner cleared merging both on 2026-12-23.

Landed: `scripts/analyze_divergence_followup.py`, tests, `knowledge/divergence-followup-2026-12.md`, ledger rows 175-178
(164-174 belong to PR #655).
Main results: 5-bar wait was inherited, not tuned; divergences reach the 50-day sooner (11 v 18 sessions) but most highs do;
SPY/QQQ confirmed-swing "stall" note withdrawn; same-day index divergence carries more 3-ATR drops on the S&P 500 and Nasdaq-100 (SPY / QQQ themselves not clear); longs after an index
divergence weaker but inside luck across the grid; bullish divergence adds nothing to U&R or prior-day-high entries.
Review points on PR #655, all fixed in #678: MACD path claim is a matching artifact; "predict nothing" wording; ledger rerun omits rows
172-174; limit the conclusion to the versions tested.
Round 2 (same day): `scripts/analyze_divergence_streaks.py`; distance, strings, weekly, trades back to 2003. SPY divergence is weaker
for breakouts in every era but small outside 2017-21, so not a billboard sign; the QQQ overbought sign repeats on 2003-16.
Round 3 (same day): strings as trades. Selling, trimming or tightening on a string loses to holding; the buy filter is weaker over 10 years but not solid;
weekly SPY / QQQ over 10 years shows no useful warning. One Lab section covers all of it (`divergence`).
Next: nothing required. Parked: BILLBOARD-QQQ-2003, DIVERGENCE-RS-CARD.
