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

### Follow-up PR: why rested-leg prices rise but R doesn't (RESTED-PRICE-VS-R)
- Owner asked (2026-12-21) why the examples pages show a positive 20-day median and a decent % higher but low R in 2024 and 2026. `scripts/analyze_rested_leg_price_vs_r.py`, `knowledge/rested-leg-price-vs-r-2026-12.md`, outputs `knowledge/rested_leg/price_vs_r*`; ledger rows 132–135 [l]; one Lab note in `stockbee-rested`.
- Answer: 65% of the trades whose stock rose over 20 sessions were stopped at the trigger day's low first (31% of all trades; win 17% vs stock up 48%). 2024 had too few winners (6 of 77; RKLB +50R made the year), 2026 small winners (7.6R average). In 2026 only, the best setups never pulled back so never traded. Wider stops win more but make less R in every year. No feature separates stopped-then-rose from held.
- GitHub issue #630 opened for the live signal tally (SPRINT SIGNAL-TALLY, replaces RESTED-LEG-SKIPPED-TALLY); SPRINT RESTED-NO-PULLBACK added.

## 2026-12-21 — Entries that don't need a dip (branch claude/rested-no-pullback)

**Ask (06:32 UTC):** catch the rested-leg setups that never dip to a U&R line (2026: +12.2% vs +3.4% median); try many entries, filters (incl. moaty metrics, MA slope / 2nd derivative, MACD, RSI, ADX), stops and combinations; run autonomously; show the missed winners' charts. He risks < 0.5% a trade, never 1%.

**What landed:** `scripts/analyze_rested_leg_entries.py` (build → pickle, report → sections 0, A–H), `knowledge/rested-leg-entries-2026-12.md`, outputs `knowledge/rested_leg/entries_out.txt` / `entries.json`, ledger rows 136–144 [m], SPRINT RESTED-BREAKOUT-ENTRY (owner's call) and RESTED-ENTRIES-INTRADAY. Examples artifact: new Missed winners page (`missed.html`, `missed.json`). A brainstorm subagent supplied the shape / peer / breadth features and managed exits.

**Review:** fresh-context reviewer, 8 findings; fixed the managed-exit look-ahead (close entries saw their own bar's high), the hindsight book (now "before the first U&R"), the "never dipped" definition (= no row-111 trade), figures, and added section I (stop bins, pillars 2–5, robustness_cuts, the doc's detail figures).

**Findings:** prior-day-high buy stop trades 77% of never-dipped setups but earns +0.27R on them (−0.34R in 2026); never-dipped vs dipped 20-day median +3.4% vs +3.2% over 10 years (ahead 5 of 9 years). Breakouts on every setup +1.21R (1,069); RS rank ≤ 10 → +1.83R (693), the one filter that holds without AXTI. 2,690 cells + 73 features + stacks lose walk-forward to simple rules; managed exits lose to the 50SMA exit. Targets: catch ≥ half of 2026 never-dipped = met (69%); beat +3.27R on unseen years = missed.

**Next:** owner's call on RESTED-BREAKOUT-ENTRY; PR #631 (price vs R) still open, its RESTED-NO-PULLBACK item is answered here.

## 2026-12-21 09:07 UTC — cool-offs, up-day skips, replication index (branch claude/rested-no-pullback)

**Ask:** test the 5-session setup gap, no cool-off, cool-offs after entries and stop-outs, and skipping entries after 2/3/4 up days (with an ATR threshold); write up everything needed to replicate the alternate entries since U&R and put it in the code base and the artifact.

**What landed:** section J (`cool_off`, `first_per_setup`, `uprun`/`uprun_atr`/`mvN_atr` features), study § 8, ledger rows 146–147, `knowledge/rested-leg-alt-entries-replication.md` (rows 115–147: definitions, scripts, commands, check figures). No cool-off beats every trigger; up-day skips barely bind on a rested label. Caught and fixed a look-ahead in my first stop-out cool-off draft (a future stop-out was counted).

## 2026-12-21 — Rested card breakout line (branch claude/rested-breakout-card)

**Ask (09:04 UTC):** the owner picked "Add the trigger" for RESTED-BREAKOUT-ENTRY.

**What landed:** `theme_radar.rested_leg_item` adds `bo` / `bol` / `bsa` (the label day's high, low, and their gap in ATR) whenever the label is on at the close; `rules.bo_rs_rank_max` = RL_BO_RS_RANK_MAX = 10. The rested card's "What to look for" adds an "Or a breakout" line for RS rank ≤ 10 (buy stop over that high, stop that low, same 50-day exit, +2.01R a trade over 436 trades with the 9/21 EMAs rising, +1.23R without NIO; a QQQ-below-200 caveat); chart levels add "Breakout: buy stop". Guide, Lab note, release 2026.12.21.1, cache v215. Figures: knowledge/rested-leg-entries-2026-12.md (PR #632), ledger rows 137 and 145.

**Next:** owner merges; the live tally (#630) should log breakout fills too.

## 2026-12-21 15:46 UTC — why top 10 RS for the breakout line (branch claude/rested-breakout-rs-bands)

**Ask:** how was the 10 chosen, why not 20 or 30, and can the display show 30?

**What landed:** `build --rs-top N` (label on the top N by RS; 20 is the default and matches the app) and a `bands` subcommand; study § 9, ledger rows 164–169 (source [p]), replication index row, `knowledge/rested_leg/rs_bands_out.txt`. The 10 had been picked by hand. By band, row 145's breakout makes +1.93R (ranks 1–5), +2.14R (6–10), −0.01R (11–15), +0.68R (16–20, +0.12R without RKLB), −0.21R (21–25), −0.39R (26–30). Showing 30 would take the card from 436 trades at +2.01R to 675 at +1.39R (line limit only; the label stops at 20) or 843 at +1.05R (label raised to 30 too). Review: 7 findings (cut-off curve, both readings of 30, recommendation not a decision, docstring rerun); all fixed. No app change; the code comment on RL_BO_RS_RANK_MAX now cites § 9.

**Next:** owner's call on keeping 10 or showing 30 anyway.

## 2026-12-22 09:52 UTC — breakout line widened to the top 20 (same branch, PR #642)

**Ask:** the owner picked "Show top 20" (we had recommended keeping 10).

**What landed:** `RL_BO_RS_RANK_MAX` 20 in `theme_radar.py`; in the PWA `RESTED_BO_RS_MAX` 20 and `RESTED_BO_BANDS`, so the
breakout line shows each name's own band: ranks 1–10 (row 145: +2.01R, 436) or ranks 11–20 (row 166: +0.26R, 239, +0.04R
without RKLB, pullback on the same names +1.19R, 2020 and 2024 made all of it), plus the top 10's figure for comparison.
Older radar files keep their own `bo_rs_rank_max` (10). Guide bullet, Lab note, What's New (the Rested legs entry moved
up as 2026.12.22.3), cache v222. Tests cover rank 14, rank 21 and an older file.
