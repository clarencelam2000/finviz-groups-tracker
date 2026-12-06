---

## 2026-09-27 — Roadmap triage + prioritization

**Status:** safe to close once the PR merges. Docs/planning only, no code changes.

**What landed:** `planning/roadmap-triage-2026-09-27.md` (P0–P3 tiers + owner asks), a pointer to
the priority order at the top of the SPRINT backlog, and AGENT-FEED-VERIFY marked verified
(manifest committed by the pipeline 2026-09-26).

**Key finding:** `evaluate_picks.py --report` paired test: selected minus non-selected is negative
at every horizon (−0.13/−0.46/−0.70/−0.76pp at 1/3/5/10d). `leaders` is worst and `all_green` is
the only positive bucket. This is **not significant yet** (overlapping windows #402, no bootstrap
#401), so measurement rigor (#401–#404) now leads the roadmap, ahead of more Picks-surface work.

**Next steps:** owner merges #425 (SPY history is unrecoverable daily), then decides the stale-PR
closures and the other asks in the doc's "what I need" section. After that, one PR for
#401/#402/#403.

---

## 2026-09-29 — process: `restate-intent` skill

- **Status:** safe to close.
- **Landed:** `.claude/skills/restate-intent/SKILL.md` + a CLAUDE.md "Restate intent" rule (under Session continuity). Doc/process only — no code, data, or PWA change, so no release triplet.
- **Why:** owner wants a plain-language restatement of goal + problem after long/rambling messages, before any work. Skill is committed per-repo (user-level skills aren't versioned and don't persist in cloud sessions); mirrored in the `distil` repo.
- **Next steps:** none.

---
## 2026-09-28 — PR #425 review + multi-ETF benchmark extension (SPY/QQQ/IWM)

**Status:** safe to close once the stacked PR is reviewed. Nothing merged by Claude.

**What landed (branch `claude/pr425-etf-extension-9psr9a`, PR stacked onto `feat/spy-full-columns` / #425):**
- Reviewed #425: sound, merges clean, tests pass. Findings: unknown quote labels were *dropped*, not "captured" as the docstring/warning claimed (now worded correctly); `BENCH_FIELD_MAP` mirrors the stock page, ETF-page labels unverified.
- Generalised the benchmark scrape to `BENCH_TICKERS = ["SPY","QQQ","IWM"]` (`delta_config.py`), eviction key `(date, ticker)`, renames `spy_index`→`index`, `SPY_*`→`BENCH_*`, `parse_spy_quote`→`parse_bench_quote`, `collect_spy`→`collect_bench`.
- `RS_BENCHMARK_TICKER = "SPY"`: `compute_deltas.load_benchmark` and `evaluate_picks.compute_scores` now filter to it. The evaluate_picks filter matters: its `drop_duplicates(keep="last")` would otherwise have silently scored picks against IWM.
- Only a SPY failure exits collect.py non-zero; QQQ/IWM failures emit `::warning::` — a non-zero exit would skip deltas and fail the picks gate for the day.
- Docs: CLAUDE.md benchmark section, README data tree + config table (`BENCH_TICKERS`, `RS_BENCHMARK_TICKER`).

**Next steps:** merge #425 then the stacked PR (or retarget), dispatch `collect.yml` once, do BENCH-ETF-2 (add real ETF labels). BENCH-ETF-3/4 in SPRINT backlog.

---
## 2026-10-23 — Picks scrape outage RCA + fix (Finviz screener redesign)

- **Status:** PR open, awaiting merge. Not safe to close until it merges (picks stays broken until then).
- **RCA:** since 2026-10-17 Finviz serves a redesigned screener (`/screener/stocks`, no `table.screener_table`, canvas grid). Not Cloudflare, not filter codes; I checked both on Actions. Full data is in `<script data-ssr-props>` JSON.
- **Landed (PR):** `_parse_table` SSR-JSON fallback rendered in legacy formats under legacy labels; `SCREENER_READY_SELECTOR` wait; `tests/test_screener_ssr_parse.py` + trimmed real fixture; `knowledge/investigations/finviz-screener-redesign-2026-10.md`. Verified live: probe on fix branch → Semiconductors 37 rows / 2 pages / 84 cols PASS.
- **Data gap:** picks for 2026-10-19..10-22 are lost (screen is live-only). Morning/pre-close/held use the same parser; they worked through 10-22 (probably a gradual rollout) but are covered by this fix too.
- **Next steps:** merge, then manually dispatch `collect_picks.yml` to capture 2026-10-23. Delete the `claude/diag-picks-screener` branch (push --delete was refused from the session).

---

## 2026-11-03 — picks outage: review + merge of screener-redesign fix (PR #435)

- **Status:** safe to close once post-merge verification below passes.
- **Landed:** reviewed PR #435. One fix applied: `_fmt_ssr_value` "earn" no longer guesses `/b` for date-only `earningsDate`; it emits bare `Mon DD` (already accepted by `replay_picks.py` and the PWA's earnings parser). Regression test added. Merged #435 and dispatched `collect_picks.yml` on default to confirm.
- **Outage scope:** picks failed 2026-10-17 → 2026-11-02 (fix sat unmerged 10-23 → 11-03). Dates 10-19..11-02 are unrecoverable (screener is live-only).
- **Next steps:** watch the next morning / pre-close / held runs (same parser). Delete stale `claude/diag-picks-screener` branch.

---

## 2026-11-03 — Open-PR triage (#418, #424, #425, #429, #430)

- **Status:** don't close until the owner merges the #425 → #430 stack in the GitHub UI (see below).
- **Merged this session:** #424 (#406 docs), #429 (roadmap triage), #418 (emerging-alpha study + exec-brief skill). For #418/#429/#430 I resolved conflicts by merging default in (only `.session/` files, plus derived `group_scores.csv` in #430: took default's, regenerated, identical). Session-note entries default had already archived were not re-added.
- **Fix pushed to #430:** `scripts/analyze_signals.py` `efficiency_series` now filters to `RS_BENCHMARK_TICKER`. Once #430 writes QQQ/IWM rows, its `drop_duplicates(keep="last")` would otherwise have measured the tape on IWM (the same bug #430 already fixed in `evaluate_picks`). Regression test added; 875 tests pass.
- **Blocker:** GitHub's API refuses to merge stacked PRs ("Merging stacked PRs via this endpoint is not supported"; auto-merge is also refused). #425 → #430 must be merged from the GitHub UI.
- **CI note:** `test` job is red on default (and so on every PR) from `eval_ai.py --all` flagging the 2026-10-26 AI capture ("Industrials" not in input). Pre-existing, unrelated to these PRs, tracked as #437. pytest itself passes.
- **Next steps:** owner merges #425, then #430. Then manually dispatch `collect.yml` once to confirm the 38 new benchmark columns and the QQQ/IWM rows populate (never live-verified; Cloudflare blocks the cloud sandbox). Then BENCH-ETF-2 (real ETF-page labels; see SPRINT).

---

## 2026-11-04 — Unblock and merge PR #430 (BENCH-ETF-1) + eval_ai exclusion

**Status:** safe to close once the exclusion PR is merged.

**What landed:** #430 was conflicted and flagged as a GitHub *stacked* PR (parent #425 already merged), so
the merge endpoint, auto-merge and base change were all refused. Merged default into its branch (clean, 875
pytest pass locally), then opened #438 from the identical head as a non-stacked PR and merged it (merge
`3ed4b4b`). Owner explicitly approved merging over the red `test` check. #430 itself may still show open:
close it by hand if so (its commits are in default).

**CI red cause (pre-existing):** `eval_ai.py --all` flagged `data/ai/debug/2026-10-26.json`
(`sectors.rotation_phase`: 'Industrials' not in input_blocks). Owner approved excluding it:
`EXCLUDED_CAPTURES` in `scripts/eval_ai.py` (`--all` only), SPRINT AI-EVAL-EXCLUDE.

**Next:** BENCH-ETF-2 (one live `collect.yml` run to confirm QQQ/IWM columns populate). Open question: was the
2026-10-26 'Industrials' a real hallucination or a guard false positive (cf. #414)?

---

## 2026-11-20 — Daily scrape outage RCA + fix (ETF quote page multi-table)

- **Status:** PR open. Don't close until it is merged (ideally before the 17:00 ET EOD run today).
- **RCA:** `collect.yml` failed every run 2026-11-04..11-19. `parse_bench_quote` (from #425/#430) read only the first of six `.snapshot-table2` tables on the ETF quote page; perf labels are in the last → 0/7 → exit 1 → deltas skipped → picks aborted (green!) → morning/pre-close refused stale picks. Verified with a live-HTML probe on Actions (throwaway step on this branch's `probe_picks.yml`, reverted before the PR).
- **Landed (PR):** scan all `.snapshot-table2` tables; regression test on trimmed real fixture `tests/fixtures/etf_quote_spy_2026-11.html`; `knowledge/investigations/etf-quote-multi-table-2026-11.md`. 915 tests pass.
- **Data gap:** snapshots exist for every day; deltas missing 11-04..11-19 (recoverable, BENCH-QUOTE-FIX-4, owner decision); SPY/QQQ/IWM rows and picks for those dates are lost (live-only).
- **Next steps:** merge, then dispatch `collect.yml` (or let the 17:00 ET run go) and confirm deltas for 2026-11-20 + picks + Monday morning status. Owner decisions pending: BENCH-QUOTE-FIX-3 (decouple benchmark failure from deltas) and -4 (backfill). BENCH-QUOTE-FIX-2 (picks job false green) is a straightforward fix.

---

## 2026-12-02 — Selector v4: Rotation bucket (Advertising Agencies audit → EMRG-14)

- **Status:** PR open. Don't close until it is merged, ideally before the 17:00 ET picks run, so tonight's list is v4.
- **Why:** Advertising Agencies has been #1 of 144 by 1-month perf for 18 sessions (+57% mo, +27% qtr) but 124th by half and 137th YTD. It was never picked: every v3 bucket needs the 6–12 month record to agree (leaders rank-sum, momentum_confirmed dead last, rs_score 0.50 vs >0.5 / ≥0.6 floors, all_green needs half/YTD > 0). Lookup SIGNAL card called it "lagging S&P" while it was +59pp vs S&P over the month.
- **Evidence:** `analyze_signals.py --compare` re-run on 99 dates. 10 sessions, excess vs average group: top10_regime +1.34pp/68%; emerging −0.57, accel −0.98, leaders −1.38, rs_new_high −1.39. Same ordering as the 54-date September run.
- **Landed (PR):** `SELECTOR_VERSION` v4. New `rotation` bucket = top `ROTATION_SLOTS` (10) by `regime_short_long`, no floor, priority 1. Leaders 11+2 → 6+1, accel 3 → 1, rs_new_high 3 → 1. `DAILY_GROUP_CAP` stays 27. Registry v4 (+ v3 hash pinned); `display_methodology` v7 (rotation first); PWA labels/colors/order; `analyze_signals` rule `rotation`; evidence_pack label + regenerated `pack_schema.json`; SIGNAL card wording (`weakRsLabel`/`weakMomentumLabel`, wording only); release 2026.12.02 + sw v103; README/scripts CLAUDE.md/docs CLAUDE.md.
- **Dry run on 2026-12-01 data:** 27 groups. 10 rotation (Ad Agencies, Utilities-Renewable, Internet Content, Entertainment, Metal Fabrication, Electronic Gaming, Solar, Other Precious Metals, Gold, Mortgage Finance). Dropped vs actual 12-01 list: Biotechnology, Insurance Brokers, Insurance-Diversified, Household & Personal Products, Industrial Distribution, Apparel Mfg, Consumer Electronics, Conglomerates.
- **Not verified:** the PWA Picks tab wasn't rendered in a browser (JS syntax check + helper unit run only). The live scrape for rotation groups can't run from cloud (Cloudflare).
- **Next steps:** after merge, check the first v4 `picks_latest.csv` has `rotation` rows and the Picks tab shows the Rotation section first. Owner decisions queued: EMRG-15 (Focus group component penalizes rotation stocks), EMRG-16 (SIGNAL composite still MIXED on turnarounds), EMRG-17 (is Emerging redundant now), EMRG-18 (regime labels for post-Sept dates).

---

## 2026-12-02 — Comeback-group scoring + selector v5 (EMRG-15..18)

- **Status:** PR open. Merge before the 17:00 ET picks run so tonight's list is v5. Safe to close after merge.
- **Owner call:** "make the best decisions based on data", so all four were decided here.
- **EMRG-18:** `compare_rules(..., benchmark=)` adds a `tape` column (all/chop/trend, median ER cut). Rotation positive in both tapes (+0.54 chop / +1.91 trend at 10 sessions).
- **EMRG-17 → selector v5:** rotation 10 → 13, emerging 4 → 1 (kept at 1 for evaluation, same as accel/rs_new_high). Registry v5, v4 hash pinned. Dry run on 12-01: 27 unique groups, 13 rotation.
- **EMRG-15:** Focus group component = percentile among all industries; rotation groups use max(sustained, regime) percentile. `loadPicks` now also loads industry deltas; falls back to the old rule if that fails. `display_methodology` v9 (was v8; renumbered when merged after the burst-penalty v8).
- **EMRG-16:** SIGNAL card swaps the momentum factor for the regime percentile when the group is top-10% regime (≥10 peers) and `momentum_confirmed` < 0.6. A 0.15-regime gate was tried first and lifted 19 groups incl. mid-pack — too loose; the percentile gate changes 6, all rotation names.
- **Tests:** 762 non-Playwright pass; Playwright: lookup_signal, focus_scoring, morning, picks_atr_earnings, picks_hod all green. New tests fail on the old code. Sandbox needed `ln -s chromium_headless_shell-1243 → -1255` (pip pulled a newer playwright).
- **Next:** EMRG-19 (re-check rotation depth by tape after ~20 v5 sessions). After merge: confirm the first v5 `picks_latest.csv` has 13 rotation groups and Focus ranks rotation names sensibly.
- **Review fixes (same PR):** `replay_picks.py` now models v8 (reads industry deltas for the picks date); PWA Focus group percentile scores on the picks date (not the pre-close delta date) and falls back to `grp_sum_mid_rank` when that date has no rows; `loadGroup` dedupes in-flight fetches; `SIGNAL_ROTATION_PCTILE` off value is >1 (1 still fires for the top group); v8 `known_gaps` rewritten; README `SELECTOR_VERSION` → v5; unrelated test tolerances restored.
## 2026-12-02 — Market tape matrix on the Today tab

**Status:** safe to close once PR #445 is merged.

**What landed (PR #445):**
- Today tab now opens with a "Market tape" card: 2×2 matrix of SPY over the last 10 sessions
  (Trending / Choppy / Drifting / Quiet), direction score, swing size vs normal, % of industries
  beating SPY (1mo), and top-5 industries by `regime_short_long`. Owner asked for the matrix in
  the UI and for no "provisional" labeling.
- All client-side from `data/benchmark/snapshots.csv` (`computeMarketTape()` / `renderMarketTape()`);
  no CSV schema change. Constants `TAPE_WINDOW`, `TAPE_DIRECTIONAL_MIN`, `TAPE_WIDE_MIN`,
  `TAPE_MAX_SPAN_DAYS` documented in-code, README, docs/CLAUDE.md. GUIDE entry `market_tape` +
  moaty-metrics.md. Release 2026.12.02.1, sw cache v104. Mock in `planning/mocks/market-tape-banner.html`.
- Owner's question about tight candles is the reason for the second axis: the efficiency ratio
  alone can't tell quiet-sideways from whipsaw-sideways.

**Blocker found:** SPY has no rows 2026-11-03 → 11-20, so today the card shows "No read" with an
amber gap note. It clears on its own once 10 clean sessions exist after 11-20 (~2026-12-04).
Tracked as TAPE-1 (also distorts analyze_signals efficiency_series). Cutoff tuning: TAPE-2.

**Next:** TAPE-1 root cause; TAPE-2 tuning after a few weeks of owner reads.

---

## 2026-12-02 — Market tape rotation chips (TAPE-3)

**Status:** PR open; safe to close once merged.

**Landed:** the "Gaining strength vs own trend" names on the Today-tab market tape are now
tappable chips (open the group peek sheet). Each shows `regime_short_long` and `rs_month`
(pp vs SPY), a blue "N picks" badge when the group has picks today (tap → Picks tab), and a
NEW / Nd streak marker computed from the full delta history (`computeTapeRotation()`). Added a
mirrored "Fading vs own trend" row (bottom 5). New constant `TAPE_LEADERS_N = 5` (3-places rule
done). Tests: `tests/test_pwa_tape_chips.py` (Playwright, in CI ignore list). Release
2026.12.02.2, sw cache v105.

**Owner-facing decisions made (flagged in chat):** streak = consecutive sessions on the same
top/bottom-5 list; NEW is never shown when there is no prior session; picks badge only switches
tabs (no group filter in Picks yet → TAPE-4).

**Next:** TAPE-4 (picks badge → filtered Picks); TAPE-1 / TAPE-2 unchanged.

**Follow-up same day — Fading row A vs B (owner asked for data).** `analyze_signals.py`
harness (scratch rules, nothing committed), 10 sessions fwd, excess vs the day's average group:
A bottom-5 by regime −1.62pp / 33% hit (99 dates); B bottom-5 among groups behind SPY on 1mo
−1.53 / 34%; the groups B would drop (fading but ahead of SPY on 1mo) −3.63 / 21% (24 dates,
~1.5/day). Split at median SPY efficiency: dropped set chop −1.31 (n=10), trend −5.03 (n=9).
Kept A. Owner flagged sparse count-based RS scores → RS-SPARSE.

---

## 2026-12-02 — RS-SPARSE step 1: continuous RS on the vs Mkt tab

**Status:** PR open; safe to close once merged.

**Landed (PWA only, no CSV/schema change):** vs Mkt "Emerging / Fading" (count-based
`rs_regime_short_long`) replaced by **Leading / Emerging / Weakening / Lagging** from
`rsQuadrant()`: each `rs_X` spread is scaled to one month (`rs_X × sqrt(21/days)`, `RS_TF_DAYS`),
recent side = week+month, long-term = quarter+half+year, ahead when > 0. "RS Score" view →
**RS strength** (`rsStrength()`, continuous pp, diverging bar `RS_STRENGTH_BAR_MAX = 10`). The
Strength/Lookup "beats N/6" chip now shows the quadrant label (count kept in tooltip; falls back to
"beats N/6" when only partial spreads exist). GUIDE: new `rs_strength`, `rs_quadrant`;
`rs_regime_short_long` entry removed; `rs_score` retagged to picks. AI prompt fixed: rs_score is 6
timeframes, not 7 (snapshots regenerated). Release 2026.12.02.3, sw cache v106.

**Why:** 2026-12-01 had 60 industries labelled Fading; 25 of them were ahead of SPY on both
recent and long-term sides (e.g. Discount Stores +7 to +21pp on mo/qtr/half/yr, −3pp on week).

**Low-confidence calls (flagged to owner):** sqrt-of-time normaliser (assumption); YTD excluded;
no dead band at zero; section order Emerging first; RS strength averages all 5 timeframes so a
group can rank high while its recent side is negative (e.g. Oil & Gas Refining #8, Weakening).

**Next:** RS-SPARSE-2 (picks gates, needs `--compare`), -3 (rs_accel), -4 (rs_confirmed in Lookup
SIGNAL + AI), -5 (normaliser check). All in SPRINT.

---

## 2026-12-02 — PR #447 review (RS-SPARSE continuous quadrants): AI-prompt fix + churn measurement

**Status:** safe to close once #447 is merged (owner asked the reviewer to merge).

**What landed (on PR #447's branch):**
- `scripts/generate_ai.py`: `_RS_BEAT_COLS` no longer includes `beats_benchmark_day`, so per-row "beats SPY on N/M" counts the same 6 timeframes the header now states (rows said N/7 under a "6 timeframes" header). Docstring fixed; risk_radar golden prompts regenerated; regression test `test_serialize_rs_signals_beat_count_excludes_day`.
- Tests: 877 pass; 11 fail as pre-existing (`google-genai` not installed in the sandbox: `test_call_api_*`, `test_build_call_config_*`).

**Review verdict:** right problem (count-based labels called 25/60 "Fading" industries Fading while ahead of SPY on both sides, per PR text — not re-verified), right solution shape. Open nits not fixed here: `rsBeatsChip` comment overstates the partial-data fallback; `rs_score` GUIDE tagged to the Picks tab but not shown there; stale "RS Score view"/"beats N/6" comments; `moaty-metrics.md` lacks a "no longer displayed" note on `rs_regime_short_long`; no Playwright assertion on quadrant section placement.

**Churn measurement** (results in SPRINT § RS-SPARSE-5). Script to re-run:
```python
import pandas as pd, numpy as np
df = pd.read_csv('data/industries/deltas.csv')
D = {'week':5,'month':21,'quarter':63,'half':126,'year':252}
for k,d in D.items(): df[k] = df['rs_'+k]*np.sqrt(21/d)
df['s'] = df[['week','month']].mean(axis=1); df['l'] = df[['quarter','half','year']].mean(axis=1)
dates = sorted(df.date.unique())[-40:]; df = df[df.date.isin(dates)].sort_values('date')
def hyst(vals, b):                      # b=0 reproduces PR #447 flip-at-zero
    st=None; out=[]
    for v in vals:
        if pd.isna(v): out.append(st); continue
        if st is None: st = v > 0
        elif st and v < -b: st = False
        elif not st and v > b: st = True
        out.append(st)
    return out
for b in [0, 0.5, 1]:
    ch = 0
    for _, g in df.groupby('name'):
        q = list(zip(hyst(g.s.tolist(), b), hyst(g.l.tolist(), b)))
        ch += sum(q[i] != q[i-1] for i in range(1, len(q)))
    print(b, round(ch/(len(dates)-1), 1), 'label changes/day')
```

**Next:** RS-SPARSE-5 (hysteresis b≈1pp in the PWA), then RS-SPARSE-2 (`--compare` before touching picks gates).

---

## 2026-12-02 — Ticker watermark on TradingView chart panels

- **Status:** safe to close once PR merges.
- **Landed:** `tradingViewChartHtml()` in `docs/index.html` (shared by Lookup, Picks, Morning, Positions, Watchlist) now overlays the ticker as a faint centered watermark (`.chart-watermark`, `pointer-events:none`, alpha 0.08, font size = 30% of panel height). Release 2026.12.02.4 + `sw.js` cache v107.
- **Not verified visually:** the TradingView iframe can't load from the cloud container; only the overlay markup was checked.
- **Next / deferred:** company name under the ticker — needs a name source at each call site (callers pass only the symbol). Tracked as SPRINT task CHART-WM-NAME.

---

## 2026-12-02 — Chart watermark sizing fix (follow-up to #448)

- **Status:** safe to close once PR merges.
- **Problem:** watermark font was 30% of panel *height* (~168px), so 4-letter tickers (HTHT, ACGL) overflowed the ~350pt-wide phone panel. Fix: font-size from panel width via container query units (`container-type:inline-size` on the chart wrapper; `min(104/len cqw, 24cqw)`, px fallback first), `white-space:nowrap`. Release 2026.12.02.5, sw cache v108.
- **Verified:** isolated render at 350px width for HTHT/ACGL/BRK-B fits. Not verified inside the live TradingView panel on device.
- **Deferred:** CHART-WM-NAME (company name) still in SPRINT.

---

## 2026-12-02 — Owner swing rules ported from Muse spec (R2 burst + R3 LoD) + rulings doc

**Status:** safe to close once the PR merges. Follow-up BURST-LIVE-CHECK must be done after the first live `collect_picks.yml` run.

**Context:** owner shared a spec written by another AI (Muse) listing their swing rules. Checked it against the code: R1/R4 already match, R5 is already stricter (Focus excludes below-50MA), Muse's Focus formula omitted the overhead penalty. Owner rulings this session: Yahoo for closes (over a 5-day Perf Week shortcut), burst cut max **50% at 4 ATR**, R3 line **0.6 ATR** (stricter than 0.8), RSI 40–70 badge dropped.

**What landed:**
- `scripts/price_history.py` (new): Yahoo chart closes → `close_spark` (6 closes, oldest→newest, ending on the picks date). Never fatal; stale/failed → blank; circuit breaker after 5 straight failures. picks schema 118 → 119 (owner-approved). Live smoke test from cloud worked (NVDA, BRK-B).
- PWA `docs/index.html`: `BURST_*` constants, `burstInfo()`/`burstPenaltyFrac()` as a 5th Focus haircut; amber "3-up +X ATR" row chip; Focus debug breakdown now also shows the overhead (was missing) and burst lines. `ATR_FROM_LOD_CLEAN` 0.8 → 0.6 and `sortMorningEntries` 'focus' demotes names above it within each bucket.
- Parity: `replay_picks.burst_penalty_frac()` (drives the Morning scrape universe too), `display_methodology.json` v8, anti-drift test for `BURST_*`.
- `knowledge/swing-style-rulings.md` (new): rulings, do-not-build list, open questions, corrections to Muse, the 5-day-shortcut measurement.
- GUIDE `burst_3up` + moaty-metrics entry; release 2026.12.02.6; sw cache v109.

**Measured this session:** 5-day Perf Week vs the real 3-day rule (80 tickers, 17,721 ticker-days): best 35% recall / 43% precision. picks.csv history covers 33% of tickers 3 sessions back. 95.3% of Focus-eligible rows already have RSI 40–70.

**Tests:** CI-equivalent run 909 pass, 11 fail (pre-existing: `google-genai` not installed). Playwright: new `test_pwa_burst.py` (added to CI ignore list) + 3 R3 tests in `test_pwa_morning.py` pass; Focus/trade-ticket/watchlist suites pass. `test_pwa_positions.py` (6) + `test_pwa_preclose.py` (3) fail identically on the unchanged page: pre-existing, not touched here. Sandbox note: Python Playwright 1.63.0 + `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers` matches the preinstalled Chromium (repo pins 1.44; not changed).

**Next:** BURST-LIVE-CHECK (does Yahoo answer from GitHub Actions?), BURST-OUTCOME (measure once ~40 sessions of closes exist). Open questions for the owner are listed in the rulings doc (tag definition).

---

## 2026-12-04 — RCA: missing 2026-12-02 pre-close status + PICKS-SESSION-GUARD

- **Status:** PR open. Safe to close once it merges. Check after merge (SPRINT PICKS-SESSION-GUARD): next late backstop fire logs `SKIP`, every weekday gets a pre-close file.
- **RCA:** `collect_picks.yml`'s 23:31 UTC GitHub schedule backstop (Dec 1's fire) ran ~19h late, at 13:21 ET on Dec 2 (run #197, `event: schedule`). `collect.yml`'s equally late backstop had written Dec 2 intraday deltas at 10:47 ET, so the stale-read guard passed and mid-session picks were written dated Dec 2. The 15:30 ET pre-close run then refused (`picks_latest.csv max date 2026-12-02 is not strictly before today`), exit 1, no alert. The 17:05 gated picks run rewrote Dec 2 correctly.
- **Why first time:** backstop delay was 3.4–7.5h through Nov (always before 09:00 ET, so `trading_date()` rolled back to the prior day: harmless), then 12.5h, 18.8h, 22.7h on Dec 1–3. Dec 2 was the first fire inside market hours. Dec 3's fire (#200) checked out a stale queued commit and failed red on a rebase conflict.
- **Landed (PR):** `PICKS_EARLIEST_ET` (16:30 ET) session-settled guard + `--backstop` gap-only mode in `collect_picks.py`; schedule runs reset to branch tip; `select_reference_picks()` fallback in `collect_morning.py` (tag against latest date before today from `picks.csv`); issue-on-failure alert in the morning and pre-close workflows; RCA doc `knowledge/investigations/preclose-missing-2026-12-02.md`; docs (README, scripts/CLAUDE.md, CLAUDE.md). New `tests/test_picks_session_guard.py`.
- **Tests:** CI-equivalent run 930 pass (incl. 21 new), 11 fail (pre-existing: `google-genai` not installed locally).
- **Not verified:** the issue-on-failure step and the schedule-path reset only run on Actions; not exercised live yet.
- **Next:** GH-CRON-DRIFT (owner decision on the late backstops; `collect.yml` still writes intraday snapshots when late).


---

## 2026-12-04 — GH-CRON-DRIFT: gate collect.yml's late GitHub backstop

**Status:** PR open, safe to close once merged.

**Landed:** reviewed and merged #451 (PICKS-SESSION-GUARD). New PR: `scripts/backstop_gate.py` + `collect.yml` wiring. The GitHub `schedule:` backstop now resets to the branch tip, then skips every step unless its trading date has no snapshot collected at/after `BACKSTOP_SETTLED_ET` (16:30 ET) and it isn't mid-session. Cloudflare/manual runs are untouched. Decision (made on the owner's delegation): keep the backstops, don't drop them (ADR-010 single-trigger risk).

**Side effects checked:** the picks gate (`fetchEodRun`) only queries `event=workflow_dispatch` runs, so a skipped backstop run can't satisfy it. Skipped runs don't write `fetch_log.csv`, don't commit, don't ping healthchecks. The old ~14:48 ET daily intraday snapshot from the backstop goes away; the 15:50 Cloudflare pre-close collect still writes one.

**Next:** after merge, confirm the next schedule-event `Daily Snapshot` run logs `SKIP:`.

---

## 2026-12-04 — Price bars: 21EMA reclaim + weekly 30-minute archive (ADR-015)

**Status:** PR open, safe to close once it merges. Owner said "Build both" after a design pass (advisors: swing trader, data engineer, cost skeptic).

**Decided (ADR-015):** no daily-bar store (Yahoo keeps daily bars for decades); 21EMA computed live from ~6 months of closes (measured: 63 bars within 0.02% of a 2-year EMA, a 1-month pull is ~1% off); only 30-minute bars are archived, because Yahoo drops them after ~60 days.

**Landed:**
- `price_history.fetch_ema21` / `ema_last` / `daily_closes_from_chart`: 21EMA as of yesterday's close, `None` below 63 closes, never fatal.
- `collect_morning.attach_ema21_refs`: appends `("ema21", ema)` last to the reclaim refs (picks and watch), so prior low and 50MA keep precedence. No new columns: `reclaim_ref = ema21`.
- PWA: `RECLAIM_REF_LABELS` (Morning card "Reclaimed 21EMA"); watch card "Ref (21EMA)" from the public row.
- `scripts/archive_bars.py` + `.github/workflows/archive_bars.yml`: orphan `bars` branch, `30m/YYYY/YYYY-Www.csv.gz` write-once, picks over the last 15 sessions + SPY/QQQ/IWM (owner raised from 10 so every pick gets 2 full weeks), first run on an empty archive auto-backfills 60 days (59d fallback) for names picked in the last 60 sessions (~1,350 tickers, ~16 MB), completed 09:30–15:30 ET bars only (DST-safe), high-water-mark dedupe. `tests.yml` ignores `bars`. Local end-to-end run: 5 tickers → 1,340 bars, 25 KB; re-run writes nothing.
- Docs: ADR-015, README configurable params, CLAUDE.md, scripts/CLAUDE.md, docs/CLAUDE.md. Release 2026.12.04.1, sw v111 (renumbered at merge).

**Tests:** CI-equivalent run 975 pass. Playwright page tests could not run here (browser downloads are disabled in this sandbox); the page script passes `node --check`.

**Not verified:** Yahoo 6-month pulls and the `bars` push from GitHub Actions; the orphan-branch steps were rehearsed against a local bare remote only.

**Next:** BARS-P2-FIRST (dispatch the archive once after merge with default inputs, or wait for Saturday; it backfills by itself), BARS-P1-LIVE (check the `ema21:` log line on the next 10:05 run). Not touched, per owner: the two Focus bugs and PICKS-SPLIT.

---

## 2026-12-04 — ATRP daily range regime (trader concept from TTWO discussion)

**Status:** PR #457 open, safe to close once it merges.

**Context:** owner brought a trader's ATRP idea (ATR as % of price vs its own 50-day average, "elevated ×21" streak) and said "let's do it" to: (A) a context chip + sizing note, (B) an outcome test.

**Landed (PR #457):**
- `price_history.py`: `ohlc_from_chart`, `atr_wilder`, `atrp_stats` (atrp, avg50, ratio, streak, base_pre = pre-streak normal), `fetch_price_reads` (one Yahoo request now feeds close_spark AND ATRP; `YAHOO_CHART_URL` 1mo → 1y), `write_atrp_json`. `collect_picks.py` writes DERIVED `data/picks/atrp_latest.json` (no CSV column).
- PWA: "Daily range (ATRP)" row in the shared Volatility & setup section (Picks/Morning/Watch), amber "Wide-range regime · size down" chip at `ATRP_ELEVATED_RATIO` 1.2 (Claude-set), trade-ticket note. GUIDE `atrp_regime`. Release 2026.12.04.2, sw v112.
- Study: `scripts/analyze_atrp.py` + `knowledge/atrp-regime-study-2026-12.md`.

**Measured:** live TTWO read 4.93% vs 3.82% avg (1.29×), streak 21, pre-launch normal 3.42% (1.44×); matches the trader's numbers. Study (21,173 pick events, 89 dates, Jun–Dec 2026): 21+ streak → −3.2pp vs same-day pool at 10 sessions (both same-day and per-ticker averaging, 443 tickers); ratio ≥1.2 alone −1.1pp per ticker; no higher 1-ATR stop rate within 5 days (damage shows at 10 days, not early). "Mild elevation is best" did not survive per-ticker averaging.

**Tests:** CI-equivalent 988 pass + new; 11 pre-existing fails (`google-genai` not installed). Playwright (1.63.0 + `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`): 48 pass incl. new `test_pwa_atrp.py` (in CI ignore list).

**Next:** ATRP-LIVE (first live write from Actions), ATRP-FOCUS (owner decision: streak penalty in Focus?).

---
---

## 2026-09-17 — Public agent feed (manifest + latest_signals) for external agents

**Status:** safe-to-close once PR is merged. Public-feed work landed; private-book access is deliberate fast-follow (see SPRINT § AGENT-FEED).

**Context:** Owner (Clarence) wants his Meta agent "Muse" to read the Finviz tracker directly. Repo is public (verified), so reads need no credentials. Decided against Muse consuming raw CSVs (118-col picks, generated delta schema → brittle coupling) in favor of a small, versioned JSON contract the pipeline publishes.

**What landed:**
- `scripts/build_signals.py` — pure builders `build_signals()` / `build_manifest()` + `main()`. Writes `data/api/manifest.json` (freshness, self-describing file index, history pointers, config constants: `atr_bands`, `lookback_windows`, `regime_short_long`) and `data/api/latest_signals.json` (`schema_version` 1.0, `as_of`, `session=eod`, `universe`, `emerging_leaders` top-15 by regime, `top_movers`/`fading` by `rank_ytd_delta_20d`, `picks` grouped by real `list_category` = leaders/all_green/accel/emerging/rs_new_high). ~80KB output.
- Wired into `collect.yml` (after evaluate_picks; existing `git add data/` catches it) and `collect_picks.yml` (after scrape; expanded `git add` to `data/picks/ data/api/` so the picks section is same-day fresh).
- `tests/test_build_signals.py` — 7 tests (shape/version, sort+NaN drop, movers/fading split, picks-by-category with raw ATR + NaN passthrough, manifest index/config, empty-frame safety, main() writes valid JSON). Full non-playwright suite green (123 passed).
- Docs: README § Agent feed (config table), CLAUDE.md scripts table + data/api/ in the data-structure block.

**Design decisions (grounded, not assumed):**
- **Privacy boundary:** feed is public-signals-only. Position/held/P&L status lives only in worker-positions D1 (HMAC bearer auth) and is NEVER written to a public file. Muse's proposed picks `status` field was dropped for this reason.
- **ATR band not persisted:** per data-pipeline.md, emit raw `atr_ext_50` + publish thresholds in manifest; consumer derives the band. Avoids stale labels on retune.
- **Two files, not one:** manifest = cheap freshness poll + index; signals = payload. Combining would drag the full payload on every freshness check.
- Corrected two of Muse's assumptions against real schema: `list_category` is selector buckets (not All/Focus), and `atr_ext_50` is per-ticker (not per-group).

**Next steps / deferred (SPRINT § AGENT-FEED):**
- Fast-follow: read-only authenticated endpoint on worker-positions (`GET /positions/summary`) + vaulted token for Muse, if/when owner wants position-aware answers. Security-sensitive; needs explicit sign-off. Prefer a narrow REST endpoint over handing Muse Cloudflare/wrangler account keys (blast-radius).
- Verify the two new workflow steps actually run green in Actions on the next scheduled collect (couldn't run collect.py in cloud — Cloudflare blocks it).

---

## 2026-09-06 — PR #412 review, fix, and merge (AI-NEXT-P0a evidence pack)

**Status: safe to close** — PR #412 merged to default; fixes verified with tests; one unrelated
pre-existing failure filed as its own issue rather than scope-creeped into the PR.

**What landed:** Code review of PR #412 (`scripts/evidence_pack.py` — the AI-NEXT-P0a evidence
pack builder/registry/validator) surfaced two confirmed bugs, both fixed and pushed to the PR
branch before merge:
1. `setup_present` ORed together two Finviz field groups with different coverage-cliff start
   dates (RSI/Volatility/RelVol/52W High from 2026-09-01 vs SMA20/SMA50/ATR from 2026-09-03).
   During that 2-day gap this wrongly emitted the still-missing SMA fields as `null` instead of
   omitting them, and skipped the required caveat note — contradicting the omitted-vs-null
   contract the PR itself documents. Fixed by splitting into independent `rsi_block_present` /
   `sma_block_present` flags, each gating only its own fields.
2. The confidence-downgrade "field flagged in notes" check used a raw substring test, so the
   field id `change` matched inside the routine no-prior-read note's "...what changed.",
   forcing every `row.change` citation to `low` confidence on the common case of a ticker with
   no prior read. Fixed with a word-boundary regex match.

Both fixes have regression tests (`tests/test_evidence_pack.py`, +3 tests, 49 total). Full
non-Playwright suite green (795/795) both before and after merge. `--check-schema` and
`--dry-run` (the PR's own "owner should verify after merge" commands) both confirmed passing
against the merged default branch.

**CI:** the `test` job's pytest suite was green throughout. Its later `eval_ai.py --all` step
failed on `data/ai/debug/2026-09-04.json` (`'Leisure' in output but not in input_blocks`,
`industries.note`/`industries.rotation_map`) — confirmed pre-existing and unrelated to PR #412
by reproducing it identically on the base branch with none of the PR's changes applied. Filed
as **#414** rather than pulled into this PR's scope; needs someone to inspect that capture file
and decide if it's a genuine hallucination or an `eval_ai.py` false positive.

**Notable finding for the owner:** while checking whether PR #412's `AI-NEXT-P0c` spike
(`scripts/spike_structured_output.py --limit 60`, real Gemini calls) could run from this cloud
session, found `GOOGLE_API_KEY` and `VERTEX_API_KEY` already present as env vars here —
contradicting the PR's (and `CLAUDE.md`'s Playwright-derived) assumption that Vertex creds are
never available in a Claude Code cloud session. Deliberately did **not** spend against them:
P0c's result is a recorded, hard-to-reverse decision (it selects the AI renderer design and the
owner explicitly wanted to paste its output into a knowledge doc). Flagged to the owner directly
and noted in the `AI-NEXT-P0c` SPRINT row; needs the owner to confirm the key is meant for this
before anyone runs it.

**Next steps:** (1) owner decides whether to authorize running `AI-NEXT-P0c` from this
environment or run it themselves per the PR's original instructions; (2) someone looks at issue
#414's hallucination flag; (3) once P0c's drop-rate table lands, `AI-NEXT-P0b`/`P2a` unblock per
the SPRINT ordering.

---

## 2026-09-06 — AI-NEXT-P0c structured-output spike run (real API, owner-authorized)

**Status: safe to close** — spike run complete, decision recorded, a validator bug it surfaced
is fixed and tested, follow-ups tracked as issue #416.

**What happened:** owner explicitly authorized the spend (stated they hold ~$260 in Google API
credit expiring within days; not independently verified which billing account the in-session
`GOOGLE_API_KEY` draws from, taken on the owner's word) to run the real `AI-NEXT-P0c` spike — 60
real `gemini-3.5-flash` calls through
`scripts/spike_structured_output.py --limit 60`, using the `GOOGLE_API_KEY`/`VERTEX_API_KEY`
found present in this cloud session (see prior session-notes entry). Ran to completion (~55 min
wall clock, unusually slow per-call latency — see below).

**Headline result:** raw harness output said 90% dropped / 3.3% first-try, selecting
**renderer-owned templates** (the >15%-drop-rate design: AI picks the situation, app writes the
sentence). **Before accepting that number, re-inspected the two "first-try" successes against
their raw output and found both were actually malformed** — the model had written the field id
directly into the response text (e.g. `{row.status}`) instead of a short name mapped through
`slots`, and a gap in our own validator's regex (`_SLOT_RE` didn't match dots) let it slip
through undetected. Fixed `_SLOT_RE` in `scripts/evidence_pack.py` to also recognize dotted
field ids as placeholders, added a regression test, verified against the two real raw responses
that they now correctly get rejected. Corrected true result: **0/60 clean first-try passes**, not
2/60. The renderer-design decision doesn't change (still far past the >15% cutoff either way),
but the corrected number matters for anyone reading this later. Full writeup:
`knowledge/investigations/ai-next-structured-output-spike.md` §4/§4.0/§6.

**Also found, independent of the drop rate:** median 141s/call, p90 289s — a naive serial
per-row loop over a 40-row morning session would take ~94 minutes, blowing the documented
≤10-minute budget regardless of which renderer design ships. Not root-caused (possibly SDK-level
retry-on-rate-limit rather than genuine model latency).

**Why the number might not be the model's ceiling:** the model got `cites` (a flat array) right
100% of the time and only failed the semantically-redundant `slots` object every time —
`RESPONSE_SCHEMA` doesn't structurally require `slots` to be non-empty, so nothing but prose
instructions asked for it. A schema restructure (e.g. `slots` as `{name, field}` pairs, same
shape as `cites`) followed by a small ~10-20 call confirmatory run might tell a different story.
Not run — flagged in issue #416, needs owner sign-off given API spend already used.

**Tracking:** `.session/SPRINT.md` `AI-NEXT-P0c` row marked Done with the corrected result;
issue #416 opened for the two follow-ups (schema-fix retest, latency budget). `AI-NEXT-P0b`/`P2a`
are now unblocked per the SPRINT ordering.

**Next steps:** owner decides whether the ~10-20 call confirmatory retest (issue #416, item 1) is
worth the remaining API credit before the expiry window closes; otherwise `AI-NEXT-P0b` (shared
renderer) is next in the SPRINT order.

---

## 2026-09-10 — AI-WALLET: protect Gemini spend before free-trial credits expire

**Status: safe to close** for the wallet core (5 commits, pushed, PR opened — backend only,
fully tested). Two user-facing PWA items deliberately deferred + tracked (see below).

**Why:** owner's $300 GCP free-trial credits expire within ~24h; after that spend draws on a
$10/mo Gemini credit **shared with other projects**. Measured the real bill from Tier-2
captures (29 clean runs): ~11 calls/run × **3 runs/day**, ~7k prompt + ~2.6k visible-output +
**~21k billed _thinking_ tokens/run**. Thinking bills at the output rate, so on
`gemini-3.5-flash` (~$9/1M out) that's **~$14–17/mo — exceeds the shared $10 alone.** (My first
pass wrongly called it "trivial" using a placeholder output price 20× too low; corrected with
real pricing via web search + the captured token metadata.)

**What landed (branch `claude/amazing-wozniak-vc8hwi`):**
1. `GEMINI_MODEL` 3.5→**3.8 Flash** — durably cheaper output, much cheaper during intro window
   (through 2026-12-31). API-safe (we never used the `minimal` level 3.8 dropped).
2. **`THINKING_LEVEL="low"`** — the big lever (~85% of the bill was MEDIUM-default thinking).
   Applied every call via `_build_call_config`, defensively (degrades to default, not outage).
3. **`AI_DISABLED=1` kill switch**, **`MAX_API_CALLS_PER_RUN=25`** runaway guard
   (`RunawayGuardError`, exit 1), **`DEFAULT_MAX_OUTPUT_TOKENS=2048`** anti-truncation rail.
4. **Actual-cost accounting:** `_extract_usage` now captures `thoughts_token_count` +
   `cached_content_token_count` + full `usage_metadata.model_dump()` (field names confirmed by
   introspecting the installed `google-genai`, not docs). New **`scripts/ai_cost.py`** meter
   (date-aware pricing incl. the 2027-01-01 intro→standard cliff) — **reused by AI-NEXT**.
   Per-run tokens+`cost_usd` logged to `ai_run_log.jsonl`; `data/ai/spend.json` = month-to-date.
5. **Input-diff dedupe** (`_compute_input_signature`) kills the EOD backstop's redundant 3rd
   run (~33%); also covers non-trading-day re-fires. No separate trading-day guard (unreachable).
6. Docs in 3 places (README / scripts CLAUDE.md / root CLAUDE.md).

Tests: 856 pass (full non-Playwright suite). ai_cost: 13 tests; generate_ai: +12 new tests.

**Owner to handle (GCP console, out of repo — owner said they'd do it):** billing budget +
**hard API quota cap** (the only real server-side stop; budgets only alert). Confirmed: the
expiring credit is the $300 trial, NOT the $10/mo (which survives).

**Deferred + tracked (both are `index.html` / user-facing → need real-browser verification not
reliable in this cloud session; see SPRINT AI-WALLET):**
- **AI-WALLET-PWA**: render `spend.json` at the bottom of the AI tab (owner's explicit ask — no
  Python dashboard). Backend data already ships; render is a small follow-up + release triplet.
- **AI-WALLET-CONVICTION**: remove the Conviction half of the `pulse` call (owner finds it
  unused; modest token save). Backend prompt/parser + guarded PWA render deletion + release triplet.

**Next:** do both PWA items in a follow-up PR with a browser check, then gate the AI-NEXT
expansion (60–90 calls/day) behind thinking_level + Batch API + the spend surface.

---

## 2026-09-08 — Emerging-bucket alpha: methodology riff + exec-brief comms skill

**Status: safe to close** — no code touched in the pipeline; this session produced a measurement
plan (SPRINT § EMRG-1..8), a communication skill, and one outstanding owner decision.

**What the owner asked:** is there alpha in the `emerging` picks bucket, and is
`scripts/evaluate_picks.py` even the right instrument? Explicitly wanted methodology discussed
before any code.

**Grounding measured (do not re-derive):**
- 62 trading dates in `data/industries/deltas.csv` (2026-06-09 → 09-04). The emerging gate is
  computable on **55** (needs `rs_score`, first non-null 2026-06-18).
- Gate (`regime_short_long > 0.15 & rs_score > 0.5`) fires on **393 group-days**; mean 7.1/day,
  range 3–16. Only **202** reach `picks.csv` — `EMERGING_SLOTS = 4` at priority 2.
- All **202/202** emerging rows genuinely pass the gate. **The backfill-contamination hypothesis
  is disproved** — `add_bucket_with_backfill` walks only the already-filtered qualifying pool,
  so it can never pad with non-qualifiers. 14 rows sit past natural rank 4; all 14 still pass.
  Don't re-open this.
- 77/202 emerging rows are multi-tagged (`emerging|rs_new_high` 29, `emerging|leaders` 15, …).
- `picks.csv` spans 49 dates across **three selector versions** (v1: 5, v2: 35, v3: 9), which
  `print_report` currently pools without splitting.

**Owner decisions taken this session (locked — do not re-litigate):**
1. **No waiting for a longer sample.** The owner's hypothesis is that signal efficacy is
   *regime-dependent* (a swing trader adapts style to a trending vs choppy tape). That
   reframes the problem rather than just the timeline: pooling more history across regimes
   yields an average true in no regime. Analyse *within* regime instead. My "wait until spring"
   argument was wrong on its own terms and was withdrawn.
2. **Bucket overlap is a feature, not contamination.** A group tagged by several buckets is
   "firing on more cylinders" — that's a candidate conviction/sizing signal (EMRG-6), not noise
   to isolate. The goal is deciding where to put money, not a clean experiment.
3. **Tradeability gap is out of scope.** The owner picks the strongest names inside a chosen
   group; the group is a heuristic pointer, not a position.
4. Terminology: "spike" in this project means a *research spike*, never a price spike.

**Real methodological findings that survived:**
- **Row-pooling bias.** `evaluate_picks.py` averages 393 rows, so a 16-qualifier day counts 16×
  and a 3-qualifier day 3×. Broad-signal days are likely strong-market days, so part of the
  measured "edge" is just market direction. Fix: collapse to one number per date
  (mean firing − mean non-firing) → a daily spread series and a cumulative equity curve, which
  also makes the regime hypothesis *visible* rather than statistical. (EMRG-2/EMRG-3.)
- **We grade the picker, never the signal.** Everything to date measures a 4-slot ranked
  selector on `picks.csv`, not the gate. Replaying from `deltas.csv` gives 393 obs instead of
  202 and starts a week earlier, with no slots/priority/version breaks. (EMRG-2/EMRG-5.)
- **The thresholds are unexamined.** `EMERGING_REGIME_FLOOR = 0.15` / `EMERGING_RS_FLOOR = 0.5`
  were picked, never tested. Owner flagged the **gradient/dose-response test as the highest-value
  item** (EMRG-4): daily quintile-sort all 144 groups by `regime_short_long`, forward return per
  bin. Shape → action: staircase means the threshold is just a dial; flat-then-jump means tighten
  it; flat means the variable is wrong; inverted means wrong side.
- **No negative control anywhere.** Nothing has ever checked whether the harness shows an edge on
  randomly-selected groups (EMRG-7). Cheap and highest-leverage-per-hour.
- **Execution-timing bias** (EMRG-8): picks publish 17:00 ET, post-close, but forward returns
  start `close(t)→close(t+1)` — an overnight gap we couldn't have traded. Likely only
  documentable; `snapshots.csv` has no opens.

**What landed in this PR**
- `.claude/skills/exec-brief/SKILL.md` — the owner's required communication style (headline
  first, one decision with a recommendation + cost-of-not-deciding, layered detail, three
  bullets not eight, pushback rules incl. "statistical rigour is not the goal, making money is").
  Written at the owner's request after this session's first two replies were, fairly, called out
  as information dumps.
- `CLAUDE.md` § Communication style — pointer so the skill applies by default, not only on
  explicit invocation.
- `.session/SPRINT.md` § Emerging-bucket alpha study — EMRG-1..8 with the locked framing and the
  "not doing" list, so none of the above lives only in chat.

**Blocker / next step.** **EMRG-1 needs an owner decision: how to define market regime**
(SPY vs its 20-day average / add a chop filter / the owner's own mental model). It's a trading
judgment, not a data question, and EMRG-3 can't start without it. EMRG-2, EMRG-4, EMRG-5,
EMRG-6 and EMRG-7 are all unblocked and runnable from a cloud session today — no Finviz access
needed, they read committed CSVs only.

**Follow-up in the same session — regime definition answered, EMRG-1 unblocked.**

Owner had no quantitative model, only chart-reading heuristics: time split above/below the 20SMA,
staying inside a 50d high/low range, MA slope, MACD-ish. Checked what the data can actually
support before designing anything:

- `data/benchmark/snapshots.csv` carries **only `perf_*` for SPY** — no price, no SMA, no 52W
  high/low. `SMA20`/`SMA50`/`52W High`/`52W Low` exist only in `picks.csv`, per *stock ticker*,
  and only from 2026-09-03.
- A synthetic SPY index compounds cleanly from `perf_day` (55 days, +3.93% total). But a 20SMA
  costs 19 warm-up days → **36 of 55 usable**; a 50d high/low leaves ~5. **The 50d-range
  heuristic is not viable on current history** — that's a data fact, not a judgment.
- Recommended substitute: **efficiency ratio** over 10 days (`abs(net move) / sum(abs(daily
  moves))`) — same "moving around but going nowhere" intuition, 9 days of warm-up instead of 19.
- Secondary source: cross-sectional breadth over the 144 industries (share with `perf_week > 0`),
  available on all 62 days. Mean 0.52, std 0.12, but **crosses 0.50 seventeen times in 62 days** —
  too noisy raw, needs smoothing.

**The better move, found while checking the above: July vs August is a natural experiment.**
July = SPY **+0.03% over 22 sessions** (textbook chop). August = **+2.67% over 21 sessions**
(trend). Two regimes of near-equal length already in the data. Split EMRG-2/EMRG-4 on the month
and the regime question gets a first answer with **no classifier at all**. Tracked as **EMRG-1a**,
and it demotes EMRG-1 from blocker to "build it properly only if EMRG-1a shows the split matters".

**Also extended `.claude/skills/exec-brief`** at the owner's request with six more executive-comms
rules: separate measured/inferred/guessed and always state what would change your mind; recommend
even when uncertain; flag one-way vs two-way doors so exec attention scales with reversibility;
give cost in time/money/risk rather than engineering units; bad news first; don't hand back
homework, and answer the obvious follow-up in the same message.

**Nothing is blocked now.** EMRG-1a, 2, 4, 5, 6, 7 all run from a cloud session against committed
CSVs.

**Second follow-up — owner rejected the month split; regime segmentation revised; issue #419 filed.**

Owner's correction (they are the domain expert on tape reading, and the data backs them): the
whole summer was chop. The only real thrust was **2026-07-28 → 08-14**, preceded by weakness
**07-14 → 07-28**. A July/August month boundary cuts straight through that thrust, so the month
split I proposed was wrong. **Verified their read independently** with a 10d efficiency ratio
(`abs(net move) / sum(abs(daily moves))` off `perf_day`): thrust segment **ER 0.51** vs 0.14 /
0.22 / 0.14 for the other three segments, and the **six most-trending 10d windows in the entire
sample all fall inside 07-28..08-14**. Eyeball labels and objective measure agree — neither is
fitting the other.

**The consequence reshapes the study:** only **~14 of 55 sessions are trend**. A binary
chop-vs-trend comparison is too lopsided to be worth running. Use the **continuous 10d ER as a
covariate** against the EMRG-2 daily spread instead — all 46 ER-available days contribute and no
bucketing is needed. Recorded in EMRG-1a.

**Filed #419 (P0): scrape all available SPY quote-page columns.** `scripts/collect.py` already
fetches the full SPY quote page (`.snapshot-table2`) and then discards everything outside a
7-entry `SPY_LABEL_MAP`. We have no Price, SMA20/50/200, 52W High/Low, ATR, RSI, Volatility or
volume for SPY — and **this is unrecoverable**, Finviz serves point-in-time only. Fetch cost is
already paid; the fix is widening the parse. Recommended capturing *every* label on the page
rather than another fixed allowlist. Owner approved the ground-truth schema change under
`.claude/rules/data-pipeline.md` on 2026-09-08 — the "compute it where it's consumed" escape
hatch cannot apply to data never captured.

**Third follow-up — EMRG-2/4/7/9 built and run. The headline result is not the one we expected.**

Owner asked for an Opus adviser review before building. Worth it — it found **two real arithmetic
defects** in the design, both fixed before any number was reported:

1. **Count-dependent gain.** `mean(fire) − mean(nonfire)` equals `N/(N−k) × (mean(fire) −
   mean(all))`. With k = 3..16 firing groups over N ≈ 144, that is a 1.02x..1.12x multiplier —
   and **k is itself regime-correlated** (more groups fire in a trending tape), so the complement
   form quietly amplifies exactly the days the regime analysis is about. Now subtracts the full
   cross-sectional mean; `fwd_nonfire_mean` retained for reference.
2. **Compound-then-subtract cross terms.** Differencing simple compounded returns leaves a
   market×spread term that does not cancel, inflating the spread whenever the market rose —
   biased in the same direction as the hypothesis. Now compounds in **log space** and converts
   back only for display.

Both were real; **neither moved the numbers much** (h=10 spread +0.60 either way), which is itself
worth knowing — the result is not an artifact of those bugs.

Adviser's leakage checks came back clean: the forward window starts at `pos+1` so the signal day
(already inside the gate's `perf_week`) is excluded, and `deltas.csv`/`snapshots.csv` have **0
duplicate (date, name) rows**, so last-write-wins already collapsed any pre-close/EOD ambiguity.

**Results (`scripts/analyze_emerging.py`, 54 dates):**

| h | spread (fire − cross-section) | pos% | random control | control pos% |
|---|---|---|---|---|
| 1 | −0.06 | 50% | −0.04 | 48% |
| 3 | +0.19 | 48% | +0.09 | 48% |
| 5 | +0.33 | 54% | −0.09 | 48% |
| 10 | +0.60 | 60% | −0.78 | 33% |

Gradient (excess vs same-day cross-section, by `regime_short_long` quintile) is **cleanly
monotone at h=5 and h=10** (h=10: −0.46 / −0.33 / −0.26 / +0.22 / **+0.87**) and **flat at h=1**
(−0.01 / +0.03 / −0.01 / −0.05 / +0.05).

**THE RESULT THAT MATTERS — fresh triggers are negative; the edge is entirely in stale streaks:**

| h | fresh (first day of fire) | n | stale (day 2+) | n |
|---|---|---|---|---|
| 1 | **−0.21** | 146 | +0.13 | 244 |
| 3 | **−0.49** | 143 | +0.63 | 232 |
| 5 | **−0.57** | 135 | +0.83 | 219 |
| 10 | **−0.19** | 122 | **+1.06** | 180 |

Negative at every horizon for fresh, positive at every horizon for stale. **This inverts how the
bucket is used** — the Picks surface highlights newly-firing groups, and new fires are where the
edge is not. Sign consistency across all four horizons in both cohorts is the notable part; the
magnitudes are not trustworthy at this n.

**Honest limits, per the adviser (do not overstate these numbers):**
- The trustworthy statistic is the **h=1 gradient shape**, pooled over ~7,900 group-days: no
  window overlap, no compounding trap, and monotonicity is a shape claim. It is currently **flat**.
- The **h=10 spread and the spread-vs-efficiency-ratio correlation are presentation-grade only**.
  ER has one high excursion (the 07-28..08-14 thrust), so that correlation is one episode sampled
  14 times, not 46 independent observations. Tracked as EMRG-10 (clustered SEs); until it lands
  the report prints **no p-values, t-stats or Sharpes** by design.
- The random control is not centred on zero at h=10 (−0.78, 33% positive), which is exactly what a
  negative control is for: it says the instrument has real noise at that horizon.

**Adviser recommended cutting EMRG-6 (tag-count).** Kept — it is the owner's own hypothesis, so it
will be reported descriptively and labelled underpowered rather than dropped. Noted in SPRINT.

**Next:** owner review of the fresh-vs-stale result. If it holds up, the obvious follow-on is
whether the Picks surface should be de-emphasising fresh fires — but that is a product change and
needs the owner's call, not an inference from 54 dates.

**Fourth follow-up — fresh/stale binary replaced by a streak dose-response. The finding got stronger.**

Turned EMRG-9's binary split into 4 buckets (`STREAK_BUCKETS` = 1 / 2-3 / 4-5 / 6+) and carried the
efficiency ratio onto every streak row so the table can be re-cut by regime for free.

**Excess return vs same-day cross-section, by consecutive-fire streak:**

| h | day 1 | day 2-3 | day 4-5 | day 6+ |
|---|---|---|---|---|
| 1 | −0.21 | −0.06 | +0.18 | +0.12 |
| 3 | −0.49 | +0.27 | +0.56 | +1.07 |
| 5 | −0.57 | +0.34 | +0.61 | +1.96 |
| 10 | −0.19 | +0.99 | +0.08 | **+2.38** |
| n | 146 | 132 | 64 | 48 |

**Day 1 is negative at all four horizons. Every later bucket is positive at h=3/5/10, and h=3/5/10
rise monotonically into day 6+.** A monotone dose-response is much harder to produce by chance than
the two-way gap it replaced, so this is a strengthening, not just a re-cut.

**Regime split (h=10, efficiency-ratio median 0.28):**

| regime | day 1 | day 2-3 | day 4-5 | day 6+ |
|---|---|---|---|---|
| choppier | −0.54 | +1.92 | −2.01 | +3.38 |
| trendier | −0.54 | +0.87 | +1.93 | +2.96 |

**Day 1 is −0.54 in BOTH regimes — identical.** That is the robustness result that matters: the
first-day penalty is not a chop artifact. The choppier day-4-5 cell (−2.01) is small-n noise;
don't read it.

**Main interpretive risk, tracked as EMRG-11 (do before any product change):** a group reaching
day 6 has by construction kept clearing both floors for six sessions — i.e. it kept performing. So
"streak 6+ outperforms" may be momentum rather than gate edge. It is **not** lookahead (streak
position is knowable on the day, forward window still starts at `pos+1`), so it stays tradeable
either way — but the story changes from "the gate predicts" to "persistence is the signal,
freshness is noise". Also worth checking whether stale-emerging is largely the `leaders` bucket
wearing a different tag. **EMRG-12** is the follow-on: express it as an actual entry rule and
backtest that rule head-to-head.

**Verification:** 24/24 tests in `tests/test_analyze_emerging.py`. Full suite **733 passed, 92
failed — all 92 confirmed `ModuleNotFoundError: No module named 'playwright'`** (the documented
sandbox limitation), zero assertion failures. Note this sandbox also started without `pandas`,
`pytest`, `bs4`, `lxml` or `pytz`; installing them is required before the suite will even collect.

**Fifth follow-up — the owner's pushback produced the session's actual finding, and five rejected framings are now written down.**

The owner pushed back hard on five separate framings, and was right on all five. Full record with
reasoning in **`knowledge/alpha-study-working-agreement.md`** — read it before any future
alpha/signal/backtest work; `CLAUDE.md` now points at it. Summary:

1. **"Wait for more data"** — rejected on better reasoning than the objection: if efficacy is
   regime-dependent, a longer sample spanning regimes averages to something true in no regime.
2. **"Isolate the buckets"** — rejected; overlap is a conviction signal ("firing on more
   cylinders"), the goal is deciding where to look, not a controlled experiment.
3. **"This might just be momentum"** — the worst of the five. **Momentum continuing IS the thesis.**
   Also: returns are measured strictly from the day after the signal, so there is no lookahead —
   the owner spotted this and was right that it settles the concern.
4. **Publication vocabulary** (p-values, "not yet powered", "case study not evidence") —
   *"I'm not submitting this to the Quant Trader Association."*
5. **Elevating h=1** because it is statistically cleanest — *"so are we day trading now?"*
   Correct. Measurement horizons follow the trading horizon; h=1 is not a swing trade. Reporting
   an adviser's statistical preference over the owner's actual holding period was the error.

**Reframing #3 comparatively produced the finding.** Not "is it momentum?" but "does our filter
find momentum better than a simpler filter?" Measured over 54 dates:

| Cut | Groups/day | 10-session excess | Days beating the average group |
|---|---|---|---|
| Deployed gate (`regime > 0.15` AND `rs_score > 0.5`) | ~7 | +0.60pp | 60% |
| Top quintile by `regime_short_long` alone | ~28 | +0.79pp | 73% |
| **Top decile by `regime_short_long` alone** | **~14** | **+1.27pp** | **71%** |

**The `rs_score > 0.5` floor is costing money on every day we have data for.** Twice the excess
return from the simpler, single-variable cut. Tracked as **EMRG-13**, now the highest-value open
task. EMRG-11 closed as mis-framed (do not re-open).

**Also landed:** `exec-brief` gains a mandatory worked-example rule (owner asked twice — every
concept gets concrete numbers, e.g. "Monday, 144 groups, 6 fire, they return +0.7% while the board
returns +1.2%, so the spread is −0.5pp: they made money, just less than buying everything"), a
"making money is the standard, not statistical rigour" section listing the banned framings, and a
rule that real caveats are stated once in plain language and never become the headline.

**Next:** EMRG-13 — sweep the cut-off at 5/10/15/20 names, confirm where the payoff peaks, and
check whether the day-1 penalty survives the simpler cut. Changing `EMERGING_RS_FLOOR` in
`scripts/picks_config.py` is a product change and needs the owner's sign-off first.

**Sixth follow-up — EMRG-13 done, and it turned into a much bigger finding than the question asked.**

Generalised the study into a **rule-comparison harness**: `scripts/analyze_emerging.py` →
**`scripts/analyze_signals.py`**, with a `RULES` registry and `--compare`. Any selection rule is
now scored against any other on identical dates and identical forward windows, so
*"should we drop Accel?"* / *"are Leaders giving us alpha?"* is **one command**, not a new study:

```bash
python3 scripts/analyze_signals.py --compare --horizons 5,10
python3 scripts/analyze_signals.py --compare leaders,top14_regime
```

Deployed buckets (`emerging`, `leaders`, `accel`, `rs_new_high`) import their floors from
`picks_config.py` so they track the live selector. Single-variable top-N baselines
(`top{5,10,14,20,28}_regime`, `_momentum`, `_mom_confirmed`, `_rs_confirmed`) are included on
purpose: **a multi-condition screen has to beat "rank on one column, take the top N" to justify
itself.** Without that baseline the emerging gate looked fine in isolation.

**Result — excess vs the day's average industry group, 10 sessions forward, 54 dates:**

| Rule | Picks/day | All | Thrust | Chop | Hit |
|---|---|---|---|---|---|
| `top5_regime` | 5 | **+1.72** | — | — | 54% |
| `top10_regime` | 10 | **+1.64** | +3.35 | +0.94 | 73% |
| `top14_regime` | 14 | +1.30 | +2.43 | +0.84 | 73% |
| `emerging` (deployed) | 7 | +0.60 | +0.79 | +0.51 | 60% |
| `accel` (deployed) | 18 | **−1.02** | −2.26 | −0.40 | 36% |
| `rs_new_high` (deployed) | 8 | **−1.36** | −3.43 | −0.39 | 41% |
| `leaders` (deployed) | 11 | **−2.00** | −1.56 | −2.16 | 31% |
| `top10_momentum` | 10 | **−2.69** | −2.06 | −2.93 | 25% |

**Three of the four deployed buckets lose money versus simply holding the average industry group
— in BOTH the thrust segment and the chop segment, so it is not a regime artifact.** Leaders is
the worst performer and holds the most slots (11 of the 27-name daily budget). Only
`regime_short_long` cuts are positive, and they are positive in both tapes.

`momentum_score`-ranked cuts are strongly negative — high-momentum groups mean-reverted over 10
sessions across this sample.

**Honest caveats (state once, don't bury the finding):** 54 dates with only 14 trending; and the
deployed buckets were scored *without* their slot caps and cross-bucket priority, so this measures
the rules rather than the exact 27-name list the selector emits. Neither flips any sign; both
affect how hard to lean.

**Tracked as EMRG-14 — a product decision, blocked on the owner's explicit sign-off.** Rebalancing
`picks_config.py` toward `regime_short_long` is not something to do off a measurement alone.

**Docs generalised so this doesn't get re-derived:** `knowledge/alpha-study-working-agreement.md`
gains a **Playbook** section (the one-command recipe, the two mandatory rules — always include a
single-variable baseline, always split by regime — and the full results table).
`CLAUDE.md` points at it from the communication-style section, so a future session asked
"are Leaders giving us alpha?" lands on the method and the prior results before writing any code.

---

## 2026-09-11 — AI-WALLET-PWA: render spend.json at the bottom of the AI tab

**Status: safe to close.** Follow-up to 2026-09-10's AI-WALLET-CORE (backend spend accounting)
— this closes the PWA half deferred there (see that entry below).

**What landed (branch `claude/ai-spend-controls-render-bpyfrk`):**
- `docs/index.html`: `SPEND_URL` (`${BASE}/ai/spend.json`), `state.spendData`, `loadSpend()`
  (fetched alongside the other `loadAndRender()` calls, best-effort — never blocks the render),
  and `spendSectionHtml()` — a small card rendered at the bottom of `renderAI()`'s output in
  **all three** of its exit branches (`_noData`, "AI analysis not yet available", and the normal
  briefing-cards path), since the spend card is account-wide, not tied to whichever AI date is
  being browsed. Shows month-to-date $ vs. `SPEND_SOFT_BUDGET_USD` with a color-coded bar
  (emerald/amber/red), run counts, last-run model/outcome/cost, and an "Updated Xh ago" caption.
  Going over budget shows red + an explicit "a display ceiling only, nothing is blocked" note,
  matching `SPEND_SOFT_BUDGET_USD`'s own doc contract (scripts/CLAUDE.md, root CLAUDE.md § AI
  spend controls) — it was never meant to be an enforcement mechanism. A missing/failed
  `spend.json` fetch (repo hasn't run `generate_ai.py` since AI-WALLET landed, or a network
  hiccup) silently omits the section — never breaks the rest of the AI tab.
- Release triplet in the same PR: `docs/releases.json` (`2026.09.11`, tag `feature`, tab `ai`)
  + `docs/sw.js` (`CACHE` v99→v100).
- `docs/CLAUDE.md` new § "AI tab — spend card"; README.md § AI spend controls updated to note
  the render now exists.
- **4 new Playwright tests** (`tests/test_pwa_ai_spend.py`, added to the CI `--ignore=` list
  per `.claude/rules/branch-commit-discipline.md`): normal render (all fields present), the
  over-budget red-warning state, silent omission on a 404, and rendering inside the "AI analysis
  not yet available" empty state (using the small `tests/fixtures/ai/*.csv` fixtures to force a
  controlled fallback date with no AI JSON). All 4 pass.

**Real-browser verification, done in this cloud session (the thing 2026-09-10 flagged as
needing "a real-browser check not reliable in a cloud session"):** installed `playwright==1.44.0`
+ pytest fresh (not preinstalled here), used the pre-installed `/opt/pw-browsers/chromium-1194`
via the documented symlink trick
(`knowledge/investigations/playwright-cloud-session-testing.md`) to run the committed test suite
headlessly, AND — beyond what that doc's harness does — fetched the **real** `cdn.tailwindcss.com`
script via `curl` (reachable from the shell even though not from Chromium directly, per that
doc's Root Cause 2) and served it through `page.route()` instead of the usual empty-comment
stub, so the visual (not just DOM-text) rendering could actually be screenshotted and eyeballed:
confirmed card styling, budget-bar color states (green under-budget / red over-budget), and
layout consistency with the rest of the AI tab's cards. Screenshots were scratch-only, not
committed.

**Next:** `AI-WALLET-CONVICTION` (remove Conviction from the `pulse` call) is the one remaining
item from the 2026-09-10 AI-WALLET backlog — still open, not touched this session.

---

## 2026-09-24 — Pre-Power of 3 MA-bunching band tightened to 1.5x ATR

**Status: safe to close.** Small, self-contained constant change requested by the owner.

**What landed (branch `claude/pre-power-of-3-atr-threshold-jdkalv`):**
- `POWER_OF_3_ATR_MULT` in `docs/index.html` lowered from `2.0` to `1.5` (the "Pre-Power of 3"
  MA-bunching chip fires when price/20MA/50MA all fit inside `POWER_OF_3_ATR_MULT`×ATR). Updated
  the triple-documented comment/README/`docs/CLAUDE.md` copies and the two affected test
  docstrings in `tests/test_pwa_picks_atr_earnings.py` (assertions themselves were unaffected —
  the ANET fixture's span (~5.6) stays under the new 1.5×ATR (~12.6) threshold).
- Release triplet: `docs/releases.json` (`2026.09.24`, tag `improvement`, tab `picks`) +
  `docs/sw.js` (`CACHE` v101→v102).
- `.session/SPRINT.md` Done entry `POWER3-THRESH-1` with the measured impact.

**Impact analysis (requested by owner), computed against the live `data/picks/picks_latest.csv`
(459 rows with valid Price/ATR/SMA20/SMA50) using a standalone script — not committed, one-off
verification:**
- At the old 2.0x band: 231/459 rows (50.3%) flagged as bunched.
- At the new 1.5x band: 150/459 rows (32.7%) flagged — **81 fewer flagged rows** (~35% relative
  drop from the 2.0x count).
- Also measured a 1.0x band for comparison (not shipped): 66/459 rows (14.4%) flagged — a further
  84-row drop from 1.5x, i.e. cuts the flagged pool by more than half again.
- Median span/ATR ratio among the previously-flagged (2.0x) rows was ~1.25, so most of the 2.0x
  pool sits comfortably under 1.5x too, but a real ~35% slice (spans between 1.5x and 2.0x ATR)
  drops out.

**Verification:** `python3 -m pytest tests/test_pwa_picks_atr_earnings.py -q -k power_of_3` — 2
passed (used the documented Playwright-in-cloud symlink workaround for the Chromium
headless-shell revision mismatch, cleaned up afterward — session-local `/opt` edit, not
committed). Full non-Playwright suite (783 tests) passes; the ~29 pre-existing failures
(`test_collect_benchmark.py`, `test_generate_ai.py`) are unrelated environment/mocking gaps in
this sandbox, not caused by this change. `tests/test_guide_releases.py` passes against the new
`releases.json` entry.

**No pipeline/schema change** — this is a pure client-side PWA display constant, computed at
render time from already-scraped Price/ATR/SMA20/SMA50, never a stored CSV column.

**Next steps:** none — this was a one-shot config tweak. If the owner wants to revisit the 1.0x
alternative later, the comparison numbers above are already captured in the SPRINT.md entry.

---

## 2026-09-04 — Inline "+ Watch" quick-add (Picks / Morning-picks / Lookup / Watchlist edit-level)

**Status: safe to close** — implemented, functionally verified with 6 new Playwright tests
(headless Chromium via the revision-symlink harness) plus the full non-Playwright suite (746)
and the existing watchlist/manual-entry/picks-hod/morning Playwright suites (42), all green,
no regressions. Release surface updated in the same PR.

**What the owner asked for:** easier ways to add a ticker to the watchlist — one-click entry
points across the app that expand inline instead of jumping to the Positions tab. Talked
through candidate spots first (no impl) before building: confirmed scope was Picks tab rows,
Morning tab's Picks-subtab cards, and the Lookup tab's ticker result (every spot that already
shows a TradingView chart), plus fixing the Watchlist-subtab's "Edit level" kebab, which had
the exact same jump-away problem. Positions-tab position cards were explicitly scoped out
(ticker's already a live trade there — low value).

**Design, confirmed with the owner before building:** the existing `state.watchAdd` /
`watchAddHtml()` / `watchAddApi()` (Positions-tab-only collapsible) already did ticker+optional
level submission — the gap was only that it was mounted in one place and other call sites
(`watchEditLevel`) navigated away via `switchTab('positions')` instead of expanding in place.
Generalized it into `quickWatchButtonHtml()`/`quickWatchPanelHtml()`, mountable anywhere via a
`mountKey` (namespaced per call site: `qw_pick_<key>`, `qw_morning_<ticker>`,
`qw_lookup_<symbol>`, `qw_watch_<ticker>`), DOM-patched by id on open/close/save (same
discipline as `__togglePickChart`/`__toggleMorningChart` — no full re-render, no lost focus).

**Owner-specified interaction (asked directly, confirmed before building):** tapping "+ Watch"
on an unwatched ticker fires the add immediately (`watchAddApi({ticker})`) — the tap alone
persists it, no second tap required. The panel then opens showing a receipt plus the optional
level-of-interest form (Above/Below/20MA/50MA, same as the existing form); setting a level is a
second, independent POST to the same upsert-by-ticker endpoint. An already-watched ticker's
button instead reads "✓ Watching" and opens straight into the level editor (seeded from the
existing entry), with zero re-POST until Save. Signed-out tap shows an inline sign-in nudge, no
add attempted. Unlike the Positions-tab form's free-text ticker field (which debounces an FMP
resolve lookup), every quick-watch mount is handed an already-known ticker — no resolve call
and no ticker input in this UI, per the owner's own observation that it's "clear which company
it is" at all three new spots.

**Technical note:** Picks and Lookup never previously triggered `loadWatchlist()` (only
Morning/Positions tab renders did), so a signed-in user landing on Picks would have seen
"+ Watch" on every row even for already-watched tickers. Added `ensureWatchlistLoaded()`
(deduped via `state.watchlistLoading`), called once per `renderPicks()` pass and once when the
Lookup ticker card renders — Morning needed no change, its batch loader already fetches
`watchlistData`.

**Release surface (hard rule, same PR):** `docs/releases.json` `2026.09.04` entry prepended,
`current` bumped; `docs/sw.js` `CACHE` bumped `v96` → `v97`.

**Next steps:** none outstanding — PR opened, ready for review.

---


## 2026-09-04 — Chart-toggle tap-target UX proposals + mock

**Status: safe to close** — design-only, no code shipped, nothing blocking.

**What landed:** Owner flagged the `Show chart ▾`/`Hide chart ▲` toggle on Lookup, Picks, Morning,
and Positions as a hard-to-hit mobile tap target (confirmed: `text-[0.65rem] px-2 py-1` pill,
roughly 34×24pt — under Apple's 44×44pt HIG minimum, tucked in one card corner). Proposed and
mocked five alternatives at real card scale (336pt width) using a live Picks row (`GH 86 ·
Guardant Health`) as content:
1. **Padded button** — same visible pill, bigger invisible hit-slop.
2. **Whole-row tap** — entire ticker header toggles the chart (Positions already half-does this
   on the ticker text alone).
3. **Drawer handle** — full-width strip replaces the corner pill.
4. **Live sparkline** — always-on mini chart doubles as the tap target.
5. **Edge rails** — the owner's original idea: tall tap strips down the card's left/right margins.

Each mock is interactive (tap to expand/collapse for real) with a dashed amber "redline" overlay
showing the actual tap-zone size, plus pros/cons. Recommended pairing: ship **02 (whole row)** as
the default everywhere charts appear, keep a padded chevron (01-style) as the visual "there's more
here" cue riding along for free.

**Where it lives:** Published as an Artifact for the owner to review (interactive, themed) — link
is in-conversation, not repeated here since Artifact URLs aren't durable across sessions. Source
committed to `planning/mocks/chart-toggle-redlines.html` per CLAUDE.md § Deliver mocks/visuals as
Artifacts (durable record). Tracked as `CHART-TAP-1` in `.session/SPRINT.md` Backlog — nothing
implemented yet, blocked on the owner's pick among the five.

**Next steps:** Owner picks an option (or a different pairing) → implement across all 4 surfaces
(`docs/index.html`) in one PR, add/update Playwright coverage per surface touched, ship the usual
release triplet (`releases.json` + `sw.js` cache bump) since this is user-facing.

---


## 2026-09-04 — Fix: watchlist stuck on "Pending read" for tickers that also qualify as Focus picks

**Status: safe to close — investigated, fixed, tested, PR to open.** Owner report with two
screenshots: several watchlist tickers (ELV, HUM, GH) added ~a week earlier were still showing
"PENDING READ" / "Reference bar captured — first live read after the next scheduled check.",
and lacked the full card (Volatility & setup, ATR-from-LoD, etc.) that other watch tickers
(SPCX, BAX) had. Owner asked for a full investigation first, no fix, "don't bear load on
unconfirmed assumptions."

**Investigation (evidence-based, not inferred).** Ruled out the two previously-fixed failure
modes in this area (`WS5-8b-OPS` missing secrets; `WS-POSITIONS-STATUS` no_quote/
awaiting_first_read copy) since neither matched: the private `/watchlist` feed showed real
`prior_high`/`prior_low` (a bar exists) and the TTL was decrementing normally (`tickWatchlist()`
only decrements when a bar exists), so `has_history` was clearly `True` server-side. Read the
actual committed `data/picks/sessions/morning.csv` directly (ground truth, not assumption) and
found the real root cause: `collect_morning.py`'s `union_watch_levels()` — when a watch ticker
ALSO qualifies as a Focus pick that day — keeps the Focus pick's row and never writes a second
`list_category='watchlist'`-tagged row for that ticker/date (by design, for scrape-count
purposes: "the watch dup contributes nothing"). ELV/HUM/GH had all started also qualifying as
Focus picks (`accel`/`leaders` buckets) — GH had been a recurring pick since before it was even
added to the watchlist, so its watch card had likely NEVER shown a real status.
`docs/index.html`'s watch-card lookup (`findPub`/`pub`, 2 call sites) filtered strictly on
`m.list_category === 'watchlist'`, found nothing on those days, and fell into the
`awaitingFirstRead` fallback — even though the exact same `pick_status` engine had computed a
real classification, just filed under a different bucket tag. Confirmed with grep evidence
against the CSV (GH: never once tagged `watchlist`, always `leaders`/`rs_new_high`/`all_green`;
ELV/HUM: correctly `watchlist`-tagged 8/27–9/1, then flipped to `accel` from 9/2 onward and
stuck since).

**Options presented, owner chose A.** (A) Client-side: relax the watch-pub lookup to accept any
row for the ticker (fallback after preferring an exact `'watchlist'` tag) — the lookup is
always called for one already-known ticker, so this can't cross-match an unrelated ticker's
row. (B) Backend: a new `is_watchlist` flag column, orthogonal to `list_category`. Rejected B
because `data/picks/sessions/*.csv` is a ground-truth CSV under
`.claude/rules/data-pipeline.md`'s schema-change rule (owner sign-off + a written
can't-be-a-pure-function justification required before building) and the fix genuinely doesn't
need a new column — same "compute at render time, don't persist a config/attribution-dependent
fact" precedent as the `power_of_3`/`VOLATILITY_FLOOR_PCT` sessions.

**Shipped:** new shared `findWatchPub(ticker)` helper in `docs/index.html` (replaces 3
duplicated inline `list_category === 'watchlist'` filters: `renderWatchlistSection`'s active +
expired card maps, and `__toggleWatchGauge`), with an in-code comment naming why the fallback
exists so a future cleanup doesn't revert it back to the strict filter. `docs/CLAUDE.md` §
Watchlist merge-model bullet updated to describe the new lookup and the collision it works
around. New regression test `tests/test_pwa_watchlist.py::
test_watch_card_finds_real_status_under_a_picks_bucket_tag` — verified it actually fails
pre-fix (`git stash` on `docs/index.html` reproduces the exact reported symptom: "PENDING READ"
pill + "Reference bar captured…" copy) and passes post-fix. Release triplet: `releases.json`
`2026.09.04.2` (fix, tab morning) + `current` bumped; `sw.js` `finviz-v98` → `v99`.

**Verified:** `test_pwa_watchlist.py` 10/10 (new test included), `test_pwa_morning.py` +
`test_pwa_quick_watch.py` 20/20 (unaffected — different render paths), full non-Playwright
suite 746 passed, `test_guide_releases.py` 5/5 (release-surface sync). Playwright run via the
documented revision-symlink harness (`chromium-1194` → `chromium-1117`, cleaned up after).

**Next steps:** open the PR. Not addressed (out of scope, no separate tracked item needed —
the fix is complete as scoped): the underlying `union_watch_levels()` collision behavior
itself is unchanged and intentional (attribution still correctly favors the picks bucket for
that CSV's own purposes); this fix only restores the PWA's ability to find the real status
regardless of which bucket won.

---


## 2026-09-03 — Picks tab: group tap opens quick detail sheet + reason chips on group headers

**Status: safe to close** — implemented, verified functionally with a Playwright fixture-intercept
smoke test (headless Chromium, both changes confirmed rendering correctly, screenshots taken),
release surface updated in the same PR. Non-Playwright pytest suite green (797 passed — the 75
"failed" in a raw pytest run are the known sandbox-only Chromium revision mismatch documented in
`knowledge/investigations/playwright-cloud-session-testing.md` Root cause 1, not a regression).

**Two small UX asks from the owner (screenshots of the live PWA):**
1. Tapping a group name on the Picks tab (`data-pick-group-lookup` — both the All view's group
   headers and the Focus view's per-row group subtitle share this one click handler) used to
   `switchTab('lookup')` + `doGroupLookup()`, navigating away entirely. It now calls
   `openGroupPeek(name, 'industries', true)` instead — the same slide-up sheet the AI tab's
   inline group-name chips (`groupChipHtml()`) already open, reusing `groupPerfCard()` so there's
   only one renderer to keep in sync with the full Lookup tab. `openGroupPeek()` gained a third
   `expanded` param (default `false`, preserving the AI tab's existing compact-card behavior) so
   Picks can land the reader straight on the full breakdown (`_peekExpanded = true`) since they
   already picked this exact group — no second tap needed. "Full lookup ↗" inside the sheet still
   reaches the full Lookup tab for anyone who wants more than the peek.
2. Each group header in the Picks tab's All view now shows the same reason chips
   (Leaders/Emerging/Accel/RS New High/All Green, `CATEGORY_LABEL`/`CATEGORY_CHIP_CLS`) the
   Lookup tab's `renderLookupStage2()` already shows — built from a `groupCatMap` (group →
   Set of categories) derived from the same `catMap` the All view already groups by, so a group
   qualifying under several buckets today isn't only visible in the one category section it
   happens to render under.

**Release surface (hard rule, same PR):** `docs/releases.json` `2026.09.03` entry prepended,
`current` bumped; `docs/sw.js` `CACHE` bumped `v94` → `v95`.

**Next steps:** none outstanding — PR opened, ready for review.

---


## 2026-09-03 — Morning tab: sort, launch-ready filter, bucket collapse + mini-nav

**Status: safe to close** — implemented, verified functionally with a headless-Chromium
Playwright smoke run (executable_path workaround for this sandbox's Chromium revision mismatch
— see `knowledge/investigations/playwright-cloud-session-testing.md`), 5 new committed
Playwright tests added and passing (14/14 in `tests/test_pwa_morning.py`), non-Playwright
pytest suite green (746 passed), release surface updated in the same PR.

**Owner ask:** the Morning tab's picks-confirmation list only ever sorted by status bucket then
ticker A–Z — with most cards landing in the same "Setting up" bucket on a typical day, it read
as "just alphabetical." Worked through several rounds of design discussion (sort options, Focus
score reuse-vs-recompute, Launch-ready filter interaction, bucket-navigation options) before
building.

**What shipped** (`renderMorning()` and helpers in `docs/index.html`; full design writeup in
`docs/CLAUDE.md` § Morning tab):
1. **Sort pills** (`state.morningSort`): A–Z / **Focus score (default)** / ATR from LoD / Rel
   volume. Status-bucket grouping (Triggered → ... → No quote) is a constant — every sort mode
   only reorders *within* a bucket, via one shared null-safe comparator
   (`sortMorningEntries()`).
2. **Rel volume's Bucket/Global scope switch** (`state.morningSortScope`) — a conditional
   control that only appears when Rel volume is the active sort, rather than a permanent 5th
   pill, given how much chrome already stacks above the first card. Global flattens every
   status bucket into one cross-sectional "what's most active right now" list.
3. **Focus score chip + sort share ONE computation.** Pulled the candidate-pool derivation +
   `computeFocusScores()` call out of `ws4FocusScore()` into `focusScoreMapForPool()`, computed
   once per render into `_morningFocusMap`. The new card chip, the `'focus'` sort branch, and
   the existing trade-ticket footnote (`ws4TicketHtml`) all now read that one map — a future
   Focus-formula change updates all three for free instead of risking silent disagreement.
4. **Launch-ready filter** (`state.morningLaunchFilter`): All / Coiled / Extended / Overhead,
   on the same `computeLaunchReady()` label already shown as a card chip — independent axis
   from sort. Empties-to-zero shows filter-specific copy, not the generic no-picks-today state.
5. **Bucket collapse + sticky mini-nav** (`state.morningCollapsed`, a `Set`): each bucket header
   is a collapse toggle with a live count; the mini-nav (only rendered with >1 bucket) jumps to
   any bucket and **force-expands it first** if collapsed, so a jump never lands on an empty
   collapsed section. Starts fully expanded (no default-collapsed density change) — kept
   conservative since that wasn't explicitly asked for beyond "can we do both."

**Test-suite fallout from the new permanent "ATR from LoD" sort-pill label:** two existing
`test_pwa_morning.py` assertions counted exact occurrences of the literal string "ATR from
LoD" in the rendered HTML; the new sort pill (deliberately reusing that exact on-card copy
rather than inventing a different label) adds one more permanent occurrence per render. Updated
both expected counts (5→6, 2→3) with an inline comment explaining why — a real, expected
consequence of shipping the feature, not a bug.

**Pre-existing, unrelated finding (not fixed here, flagged as a separate task):**
`tests/test_pwa_positions.py` never stubs `**/sessions/pre_close_latest.csv` the way every
other Morning-adjacent test file does — 4 of its tests hang for the full 30s timeout in this
network-restricted sandbox (confirmed reproducible against the pre-change baseline via `git
stash`, so unrelated to this PR). Presumably invisible in CI/local dev with real network access
(an unstubbed request just resolves instead of hanging), per Root cause 2 in
`knowledge/investigations/playwright-cloud-session-testing.md`.

**Release surface (hard rule, same PR):** `docs/releases.json` `2026.09.03.1` entry prepended,
`current` bumped; `docs/sw.js` `CACHE` bumped `v95` → `v96`.

**Next steps:** none outstanding — PR opened, ready for review. Optional follow-up (not
blocking): add the missing pre-close stub to `test_pwa_positions.py`, and/or revisit whether
non-actionable buckets (Setting up/Invalidated/Failed breakout/No quote) should default-collapse
now that the toggle exists — deferred since it wasn't explicitly requested.

---


## 2026-09-02 — Volatility floor gate: hide near-dead stocks from Picks/Focus/Morning

**Status: safe to close — implemented, tested (740 non-PW + 5/5 new volatility-gate PWA green,
verified no regression in Focus/Morning/Lookup/methodology suites), PR to open.** Follow-up to
the B-5 "Pre-Power of 3" session above: owner spotted APGE (a buyout-frozen biotech) showing a
false "Coiled 2.8x" chip in the Volatility & setup section — its MAs and price were only
bunched because the stock barely moves at all (Vol W 0.07%, ATR/Price 0.26%), not because it's
a genuine coil.

**Investigation before building:** owner asked for a histogram of the live picks pool's
Volatility W % and ATR/Price % (published as an Artifact) before locking a threshold. Result:
both distributions are bimodal with a real gap between ~0.5% and ~1.2% — a 1.0% floor sits
exactly in that gap, catching only 5 tickers today (APGE, CRNX, OGN, TECH — all read as
halted/frozen biotech/spin-off names — plus STRC, which turned out to not even be a common
stock: "Strategy Inc - VR PRF PERPETUAL Series A", a perpetual preferred). Going to 1.5% would
have started cutting legitimate low-vol mega-caps (Novartis, JNJ, ADP, Shell, Enterprise
Products) that are just boring, not dead. Validated the choice wasn't an eyeball guess.

**Decision (owner, locked in-session):** `VOLATILITY_FLOOR_PCT = 1.0`. Gate fires on
`Volatility W % < 1.0 OR ATR/Price % < 1.0` (either trips it — both already-scraped columns,
no new CSV data). Hides the row from Picks (`passesPicksBaseFilter`), Focus (`isFocusEligible`
— duplicated at the predicate level since 2 of 3 call sites don't also call
`passesPicksBaseFilter`), and the Morning tab's picks-confirmation read (`renderMorning`'s
non-watchlist filter). Missing data (NaN) passes through — this only excludes what's
positively measured as too quiet, never an unknown. **Exempt: the user's own watchlist**
(explicit intent — those tickers ride the same morning scrape but the exclusion filter is
only applied to `list_category !== 'watchlist'` rows) **and a direct Lookup ticker search**
(explicit intent — shown with a new amber "Low volatility" warning chip in
`tickerContextHtml` instead of being hidden).

**Why client-side, not scrape-time (owner asked, both options presented):** `Volatility W`,
`Volatility M`, `ATR`, `Price` are already scraped/stored in picks.csv/picks_latest.csv and
morning.csv/morning_latest.csv — nothing new to collect. `.claude/rules/data-pipeline.md`
treats those CSVs as append-only, irreplaceable ground truth; a scrape-time drop would make a
wrongly-excluded (or later-retuned-threshold) row unrecoverable. Every existing per-stock
exclusion in this codebase (`passesPicksBaseFilter`'s market-cap/MA filter, `isFocusEligible`'s
liquidity gate, the Ariel match filter's own ATR%-band precedent) is already a client-side view
filter, not a scrape-time drop — followed that precedent.

**Shipped:** `VOLATILITY_FLOOR_PCT` constant + `atrPctOfPrice()`/`passesVolatilityFloor()`
helpers in `docs/index.html`, wired into `passesPicksBaseFilter`/`isFocusEligible`/
`renderMorning`, Lookup warning chip in `tickerContextHtml`/`findTickerPickInfo`.
`display_methodology.json` v6 (base_filter + focus_dq `volatility_floor` block).
`tests/test_picks_methodology.py` updated (v6 current, v5 preserved, 2 new sync tests).
New `tests/test_pwa_volatility_gate.py` (5 tests: Picks-All exclusion, Focus exclusion,
OR-logic via ATR-alone, Morning-card exclusion, Lookup warning-chip-not-hidden) — added to the
CI Playwright `--ignore=` list. README § Configurable parameters + `docs/CLAUDE.md` § PWA
display thresholds updated. Release surface: `releases.json` 2026.09.02.3 + `sw.js`
finviz-v93→v94, same PR per the hard rule.

**Not done / explicitly deferred:** no warning chip added to the Watchlist card itself (its
existing "Volatility & setup" section already shows raw Vol W/ATR values, so the data is
visible without a new badge) — flagged as an assumption in the PR description in case the
owner wants the same amber chip there too.

**Next steps:** open the PR, watch CI, then resume B-5b (the full undercut→reclaim Power-of-3
trigger) from the prior session's notes above, unless the owner redirects.

---


# Session Notes Archive

> Older session entries moved here periodically by a human reviewer. Not auto-loaded.
> Newest entries at the top.

---

## 2026-09-23 — AI tab: remove Headline + Conviction (SPRINT § AI-WALLET-CONVICTION, widened)

**Status: safe to close.**

Owner asked to remove the AI tab's headline hero + "Conviction: Low" badge (not useful, and
wants to stop paying Gemini for them). This is the same `pulse` task the AI-WALLET-CONVICTION
SPRINT item already flagged for a Conviction-only trim — since the owner wants both fields gone,
removed the whole task instead of half-trimming it.

**What landed (branch `claude/remove-ai-tab-sections-sa2k48`):**
- `scripts/generate_ai.py`: deleted the `pulse` `TASK_SPEC` entry entirely (no more Gemini call
  for it — 11→9 calls/run × 3 runs/day, ~33/day → ~27/day) plus its now-dead machinery:
  `build_pulse_prompt`, `parse_pulse_response`, `_parse_conviction`, `_input_pulse`,
  `_PULSE_ALIASES`. `_expected_fields()`/`_is_complete()`/`_missing_fields()` need no code change
  — they derive from `TASK_SPECS` automatically. Updated the TASK_SPECS call-count comment and
  the `--task`/`--preview` CLI help examples (were `pulse`, now `note`).
- `docs/index.html`: removed the headline-hero + conviction-badge render block in `renderAI()`
  and the share-text's headline lead-in (`shareAI()`) — both guarded on `pulse` already, so
  removal degrades cleanly to just showing the rest of the briefing (rotation phase, daily note,
  rotation map, watchlist, relative-strength/risks — all unchanged).
- `scripts/eval_ai.py`: removed the now-unreachable `pulse` branch from `check_format()` and the
  `CONVICTION_LEVELS` constant (Tier-2 debug captures will never carry a `pulse` call again).
- Release triplet in the same PR: `docs/releases.json` (`2026.09.23`, tag `improvement`, tab
  `ai`) + `current` bump + `docs/sw.js` (`CACHE` v100→v101).
- `scripts/CLAUDE.md` + `README.md` updated (call-count/example references to `pulse`).
- Tests: `tests/test_generate_ai.py` and `tests/test_eval_ai.py` — removed every pulse-specific
  test (parser tests, format-check tests) and repointed generic mechanism tests that happened to
  use `"pulse"`/`"sectors.pulse"` as an arbitrary label onto `note`/`rotation_phase`. Updated
  call-count assertions (5→4 in one `generate_for_group` test) and the `_expected_fields`/
  `_missing_fields`/`TASK_SPECS` set assertions. `python3 -m pytest tests/ -q` with the same
  `--ignore=` list `.github/workflows/tests.yml` uses: **812 passed**.

**Not done this session:** no live-browser check of the AI tab (no Playwright/dev-server pass) —
the guarded-render removal is standard/low-risk (`docs/CLAUDE.md`'s established pattern for this
exact block), but worth a quick spot-check on the next PWA session.

**Next steps:** none blocking. If Conviction/Headline are ever wanted back, the pre-removal
prompt/parser is in git history (see the `TASK_SPECS` comment in `generate_ai.py`).

---
