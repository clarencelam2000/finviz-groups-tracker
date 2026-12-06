# Session Notes

> **Future Claude:** read this immediately at session start. Summarize the current state for the user before doing anything else.
>
> **Format:** Append a new `---` delimited block per session. Header = date + workstream description. Keep the last 4 sessions here; a human will periodically move older entries to `.session/archive/session-notes-archive.md`. Do NOT replace existing entries — append only.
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

## 2026-12-05 — ATRP review, sensitivity study, facts-only display + owner rules

**Status:** new PR open (supersedes #457, which was closed unmerged so the chip version can't ship). Safe to close once it merges.

**Owner directives recorded (CLAUDE.md § Session continuity + new AGENTS.md):**
- *Don't ask questions the owner doesn't need to answer.* Mechanics (branch, PR shape, layout) are ours to decide: pick the side-effect-free option and say so in one line. Also added to the `restate-intent` skill.
- *The app shows facts, not advice or preliminary conclusions.* No sizing/stop/entry advice in UI copy; study results stay in `knowledge/`.

**Landed (this PR, on top of #457's commits):**
- PWA: removed the 1.2× "Wide-range regime · size down" chip, `ATRP_ELEVATED_RATIO`, the ticket sizing note and the amber colour. The row shows ATRP, ratio (with the avg %), streak, and today vs the pre-run average as plain numbers; the ticket shows one neutral ATRP line. GUIDE, `moaty-metrics.md`, release 2026.12.04.2 notes, README/docs CLAUDE.md constant rows updated. `test_pwa_atrp.py` now asserts no advice words.
- `price_history.fetch_price_reads`: an ATRP parse error no longer blanks `close_spark` or trips the circuit breaker (+ test).
- Study: `knowledge/atrp-sensitivity-2026-12.md`, scripts in `knowledge/investigations/atrp-sensitivity/`, comparison page `planning/mocks/atrp-sensitivity-2026-12.html` (also a private Artifact). The #457 study doc is marked preliminary/superseded in part.

**Measured (89 dates, 10-session hold, one number per date vs same-day picks):** streak ≥ 21 −1.2pp (−3.3pp per event), lags on 59% of dates, Jun–Aug −2.5 vs Sep–Dec +0.4; ratio ≥ 1.2 +0.5pp (no edge); random-flag band ±0.55. ATR14/avg50 are the best settings. Lead: top 20% 20-day return −1.6pp per date, 70% of dates, both halves; `atr_ext_50` misses most of it.

**Tests:** price_history 33 pass; Playwright (pip `playwright` 1.65 + symlinks `/opt/pw-browsers/chromium{,_headless_shell}-1255 → -1243`): atrp + atr_earnings 14 pass, morning/watch/quick-watch/trade-ticket 45 pass.

**Tracking:** ATRP-FOCUS closed (no). New: ATRP-FACTS (this PR), ATRP-RUN20 #458, ATRP-RECHECK #459, ATRP-REVIEW #460 (owner wants to revisit the page). ATRP-LIVE still open.

---

## 2026-12-05 — PR #461 review + ATRP follow-up fixes

**Status:** safe to close once the follow-up PR merges.

- Reviewed PR #461 (ATRP facts-only + sensitivity study). No blocking bugs: facts-only rendering checked, `atrp_latest.json` is committed by `collect_picks.yml`'s `git add data/picks/`, the live `atrp_stats` and `analyze_atrp.atrp_series` give the same latest-day numbers on a 250-bar series. The owner asked to merge it; merged as `652ad38`.
- Follow-up PR (ATRP-FIXUP): (1) `ATRP_WARMUP_BARS` docs said "42 ATR values discarded"; the code skips 42 leading bars (~29 ATR values). The code is unchanged and the docs now match it (price_history.py, README, scripts/CLAUDE.md). (2) `analyze_atrp.py` `CACHE_DEFAULT` pointed at a dead scratchpad path; it now defaults to gitignored `exports/atrp_yahoo_cache/`, with a regression test. Also removed a stale `ATRP_ELEVATED_RATIO` mention from the root CLAUDE.md scripts table.
- Next: ATRP-LIVE still open: check the first EOD picks log for `atrp: N/M tickers filled`.

---

## 2026-12-05 — 21 EMA + 50 SMA on TradingView charts

**Status:** safe to close once PR merges.

- `docs/index.html` `TV_CHART_STUDIES` adds 21 EMA + 50 SMA to every embedded TradingView chart; legend un-hidden so lines are labelled. Release 2026.12.05, sw cache v113.
- Verified live with Playwright against the free advanced-chart embed: object form `{id:'MAExp@tv-basicstudies', inputs:{length:21}}` sets lengths; string form `STD;EMA` only gives default 9.
- **Not possible in the free embed:** public/community scripts (`PUB;<id>`) are silently ignored (tested with one id); `studies_overrides` for line colours made the studies disappear. Both lines use TV's default blue. Follow-up: SPRINT TV-CHART-IND.

---

## 2026-12-05 — TradingView charts: RSI/MACD/ATR + Daily/Weekly toggle (TV-CHART-IND)

**Status:** safe to close once the PR merges.

- **What landed:** `TV_CHART_STUDIES` now holds 21 EMA, 50 SMA, RSI, MACD and ATR. A Daily/Weekly pill above every embedded chart is persisted in localStorage (`tvChartInterval`). Chart height is now `TV_CHART_HEIGHT` = 640 on every surface. Release `2026.12.05.2`, sw.js v114.
- **Findings (verified live in Chromium):** the free embed renders at most 5 studies and silently drops a 6th, which is why the 200 SMA (owner's nice-to-have) is left out. RSI/MACD/ATR need the object form `{id}`, because the bare string form didn't render. Changing only the iframe src hash doesn't reload it, so the toggle swaps in a cloned iframe.
- **Sprint:** TV-CHART-IND done; CHART-WM-NAME removed at the owner's request.
- **Next:** none. If the owner wants the 200 SMA, another study has to come out first.

---

## 2026-12-05 — Opening range (first 30-min candle) on Morning cards (OR-FLAG, issue #453)

**Status:** PR open for the owner's merge. Safe to close once it merges.

**Decided:** owner said "Yes proceed this is helpful and 0.6 is ok" (2026-12-05, main chat) to: two new store columns `or_high`/`or_low` (raw Yahoo 09:30 candle), width in ATR + distance from OR high on each card, green tight flag at 0.6 ATR, pre-close OR-high break / OR-low check.

**Measured (2026-12-04, bars branch W49, 59 sessions, 8,757 pick-next-day candles):** median width 0.53 ATR; <0.3: 8%, 0.3–0.5: 37%, 0.5–0.6: 18%, wider: 37%. Finviz's 10:07 High/Low vs the real candle: > 0.05 ATR off on ~1 in 4 names (why Yahoo). Finviz day high/low vs Yahoo bars with zero tolerance: ~10% false breaks; at 0.02 ATR ~1.5% (`OR_BREAK_TOL_ATR`).

**Landed:**
- `price_history.opening_range_from_chart` / `fetch_opening_ranges` (`OR_CHART_URL` range=1d 30m; reuses `archive_bars.bars_from_chart`; never fatal, circuit breaker). Live smoke from cloud: NVDA, BRK-B, SPY filled.
- `collect_morning`: `STORE_COLUMNS` + `or_high`, `or_low` (appended last, superset-additive); `build_status_rows(opening_ranges=...)`; fetched after the scrape on both sessions.
- PWA: `OR_TIGHT_ATR` 0.6, `OR_BREAK_TOL_ATR` 0.02, `morningOrInfo()`/`morningOrRows()` on Morning cards (all statuses) and Watch cards. Only the tight width is coloured (facts-not-advice rule). GUIDE `opening_range` + moaty-metrics entry. Release 2026.12.05.3, sw v115.
- Docs: README params, docs/CLAUDE.md table, scripts/CLAUDE.md.

**Tests:** CI-equivalent run 1007 pass, 11 fail (pre-existing: `google-genai` not installed). New `tests/test_pwa_opening_range.py` runs the page's own functions under Node (no browser; skips without node) so it stays in CI. No Playwright run here (no browser in this sandbox).

**Next:** OR-FLAG-LIVE (first live run after merge). Not touched: Focus bugs, picks.csv split.

---

## 2026-12-05 — Opening range: Friday backfill + Watch reclaim card

**Status:** safe to close once the follow-up PR merges.

**Landed:** reviewed and merged #465 (OR-FLAG). Follow-up PR: (1) `morningOrRows(pub)` added to the Watch card's reclaim layout, which #465 missed (regression test in `tests/test_pwa_opening_range.py`); (2) owner-approved one-off backfill of `or_high`/`or_low` for 2026-12-04 in all four `data/picks/sessions/*.csv` files from Yahoo 30-min bars, written through `collect_morning.write_store` (78/78 filled on both reads; verified every other field unchanged, only 2026-12-04 rows filled). Release 2026.12.05.4, sw v116.

**Next:** OR-FLAG-LIVE on Monday's 10:05 run.

---

## 2026-12-06 — Launch-ready: Coiled tightness, "Near high, extended" rename, position chips (CHIP-TIGHT)

**Status:** safe to close once the PR merges.

**Why:** owner asked (1) why ORKA wasn't Coiled (answer: 9.02% below its 52-week high vs the 8% cutoff; ext 2.30 passed), (2) said the amber "Extended" chip really means *extended near highs* and Coiled should imply tightening, (3) asked for more chips of the same kind.

**Decided (owner yes, main chat):** Coiled adds a tightness test; chip renamed; add At high / At 20MA / Near 50MA. Weekly-vs-monthly volatility was proposed by the owner as the all-names fallback — plain W<M is true for ~90% of the pool so a ratio (<0.9) is used.

**Measured (2026-12-04 pool, 273 picks, one day — no outcome study):** old Coiled = 31; 5-day mean Range/ATR < 1.0 keeps 20; tight_range_7 keeps 2 (too strict); ATR-contracting keeps 9; vol W/M median 0.77 pool / 0.86 Coiled; 51 names have no spark history but all have vol W/M (only 2 were Coiled). Chip counts: At high 16, At 20MA 25, Near 50MA 21.

**Landed:** `docs/index.html` (`launchIsTight`, `computePositionChips`, `positionChipsHtml`, constants `LAUNCH_TIGHT_*`, `CHIP_AT_20MA_ATR`, `CHIP_NEAR_50MA_ATR`; filter key renamed), GUIDE (`launch_ready` edited, `position_chips` added) + `knowledge/moaty-metrics.md`, README + `docs/CLAUDE.md` tables, `releases.json` 2026.12.06, `sw.js` v117, `tests/test_pwa_launch_chips.py` (Node harness, 8 tests), `tests/test_pwa_morning.py` AAA fixture got a tight `range_atr_spark`.

**Not verified here:** Playwright suites (`test_pwa_morning`, `test_pwa_watchlist`) need `playwright`, absent in this cloud session — all 107 failures are `ModuleNotFoundError`, identical before the change. Page JS syntax-checked and the new functions run under Node. Check CI.

**Next:** none required. Optional: a ratio/range sparkline on the card if the owner wants tightening-over-time visible; revisit 1.0/0.9/0.5/1.0 cutoffs if the owner wants a different feel.

---

## 2026-12-06 — Position chips use live price on Morning/Watch (CHIP-LIVE, follow-up to #468)

**Status:** safe to close once the PR merges.

**Why:** review of #468 found the Morning/Watch chips read the stored picks_latest row (last EOD) while the card shows the live intraday quote; the owner asked to use the live price, especially on Morning.

**Landed:** `renderMorning` and `watchCardHtml` build chips from `setupRowForCard(ticker, freshRow)` (fresh Price/ATR/SMA20/SMA50/52W High over the picks row). SMA200 is not in the morning store (`SETUP_COLUMNS`), so it comes from the picks row; only its sign gates Near 50MA. Picks and Lookup remain last-close by design. GUIDE `position_chips` now lists picks/lookup/morning and says live vs last close (synced to `knowledge/moaty-metrics.md`); `releases.json` 2026.12.06.1; `sw.js` v118. Test: fixed the misleading Coiled-window test, added a source guard that chips use the live-merged row.

**Not verified here:** Playwright suites (no playwright in the cloud session); no browser check of the chips on a live Morning card.

**Next:** none required.
