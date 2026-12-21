## 2026-12-21 — Stockbee v2 addendum + eval metrics harness (PR #628)

**Status:** PR #628 open (owner tier), review fixes in; waiting on the owner's merge.

**Ask (2026-12-20 17:58 UTC):** test and apply Gemini's v2 Stockbee addendum and its "evaluation metrics harness"; commit the harness to the repo's study guidelines; say whether the first addendum was fully covered. 2026-12-21: the owner sent a review doc (another session's) asking to fit the harness to the existing study rules before merging.

**What landed**
- `scripts/eval_harness.py` (+ `tests/test_eval_harness.py`): pillars 1–5, feature tests. `distribution()` now carries the EV notes (pattern 18 / `evlib.ev()`: 5R+/10R+ share, big share, halves, years positive, worst year, streak) via `years=`, `dates=`, `tail_r=`; it is the one `ev()` for new studies. Bracket key renamed `bracket_r_timeout_0`.
- `knowledge/eval-metrics-harness.md`: decision rule up top (managed R with EV notes decides; lists through entries, rule 10; pillars 2–3 never rank long-hold setups); § 4 table by study type; § 3 links `robustness_cuts.py`, pattern 17, `analyze_r_in_trade.py`, and says Newey–West replaces the 2026-12-06 subsample t. Working agreement rule 14 shortened to point at § 4; CLAUDE.md pointer updated.
- `scripts/analyze_stockbee_v2.py`, `knowledge/stockbee-v2-harness-2026-12.md`, outputs `knowledge/stockbee_v2/`; ledger rows 127–131 [k]; Lab section `stockbee-v2`; rested card's buy-stop and next-session lines (quiet rest with QQQ above its 200-day only); release 2026.12.20.11, cache v213.
- Two fresh-context reviews: 12 findings (11 fixed, PR comment), then the owner's review doc (all applied; the Lookup release note kept: PR #617 shipped `restedCardHtml` under Lookup charts without a note).

**Second reviewer addendum (2026-12-21):** `distribution()` adds `by_year`; checked against all five legacy `ev()` copies (`evlib.py`, `analyze_momentum_rank.py`, `analyze_rested_leg_features.py`, `analyze_group_ev.py`, `analyze_gap_zones.py`): only evlib's per-trade weights aren't covered (noted in the docstring). Each copy has a one-line "Legacy" pointer; callers untouched. Harness § 4 says to pass `years=`/`dates=`; § 5 adds a rule 6 row. Study § F adds the same-trade comparison (129 trades: close +11.0R vs buy-stop +4.60R). Card wording now "about 30% less R a trade (+4.6R vs +6.5R)". The 2026.12.20.10 Lookup note stays: PR #617 (848b29c4) shipped `restedCardHtml` under Lookup charts.

**Next:** owner merges #628. SPRINT: STOCKBEE-NW-GATE (owner's call), STOCKBEE-V2-SURVIVORSHIP, STOCKBEE-V2-BUYSTOP-PATH, RESTED-LEG-ALERT, RESTED-LEG-SKIPPED-TALLY, RESTED-LEG-PORTFOLIO-SIM.

## 2026-12-21 — Rested card breakout line (branch claude/rested-breakout-card)

**Ask (09:04 UTC):** the owner picked "Add the trigger" for RESTED-BREAKOUT-ENTRY.

**What landed:** `theme_radar.rested_leg_item` adds `bo` / `bol` / `bsa` (the label day's high, low, and their gap in ATR) whenever the label is on at the close; `rules.bo_rs_rank_max` = RL_BO_RS_RANK_MAX = 10. The rested card's "What to look for" adds an "Or a breakout" line for RS rank ≤ 10 (buy stop over that high, stop that low, same 50-day exit, +2.01R a trade over 436 trades with the 9/21 EMAs rising, +1.23R without NIO; a QQQ-below-200 caveat); chart levels add "Breakout: buy stop". Guide, Lab note, release 2026.12.21.1, cache v215. Figures: knowledge/rested-leg-entries-2026-12.md (PR #632), ledger rows 137 and 145.

**Next:** owner merges; the live tally (#630) should log breakout fills too.
