## 2026-12-16 — Picks sources: which stocks reach Picks (study + selector v7 `top_rs` bucket)

**Status:** PR open (owner tier: selector change in `scripts/picks_config.py` + `docs/`). Safe to close once it merges; then PICKS-SOURCES-LIVE on the first v7 picks run.

**Owner ask:** bring Picks entry criteria up to date with this month's features (RS, Leaders, Themes, ETFs…), add and trim, bottom-up allowed; work autonomously.

**Gap found:** Picks was top-down only (27 groups → their members). 2026-12-15: 209 of 248 trend-template + RS ≥ 80 stocks were not in Picks.

**Study** (`scripts/analyze_picks_sources.py`, 10y Yahoo bars for 2,308 radar names, 1.17M managed trades in R, setups from `analyze_radar_stages`, gate = Focus R1/R5 + $15M + within 20% of high; v6 selector built as a proxy from basket returns). 50SMA exit: universe −0.04R, random 20 −0.04R (p95 −0.017), proxy-selected groups −0.06R, template+RS≥80 −0.05R, **top 20 by RS +0.19R (8/9 yrs)**, **live replica (yesterday's RS, looser pre-filter, gate after) +0.25R, both tapes, 7/9 yrs**, 10R+ 2.94% vs 2.40%. Top-RS inside the selected groups ≈ 0. Staircase top 10 > 20 > 30 > 40. Trim candidates (template ≤ 5/8, RS < 50) ≈ rest of Picks → no trims. RS line high as a source ≈ universe. 2026 Jul–Dec live window: every set negative, top RS slightly worse than the universe. Doc: `knowledge/picks-sources-study-2026-12.md`; addendum in `knowledge/alpha-study-working-agreement.md`.

**Landed (one PR, no CSV schema change — a new `list_category` value only):**
- `picks_config.py`: `SELECTOR_VERSION` v7, `TOP_RS_SLOTS` 20, `TOP_RS_MIN_DOLLAR_VOL_M` 15, `TOP_RS_NEAR_HIGH_PCT` 20, `TOP_RS_SMA50_BIT` 16, `TOP_RS_MAX_LAG_SESSIONS` 2, `TOP_RS_PAGE_CAP` 2, `STOCK_LEVEL_BUCKETS`.
- `collect_picks.py`: pure `sessions_between`, `select_top_rs` (radar names → top 20), `build_ticker_list_url` (wide block + `t=`), `build_top_rs_rows` (group = stock's industry, grp_* from its deltas row); `load_radar`; main scrapes top_rs first (≤ 2 pages) then groups with the rest; guards stay on the group scrape. Dry-run prints the list.
- Live Finviz check from the cloud (1 request): 84 columns, 17 of 20 tickers back.
- `evaluate_picks.py` leaves `top_rs` out of the group scoreboard; `evidence_pack.py` label + regenerated `data/ai/pack_schema.json`; `selector_versions.json` v7 (v6 hash pinned in the test).
- PWA: `top_rs` in CATEGORY_LABEL/CHIP, catOrder, PICK_FILTER_BUCKETS, CAT_ORDER/LABELS/COLORS, display order (fuchsia, last); Guide `top_rs` (facts only) + moaty-metrics section. Release 2026.12.17 (dated the first v7 run), sw v175.
- Tests: `tests/test_top_rs_picks.py` (16). Docs: README (constants + study table), CLAUDE.md key-scripts row, scripts/CLAUDE.md selector item 7.

**Decided myself:** slots 20 (study best; ~11–17 land after Finviz filters); scrape first with its own 2-page budget (packed days lose ≤ 2 all_green pages); ties by $ volume; bucket shown last in the All view, no verdict colour; rows of a ticker already in a group bucket get a second row (same multi-tag design as today).

**Next:** PICKS-SOURCES-LIVE; ideas PICKS-SOURCES-RS-CHIP, PICKS-SOURCES-FOCUS (ask owner). 
Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed). Bars cache was in the session scratchpad (not kept).

### Review fixes (same PR)
Reviewer subagent: no correctness bugs. Fixed two nits: the Lookup group card no longer shows a "Top RS" chip for an unselected group (`PICK_STOCK_LEVEL_BUCKETS`, mirrors `STOCK_LEVEL_BUCKETS`, test-guarded); a failed top_rs scrape page is caught (warning, bucket skipped, group picks still written). Not changed: top_rs header not separately drift-checked (same screener block as the group scrape, which is checked); a 20-row result costs a 2nd empty page (inside the 2-page budget).

### Follow-up PR (2026-12-17): TOP-RS-FILL, RADAR-NO-REWIND, owner question patterns
Status: PR open, safe to close once merged.
- **First v7 run (12-16):** 17 top_rs rows. Log: `top_rs: 20 of 495 candidates (radar 2026-12-14, lag 2)`. Two causes found:
  - Lag 2: the 05:15 ET theme_breadth run (fired by the ~12h-late GitHub picks backstop) hit Yahoo's null last close (LAST-CLOSE-PY wasn't merged yet) and rewound `radar_recent.json` from 12-15 to 12-14. Fix: `theme_radar.would_go_backwards` keeps the stored file when a run ends earlier.
  - 17 of 20: ETON / ATEX / SG are under the screener's $2B `cap_midover` (radar is $1B+). Fix: selector v8, `TOP_RS_REQUEST` 30, keep the 20 best-ranked that come back. v7's effective_date corrected to 2026-12-16 (its real first run) and hash-pinned.
- `top_rs_alert`: a top_rs skip or a radar > 1 session old prints a GitHub `::warning::` (was a plain print).
- Follow-up study cuts in `knowledge/picks-sources-study-2026-12.md` § Follow-up cuts: gap is 180/185 unselected groups; size curve (ranks 21+ add ~+0.04R); best 5 months = 83% of top-20 R; rebound tape strongest; RS-line-before-price +0.26R in an up tape (candidate PICKS-SOURCES-RSLP-TAPE); themes as source = nothing.
- `knowledge/owner-question-patterns.md` (11 patterns) + pointers in CLAUDE.md and OPS.md § Review step.
- Scratch: `/tmp/claude-0/s/157379002292/scratchpad/deep.py` (cuts), `trades_deep.pkl` (not kept).

### 2026-12-17: engine exit over 10 years + RS entry-condition tuning (docs-only PR)
- `knowledge/rs-entry-conditions-2026-12.md` + scripts/results in `knowledge/picks-sources/`.
- Engine exit cuts the tail (Top RS +0.06R vs +0.25R on a 50SMA close); the 20SMA rules are the cause.
- Best rule: Top 20 RS + U&R prior low + 9/21EMA rising + stop ≤ 1 ATR: +0.53R (up or FTD), +0.61R (my_up), +0.75R (SPY FTD window). RSNHBP works only under some up-market rules.
- Owner position (2026-12-17): tuning regimes is fine; no selection-bias vetoes. Next: ENGINE-20SMA-TAIL (owner), TOP-RS-UAR-READ, MARKET-STATE-FACTS.

### 2026-12-17 (round 2, owner follow-up)

- Ran the owner's exits/entries over 10 years (`knowledge/picks-sources/exits.py`, `cuts*.py`):
  trim-then-9EMA exit +0.07R vs +0.53R (the 9EMA close costs it, trim/BE cost ~0.04R); U&R 9EMA
  +0.71R but mostly 2020; 21EMA +0.15R; stop < 3% no better than ≤ 1 ATR; best cut = my_up AND
  up-or-FTD +0.66R, halves +0.67/+0.66; engine in full (§ 5.4); 2021 = index up, leaders down.
- New `knowledge/setup-ledger.md` (34 rows, definitions, replicate), retrospective
  `knowledge/investigations/rs-alpha-retrospective-2026-12-17.md`, working-agreement §§ 9–12,
  owner-question-patterns 12–16, CLAUDE.md pointer.
- SPRINT: ENGINE-20SMA-TAIL exact change spec (owner decision), SETUP-LEDGER-BACKFILL (backlog),
  MARKET-BREADTH-GATE, TOP-RS-UAR9-READ; TOP-RS-UAR-READ + MARKET-STATE-FACTS being built.

### 2026-12-17 (build: Top RS U&R chip + market state)

Status: code and tests done on the worktree branch; not pushed, no PR yet (the coordinator opens it).

What landed:
- `price_history.trend_read` / `write_trend_json` / `fetch_price_reads(..., trend=dict)` → DERIVED `data/picks/trend_latest.json` (`TREND_*` constants; EMA9/21 rising, prior-low U&R `uar_pdl`, `stop_atr`). Written by `collect_picks.main()`. Freshness store `trend`.
- `scripts/market_state.py` → DERIVED `data/picks/market_state.json` (SPY/QQQ uptrend parts + follow-through-day state machine; `MS_*`/`FTD_*`). Step in `collect_picks.yml` (`continue-on-error`, only after the picks step succeeded). Freshness store `market_state`.
- PWA: Today facts line (`renderMarketStateLine`), Top-RS chip on Picks rows (`trendChipHtml`) and on Morning `reclaim`/`prior_low` cards (`morningUarChipHtml`), two Guide entries (`market_state`, `top_rs_uar`), release bullets folded into 2026.12.17, CACHE v176.
- Tests: `tests/test_trend_read.py`, `tests/test_market_state.py`, `tests/test_pwa_trend_chip.py`.
- Generated both JSON files from Yahoo (picks date 2026-12-16) so the app shows them before tonight's run.

Next steps:
- After merge: tonight's picks run log should print `trend_latest.json: N tickers` and the market-state step should be green; Today shows two lines, Picks shows chips on Top RS rows with a prior-low U&R.
- TREND-MARKET-STATE-LIVE: confirm both files' `date` = the picks date in `check_freshness`.

### 2026-12-17 engine option A

Owner yes on ENGINE-20SMA-TAIL (option A, Top RS positions only). Built:
- `worker-positions/src/advance.js`: new `PRE_WIDEN_TRAIL` (`"20ma"` default = unchanged; `"none"` = no 20SMA trail until the 50MA trail applies, stop = max(stop, breakeven)). `TWO_CLOSE_EXIT: 999` via `meta.config` disables the two-close exit (tested).
- PWA: `TOP_RS_ENGINE_PRESET` in `docs/index.html`; `ws5BuildPayload` adds `meta.config` + `meta.list_category` for `top_rs` rows; confirm step checkbox (default on); Positions Details row "Exit rules: Top RS (...)". Release 2026.12.17.3.
- `scripts/analyze_r_expectancy.py`: `ENGINE_PRE_WIDEN_TRAIL`, `TOP_RS_ENGINE_PRESET`, per-entry `engine_cfg`; parity fixture regenerated (original 240 cases byte-identical, +240 knob cases with `config`).
- Not done / next: nothing touched in production D1; deploy on merge. Existing positions are unaffected (no `meta.config`).

### 2026-12-17 (feature study + 2021 deep dive; PR #586 merged)

- PR #586 merged (Top RS U&R chip, market state, setup ledger). Branch restarted from default.
- New `knowledge/rs-winners-losers-features-2026-12.md`: ~45 entry-time features on 31,206 Top-20 RS trades
  (`knowledge/picks-sources/feat.py`, `feat_an.py`, `feat2.py`, outputs). Clean splits in both halves:
  RS rating < 98 −0.19R vs ≥ 98 +1.00R; $vol < $125M −0.02R vs ≥ $125M +1.55R. Not crowded/stale +0.99R,
  breadth thrust +1.09R. Stacked "refined" +2.23R but front-loaded (2022–26 +0.55).
- 2021: same stop rate as other years; win rate 10% and avg winner 4R (2020: 22%, 18.8R); list thin
  (69% < $125M) and 32% energy/shipping/uranium; no tested gate turns 2021 positive (2018, 2022 same shape).
- Ledger rows 35–43. SPRINT: TOP-RS-CHIP-FACTS, TOP-RS-THROTTLE, MARKET-BREADTH-GATE updated.
- Today copy: follow-through line now "follow-through day on Dec 16 (session 1 of its 40-session window)"
  (QQQ 12-16 verified as a real FTD on final volume: +1.98%, 49.3M vs 42.9M; day 18 of the attempt from the 11-20 low).
- Next: option A engine preset (subagent in a worktree) → its own PR after this one merges.

### 2026-12-17 (Lab tab + RS/$vol chip)
- **TOP-RS-CHIP-FACTS built** (owner yes): `trend_latest.json` now has per ticker `rs` (radar `rs` field via
  `radar_rs_by_ticker`) and `dvol20_m` (20-session mean close × volume, $M, `dvol20_m()` in the same Yahoo
  pull), top-level `rs_date`. PWA chip "RS 98 · $312M/day" on every Picks row and Morning card (neutral slate,
  `rsDvolChipHtml` / `morningRsDvolHtml`, `$` falls back to Price × Avg Volume), Guide entry `rs_dvol`.
  Tests `tests/test_rs_dvol_facts.py`, `tests/test_pwa_rs_dvol_chip.py`.
- **LAB-TAB built**: last tab "Lab", renders `data/research/lab.json` (schema in docs/CLAUDE.md), filled with the round-3 tables (checklist, build-up, monotonicity,
  Webster gates, overlay exits, throttles, first pullbacks; long cells wrap, `LAB_WRAP_CHARS` 40), `check_lab_shape` in validate_data.
  Tests `tests/test_pwa_lab_tab.py`.
- Release: folded into the newest 2026-12-17 entry (now `.5`, 2 entries/date is the cap) instead of a third entry.
- Unsure: Morning cards have no Avg Volume column, so $ volume there comes only from `dvol20_m`.
- Review fix: `merge_rs_dvol` wrote every radar ticker (~2,300) into trend_latest.json; now picked tickers only.
- Round 3 study: `knowledge/rs-lab-round3-2026-12.md`, ledger rows 44–63; six-point checklist ladder
  3 → −0.70, 4 → −0.25, 5 → +1.12, 6 → +3.31R (both market); Webster trouble-both −0.42R; market overlay exits
  cut winners; last-100 throttle halves drawdown for 11% of R; first 21EMA pullback after 3+ ATR +1.44R.
  SPRINT: TOP-RS-SCORE (owner decision), FIRST-PULLBACK-21, WEBSTER-STATE-FACTS, LAB-TAB.
- Next: after merge check tonight's picks run prints `trend_latest.json: N tickers` and rows show the chip.

### 2026-12-17 (round 4 app: checklist chip, market reminders, Lab v2)
- **TOP-RS-SCORE building (owner yes: make it look good, more detail expanded).** `trend_read` gains `adr20_pct`,
  `ext21_atr`/`ext9_atr`, `stop_pct`, `uar_e9/e10/e21/s50`, `uar_any`, `peak21_atr20`, `first21`; `collect_picks`
  writes `top_rs_days20` per Top RS ticker (`top_rs_days_in_window`, history via `picks_store` only). PWA `topRsChecks()`
  (+ `TOP_RS_CHECK_*`), "✓ 5/6 checks" pill with dots on Top RS rows, Checklist block in the expanded card, link →
  Lab `checklist`. Crowded = more than 2 Top RS rows in the industry in today's rows (client-side, the row itself counted).
  Guide `top_rs_checks`.
- **MARKET-REMINDERS building (owner ask).** `market_state.json` adds per index `above_sma50`/`sma50` and `webster`
  ({state, day, ftd_date, line, rally_low}, `webster_states` = port of `knowledge/picks-sources/lab.py` `webster`,
  checked identical to the reference on live SPY/QQQ bars) and top-level `groups` {my_up, up_or_ftd, segment,
  webster_trouble_both}. PWA `marketReminderHtml` on Picks, Morning, the I-took-it sheets and Today (detail),
  link → Lab `market`. Amber left border only for ftd_only / neither / both Webster trouble. Guide `market_reminder`.
  Live check 2026-12-16 bars: QQQ webster ftd (FTD Dec 16, line 627.83), SPY rally day 17; groups segment ftd_only.
- **Lab v2**: schema 2 renderer (inline markup, callout, kpis, bar chart with optional second series, tone/bold table,
  examples, `openLab`, section ids); `check_lab_shape` validates it. lab.json content is left to the main session.
- Release folded into 2026.12.17.6, cache v180. Tests: `test_trend_read`, `test_top_rs_days`, `test_market_state`,
  `test_validate_data`, `test_pwa_checklist_reminders_lab` (Node), `test_pwa_top_rs_checklist_lab` (Playwright).
- Unsure: (1) `first21` takes the LATEST bar at the 20-bar peak; (2) `labels2` is read as the two legend names;
  (3) the stop check is n/a for a missing trend read too, so "n/5" can also mean "no stop data";
  (4) up_only/both labels in `MARKET_SEGMENT_LABEL` are my wording.
- Follow-ups tracked in SPRINT: MARKET-REMINDERS (building), TOP-RS-SCORE (building).

### 2026-12-17 (round 4 research + tiebreaks + Top RS 30; main session)
- **Round 4 study** `knowledge/rs-lab-round4-2026-12.md`, ledger rows 64–73 (one position per stock from here on).
  Round 3 double-counted: 6/6 top 20 both = 860 triggers +3.31R → 240 positions +2.64R (halves +4.37/+1.81).
  The halves gap is 2020 (TSLA/RIOT/NIO 70R+); 6/6 without 2020 +1.48R. Top 30 +0.46R vs top 20 +0.48R per position.
  Tiebreaks inside 6/6 (RS 99, stop ≥ 3.4%, template streak < 47, market template share up): 6/6 + 2 → +3.40R
  (217; +2.07R ex 2020). Walk-forward with re-learned cutoffs held (+1.50 vs −0.63R); a free 50-feature search FAILED
  walk-forward, so no more tiebreaks without one. Segments: FTD only −0.36R for the whole list (both halves).
  Scripts `knowledge/picks-sources/r4_*.py` (+ `*_out.txt`).
- **TOP-RS-30 (selector v9):** `TOP_RS_SLOTS` 30, `TOP_RS_REQUEST` 45, `TOP_RS_PAGE_CAP` 3 (Dec 16 run used 29/50 pages).
- **TOP-RS-TIEBREAKS:** `trend_latest.json` gets `tts` (radar template streak); PWA `topRsTiebreaks()` +
  `marketTemplateChange()`, "+n/4" on the checklist pill and a Tiebreaks block when expanded (`TOP_RS_TB_*`).
- **Lab content v2:** `data/research/lab.json` schema 2: headline kpis, market segments chart+table, checklist ladder
  and tiebreak table, year-by-year chart + real trades, top-N chart; round 3 sections kept, retitled.
- Review of the subagent's work: segment `up_only` (uptrend, not above the 50SMA) was split from FTD only in the
  study too (an earlier draft had lumped it in: −0.31R → −0.36R).
- Next: after tonight's picks run check `trend_latest.json` has `adr20_pct`/`tts`/`top_rs_days20`, `market_state.json`
  has `groups`, and Picks shows up to 30 Top RS rows with the pill + tiebreaks.

### 2026-12-17 (round 5: hill climbing for 3R+)
- Owner: keep climbing for 3R+; re-entries in a held name count (managed independently).
- `knowledge/rs-lab-round5-3r-2026-12.md`, ledger rows 74–79, Lab section `chase3r`. 6/6 + 2 tiebreaks with
  re-entries: +4.86R (429), but 2020 = +19.7R on 80 trades; without 2020 +1.46R, 2022–26 +1.79R.
- Beam search (r5_hill/hill2) reached +4.7R to +7.8R in-sample (low-priced names up 239%+); walk-forward
  (r5_wf2): picked rules −0.19R over 2021–26 vs +1.58R for plain 6/6 (the first r5_wf "+0.07R" pooled years
  with no rule; review on #593 caught it). Second search to fail walk-forward (round 4 was the first).
- Exits (r5_mgmt, re-simulated on bars): 21EMA → 50SMA at +5R = +4.89R, worst year −0.66R (vs −0.96R);
  breakeven at 1R and 250-day holds both cost R. Equity-curve gate (r5_gate): noise.
- SPRINT: TOP-RS-EXIT-SWITCH (owner decision). No app code change.
