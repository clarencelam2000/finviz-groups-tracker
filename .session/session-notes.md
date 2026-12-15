# Session Notes

> **Future Claude:** read this immediately at session start. Summarize the current state for the user before doing anything else.
>
> **Format:** Append a new `---` delimited block per session. Header = date + workstream description. Keep the last 4 sessions here; a human will periodically move older entries to `.session/archive/session-notes-archive.md`. Do NOT replace existing entries — append only.

## 2026-12-11 — Autonomous sweep: tape split fix, rotation depth re-check, Focus parity, #489 unblock

**Status:** PR #507 open for owner merge; safe to close once it merges. Owner said yes to both asks below: #489 resolution pushed, SPY backfill done (in #507).

**What landed (PR #507, branch `claude/affectionate-noether-ecxj2x`):**
- **TAPE-1 (bug):** `analyze_signals.efficiency_series` counted SPY rows as sessions, so the "10-session" tape window on 11-20 → 12-03 spanned ~22 sessions across the Nov SPY gap. It now takes the snapshot calendar (`sessions=`); `compare_rules`/`compute_spread`/`compute_streaks`/`analyze_r_expectancy.tape_labels` pass it. 9 dates lose their tape label, 1 flips. Test fails on old code.
- **EMRG-4 / EMRG-19 research:** `knowledge/rotation-depth-recheck-2026-12-11.md`. 103 dates, 10 sessions: regime ranks 1–10 +1.25pp vs the average group, ranks 11–14 +0.34 (−0.17 chop), ranks 15–40 a flat ~+0.3; deployed rotation (14) +0.98. The decile gradient is a staircase overall but reverses in Sep and Nov. No selector change proposed.
- **PICKS-3B-FOCUSTEST:** `tests/test_pwa_focus_parity.py` (Playwright, real 2026-12-10 pool in `tests/fixtures/focus_parity/`, clock pinned) checks that the PWA Focus list matches `replay_picks` (same names, score ±1 on the ×100 badge). Mutation-checked. The only gap: the app counts days-to-earnings from today, the replay from the picks date (HEI 25 vs 31). `replay(..., as_of=)` was added, and `collect_morning` now passes today, so the 10:05 scrape universe matches what the app shows.
- SPRINT: stale 🟡 rows closed (PART-TDZ, AI-STALE-SHA, BURST-CHIP-WRAP, THEME-BREADTH). CHORE-1 re-checked: `Infrastructure Operations` is still a live Finviz filter with no members, so it is not stale; suggest closing.

**Owner said yes (both done):**
1. **PR #489** conflict resolution pushed to `claude/laughing-brown-26vqrf` (merge with default, both CI jobs kept in tests.yml, SPRINT/notes unioned, `test_collect_parsing.py` updated for REPO-GUARDS-4's raise, ATRP stub fix in the morning test, REPO-GUARDS test switched to `test_playwright_tests_are_found_by_the_ci_grep`).
2. **SPY backfill:** new `scripts/backfill_bench_perf.py` (+ tests) wrote 12 SPY rows 11-04 → 11-19, perf_* only, from Yahoo daily closes (Finviz windows measured: 1/5/21/63/126 sessions, year = 365 calendar days, ytd vs prior-year close; matches existing rows to 0.02pp). Reran `compute_deltas.py` 11-04 → 12-10. Those 12 dates had no delta rows at all (snapshots were backfilled in #468 without deltas), so +132 sector / +1,728 industry rows; existing rows changed only in rs_slope/rs_accel/rs_new_high/rs_cross on 11-20 → 12-09.

3. **Watchlist fetch loop (app bug, found via #489's CI):** a failed `/watchlist` fetch made Lookup/Picks re-render and refetch forever. I fixed it here first, then found #489's session fixed it too (WATCHLIST-LOOP, more complete: also clears the flag on sign-in/refresh; same release number 2026.12.11.7). Dropped my copy so the two PRs don't collide; #489 carries the fix.
4. **BENCH-1130 / BENCH-GAP-2 (owner yes):** SPY 2026-11-30 row rewritten from Yahoo via new `--replace` mode (it was a Dec 1 pre-market scrape: perf_day 0.29 → 0.63); deltas rerun 11-30 → 12-10 (RS columns only). QQQ/IWM filled 09-28 → 11-19 (they had never been collected before 11-20). After this, every benchmark ticker has a row on every session since 09-28.

**Note:** once #489 merges, the `--ignore=tests/test_pwa_focus_parity.py` line this PR adds goes away with the grep switch. Whichever PR merges second resolves one trivial conflict in tests.yml.

**Next:** today's live checks from the previous sweep still apply: the EOD AI run uses the fresh snapshot (AI-STALE-SHA), the 10:05 morning log shows no 30 s waits (FINVIZ-GRID-WAIT), and the first scheduled PWA smoke fires around 01:17 UTC. EMRG-19: re-run around 2026-12-16, when live v5/v6 rows settle.

---
## 2026-12-11 — PR #507 review + merge, fast follows

**Status:** safe to close once the fast-follow PR merges.

- **PR #507 merged** (squash `2f89e36d`) after resolving conflicts with #489 (tests.yml took the grep-based browser-test discovery; SPRINT/notes unioned). CI fully green incl. the 4 Playwright shards; 1,526 non-browser tests pass locally. Data checked: headers unchanged, no dup keys, SPY/QQQ/IWM have a row on every session since 09-28.
- **Fast follows (this PR):** (1) Focus score badge in `docs/index.html` gets `data-focus-ticker` / `data-focus-score`; `test_pwa_focus_parity.py` reads those instead of the `text-indigo-300` class and the "strip trailing digits" ticker parse. No visible change (`no-release`). (2) Agent feed: manifest `notes` from `build_signals.HISTORY_NOTES` (benchmark backfill caveat), `SCHEMA_VERSION` 2.0 → 2.1 (additive), README/CLAUDE.md rows, test.
- **SPRINT:** BENCH-QUOTE-FIX-4 (done by #507) and BENCH-ETF-3 (done here) closed.
- **Live checks still open:** tonight's EOD deltas for 12-11 have `rs_*` filled; tomorrow's 10:05 morning run uses `as_of=today` (only names with earnings 3–10 days out should move); the next `build_signals` run writes `notes` + `schema_version` 2.1 to `data/api/manifest.json`. EMRG-19 re-run ~2026-12-16. Merged branch `claude/affectionate-noether-ecxj2x` could not be deleted from here (proxy 403); delete in the GitHub UI.

---
## 2026-12-11 — Autonomous sweep: picks report headline, browser-test hygiene, issue triage

**Status:** PR open on `claude/focused-turing-yl093v`; safe to close once CI is green and it merges.

**What landed:**
- **#403 (picks report):** `evaluate_picks.py --report` now leads with exMED / exNONSEL, prints a per-horizon "SPY vs median group" gap table (`benchmark_gap()`), and puts exSPY last with a flag. Real data: at h=10 exSPY −0.99, of which +0.45 is SPY beating the median group; exMED −0.42. Low-sample caveat reworded to the owner's language. README row updated.
- **PW-CI-FOLLOWUPS (1)–(4), #509–#512** (done by a subagent, reviewed here): `/watchlist` stubbed in every signed-in `_mock_worker`; repo guard checks the shard regex; stale `--ignore=` advice removed from planning docs/docstrings; new `tests/static_server.py` free-port server in every browser test except `test_pwa_focus_parity.py` (#475 touches it); Tailwind/PapaParse CDNs stubbed in `test_functional_playwright.py` (Tailwind stub = a `.hidden` rule, the intro tests need it). Verified here: 80 browser tests across 5 converted files pass; the Streamlit selector test can't start in the sandbox (fails on base too).
- **Issues:** closed #389 (test exists), #414 (capture aged out, `eval_ai --all` green), #406 (both parts resolved); closed #401/#402 not-planned (working agreement rejects intervals / "underpowered" framing); #405 got the 103-date update (emerging's edge didn't hold; leaders still 13 of ~27 slots and lag).
- **SPRINT:** stale PLAN-1, BENCH-ETF-1, AI-EVAL-EXCLUDE, WS5-2 rows moved to Done (each re-checked live).
- **Live check:** FINVIZ-GRID-WAIT fix confirmed — today's 10:05 morning run scraped 77 tickers in ~56 s.

**Needs owner:** #405 / ADR-007 slot caps — leaders hold 13 of ~27 daily slots and lag the average group (−0.89 at 10 sessions on 103 dates) while regime ranks 1–10 lead (+1.25). Trading call, not mechanics.

**Next:** after #475 merges: reword the port rule in branch-commit-discipline.md to point at `tests/static_server.py`, convert `test_pwa_focus_parity.py`. Tonight: AI-STALE-SHA first live check (EOD AI run uses the fresh snapshot).

---

## 2026-12-12 — PR #516 merged; PW-CI-FOLLOWUPS closed

**Status:** PR open; safe to close once CI is green and it merges.

- Merged #516 (free-port browser tests, picks report leads with exMED) after resolving notes-only conflicts with the default branch; all 13 checks green.
- This PR: `test_pwa_focus_parity.py` now uses `tests/static_server.py` (no browser test uses a fixed port any more); the rule in `branch-commit-discipline.md` says to use that server instead of "a port no other file uses". PW-CI-FOLLOWUPS marked done.
- Next: CI-FAST-WAITS (replace fixed sleeps in browser tests) is now unblocked.

---

## 2026-12-12 — CI-FAST-PIPELINE-CHROMIUM

**Status:** PR open; safe to close after merge.
- #517 merged (shard Chromium install 6–11 s, no apt on any shard). #508 closed: owner set the ruleset (6 required checks; "up to date" left off on purpose, data bots push several times a day).
- Same launch-check-then-apt step now in the 8 data workflows (collect, collect_held, collect_held_preclose, collect_morning, collect_picks, collect_preclose_status, probe_picks, theme_breadth) and `smoke_live.yml`. Same runner (ubuntu-22.04) and Playwright pin (1.44.0) as the proven shards; on a failed launch it falls back to the old apt install, so worst case is the old speed.
- **Check:** next 10:05 morning run and tonight's EOD/picks logs: `Install dependencies` shorter, no `::warning::Chromium launch failed`.
- Still open: CI-FAST-WAITS.

---
## 2026-12-12 — CI speed: faster browser-test shards (CI-FAST)

**Status:** PR open; safe to close once CI is green and it merges.

**Measured first (CI, last 40 PR runs):** PRs that skip browser tests already finish in ~1 min.
PRs touching `docs/`/dashboard take ~3.5–4 min, almost all of it the 4 browser shards
(~45 s pip install + 125–150 s tests each).

**Landed (one PR):**
- `tests/pw_shared.py` + `tests/conftest.py`: one Chromium for the whole pytest run; every
  `browser.new_page()`/`new_context()` is a fresh context, closed on `browser.close()` or at the
  end of the `with sync_playwright()` block. No test file edited. Local browser suite 524 s → 452 s,
  same results. `PW_SHARED_BROWSER=0` turns it off. Test: `tests/test_pw_shared.py`.
- `tests.yml`: shards install `requirements-test.txt` + dev only; the shard holding
  `tests/test_functional_playwright.py` (Streamlit) also installs streamlit/plotly/pyarrow at the
  `requirements.txt` pins. Files dealt by measured time (`tests/browser_test_times.json`,
  fallback 2.5 s per test). `--durations=15` in the shard log for the next tuning pass.

**Not done, tracked:** CI-FAST-WAITS (285 fixed sleeps ≈ 2 min of suite; needs per-wait conditions).
Auto-merge for the auto tier still waits on the owner (OPS.md § 4).

**Next:** compare the PR's shard times with the ~200 s baseline; if a shard shows a missing
import, add that package to `requirements-test.txt`.

---

## 2026-12-12 — Merge PR #520 (CI-FAST); branch ruleset blocked data pushes

**Status:** safe to close.

- Merged #520 (shared Chromium for browser tests, slimmer shards). All 13 checks were green.
- **Incident:** the owner turned on the "Dec 2026 CI" ruleset (06:24 UTC today) on the default branch, with required status checks and an empty bypass list. That rejected the Daily Picks backstop's `data/api/` push (GH013). Every data workflow pushes straight to the branch, so Monday's collection would have failed too. GitHub Actions can't be added as a bypass actor on this personal-account repo. Fix: the owner removed **only** "Require status checks to pass" and kept "Restrict deletions" and "Block force pushes". The failed backstop run was rerun after the change.
- **Rule for later:** don't re-add required status checks on the default branch unless the data workflows push with a token that can bypass the rule (see CI-AUTOMERGE).
- Sprint: closed CI-PORTS (done in #516) and removed the duplicate CI-FAST-WAITS row.

**Next:** CI-FAST-WAITS, file by file, starting with `test_pwa_positions.py` (51 sleeps). Each sleep needs a real wait condition, and each file needs a local browser run before its PR.

---
## 2026-12-12 — CI-FAST-WAITS: real waits in browser tests

**Status:** PR open; safe to close once CI is green and it merges.

- Earlier in this session: merged #475 (CI-GATES) after resolving a notes-only conflict; all 13 checks green. My advice to the owner to turn on "require status checks" caused the ruleset incident logged above (data workflows push straight to the default branch). Lesson: check who pushes to a branch before recommending a branch rule.
- This PR: every browser test now waits for what its assertion reads instead of sleeping. New `tests/pw_waits.py` (`wait_app_ready` = first `loadAndRender()` finished: `#refresh-btn svg` not `.spinning` + `ws5ConfirmTakeIt` defined; `wait_html`; `wait_until` for captured requests; `WAIT_MS` 10 s). Short fixed waits remain only behind negative checks, each commented; the WATCHLIST-LOOP regression test keeps 1 s.
- Local: browser suite 452 s → 111 s, 186/186 on 3 full runs; each file also passed 4–5 runs alone. `tests/browser_test_times.json` refreshed so shards stay balanced.
- Local browser runs need `ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1259` (pip playwright now expects rev 1259; session-only).
- Gotcha: Tailwind is stubbed in some tests, so `hidden` has no CSS; wait on `classList.contains('hidden')`, not Playwright `state="hidden"`.

**Status:** PR open for the owner's merge. Safe to close once it merges, ideally before Monday's 17:00 ET picks run.

**Decided:** owner picked option 1 (one CSV per month) from the #455 options, 2026-12-06 main chat.

**Landed:**
- `scripts/picks_store.py`: `load_history_df` / `read_history_rows` / `iter_history_rows` / `load_date_df` (read a folder or one CSV file), `write_history` (rewrites only named months; refuses a `.csv` path), `migrate_legacy` (one-time split, refuses if both layouts exist). `tests/test_picks_store.py` (14 tests).
- `data/picks/picks.csv` → `data/picks/history/picks_2026-06.csv` … `picks_2026-12.csv` (29,219 rows, content and order identical; largest month 11.4 MB, Sep).
- Writer: `write_picks(history_dir, …)` still reads the whole history (trailing columns) and rewrites date's month + max date's month. `ensure_picks_csv(history_dir)` rewrites only months whose header differs from `picks_columns()`. `collect_picks.main()` calls `migrate_legacy` first.
- Readers moved: evaluate_picks, collect_morning (`select_reference_picks` source label now `"picks_history"`), archive_bars, replay_picks (`load_date_df` reads one month only), analyze_atrp, build_signals (manifest `SCHEMA_VERSION` 2.0, `picks_history` = folder, new `picks_history_files`).
- Docs: root CLAUDE.md data tree, scripts/CLAUDE.md, README (`PICKS_HISTORY_DIR`, `SCHEMA_VERSION`), data-pipeline rule.
- Closed #437 (CI red): resolved by `EXCLUDED_CAPTURES`; 37/37 recent Tests runs green.

**Verified on real data:** identical outputs old file vs folder for `evaluate_picks.load_selected_groups` (1,820 rows), `replay` (2026-08-14, 2026-12-04, default date), `universe_from_picks` (15 and all sessions), morning fallback; replaying the 2026-12-04 write leaves all 7 month files byte-identical and reproduces `picks_latest.csv` exactly; `ensure_picks_csv` is a no-op. pytest: 1034 pass, 11 fail (pre-existing, `google-genai` not installed).

**Not verified here:** a live GitHub Actions run. **Side effect to know:** external agent-feed consumers halt on the 2.0 major bump until updated.

**Next:** PICKS-SPLIT-LIVE (Monday's picks run). #404 (R-multiple expectancy) can run in a parallel session; it should read history via `picks_store.load_history_df()`.

---

## 2026-12-06 — NH badge alpha check + selector v6

**Status:** safe to close once the PR merges. NH-CHIP-1 waits on the owner's choice.

**What landed (one PR):**
- Selector v6: `RS_NH_SLOTS` 1 → 0, `ROTATION_SLOTS` 13 → 14 (owner sign-off: "don't keep a strat that loses money"). v5 frozen + hash pinned in `tests/test_collect_picks.py`. Floor test now monkeypatches one slot back on; new test asserts the bucket is off.
- Study: week-rank and month-rank "at best of last N sessions" (N = 5/10/20/50) scored on the same 54 dates, non-overlapping t-stats, random-pick control ≈ 0. Month-rank NH among top 20 loses −0.86 to −1.93. Weekly +0.61, adds nothing over rotation. Nothing clears t≈2, rotation included (rotation was −0.64 in the first half of the sample). Written up in `knowledge/alpha-study-working-agreement.md`.
- Methodology catch: my first pass scored rules on different date sets (84 vs 99) and overstated the weekly rule. Always restrict to common dates.
- Release 2026.12.06.2, sw v119.

**Next:** NH-CHIP-1. Recommended: neutral chip copy that drops the "leadership signal" claim, and a Movers-tab rework. Owner to pick.

---

## 2026-12-06 — R-multiple expectancy by entry setup (PICKS-4B pass 1, issue #404)

**Status:** safe to close once the PR merges.

**Landed:** `scripts/analyze_r_expectancy.py` (+ `tests/test_analyze_r_expectancy.py`, 21 tests), `knowledge/r-expectancy-2026-12.md`, README params table, CLAUDE.md / scripts/CLAUDE.md rows, SPRINT (PICKS-4B pass 1; new R-EXP-ENGINE, R-EXP-ARIEL, R-EXP-5M, R-EXP-SCOREBOARD).

**Owner definitions (2026-12-06 chat):** U&R = undercut of prior low / 21EMA / 50SMA / swing low, buy the cross back above, stop = today's low. Red candle = close below prior close. 30m entries: ORH (5-min close above the 09:30–10:00 high, stop OR low) and V6b pivot (after a red 30m string, break of the latest green bar's high, stop its low, void on a 30m close below the string low). Exit pass 1 = stop or close below 21EMA / 50SMA; pass 2 = owner's real management; pass 3 = Ariel rules. `knowledge/swing-style-rulings.md` is the owner's rules doc.

**Findings:** every setup ≈0 to −0.3R per trade with pass-1 exits. RSI(3) at the pick-day close splits PDH clearly (≥70: −0.37R, <50: −0.05R, since 09-11, 50SMA exit); red prior candle does not help. Four measurement traps found and fixed (see the knowledge doc § Measurement decisions): signal-close entry, same-bar ordering, U&R hindsight fill, near-zero stops (MIN_RISK_ATR = 0.25), broken Finviz ATR cells.

**Data:** Yahoo daily bars cached in gitignored `exports/r_expectancy/` (re-fetch ~12 min, nothing perishable). 30m bars from the `bars` branch (2026-09-11 → 2026-12-04). Picks history read through `picks_store.load_history_df()` (#455 merged mid-session).

**Next:** R-EXP-ENGINE (replay advance.js) is the obvious next step.


---

## 2026-12-06 — R expectancy passes 2–3, 5m/1m entries, winners + app-feature search (#404, cont.)

**Status:** safe to close once PR #472 merges. Research only, no app change.

**Landed (PR #472):**
- `analyze_r_expectancy.py`: `engine` exit (line-for-line `advance.js` port, 382/382 parity vs node), `ariel` exit, 5m setups (`pdh5`, `orh5`, `uar5_*`, `_worst`), 1m reruns (`uar1_*`, `pdh1`).
- New `r_features.py` (app-feature join), `search_r_criteria.py` (2-feature rules, real R + `ex_top3` / shuffle `noise_floor`), `analyze_r_winners.py` (quintile steadiness). Tests in `tests/test_r_research.py`.
- Findings in `knowledge/r-expectancy-2026-12.md` § Passes 2–3.

**Findings:**
- U&R bought on the cross is positive at every level (21EMA +0.35R Ariel). Breakouts stay ≤ 0.
- 1m check says the 5m fill overstates by ~0.15–0.25R.
- Ariel management is best on 6 of 7 setups.
- The top 5% of picks hold 57% of the move.
- Only 8 of 651k rules beat the shuffle without leaning on their top 3 trades.

**Caches:** Yahoo 5m/1m caches live only in gitignored `exports/r_expectancy/` and are perishable.

**Next:**
- R-EXP-5M-ARCHIVE: owner decision.
- R-EXP-PICKS-GAP: picks history is missing 10-19→10-30 and 11-04→11-19.
- R-EXP-SCOREBOARD: still waiting for a stable edge.

### 2026-12-06 addendum — R study round 3 (owner feedback)

- Replaced the 0.25-ATR R floor with `SLIPPAGE_ATR` = 0.02 per side. Tight U&R stops now keep their large R; U&R 21EMA Ariel is +1.01R, and is gone at 0.05 slippage (R-EXP-SLIPPAGE).
- Added `tail_n` / `tail_dates` (10R+ trades and the dates they came from) to the rule search.
- New `scripts/analyze_r_in_trade.py`: red day-1 closes almost never become 10R+ trades; 83–91% of U&R 10R+ winners were ≥ +3R at the day-1 close. Candidate app fact: R-EXP-DAY1-FACT.
- Committed `knowledge/app-feature-inventory.md` and a README summary table.
- 1m bars were a one-time calibration of the 5m fill order. Only 5m is proposed for archiving.

### 2026-12-06 addendum 2: ex-top-3 removed, 5m archive live

- Removed `ex_top3`, `top3_share` and the `cap` column from the search and winners scripts (owner: "I don't get it"). Nothing ranked on them; the worse-half `floor` and `tail_n`/`tail_dates` remain.
- 5m bars are now archived. `archive_bars.py --interval 5m` runs weekly beside 30m. I seeded `bars` directly (commit ad60721e) with 13 weekly files covering 2026-09-11 → 12-04. Data before ~10-07 can no longer be fetched from Yahoo.
- Fixed `load_30m`: it read every file on the branch and would have mixed in the 5m bars. The R study now reads 5m from the archive.
- First scheduled 5m run: the Saturday after merge. Check the Actions log for "5m archive: … bars newer than the archive".

---

## 2026-12-07 — PR #472 review fixes (R study) + owner directive on trade independence

**Status:** safe to close once the fixes PR (into #472's branch) is merged.

**What landed (on top of #472):**
- `archive_bars.yml`: the 5m step is `continue-on-error`, so a 5m failure can't stop the 30m
  commit; a later step still warns, fails the job and opens the alert issue.
- `analyze_r_expectancy.py`: pick-day High/Low (pdh trigger/stop, prior_low level) from the
  Yahoo bar, not the Finviz picks row (split-adjustment mismatch). Test added.
- `search_r_criteria.py`: noise line = 95th pct over `NOISE_SHUFFLES` = 20 shuffles
  (`--noise-runs`). Test added. (`analyze_r_winners.py` already used 5 seeds — no change.)
- `knowledge/alpha-study-working-agreement.md` §§ 6–7: the owner rejects "overlapping trades /
  independence" objections (they add to positions, each trade has its own stop) and any
  penalising of the long tail or low win rate.

**Not changed:** the slippage sensitivity of U&R is not a code bug; it stays R-EXP-SLIPPAGE.

**Next:** R-EXP-RERUN (refresh numbers in `knowledge/r-expectancy-2026-12.md`), then merge #472.

---

## 2026-12-07 — R study re-run after PR #474 review fixes (#404)

**Status:** safe to close once PR #472 merges. Research only; the app is unchanged.

**Landed:** PR #474 was merged into #472. It brought four changes:
- The split fix: pick-day High/Low now come from Yahoo.
- The noise line now pools 20 shuffles.
- The archive workflow keeps the 30m commit if the 5m step fails.
- Owner rules on re-triggers and tails.

**Re-run results** (written up in `knowledge/r-expectancy-2026-12.md`):
- The split fix leaves per-trade R unchanged.
- With the 20-shuffle noise line, only 1 of 652k two-feature rules survives, and only barely. So no reliable filter exists yet.
- The U&R setups as a whole still hold: 21EMA +1.02R and 50SMA +0.84R with Ariel management at 0.02-ATR slippage.
- Cache-only runs reproduce byte for byte, which closes R-EXP-REPRO.

**New issue:** PICKS-TICKER-TRUNC. Picks for 07-16 and 07-17 stored tickers truncated to their first letter (48 rows).

**Next:**
- R-EXP-SLIPPAGE: the owner's real fills. This is what decides whether the U&R edge is real.
- PICKS-TICKER-TRUNC.
- R-EXP-PICKS-GAP.
- First weekly 5m archive run after merge.
- R-EXP-DAY1-FACT if the owner wants it.

### 2026-12-08 addendum: owner follow-ups

- **Knowledge doc § Owner follow-ups** now covers four things: the day-1 definition and examples, the four management styles compared, the owner's market-conditions caveat (with monthly and tape splits), and the decisions below.
- **Slippage measurement dropped** (owner decision).
- **July truncated tickers are recoverable:** 139 of 148 map to a full ticker via the Company name.
- **New rule in CLAUDE.md and the exec-brief skill:** a "your call" item must carry options, examples, cost and a recommendation.
- **New SPRINT row R-EXP-MGMT-ABLATE.** I checked the guess that "the breakeven rule hurts U&R" and it is wrong.

---

## 2026-12-06 — Weekly entry scoreboard from 30m bars (BARS-SCOREBOARD)

**Status:** PR open for owner merge; safe to close. Research only: no repo data writes, no PWA change.

**Why:** owner picked a weekly scoreboard that reruns the 30-minute-bar entry study each week ("run autonomously, flag low-confidence calls", 2026-12-06).

**Landed (PR):** `scripts/bars_scoreboard.py` (one job: bars branch + picks history + Yahoo daily → one JSON with edge vs the 10:00 basket, fixed A–D grade, 26-run history), `tests/test_bars_scoreboard.py` (13 tests), README § Entry scoreboard, CLAUDE.md key-scripts row, `knowledge/bars-entry-study-2026-12.md` (method, rubric, departures from the draft spec, Dec 5 and Dec 6 findings), SPRINT rows BARS-SCOREBOARD and BARS-SCOREBOARD-FILLS.

**First run (bars through 2026-12-04, 29 scored days):** B for undercut & rally at the prior-day low (+0.11 ATR, 72% of days) and the new key-MA undercut & rally (+0.21, 76%). The 10:05 trigger is C under the shared stop rule (+0.56 without a stop). Written to the owner's cockpit page `scoreboard/latest` (version 2). Copy runnable from `/mnt/project-files/bars-study/scoreboard/`.

**Next:** the weekly routine is set by the channel (not this PR). It should run after `archive_bars.yml` (Saturday 14:00 UTC, drifts), so Sunday HKT, not Saturday 10 AM HKT. BARS-SCOREBOARD-FILLS (owner's own fills vs the study) stays in backlog.

**Review follow-up (same day):** Clarence's PR 471 review (4 important fill biases, 5 nits) all fixed in `STUDY_VERSION` 3, with 5 new tests; rerun gave the same grades (edges within 0.02 ATR) and replaced the Dec 6 history entry on the cockpit page (version 3). New constants `SPLIT_TOLERANCE`, `READ_PRICE_SLACK_ATR`. Weekly routine `Weekly entry scoreboard` set by the channel: Sundays 1:36 PM HKT.

**Second review pass (2026-12-07):** the v3 split fix still mixed scales when a split lands *after* the bars were archived (archived 30m bars are write-once; Yahoo daily is re-fetched every run). `STUDY_VERSION` 4 adds `bar_scale()` + `BAR_SCALE_TOLERANCE` (0.10): each day's last 30m close is compared with Yahoo's close and all daily prices (prior low/close, 21EMA, 50SMA, forward path) are rescaled to the bars. 2 new tests. The next weekly run writes a v4 history entry; no rerun was done in-session (Yahoo fetch needs the routine).

---

## 2026-12-07 — CI gates and merge tiers so PRs can merge without the owner (CI-GATES)

**Status:** PR open for owner merge. Auto-merge is NOT on: that waits for his separate yes and two settings changes (OPS.md § 4).

**Why:** owner, 2026-12-07: "Prefer things just run auto - what actually needs me and why?" and asked for linters, reviews and validating scripts, plus instructions so things run smoothly. Audit with advisor agents found: browser tests never ran in CI (20 files on a hand-kept ignore list), no lint or JS syntax check, no check on the data the jobs commit, no check after a merge, and the Focus rules live twice (JS in the app, Python in `replay_picks.py`) with nothing comparing them.

**Landed (PR):**
- `scripts/validate_data.py` + `validate_data.yml`: checks every committed CSV/JSON store (headers, keys, dates, rows per date, delta coverage, ranges, picks_latest slice, append-only vs base). Runs in the PR `test` job and as a `workflow_run` after each data job, never inside `collect.yml` (the picks gate needs that run green). Known Nov 4–19 delta hole whitelisted in `KNOWN_DELTA_GAPS` (BENCH-QUOTE-FIX-4).
- `ruff.toml` (syntax/undefined names only) + `scripts/check_static.py` (`node --check` on the PWA script and sw.js, JSON parse): `lint` job.
- `pwa-e2e` job runs every Playwright test on ubuntu-22.04; the `test` job's ignore list is now built automatically. New `tests/test_pwa_focus_parity.py`: app Focus list vs `replay_picks` for the newest 3 dates.
- `scripts/merge_tier.py`: auto / watched / owner per PR, label + sticky comment (`merge-tier` job). Backtest on the last 50 merged PRs: 14 auto, 2 watched, 33 owner (one unreadable). A reviewer subagent found 2 bugs (worker health check, nested JS functions hiding the Focus formula) and 7 gaps; all fixed with tests.
- `scripts/smoke_live.py` + `smoke_live.yml`: after a merge or worker deploy, checks Pages serves the merged index.html, the live app renders Picks with no page errors, and the 3 workers' /health. Opens an issue on failure; no auto-revert yet.
- `OPS.md` runbook; CLAUDE.md, AGENTS.md, PR template and branch-commit rules point to it. Reviewer-subagent comment required on every PR.
- Fixed old browser tests that had never run in CI (broken route globs, intro overlay, live pre-close leak, streamlit not a CI dep).

- Failure-email noise (owner got ~8 failure emails 14:24-14:50 UTC Dec 7 while the old browser tests were fixed by pushing to CI): Tests now runs on push only for the default branch (PR branches via pull_request, one run per commit), newer PR pushes cancel older runs, OPS.md § 2 says to run browser tests in-session before pushing. smoke_live manual runs now check out the branch they start from.

**Next:** owner merges, then turns on "Allow auto-merge" and a ruleset requiring the 6 checks + up-to-date branches. Then CI-AUTOMERGE (phase 2). Follow-ups in SPRINT: CI-AUTOMERGE, CI-LINT-2, CI-REVIEW-BOT, CI-PORTS.

---
## 2026-12-08 — July truncated-ticker repair (PICKS-TICKER-TRUNC)

**Status:** safe to close once this PR merges.

**What landed**
- PR #472 merged (R study rounds 3–4, 5m bar archive, in-trade study, feature inventory, "your call" rule).
- The owner said to go ahead with the recommendations that were high confidence. That covered the July repair. The day-1 R fact was a mild, conditional yes, so it was not built (SPRINT R-EXP-DAY1-FACT notes why).
- New `scripts/repair_truncated_tickers.py` plus `tests/test_repair_truncated_tickers.py`. It repaired 156 rows on 2026-07-16/17 in `data/picks/history/picks_2026-07.csv`. Only the `ticker`/`Ticker` cells changed (verified with a cell-by-cell diff). 153 rows were checked against Yahoo's daily range for that date; NSA, LXP and VAL rest on name or our own prices.
- The missing ~150 rows/day on those dates were overwritten by the collapsed key and can't be recovered. Written up in `knowledge/investigations/picks-ticker-duplication-2026-07-15.md` § Data repair.

**Next:** R-EXP-MGMT-ABLATE (which Ariel rule drives the gap), R-EXP-PICKS-GAP, R-EXP-SCOREBOARD. The first weekly 5m archive run is Saturday 2026-12-12.

**Addendum (2026-12-08, later):** PR #477 merged. The owner confirmed they use a day-1 cut, so R-EXP-DAY1-FACT is now Ready to build (see SPRINT for the shape). Recommended next session: build it on its own, in a fresh session.

---
## 2026-12-08 — R-EXP-DAY1-FACT: day-1 R on the 15:40 pre-close read

**Status:** safe to close once the PR merges (worker auto-deploys on merge).

**What landed:** `worker-positions/src/preclose.js` — `day1Fact(pos, bar)` (pure): for a position whose
`entry_date` == the advisory's trade_date, R = (close − fill)/(fill − initial_stop), ATR = (close − fill)/bar.atr
(null when a denominator is missing/≤0). Stored as `category:"day1"` items inside the existing `preclose_advisory.items`
JSON — no migration, no new column, `n_flagged` still counts exit items only. The entry-day engine guard is unchanged
(no false stop_hit). PWA `advisoryBandHtml` splits day1 items out and `posDay1FactsHtml` renders
"TICKER Day 1: 303.21 vs fill 305.41 · −0.3R · −0.24 ATR" in neutral slate (facts only). releases 2026.12.08, sw v119.

**Checks:** worker vitest 314/314. Python suite: 957 pass; 11 `test_generate_ai.py` failures + 5 Playwright-import
collection errors are identical on the untouched base (container env), not from this change.

**Next:** watch the first real 15:40 run on an entry day to see the line render live.

---
## 2026-12-08 — Chrome DevTools MCP for coding sessions (DEVTOOLS-MCP)

**Status:** PR open for owner merge; safe to close. Blocked on one owner call (DEVTOOLS-ROOT).

**Why:** owner said "Add it" to adding the official Chrome DevTools MCP server so cloud sessions can debug the live PWA in a real Chrome.

**Landed (PR):** `.mcp.json` (`chrome-devtools-mcp@1.15.0`, `--headless --isolated --no-usage-statistics --no-performance-crux`, `--executablePath` = hook's symlink, no-stats + no-update-check env vars); `.claude/settings.json` (`enabledMcpjsonServers: ["chrome-devtools"]` + SessionStart hook); `.claude/hooks/install-chrome-for-devtools.sh` (cloud only, idempotent, ~5 s first run, ~0.02 s after); README § Chrome DevTools, CLAUDE.md section, SPRINT rows DEVTOOLS-MCP / DEVTOOLS-ROOT.

**Verified in a cloud session:** the hook installs Chrome for Testing 158.0.8127.91 (no missing libraries); the server starts over stdio with the exact `.mcp.json` args, reports v1.15.0, confirms usage statistics off, and lists 33 tools. `claude mcp list` sees the server (shows "pending approval" in that non-interactive listing).

**Not working yet:** every browser tool fails with "Chrome does not start as root" (cloud sessions run as root). The usual fix is `--chrome-arg=--no-sandbox`; not added because it turns off Chrome's own sandbox, so it's the owner's call (DEVTOOLS-ROOT). The live-app console test is still to do after that.

**Not verified:** that a fresh web session auto-loads `.mcp.json` and runs the hook (only checkable by starting one after merge). Google Chrome proper can't be installed here: the cloud proxy blocks dl.google.com and googlechromelabs.github.io.

**Update same day (DEVTOOLS-ROOT, owner chose "Try non-admin first"):** added `.claude/hooks/chrome-devtools-mcp.sh` as the `.mcp.json` command. As root it creates/uses plain user `chromedev` (hook does `useradd --system`), installs Chrome to `/opt/chrome-devtools-mcp/` (root's home isn't readable by that user), copies the proxy CA bundle there for Node and into the user's NSS store for Chrome, then `setpriv`s to the user. Sandbox verified on: renderer has `Seccomp: 2`, `NoNewPrivs: 1`, its own pid/user namespaces; no `--no-sandbox` anywhere. From a clean container (no Chrome, no user) the first server start self-installs (~8 s) and works.

**Console test:** the cloud network refuses `clarencelam2000.github.io` (HTTP 403 from the egress proxy, root too), so the live URL can't load in a cloud session. Served `docs/` from the default branch on `127.0.0.1:8765`: page loaded, live data from raw.githubusercontent.com returned 200 (proves the proxy CA works for the plain user), console showed 2 load failures = `cdn.tailwindcss.com` and `cdnjs.cloudflare.com` (also blocked by the network), a 404 for `/favicon.ico` (local server root, not the app) and one deprecation warning (`apple-mobile-web-app-capable`). Without PapaParse the tabs show "No data available". Tracked as DEVTOOLS-NET.


---
## 2026-12-09 — Chart toggle moved under card header (Picks + Morning)

**Status:** safe to close. PR #480 merged.
**Landed:** expanded Picks cards render the TradingView chart toggle first in the risk panel; Morning cards render `morningChartAffordance` (chart only) before the status body, with Watch split into new `morningWatchAffordance` at the bottom. Still tap-to-open (owner confirmed). Release 2026.12.09.2, sw cache v121. Mock: `planning/mocks/chart-under-header.html`. Positions/Watch tab charts untouched.
**Next:** none. 11 pre-existing test failures in cloud env (generate_ai etc.) unrelated.

---
## 2026-12-09 — Filters on Picks + Morning (PICK-FILTERS)

**Status:** PR open for owner merge; safe to close.
**Why:** owner asked for filters at the top of Picks/Morning: own $ volume floor, a volatility measure, and the existing chips. Agreed: AND between groups, OR within the chip group.
**Landed:** `passesPickFilters()` + `pickFiltersBarHtml()` in `docs/index.html`; one filter set (`state.pickFilters`) shared by both tabs, saved in localStorage `fvt_pick_filters_v1`. Fields: $ vol ≥ $M (Price × Avg Volume), ADR % min–max (= Finviz Volatility M; ATR % left out as it tracks it closely), chips (At high / At 20MA / Near 50MA / Coiled / Near high, extended / Overhead). Missing value fails an active numeric filter. Morning's single-select "Setup:" row removed (folded into the chips). Release 2026.12.09.3, sw v122. docs/CLAUDE.md § Pick filters.
**Checks:** new `tests/test_pwa_pick_filters.py` (Node) 6/6. Playwright run locally (pip playwright + symlinked browser revision): Morning 16/17, picks_hod/volatility_gate/focus_scoring/quick_watch pass. Real-data run: Picks 183 → 19 with $100M + ADR 3–8 + 20MA/50MA chips; Morning 10 of 93; persists across reload; no page errors.
**Pre-existing failures (not from this PR):** TEST-MORNING-VOLSETUP, TEST-PRECLOSE-BAND in SPRINT.
**Next:** PICK-FILTERS-MORE if the owner wants more fields.


---
## 2026-12-10 — PR #481 merged; more pick filters (PICK-FILTERS-MORE)

**Status:** PR open for owner merge; safe to close.
**Landed:** reviewed and merged PR #481 (PICK-FILTERS; CI green, clean merge, release surface in sync). Then added three filter fields the owner picked: hide earnings within N days (no known/past date passes), max ATRs above 20MA / 50MA (Picks: active Last/HoD basis; Morning: re-derived on the live-merged row), Focus ≥ N. Owner corrected me: Focus score exists in both Picks views and in Morning. Picks now scores Focus once on the pre-filter pool (`preFilterScored`); Focus view, All-view badges and the filter read that, so filtering no longer re-scores names (Focus view used to re-score the filtered pool after #481). Release 2026.12.10, sw v123.
**Checks:** `tests/test_pwa_pick_filters.py` 9/9 (3 new). Playwright focus_scoring/picks_hod/morning/quick_watch: 38/39, the one failure is pre-existing TEST-MORNING-VOLSETUP. Real data: Picks 149 → 56 (Focus ≥ 60), 92 (20MA ≤ 1.5), 90 (50MA ≤ 3); earnings ≤ 5 days, checked with the clock set to 2026-10-31: 149 → 92; Morning 93 → 28 combined. No page errors.
**Next:** none queued. Price filter offered, not picked.

---
## 2026-12-10 — PR #482 review + merge (PICK-FILTERS-MORE)

Status: safe to close.
- Reviewed #482 (earnings / MA-distance / Focus ≥ filters). Checked: `parseEarningsInfo` always returns a numeric `daysUntil` (no null>=0 trap), Focus is scored once on the pre-filter pool and reused by the filter, badges and ranking, Morning re-derives distances on the live row. CI green. Squash-merged.
- SPRINT: PICK-FILTERS-MORE → Done; new PICK-FILTERS-NEXT backlog lists next filter candidates (group/sector, overhead, price, bucket), waiting on the owner's pick.

---
## 2026-12-10 — PICK-FILTERS-NEXT: price, 52W high, sector, group, bucket filters + tape jump

Status: PR open, safe to close after merge.
- `passesPickFilters` gains priceMin/Max, maxOffHigh, sectors[], group, buckets[]; UI rows in `pickFiltersBarHtml` (sector chips need `state.taxonomy`, loaded on first open of the bar).
- TAPE-4 done: tape "N picks" badge + group card "View →" → `showPicksForGroup()` (sets group only). `picksFromGroupToday` now applies `passesPicksBaseFilter` so the badge number matches the list (was 3 vs 2 for Gambling).
- Tests: `tests/test_pwa_pick_filters.py` 12/12 (3 new). Real-data browser run, no page errors. `test_generate_ai.py` 11 failures here are pre-existing (missing AI lib in this container).
- Open for the owner: tape jump keeps other saved filters on; group filter persists until cleared. OVERHEAD-6 sort half still open.
- Review follow-up (same PR #484): `group` filter is now session-only (stripped in save/load), badge-count note qualified to "when your other filters are off". Test `test_group_filter_is_session_only`.
- Follow-up (same day): PICK-FILTERS-COUNTS — section headers show "X of Y names" / "(X of Y)" while any filter is on (`pickSectionCount`). Wording chosen: "1 of 2 names". Release 2026.12.10.3, sw v125.

---
## 2026-12-10 — Playwright PWA tests: 17 silent failures fixed (PW-HERMETIC)

**Status:** PR open for owner merge; safe to close. Tests only, no app or data change.
**Why:** asked for the highest-value autonomous work. CI ignores all 21 Playwright files, so the Positions/pre-close/Morning UI had no working safety net.
**Found and fixed (all test bugs, none in the app):**
- Route order: Playwright runs matching routes last-registered-first; `**/positions**` was registered last and swallowed `/positions/preclose`, `ack-stop`, `confirm-exit`, `still-holding` (4 preclose + 4 positions tests).
- Live-data leaks: 4 files didn't stub `pre_close_latest.csv`, so after 15:30 ET the live pre-close read replaced the fixture (2 take-it tests); `test_pwa_morning` didn't stub `atrp_latest.json` (closes TEST-MORNING-VOLSETUP).
- `test_functional_playwright.py`: 6 PWA tests blocked by the first-visit intro overlay; 2 pinned stale values (Guide chip count 7, seen-release 2026.06.20) now derived.
**Checks:** every Playwright file passes locally (21 files, run with the symlink recipe in `knowledge/investigations/playwright-cloud-session-testing.md`). Regular suite: 1118 pass, 11 `test_generate_ai.py` failures pre-existing (container lacks the AI lib).
**Next:** PW-CI (run the Playwright files in CI so this can't recur) — fits CI-GATES #475.
**Addendum (same session, owner: "keep going") — PW-CI done in the same PR:** `tests.yml` gains a `playwright-test` job; both jobs find browser tests by grepping `from playwright`, so no ignore list to maintain (rule rewritten in `branch-commit-discipline.md`, PR template, docs/CLAUDE.md). Under CI's pins (Playwright 1.44, Python 3.12, via `uv` — recipe in the knowledge doc) `test_functional_playwright.py` still failed 6 tests on the old `**/raw.githubusercontent.com/**x.csv` globs; fixed. Result under CI pins: 228 browser + 1180 regular tests pass (the 11 `generate_ai` failures were only this container's Python 3.13). **Check after merge:** the PR's `playwright-test` job is green. First CI run failed: `ubuntu-latest` is now 26.04, where 1.44's `--with-deps` can't find `libasound2`; pinned the job to `ubuntu-22.04` like `collect*.yml`. All 5 jobs green after. Also verified and closed 7 live-check SPRINT rows (PICKS-SPLIT-LIVE, BURST-LIVE-CHECK, ATRP-LIVE, OR-FLAG-LIVE, BARS-P1-LIVE, BARS-P2-FIRST, GH-CRON-DRIFT) from real run logs. **Next:** ATRP-RUN20 (#458) in a fresh session. Note: it is ticker-level, so `analyze_signals.py --compare` (group-level rules) may need a picks-pool variant.

---
## 2026-12-10 — REPO-GUARDS: CLAUDE.md prose rules turned into CI checks

Status: PR open, safe to close after merge.
- Owner shared a post on pushing agent judgment into deterministic checks; agreed to a first PR.
- New `tests/test_repo_guards.py` (Playwright ignore-list sync, TODOs must cite an ID, `delta_config.py` tunables need a README row) and `scripts/check_pr_guards.py` run by a new `pr-guards` job in `tests.yml` (index.html → releases.json + sw.js, waiver label `no-release`; ground-truth CSV header change → label `schema-approved`). PR trigger now also fires on labeled/unlabeled.
- Fixed the two existing violations: README row for `LOOKBACK_BASIS` (label only, no code reads it), one bare "TODO" in a test docstring.
- Backtest over 27 merged PRs: only hit was #466 (owner-approved `or_high`/`or_low`), i.e. a true positive.
- Trimmed matching prose in CLAUDE.md and `.claude/rules/` to point at the checks.
- Next: REPO-GUARDS-2..6 in SPRINT (engine differential test, cron property test, runtime assertions, golden deltas test, banned-phrase lint).

---
## 2026-12-10 — REPO-GUARDS review/merge + REPO-GUARDS-2 engine parity test

Status: PR open, safe to close after merge.
- Reviewed #487 (REPO-GUARDS). No code issues; only blocker was a session-notes merge conflict with #486, resolved on its branch. CI all green incl. the new `pr-guards` job; merged (squash, 7984f4cb).
- Picked REPO-GUARDS-2 next (agreed with the implementer): a wrong engine port silently skews every "engine"-exit R study, the costliest silent failure of the five.
- Built: `worker-positions/test/parity/{gen_engine_parity.mjs,fold.mjs}` folds the real `advance()` over 240 seeded bar paths (regimes trend/stall/chop/fade/crash, young listings with no SMA50, feed-gap bars) into `tests/fixtures/engine_parity.json` (320 KB, one case per line). `engine_parity.test.js` (vitest) pins JS; `tests/test_engine_parity.py` pins `_manage_engine` and checks `ENGINE_*` == `ENGINE_CONFIG` defaults.
- Result: Python and JS agree on all 240 (exit bar, reason, blended R to 1e-7). Mutation check on the port: trail-widen, breakeven-on-close, trim-of-initial bugs fail 7 / 4 / 136 cases.
- Env note: this container needed `pip install -r requirements.txt` + `playwright` (pytz/playwright missing) before the full suite would collect.
- Next: REPO-GUARDS-3 (cron property test over 2027 ticks), then -5 (golden deltas), -4, -6.

---

## 2026-12-10 — REPO-GUARDS-2 merge + REPO-GUARDS-3 (cron year property test)

**Status:** safe to close once the REPO-GUARDS-3 PR merges.

- Reviewed and merged PR #488 (REPO-GUARDS-2, Python engine port pinned to advance.js). CI green, no blocking issues.
- REPO-GUARDS-3: `worker-cron/test/routing_year.test.js` runs every 5-minute tick of 2027 through `computeEtNow` → `jobsInWindow` → `jobsForTick` with dispatch recording. Every job fires exactly once per weekday at its exact ET target across both DST switches, never on weekends, never outside its window; self-heal after a dropped tick checked. Holiday list is read from `scripts/collect.py` so it can't drift. Mutation-checked.
- **Finding:** the dispatcher has no holiday calendar and fires on NYSE holidays (downstream rolls the date back). Pinned in the test, opened REPO-GUARDS-7 to decide.

**Next:** REPO-GUARDS-4 (runtime assertions in collect/compute_deltas), then 5, 6, 7.
- **Same session, later:** merged #492 (REPO-GUARDS-3). REPO-GUARDS-4 shipped: `scripts/pipeline_checks.py` called by collect.py and compute_deltas.py before any write. Found and fixed that `collect()` evicted today's snapshot rows before the fetch (a failed/bad scrape erased the earlier capture). Validated against all 128 historical dates. Next: REPO-GUARDS-5 (golden compute_deltas test), 6, 7.
- Merged #493 (REPO-GUARDS-4). REPO-GUARDS-5 golden test: current code reproduces production sector deltas for 12/07–12/09 exactly; fixture is those real rows.
- REPO-GUARDS-6 banned-phrase lint added (`tests/test_ui_copy_lint.py`); app copy clean today. Remaining: REPO-GUARDS-7 (owner decision on holiday dispatch).
## 2026-12-10 — Theme breadth "overheat" replication (THEME-BREADTH research)

**Status:** PR open (docs only); safe to close.
**Why:** owner shared a TSF post (cyber theme tops when most names are above 10 SMA + 21 EMA) and asked to replicate and test for any theme.
**Landed:** `knowledge/theme-breadth-overheat-2026-12.md`; SPRINT row THEME-BREADTH. Rebuilt the measure from CIBR holdings + Yahoo bars (83/80% vs their 83/85% on 12-09). Tested 9 First Trust themes, 55 events: no top over 10–20 sessions (+1.4pp vs SPY at 20d, new high in median 2 sessions); small 5d pause, worse with SPY below its 50 SMA (11 events).
**Next:** owner decides whether to build theme breadth into the app (THEME-BREADTH). Scratch code lived in the session scratchpad only.

**Update (same session):** re-tested on 21 current pure-play themes + 55 Finviz industries (members from the fasiha map, stale). Thrust edge disappears on current themes (11/19), small on industries (29/54); it held only on the broad First Trust baskets (~40 names). Breadth-level ranking ≈ 10-day price ranking overall but held up better with SPY below its 50 SMA. Owner leans go on building breadth as a fact; SPRINT THEME-BREADTH updated with design constraints.

**Update 2 (same session):** owner accepted "market signal is a signal". Broad thrust episodes (≥25% of industries thrusting in 5 sessions, 8 since 2025-04): groups that had thrust by the confirmation day beat the rest over 20 sessions in 7/8 episodes (themes, +1.3pp) and 6/8 (industries, +0.7pp). Finviz groups/screener/stock pages loaded via plain curl from cloud (FINVIZ-CLOUD row, CLAUDE.md note); screener has 41 themes / 269 sub-themes.

**Update 3 (same session, autonomous run):** pulled all Finviz themes (41) and sub-themes (268), 953 tickers; snapshot + research code in `knowledge/theme-breadth/`. Early-thruster edge holds on every distinct basket set (6–9 of 9 episodes) but fails on Finviz themes as-is (shared mega-caps, corr 0.62); de-duplicating fixes it (cutoff sweep, medium confidence). Early thrusters still ≥60% a week later: positive in all 36 setting combos. `collect.py` ran end to end from cloud (Playwright, throwaway copy); FINVIZ-CLOUD still needs a re-test on another day. Live: broad episode confirmed 2026-12-01. Build proposal `planning/theme-breadth-build.md` waits on 3 owner decisions.
- **Update 4 (build):** owner approved the build. Shipped in PR #485: `scripts/theme_breadth.py`
  (weekly Finviz screener members ≥ $1B top 40 → `data/themes/industry_members.json`; Yahoo spark
  closes; upsert `data/themes/breadth.csv`; derived `breadth_recent.json`), `theme_breadth.yml`
  (workflow_run after Daily Picks, `finviz-data-commit` group), Strength tab → **Participation**
  view (thrust / broad thrust / "thrust first" computed client-side, `PART_*`), GUIDE +
  moaty-metrics + release 2026.12.10.4 + sw v126, `breadth.csv` added to pr-guards ground truth,
  root CLAUDE.md § "Data access from cloud sessions". 2y history seeded from this session (95
  industries, 2025-03-14 → 2026-12-09). Broad thrusts on fresh members: 8 dates, latest 2026-12-01
  (18 of 46).
  - **Watch on first Actions run:** whether Finviz plain HTTP (or the Chromium fallback) works from
    Azure for the weekly member refresh. Next refresh is due 2026-12-18; if it fails, the old file is
    kept and the run shows a `::warning::`.
  - Finviz from cloud returned HTTP 429 after ~200 fast requests today; pace ≥ 1.5 s.
  - Follow-ups: THEME-BREADTH-THEMES (de-duplicated Finviz themes), THEME-BREADTH-PIT (point-in-time
    members), FINVIZ-CLOUD (re-test another day).
  - Status: safe to close once PR #485 is merged (owner merges).

---
## 2026-12-10 — Participation min-stocks filter + PR #485 review follow-ups

**Status:** PR open; safe to close once merged.
**Landed:** PR #485 (Participation view) merged with the stale-row fix. This PR adds the "Min stocks" pills (8/15/25/35, default 15, localStorage `fvt_part_min_stocks_v1`) on Strength -> Participation: one choice filters the industry list and sets `partEpisodes(data, minNames)` eligibility (replaces `PART_EPISODE_MIN_NAMES`). Card wording now "X of Y industries with M+ stocks" / "Thrust in the 21 days up to <date>". Release 2026.12.10.6, sw v128.
**Found:** 10SMA gap bug measured: 23% of basket-days differ, 3.6% differ by >= 5pp. Fix pending owner decision on whether to backfill history (THEME-BREADTH-SMA-GAP).
**Deferred (tracked in SPRINT):** THEME-BREADTH-SMA-GAP, THEME-BREADTH-REFRESH-BACKOFF (retry/backoff on Finviz member refresh).

---

## 2026-12-10 — THEME-BREADTH 10SMA gap fix + 2-year backfill

**Status:** PR open for the owner to merge (safe to close once merged).
**Landed:** #497 merged (Min stocks setting). `basket_breadth` now takes each name's SMA over its own closes, so a missing bar skips that one day instead of dropping the name from the 10SMA count for 10 sessions. Regression test `test_basket_breadth_gap_skips_one_day_only` (fails on the old code). Owner approved a rewrite of history: `--backfill` reran, and `breadth.csv` keeps the same rows and keys (41,188, 2025-03-14 → 2026-12-09, 0 duplicates).
**What moved:** 10SMA on 4,661 rows (860 by >= 5pp, max 17.5). The fresh Yahoo pull also changed 21EMA on 1,217 rows (165 by >= 5pp, max 12.5) and `n` on 1,041 (max 3). Those rows are spread evenly over all months and sit mostly in 8-name baskets, where one name is 12.5pp: the new spark data is missing different days than the original backfill's source. Broad-thrust dates at min 8/15/35 are identical before and after.
**Next:** THEME-BREADTH-REFRESH-BACKOFF (backlog, low priority).


---

## 2026-12-10 — Overnight autonomous sweep: AI stale data, chip overlap, screener waits, ATRP-RUN20

**Status:** PR #496 open for owner merge (all commits on `claude/gifted-darwin-hkmhpe`); safe to close.

**What landed (PR #496):**
- **PART-TDZ (urgent):** #497 merged ~19:00 UTC with `participationMin: PART_MIN_STOCKS_DEFAULT` in `state`, a const declared later → TDZ crash at boot, app blank. Fixed (`null`, resolved on render) + `tests/test_pwa_boot_order.py` static guard. Owner should merge #496 first thing.
- **AI-STALE-SHA (bug):** `generate_ai.yml` checked out `workflow_run.head_sha` = the commit collect.yml *started* from, so the 17:00 AI note analysed the 15:50 pre-close data and the close-data note only came from the next-morning backstop. Now checks out `head_branch`; repo guard `test_workflow_run_checkouts_use_branch_tip`. Write-up `knowledge/investigations/ai-stale-checkout-2026-12-10.md`. Spend unchanged (~2 paid runs/day; the 15:50 run now pays instead of the morning backstop).
- **FINVIZ-GRID-WAIT (bug):** Finviz grid rows are never "visible" to headless Chromium, so every morning / pre-close / held screener page waited the full 30 s (3 min on the 12-10 10:05 run). `SCREENER_READY_STATE = "attached"` in `probe_picks.py`, used by morning/picks/probe. Live check from cloud: 5 tickers in 1.8 s, all rows.
- **BURST-CHIP-WRAP (UI fix):** every wide Picks row chip sat inside the fixed `w-16` ticker column; on 12-09 data at 430 px, 101 chips overlapped the ext number (0 after). Chips now on their own line. Release 2026.12.10.6, sw v128. Shots in `planning/mocks/burst-chip-wrap/`.
- **#389 test:** `TestEnsurePicksCsvTrailingMigration` pins literal trailing values (mutation-checked).
- **ATRP-RUN20 research:** `knowledge/atrp-run20-2026-12.md`. Top-20% 20-day runners lag the same-day pool −1.55pp/date at h=10 (30% of dates positive), −0.85 at h=5, both tapes and halves; same tail-winner share, more of the worst 10%. Owner decides if anything changes.
- **SPRINT cleanup with live evidence:** closed PICKS-SPLIT-LIVE, PICKS-SESSION-GUARD, GH-CRON-DRIFT, BURST-LIVE-CHECK, ATRP-FACTS, ATRP-LIVE, OR-FLAG-LIVE, BARS-P1-LIVE, BARS-P2-FIRST, DEVTOOLS-MCP, BARS-SCOREBOARD, REPO-GUARDS-7 (holiday runs: 0 data commits on Thanksgiving; no dispatcher change). New: AI-STALE-SHA, PICKS-SPLIT-JAN.

**Checked, no action:** theme_breadth.py `--dry-run` from cloud (2,083 symbols, 0 missing; drops intraday bars) ahead of its first Actions run tonight; `Utilities - Diversified` "suspect slug" is a genuinely empty filtered group.

**Not done, on purpose:** #401/#402 (bootstrap CI / "underpowered" marker) conflict with `knowledge/alpha-study-working-agreement.md` §4; recommend closing them. #265 (taxonomy drift job) needs the owner's alert-path choice and a production worker change.

**Heads-up:** open PRs #490 and #491 both claim release 2026.12.10.4 / sw v126, which the default branch already has (from #485); #497 has since merged as .5 / v127, so #496 moved to .6 / v128. #490/#491 need re-bumps.

**Env note:** I pip-upgraded playwright here; Playwright tests then need `ln -s chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1255`.

**Next:** after merge, verify on the next trading day: EOD AI run fetches the `data: snapshot` commit; morning log has no `not found after 30s` warnings; first `theme_breadth.yml` run green.

---
## 2026-12-11 — ATRP-RUN20 1mo run rank chip

**Status:** committed locally on `claude/funny-heisenberg-et09ix`, not pushed (owner reviews first). Safe to close after push + PR.

**What landed:** Picks rows get a neutral slate chip "1mo run top N%" (`runRankPct()` / `runRankTopN()` / `runRankChipHtml()` in `docs/index.html`): percentile of `Perf Month` among every row of `picks_latest.csv`, one value per ticker, N = ceil((1 - pct) * 100), min 1. Client-side only: no CSV column, no threshold, no scoring effect. Tap (stopPropagation, row does not toggle) opens Guide entry `run_rank` (preliminary study findings, caveats; verbatim one-liner in `knowledge/moaty-metrics.md`). GUIDE `detail` now accepts an array of paragraphs. Release 2026.12.11, sw `finviz-v129`. Tests: `tests/test_pwa_run_rank.py` (Node, pure maths) and a Playwright case in `tests/test_pwa_burst.py`. Mocks at 430 px: `planning/mocks/run-rank-chip/`.

**Notes:** Perf Month (~21 sessions) is a stand-in for the study's 20-session return, stated in the Guide caveats. Playwright here needed `ln -s chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1259` after `pip install playwright`.

**Next:** owner review. ATRP-RECHECK re-run later; refresh the GUIDE numbers if they move.

---
## 2026-12-11 — 1mo run chip: top 20% only + shorter Guide

**Status:** safe to close once the PR merges.
- Owner: "top 90%" on every row was confusing, and the Guide was too long. The chip now shows only when the pick is in the top `RUN_RANK_SHOW_TOP_PCT` (20)% of the day's pool. The Guide entry is cut to a one-liner plus 2 short lines. Release 2026.12.11.1, sw v130.
- Next: nothing pending on this.

---

## 2026-12-11 — THEME-BREADTH-THEMES (Participation themes), rebased onto the SMA-gap fix

**Status:** PR #499 merged after rebase; safe to close.
- Rebased #499 onto #498 (10SMA gap fix). Dropped its own PART-TDZ hotfix commit: the same fix
  had already landed via #496 (release 2026.12.10.6, `tests/test_pwa_boot_order.py`).
- `theme_breadth.py`: `basket_type="theme"`, `fetch_theme_lists` (screener `f=theme_<value>`, full
  lists, no cap filter, <= `THEME_MAX_PAGES` 10 pages), `dedupe_themes` (drop names in >
  `THEME_MAX_SHARED` 3 themes, at compute time), `--types`. A run refreshes at most one member file.
- Data: `theme_members.json` seeded from `knowledge/theme-breadth/finviz_themes_2026-12-10.json`.
  Theme history in `breadth.csv` was re-backfilled (`--backfill --types theme`) with the fixed
  10SMA code, so both basket types share the same method. `breadth_recent_theme.json` added.
- PWA: Industries/Themes toggle on Strength -> Participation; broad-thrust date stays from
  industries, Themes lists `partThrustFirst(themes, date, minN)`. Fixed a tooltip that showed a
  literal `${PART_EARLY_LOOKBACK_DAYS}`. Release 2026.12.11.2, sw v131.
- **Next:** confirm the first scheduled `theme_breadth.yml` run writes theme rows (and refreshes
  theme members on the first day industries don't refresh).

## 2026-12-10 — NH chip rework + Movers Rotation chip (NH-CHIP-1)

**Status:** safe to close once the PR merges.

**What landed:** PR #473 (selector v6) had already merged, so this is a new PR from latest default. The NH chip is now a grey "RS 20d high" with fact-only GUIDE and moaty copy. Movers cards show teal "Rotation #N" when the group is top 14 by `regime_short_long` among peers (`ROTATION_CHIP_TOP`, mirrors `ROTATION_SLOTS`; hidden for sectors). The owner rejected "Rot" as sounding bad. NH is off Movers; ↑ cross is kept on gainers. Verified in Playwright against real data, Industries/Week/5d: Gambling Rotation #2, Resorts & Casinos Rotation #4, which matches the CSV. Release 2026.12.10.4, sw v126.

**Open (owner taste, not blocking):** whether vs-Market keeps the neutral chip or drops it. The chip is mostly redundant with the RS value + slope arrow already on those cards.
---

## 2026-12-10 — Lookup picks header: why the list and the screener differ

**Status:** PR #491 open (mock + build), safe to close once it merges.

- Owner asked why the Lookup "Stage-2 screener" link shows fewer names than the list and Charts link. Cause: different filters. The list keeps a pick if market cap > `MIN_MARKET_CAP_B` and (price > 50d OR price > 200d OR 20d > 50d); the screener link (`BUTTON_BASE_FILTERS`: `cap_midover`, `ta_sma20_sa50`, `ta_sma50_pa`) needs price > 50d AND 20d > 50d, and covers every mid-cap+ name, not just picks.
- Shipped (owner approved the Artifact mock): header "Today's picks in this group", button "Strict screener", gray line ">$5B · price above 50d or 200d MA, or 20d above 50d", and an ⓘ "How these differ" drawer (closed by default, `window.__toggleStage2Info`). Mock source: `planning/mocks/lookup-picks-header.dc.html`. Release 2026.12.10.4, sw cache v126.
- Owner questioned the first gray-line wording "some trend support" (vague); replaced with the exact three conditions.
- `tests/test_pwa_lookup_stage2_copy.py` pins the copy to the real filters (fails if `screener_config.json` button filters or the list filter change).
- Follow-up tracked: LOOKUP-STAGE2-MARKER (per-row "fails strict screen" tag).


---

## 2026-12-11 — Re-test of cloud network blocks (DEVTOOLS-NET)

**Status:** safe to close once this PR merges.

**What landed:** `curl` from a cloud session got HTTP 200 from `clarencelam2000.github.io/finviz-groups-tracker/` (696 KB), `cdn.tailwindcss.com` (302 → 200, 407 KB) and a `cdnjs.cloudflare.com` script. The 2026-12-08 "blocked" note was stale. Updated CLAUDE.md (data-access table + DevTools note), README DEVTOOLS-NET callout, SPRINT (DEVTOOLS-NET → Done). Not changed: `knowledge/investigations/playwright-cloud-session-testing.md` route-stub pattern (still useful for offline/deterministic tests).

**Real browser:** headless Chromium (Node Playwright, no proxy options) loaded the live app fully: Tailwind + PapaParse present, live Dec 10 data, no console errors, no failed requests. So the "Chromium can't reach the internet, stub the CDNs" finding in `knowledge/investigations/playwright-cloud-session-testing.md` is stale; added an update block there and in `docs/CLAUDE.md`. Python `playwright` isn't preinstalled; Chromium is now rev 1243.

**DevTools MCP failure (DEVTOOLS-RACE), fixed:** not transient. The SessionStart hook and the MCP launcher both ran the installer at 07:37:23; parallel `useradd` left the Chrome user's home owned by the wrong uid, launcher `mkdir` failed, server died. Would recur whenever the MCP starts before the hook finishes. Added `flock` in the installer and an owner repair in the launcher; server now answers `initialize`.

**Smoke check (DEV-SMOKE):** added `scripts/dev/pwa_smoke.js` (every tab, phone viewport, errors/NaN/overflow/4xx, screenshots) and put it in the session-end checklist. First run on the live app found 16 404s on the AI tab: `loadPhaseHistory` guessed 30 calendar days instead of reading `ai/index.json`, and walked oldest-first with a 14 cap, so the 15th file in the window (today's, due 2026-12-11 EOD) would have pushed today off the strip. Fixed + release 2026.12.11.5 + sw v134 + `tests/test_pwa_phase_history.py` (3 of 4 fail on old code). Local smoke run on the fix: all clear.

**Env note:** full `pytest` here has 22 failures + 6 collection errors on the default branch too (lxml/greenlet won't build, so not all requirements install); unrelated to this PR.

**Next:** after merge, run `node scripts/dev/pwa_smoke.js` on the live app (expect all clear, release 2026.12.11.5), and confirm in a fresh session that the chrome-devtools MCP connects on its own.

**Follow-up (same day, enforcement):** PR #502 merged. Added `.github/workflows/pwa_smoke.yml` (runs the smoke script on every `docs/` PR against the PR's code, and after every Pages deploy against the live app; JS errors / bad text / overflow fail, request 404s only warn) and the `pwa-check` skill. The chrome-devtools MCP reconnected later in this session after the race fix, so DEVTOOLS-RACE is confirmed live. **Next:** check the first `PWA smoke` run after the next Pages deploy went green; if the `workflow_run` trigger on "pages build and deployment" doesn't fire, switch it to a `schedule:` after EOD.


---

## 2026-12-11 — Cloud test deps (google-genai missing every session)

**Status:** safe to close.
- Root cause: cloud containers never installed requirements; `pip install -r requirements.txt` fails on Python 3.13 (old lxml/pandas pins). 11 `test_generate_ai.py` failures + 7 collection errors (pytz, playwright).
- Fix: added a setup script to the cloud environment that pip-installs the test deps unpinned. In-session: full suite (CI ignore list) 1462 passed. Unproven until the next fresh container.
- CLAUDE.md quick start now documents this and the manual fallback. CI (Python 3.12) unaffected, last 10 runs green.
- Next: confirm a fresh session runs `test_generate_ai.py` green with no manual install.

---


---

## 2026-12-11 — Autonomous sweep: smoke trigger, dead Positions links, stale backlog

**Status:** PR open for owner merge; safe to close once it merges.

**What landed (branch `claude/amazing-dirac-npcg2p`):**
- **SMOKE-TRIGGER (ops):** the PWA smoke `workflow_run` on "pages build and deployment" never fired (2 Pages deploys after #502 merged, 0 smoke runs). Now `push` on `docs/**` to default (waits up to ~6 min until Pages serves that release, then smokes live) + weekday `schedule` 01:17 UTC for data commits (those are GITHUB_TOKEN pushes, which start no workflows).
- **INLINE-HANDLER-SCOPE / WS5-WATCHADD-FIX (bug):** the app runs inside an IIFE, but inline `onclick` runs globally. Four "Positions tab" links called closure-private `switchTab` (tap did nothing, ReferenceError), and the watchlist "Try again" button touched `state` directly. Fixed with `window.switchTab` and `window.watchlistRetryLoad`; verified in headless Chromium (Positions opens, no page errors). Guard `tests/test_pwa_inline_handlers.py` checks every inline handler (fails on old code). Release 2026.12.11.6, sw v135. Local smoke: all clear.
- **THEME-BREADTH-REFRESH-BACKOFF:** already implemented (pacing 1.5 s, 429 backoff 30/90 s, no Chromium fallback on a rate limit); added the missing tests, closed.
- **FINVIZ-CLOUD:** Finviz plain HTTP reachable again on a second day (groups / screener / stock all 200 with data). Docs updated, closed.
- **Board cleanup:** PICKS-FIX-A/B (done long ago), WS5-HELD-TIMEOUT (60 straight green held runs).

**Checked, no action:** every pipeline workflow green on 2026-12-10; first `theme_breadth.yml` run wrote 472 rows (5 sessions, latest 12-10). AI-STALE-SHA and FINVIZ-GRID-WAIT fixes (#496) merged after the 12-10 runs, so tonight's (12-11) EOD AI run and tomorrow's 10:05 morning log are their first live checks.

**Needs owner:** PR #489 (17 Playwright fixes + CI job) now conflicts with default in `tests.yml`, branch-commit-discipline.md, SPRINT and session-notes. Not my branch to push; it needs a rebase in its own session.

**Next:** after merge, check the first `PWA smoke` push run is green with release 2026.12.11.6; check the first scheduled smoke run fires (~01:17 UTC Tue).

---

## 2026-12-11 — PR #489 follow-up: faster browser-test CI + watchlist reload loop

**Status:** pushed to #489's branch; safe to close once CI is green.

- Owner worry: #489 made every PR wait ~10 min (all-green rule makes a non-required check block in practice).
- `tests.yml`: `playwright-changes` (diff check) → `playwright-shard` x4 (weighted by test count) → `playwright-test` summary. Skips on branch pushes and on PRs that touch nothing browser-tested. Job-level `if`, not workflow `paths:`, so the check can be required later (#475).
- #489's red run (`test_lookup_open_position_prefills_form`) was a real app bug: `ensureWatchlistLoaded()` re-fetched after every failed (non-401) watchlist load and redrew Lookup each time, forever. Guarded on `state.watchlistError`; cleared on refresh and sign-in. Regression test fails without the fix.
- Next: owner decides whether to make `playwright-test` required (#475).

---
## 2026-12-11 — PR #489 high review + merge

Status: merged, safe to close.
- Review fixes pushed before merge: `playwright-changes` filter also triggers on `tests/conftest.py` and `scripts/delta_config.py` (browser tests import it); watchlist-loop test asserts ≥1 fetch so it can't pass vacuously; PICK-FILTERS-COUNTS bullet moved back under its own entry.
- Open nits tracked as SPRINT PW-CI-FOLLOWUPS: browser tests still hit the live worker's `/watchlist` (stub it in every `_mock_worker`); repo guard doesn't check the shard regex; stale "--ignore= list" references (planning/ai-evidence-pack-schema.md, SPRINT AI-NEXT-P0b/REPO-GUARDS rows, test_pwa_atrp/burst docstrings); shared ports (8191 etc.) despite the "unique port" rule; no push/schedule backstop run of the browser tests.

---

## 2026-12-11 — Autonomous sweep: tape split fix, rotation depth re-check, Focus parity, #489 unblock

**Status:** PR #507 open for owner merge; safe to close once it merges. Owner said yes to both asks below: #489 resolution pushed, SPY backfill done (in #507).

**What landed (PR #507, branch `claude/affectionate-noether-ecxj2x`):**
- **TAPE-1 (bug):** `analyze_signals.efficiency_series` counted SPY rows as sessions, so the "10-session" tape window on 11-20 → 12-03 spanned ~22 sessions across the Nov SPY gap. It now takes the snapshot calendar (`sessions=`); `compare_rules`/`compute_spread`/`compute_streaks`/`analyze_r_expectancy.tape_labels` pass it. 9 dates lose their tape label, 1 flips. Test fails on old code.
- **EMRG-4 / EMRG-19 research:** `knowledge/rotation-depth-recheck-2026-12-11.md`. 103 dates, 10 sessions: regime ranks 1–10 +1.25pp vs the average group, ranks 11–14 +0.34 (−0.17 chop), ranks 15–40 a flat ~+0.3; deployed rotation (14) +0.98. The decile gradient is a staircase overall but reverses in Sep and Nov. No selector change proposed.
- **PICKS-3B-FOCUSTEST:** `tests/test_pwa_focus_parity.py` (Playwright, real 2026-12-10 pool in `tests/fixtures/focus_parity/`, clock pinned) checks that the PWA Focus list matches `replay_picks` (same names, score ±1 on the ×100 badge). Mutation-checked. The only gap: the app counts days-to-earnings from today, the replay from the picks date (HEI 25 vs 31). `replay(..., as_of=)` was added, and `collect_morning` now passes today, so the 10:05 scrape universe matches what the app shows.
- SPRINT: stale 🟡 rows closed (PART-TDZ, AI-STALE-SHA, BURST-CHIP-WRAP, THEME-BREADTH). CHORE-1 re-checked: `Infrastructure Operations` is still a live Finviz filter with no members, so it is not stale; suggest closing.

**Owner said yes (both done):**
1. **PR #489** conflict resolution pushed to `claude/laughing-brown-26vqrf` (merge with default, both CI jobs kept in tests.yml, SPRINT/notes unioned, `test_collect_parsing.py` updated for REPO-GUARDS-4's raise, ATRP stub fix in the morning test, REPO-GUARDS test switched to `test_playwright_tests_are_found_by_the_ci_grep`).
2. **SPY backfill:** new `scripts/backfill_bench_perf.py` (+ tests) wrote 12 SPY rows 11-04 → 11-19, perf_* only, from Yahoo daily closes (Finviz windows measured: 1/5/21/63/126 sessions, year = 365 calendar days, ytd vs prior-year close; matches existing rows to 0.02pp). Reran `compute_deltas.py` 11-04 → 12-10. Those 12 dates had no delta rows at all (snapshots were backfilled in #468 without deltas), so +132 sector / +1,728 industry rows; existing rows changed only in rs_slope/rs_accel/rs_new_high/rs_cross on 11-20 → 12-09.

3. **Watchlist fetch loop (app bug, found via #489's CI):** a failed `/watchlist` fetch made Lookup/Picks re-render and refetch forever. I fixed it here first, then found #489's session fixed it too (WATCHLIST-LOOP, more complete: also clears the flag on sign-in/refresh; same release number 2026.12.11.7). Dropped my copy so the two PRs don't collide; #489 carries the fix.
4. **BENCH-1130 / BENCH-GAP-2 (owner yes):** SPY 2026-11-30 row rewritten from Yahoo via new `--replace` mode (it was a Dec 1 pre-market scrape: perf_day 0.29 → 0.63); deltas rerun 11-30 → 12-10 (RS columns only). QQQ/IWM filled 09-28 → 11-19 (they had never been collected before 11-20). After this, every benchmark ticker has a row on every session since 09-28.

**Note:** once #489 merges, the `--ignore=tests/test_pwa_focus_parity.py` line this PR adds goes away with the grep switch. Whichever PR merges second resolves one trivial conflict in tests.yml.

**Next:** today's live checks from the previous sweep still apply: the EOD AI run uses the fresh snapshot (AI-STALE-SHA), the 10:05 morning log shows no 30 s waits (FINVIZ-GRID-WAIT), and the first scheduled PWA smoke fires around 01:17 UTC. EMRG-19: re-run around 2026-12-16, when live v5/v6 rows settle.

---
## 2026-12-11 — PR #507 review + merge, fast follows

**Status:** safe to close once the fast-follow PR merges.

- **PR #507 merged** (squash `2f89e36d`) after resolving conflicts with #489 (tests.yml took the grep-based browser-test discovery; SPRINT/notes unioned). CI fully green incl. the 4 Playwright shards; 1,526 non-browser tests pass locally. Data checked: headers unchanged, no dup keys, SPY/QQQ/IWM have a row on every session since 09-28.
- **Fast follows (this PR):** (1) Focus score badge in `docs/index.html` gets `data-focus-ticker` / `data-focus-score`; `test_pwa_focus_parity.py` reads those instead of the `text-indigo-300` class and the "strip trailing digits" ticker parse. No visible change (`no-release`). (2) Agent feed: manifest `notes` from `build_signals.HISTORY_NOTES` (benchmark backfill caveat), `SCHEMA_VERSION` 2.0 → 2.1 (additive), README/CLAUDE.md rows, test.
- **SPRINT:** BENCH-QUOTE-FIX-4 (done by #507) and BENCH-ETF-3 (done here) closed.
- **Live checks still open:** tonight's EOD deltas for 12-11 have `rs_*` filled; tomorrow's 10:05 morning run uses `as_of=today` (only names with earnings 3–10 days out should move); the next `build_signals` run writes `notes` + `schema_version` 2.1 to `data/api/manifest.json`. EMRG-19 re-run ~2026-12-16. Merged branch `claude/affectionate-noether-ecxj2x` could not be deleted from here (proxy 403); delete in the GitHub UI.
## 2026-12-11 — Autonomous sweep: picks report headline, browser-test hygiene, issue triage

**Status:** PR open on `claude/focused-turing-yl093v`; safe to close once CI is green and it merges.

**What landed:**
- **#403 (picks report):** `evaluate_picks.py --report` now leads with exMED / exNONSEL, prints a per-horizon "SPY vs median group" gap table (`benchmark_gap()`), and puts exSPY last with a flag. Real data: at h=10 exSPY −0.99, of which +0.45 is SPY beating the median group; exMED −0.42. Low-sample caveat reworded to the owner's language. README row updated.
- **PW-CI-FOLLOWUPS (1)–(4), #509–#512** (done by a subagent, reviewed here): `/watchlist` stubbed in every signed-in `_mock_worker`; repo guard checks the shard regex; stale `--ignore=` advice removed from planning docs/docstrings; new `tests/static_server.py` free-port server in every browser test except `test_pwa_focus_parity.py` (#475 touches it); Tailwind/PapaParse CDNs stubbed in `test_functional_playwright.py` (Tailwind stub = a `.hidden` rule, the intro tests need it). Verified here: 80 browser tests across 5 converted files pass; the Streamlit selector test can't start in the sandbox (fails on base too).
- **Issues:** closed #389 (test exists), #414 (capture aged out, `eval_ai --all` green), #406 (both parts resolved); closed #401/#402 not-planned (working agreement rejects intervals / "underpowered" framing); #405 got the 103-date update (emerging's edge didn't hold; leaders still 13 of ~27 slots and lag).
- **SPRINT:** stale PLAN-1, BENCH-ETF-1, AI-EVAL-EXCLUDE, WS5-2 rows moved to Done (each re-checked live).
- **Live check:** FINVIZ-GRID-WAIT fix confirmed — today's 10:05 morning run scraped 77 tickers in ~56 s.

**Needs owner:** #405 / ADR-007 slot caps — leaders hold 13 of ~27 daily slots and lag the average group (−0.89 at 10 sessions on 103 dates) while regime ranks 1–10 lead (+1.25). Trading call, not mechanics.

**Next:** after #475 merges: reword the port rule in branch-commit-discipline.md to point at `tests/static_server.py`, convert `test_pwa_focus_parity.py`. Tonight: AI-STALE-SHA first live check (EOD AI run uses the fresh snapshot).

---

## 2026-12-12 — PR #516 merged; PW-CI-FOLLOWUPS closed

**Status:** PR open; safe to close once CI is green and it merges.

- Merged #516 (free-port browser tests, picks report leads with exMED) after resolving notes-only conflicts with the default branch; all 13 checks green.
- This PR: `test_pwa_focus_parity.py` now uses `tests/static_server.py` (no browser test uses a fixed port any more); the rule in `branch-commit-discipline.md` says to use that server instead of "a port no other file uses". PW-CI-FOLLOWUPS marked done.
- Next: CI-FAST-WAITS (replace fixed sleeps in browser tests) is now unblocked.

---

## 2026-12-12 — CI-FAST-PIPELINE-CHROMIUM

**Status:** PR open; safe to close after merge.
- #517 merged (shard Chromium install 6–11 s, no apt on any shard). #508 closed: owner set the ruleset (6 required checks; "up to date" left off on purpose, data bots push several times a day).
- Same launch-check-then-apt step now in the 8 data workflows (collect, collect_held, collect_held_preclose, collect_morning, collect_picks, collect_preclose_status, probe_picks, theme_breadth) and `smoke_live.yml`. Same runner (ubuntu-22.04) and Playwright pin (1.44.0) as the proven shards; on a failed launch it falls back to the old apt install, so worst case is the old speed.
- **Check:** next 10:05 morning run and tonight's EOD/picks logs: `Install dependencies` shorter, no `::warning::Chromium launch failed`.
- Still open: CI-FAST-WAITS.

---
## 2026-12-12 — CI speed: faster browser-test shards (CI-FAST)

**Status:** PR open; safe to close once CI is green and it merges.

**Measured first (CI, last 40 PR runs):** PRs that skip browser tests already finish in ~1 min.
PRs touching `docs/`/dashboard take ~3.5–4 min, almost all of it the 4 browser shards
(~45 s pip install + 125–150 s tests each).

**Landed (one PR):**
- `tests/pw_shared.py` + `tests/conftest.py`: one Chromium for the whole pytest run; every
  `browser.new_page()`/`new_context()` is a fresh context, closed on `browser.close()` or at the
  end of the `with sync_playwright()` block. No test file edited. Local browser suite 524 s → 452 s,
  same results. `PW_SHARED_BROWSER=0` turns it off. Test: `tests/test_pw_shared.py`.
- `tests.yml`: shards install `requirements-test.txt` + dev only; the shard holding
  `tests/test_functional_playwright.py` (Streamlit) also installs streamlit/plotly/pyarrow at the
  `requirements.txt` pins. Files dealt by measured time (`tests/browser_test_times.json`,
  fallback 2.5 s per test). `--durations=15` in the shard log for the next tuning pass.

**Not done, tracked:** CI-FAST-WAITS (285 fixed sleeps ≈ 2 min of suite; needs per-wait conditions).
Auto-merge for the auto tier still waits on the owner (OPS.md § 4).

**Next:** compare the PR's shard times with the ~200 s baseline; if a shard shows a missing
import, add that package to `requirements-test.txt`.

---

## 2026-12-12 — Merge PR #520 (CI-FAST); branch ruleset blocked data pushes

**Status:** safe to close.

- Merged #520 (shared Chromium for browser tests, slimmer shards). All 13 checks were green.
- **Incident:** the owner turned on the "Dec 2026 CI" ruleset (06:24 UTC today) on the default branch, with required status checks and an empty bypass list. That rejected the Daily Picks backstop's `data/api/` push (GH013). Every data workflow pushes straight to the branch, so Monday's collection would have failed too. GitHub Actions can't be added as a bypass actor on this personal-account repo. Fix: the owner removed **only** "Require status checks to pass" and kept "Restrict deletions" and "Block force pushes". The failed backstop run was rerun after the change.
- **Rule for later:** don't re-add required status checks on the default branch unless the data workflows push with a token that can bypass the rule (see CI-AUTOMERGE).
- Sprint: closed CI-PORTS (done in #516) and removed the duplicate CI-FAST-WAITS row.

**Next:** CI-FAST-WAITS, file by file, starting with `test_pwa_positions.py` (51 sleeps). Each sleep needs a real wait condition, and each file needs a local browser run before its PR.

---
## 2026-12-12 — CI-FAST-WAITS: real waits in browser tests

**Status:** PR open; safe to close once CI is green and it merges.

- Earlier in this session: merged #475 (CI-GATES) after resolving a notes-only conflict; all 13 checks green. My advice to the owner to turn on "require status checks" caused the ruleset incident logged above (data workflows push straight to the default branch). Lesson: check who pushes to a branch before recommending a branch rule.
- This PR: every browser test now waits for what its assertion reads instead of sleeping. New `tests/pw_waits.py` (`wait_app_ready` = first `loadAndRender()` finished: `#refresh-btn svg` not `.spinning` + `ws5ConfirmTakeIt` defined; `wait_html`; `wait_until` for captured requests; `WAIT_MS` 10 s). Short fixed waits remain only behind negative checks, each commented; the WATCHLIST-LOOP regression test keeps 1 s.
- Local: browser suite 452 s → 111 s, 186/186 on 3 full runs; each file also passed 4–5 runs alone. `tests/browser_test_times.json` refreshed so shards stay balanced.
- Local browser runs need `ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1259` (pip playwright now expects rev 1259; session-only).
- Gotcha: Tailwind is stubbed in some tests, so `hidden` has no CSS; wait on `classList.contains('hidden')`, not Playwright `state="hidden"`.

**Next:** watch the PR's shard times (expect ~1 min of tests per shard). If a shard flakes on a `wait_*` timeout, raise that one wait's condition, don't put the sleep back.

---

## 2026-12-12 — Autonomous sweep: year-end rollover audit (holiday label, YTD reset)

**Status:** PR open (owner merges). Safe to close once it merges; should merge before 2026-12-28.

- **Checked first:** live app smoke clean on all tabs, `validate_data` OK, pipeline green since 11-20 (the 12-12 10:20 UTC AI failure was the ruleset GH013; 12-11 AI already landed). Closed #509–#512 (done in #516) and #256 (Gemini 2.5 no longer used).
- **FRESH-HOLIDAY:** `freshnessLabel()` knew weekends only, so the Monday after Christmas/New Year's and the Tuesday after a Monday holiday read red "Stale · 4d". Now counts sessions in the gap with a JS `NYSE_HOLIDAYS` (drift-guarded vs `collect.py` by `tests/test_pwa_freshness.py`). Also fixed: Sunday with Thursday data said "Weekend" (Friday missed).
- **YTD-RESET:** Finviz YTD restarts in January; YTD rank deltas across Jan 1 would be median 49 places vs 4 (measured on 12-11 data). `compute_deltas` now blanks `rank_ytd_delta_Wd`/`perf_ytd_delta_Wd` when the lookback date is last year, `rank_trend_slope` uses this year's sessions only; Movers placeholder explains it. Rerunning 12-11: no diff.
- **Checked, no bug:** `archive_bars` ISO week 53 (uses iso_year for folder and name); holiday guards in collect/morning/held/picks; NYSE 2027 table (fixed a wrong comment about 2027-12-31).
- **Filed #523 HALF-DAY-PRECLOSE:** on 13:00-close days the 15:30/15:40 pre-close reads run after the close (labels only). Needs owner call.

**Live checks:** 2026-12-28 header says "Holiday · data from Dec 24" in grey. 2027-01-04..08 YTD 5d deltas blank, filled from 01-11; Movers YTD shows the "restarted" message.

**Same sweep, other PRs (each independent, owner merges):**
- **#525** (tier auto): fixes the `test_pwa_manual_entry` CI flake (form opened before the three worker fetches settled and re-rendered it). It hit #524 shard 3 and #527 shard 3; reruns passed.
- **#526** TAXONOMY-DRIFT (#265): `validate_data.py` now fails when the newest date has a sector/industry name missing from `finviz_sector_industry_map.json` (fix: re-run `seed_taxonomy.py`).
- **#527** CI-LINT-2: ruff now also checks F401/F541/F841/B023; 35 findings fixed (two real late-binding closures in `archive_bars.py`/`picks_metrics.py`, both made explicit).
- **#528** (#274): picks gate window 120 min confirmed sufficient from 79 EOD runs (finish p95 5.3 min after 17:00, longest run 11.7 min). Docs only.
- **Not touched, owner's call:** 12 stale open PRs (#362 #361 #358 #357 #278 #277 #172 #148 #146 #95 #76 #55); #357/#358 (WS5-4b) hold real unmerged work.

---
## 2026-12-14 — Autonomous sweep: rotation map, phone tab bar, Movers overlap, copy fixes

**Status:** PR #530 open (owner merges). Safe to close once it merges.

**Found by using the live app on an iPhone 13 viewport (`pwa_smoke.js` screenshots), then built:**
- **ROTMAP (feature):** vs Mkt → Map. Each group at (long-term, recent) month-scaled RS vs SPY, the same numbers as `rsQuadrant()`, so the corners are the existing four labels. Trail 5/10/20 sessions (thinned to ~6 dots), sector chips for industries ("All" = dots only), tap a dot to highlight its trail, a strip that opens Lookup, and a "changed quadrant since <date>" list. **ROTMAP-PICKS:** sky ring on industries with picks today; "N picks →" uses `showPicksForGroup()`. Client-side from `deltaAll`, nothing stored. Example on 12-11 data: Aerospace & Defense went Lagging → Leading in 10 sessions, with 46 picks.
- **TAB-SCROLL (bug):** 10 `flex-1` tabs on 390px: labels ran together, "vs Mkt" wrapped, "Positions" was cut off. The bar now scrolls sideways and `scrollActiveTabIntoView()` brings the active tab into view.
- **MOVERS-SPLIT (bug):** with 11 sectors the top-10/bottom-10 slices overlapped, so the same sector appeared as both gainer and loser. Now moved-up / moved-down only, an unchanged count, and singular "spot".
- **COPY-PICKS-50MA:** the Picks intro claimed every name is above its 50MA. 43 of 238 weren't; the wide screener dropped `ta_sma50_pa` on 06-24, and the base filter also passes names above the 200MA. Guide/moaty `atr_ext_50` said ≤5× actionable; the app uses 4×.
- Reviewer subagent found no correctness bugs. Its three nits are fixed (the sector chip scrolls back into view, the moved list only includes groups present at the trail start, the release note wording).
- **Caught before merge:** an unescaped apostrophe in a GUIDE `detail` string was a syntax error that would have blanked the app. `check_static` (CI lint) catches it. Lesson: run `python3 scripts/check_static.py` after every edit to a GUIDE string, not only at PR time.
- Preview page for the owner: https://claude.ai/artifact/XX8Fok1MpgpGeHKYvLVryb (source in `planning/mocks/rotmap-2026-12-14/`).

**Open (tracked):** ROTMAP-LIVE (owner's read on trail zig-zag; a taste call). Industry labels overlap in a sector with 20+ industries (Industrials has 24); accepted for now.

**Next:** after merge, run `node scripts/dev/pwa_smoke.js` on the live app, check that release is 2026.12.14, and open vs Mkt → Map on the phone.

---
## 2026-12-14 — What's New and Guide made readable (HUB-READ, GUIDE-LIVE)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** What's New and Guide are verbose and cramped; small changes shouldn't get their own entries; set rules for later.

**Landed (one PR):**
- **What's New:** 135 entries → 8 (Dec by week, Jun–Sep one per month; notes text 59k → 3.7k chars). Full old history kept in `knowledge/changelog/releases-full-2026-06-09_to_2026-12-14.json`. Rows are accordions (dot + title + date), month headers, only the newest open. NEW marks entries newer than the seen version captured at hub open (`hubSeenBefore`, versions compared numerically, so a seen version that no longer exists still works). A note starting `"Picks: "` (labels in `RELEASE_NOTE_TABS`) renders a button that opens the tab.
- **Guide:** closed row shows label + one-liner (clamped to 2 lines); open shows ≤3 detail bullets + "On [tab]" buttons. Details rewritten (Guide text 20.7k → 11.6k chars): internal names, phase ids and stale lines removed (avg $ volume said the Focus floor was "a planned follow-up"). Six long one-liners shortened, synced to `knowledge/moaty-metrics.md`. Legend split into per-visual accordions tagged with tabs, filtered by the chip (`guideLegendSections()`); tab intro line from the Start Here tour; new Morning chip (opening_range moved to it).
- **GUIDE-LIVE (the surprise):** opened group metrics show "Today (Dec 11) · highest Advertising Agencies +10.8pp · lowest Solar −12.7pp" from the loaded industries deltas; ties are counted ("20 industries at 100%"), quadrant/map show counts, 20d high/cross list names. A name opens Lookup.
- **Start Here:** tour said "Your 8 tabs"; now lists all 10 (Morning, Positions added to `WELCOME` + `product-intro-copy.md`). `test_pwa_intro` now requires every tab instead of a count of 8. `INTRO_KEY` not bumped.
- **Rules + tests:** `docs/CLAUDE.md` § Writing What's New and Guide copy (fold small changes into the newest entry, caps, roll-up). Caps tested in `test_guide_releases.py` (title 60, ≤6 notes × 140, ≤2 entries per date, Guide one-liner 170, detail ≤3 bullets / 420 chars). Pointers in root CLAUDE.md and branch-commit-discipline.md. Two Playwright tests in `TestPWAHub`.

**Tests:** 1787 non-browser + browser files pass locally; the Streamlit lookback test still can't start in the sandbox (same on base).

Preview for the owner: https://claude.ai/artifact/LapCjVq1pEaZEW8Y8kb5Ve (source `planning/mocks/hub-read-2026-12-14/`).

**Next:** after merge, `node scripts/dev/pwa_smoke.js` on live, release should read 2026.12.14.1; open ⓘ on the phone. Each later release: fold small changes (see the new rules).

---
## 2026-12-14 — Market tape upgrade (TAPE-5)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** make the Today-tab market tape better, maybe pull in sections from other tabs; work autonomously.

**Found on the live app (iPhone 13 viewport):** the tape said "Trending" in green on 12/11 while SPY was −3.2% over the window, −5.8% under its 50MA and −4.1% under its 200MA. The efficiency ratio has no sign. Of the 6 Trending days in the last 30 sessions, 5 were SPY falling.

**Landed (one PR, client-side only, no CSV change):**
- **Direction:** Trending/Drifting read "Trending down ▼" / "Drifting up ▲" (`tapeLabel()`); a line under the header gives SPY's 10-session % and how long the state has held (`tapeStreak()`: "1 session in this state (before: Choppy 3)").
- **History strip:** `computeTapeSeries()` (refactor of `computeMarketTape()`, which is now its last element; same numbers): one read per session with a point-in-time median. Last `TAPE_HISTORY_SESSIONS` (30) as coloured cells (▲/▼ on directional ones), SPY path + all-industries % above 21EMA drawn under them. Tap a cell → readout (date, state, SPY %, dir, swings, % above 21EMA), "Today →" clears.
- **Index rows:** `TAPE_INDEX_TICKERS` SPY, QQQ (IWM left out: owner "not my process"): day, week, price vs 20/50/200MA, % below 52W high, from the newest `benchmark/snapshots.csv` row (`computeIndexRows()`; parses Finviz text like "781.62-9.77%").
- **Participation (from Strength):** `computeParticipationTotals()` = member-weighted mean of `breadth_recent.json` → 31% above 21EMA, 23% above 10SMA on 12/11 (59% five sessions earlier), broad-thrust line (12/1: 18 of 46), button to Strength → Participation. Lazy-loads the file and re-renders once.
- Guide `market_tape` detail rewritten (3 bullets), moaty-metrics, README + docs/CLAUDE.md rows for the 3 constants. Release folded into 12-14 (2 entries/date cap): `2026.12.14.2`, sw `finviz-v140`.
- Tests: `tests/test_pwa_tape_history.py` (Node, 5), new Playwright test in `test_pwa_tape_chips.py`; that file now stubs `breadth_recent.json` and waits for it (the lazy re-render would otherwise overwrite injected HTML). 1806 pass; Streamlit lookback test still can't start in the sandbox (same on base).
- ID note: TAPE-2 was already taken (cutoff tuning), so this is TAPE-5. TAPE-6 opened (card length, owner taste).

Preview for the owner: https://claude.ai/artifact/RLLHgkiHYgXPn573zXrtQK (source `planning/mocks/market-tape-2026-12-14/`).

**Next:** after merge, `node scripts/dev/pwa_smoke.js` on live (release 2026.12.14.2) and look at Today on the phone.

---
## 2026-12-14 — AI daily brief, figure checks, Lookup mentions (AI-BRIEF)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** improve the AI integrations (AI tab and maybe other tabs), autonomously.

**Found on the live AI tab:** cards are metric soup ("momentum_score 0.82"), the AI never saw SPY, breadth or the picks, and the group-chip linkify broke words ("Financial ›s"). A number check over the last 10 debug captures: 1,940 figures, 28 not in the prompt, almost all "500" (S&P 500) and thresholds; one real miss (0.467 on 12-02).

**Landed (one PR, no CSV change):**
- `scripts/ai_brief.py` (new): inputs for a `brief` task — tape (Python port of `computeTapeSeries`, parity-tested on the real benchmark file), SPY/QQQ rows, participation (member-weighted, vs 5 sessions earlier), Rotation top 14 + sustained leaders with sector and pick counts, Focus clusters via `replay_picks.replay(..., as_of=run date)`, Watch facts (earnings ≤10d, >3 ATR above 50MA). Checks: `figure_check` (every field), `brief_problems` (5 labels, figures, advice words).
- `generate_ai.py`: `brief` is the first TASK_SPEC (industry only); failed check → one retry, keep the better answer; `checks.<field>` and `signatures.<field>` stored; a rerun reuses any field whose prompt is unchanged (no call). Fixed: a resumed run overwrote provenance/captures with only the new fields.
- `generate_ai.yml` also runs after **Daily Picks Scrape** (picks land after the EOD AI run) — only `brief` regenerates.
- PWA: Daily brief card on top of the AI tab (labels open Today / Strength-participation / Momentum / Picks; tickers open Lookup), figure-check chips on brief/note/briefing cards, Lookup "In the AI notes" card for groups, chip linkify whole-word fix, share text leads with the brief. Guide entries `ai_brief`, `ai_figure_check` (+ moaty-metrics). Release folded into 12-14 (now 2026.12.14.3), sw v141.
- Docs: README (AI daily brief table, MAX_API_CALLS note), scripts/CLAUDE.md § AI daily brief, docs/CLAUDE.md § AI tab brief, root CLAUDE.md key-scripts row.
- Tests: `test_ai_brief.py` (18), `test_pwa_ai_brief.py` (3 Node + 3 Playwright), `test_generate_ai.py` (+5), prompt snapshot `brief_industry.txt` reading frozen `tests/fixtures/ai/brief_data/` with Focus replay stubbed. 1,635 non-browser + 175 browser tests pass; Streamlit lookback test can't start in the sandbox (same on base). Smoke: all clear.
- Spend: ~$0.02 of Gemini (owner's Vertex key) on real test calls; local run outputs reverted, nothing committed under data/.

Preview for the owner: https://claude.ai/artifact/CY61cN7aGQauTGEx2bFPCj (source `planning/mocks/ai-brief-2026-12-14/`).

**Next:** AI-BRIEF-LIVE (check first live brief + the picks rerun logs 1 call), AI-TASKS-TRADER (owner taste: which old cards to keep / feed them the brief's context), AI-FIGCHECK-ALERT.

---
## 2026-12-14 — Lookup upgrade: stock setup, group insides, clearer labels (LOOKUP-SETUP / LOOKUP-INSIDE / LOOKUP-LABELS)

**Status:** PR open (owner merges). Safe to close once it merges; then do LOOKUP-SETUP-LIVE.

**Owner ask:** make Lookup better, maybe package sections from other tabs, clearer terms; work autonomously.

**Found on the live app (iPhone 13):** a ticker lookup showed only exchange + market cap for the stock itself (stock facts appeared only when it was in today's picks), then two long group cards; the Signal card says "lean on the stock's own setup" with none shown. Unlabelled/unclear rows: "Rank (wk) ▲ +12 this wk ▼36 over 50d", "Rank floor", "Raw Perf" dots, an unlabelled vs-S&P dot row, "YTD · univ". The Guide's `rank_floor` one-liner was wrong ("the lowest it has dropped to"; it is today's worst of month/quarter/half rank).

**Landed (one PR, no CSV change):**
- Worker `GET /bars?t=X` (ticker-lookup): Yahoo 1y daily OHLCV proxy (Yahoo sends no CORS header), edge Cache API 15 min (`BARS_CACHE_SECONDS`; not KV, free-plan write cap), JSON errors. `worker/test/bars.test.js`.
- PWA "This stock" card (`computeStockSetup`, pure): price/day %, 120-session sparkline with 21EMA/50MA, vs 21EMA/50MA/200MA in % and ATR (50MA ATR in the owner's ATR bands), Wilder ATR(14) + ATR %, 52W high, volume ÷ 50-day avg, 1mo/3mo return vs SPY, Stage 2, shared position chips. Checked against Finviz's SPY row for 12/11: identical to 0.01 on 20/50/200MA %, 52W high, perf month/quarter.
- "Inside <group>" card: `groupParticipation` (breadth_recent.json, member-weighted for sectors, thrust date), all-industries %, industry members (`industry_members.json`) as chips (largest first, • = today's picks, tap → Lookup, Finviz charts link); sector lists each industry's %.
- Labels + `guideInfoBtn` ⓘ on each group-card row; Signal evidence says "week rank ▲N in 5d". Guide `participation` now tagged lookup.
- Release folded into 12-14 (cap 2/date): the vs Mkt entry became `2026.12.14.4` with 3 Lookup bullets; sw `finviz-v142`.
- Tests: `test_pwa_lookup_inside.py` (8 Node), `test_pwa_lookup_setup.py` (3 Playwright), label strings updated in `test_pwa_ai_group_chips.py`, guide-link check now also reads `guideInfoBtn('id')`. Full suite 1,850 pass (Streamlit lookback test can't start here, same on base). Local smoke: all clear.
- Could not reproduce the owner's screenshot of Strength → Participation stuck on "Loading…" → SPRINT PART-STUCK.

Preview for the owner: https://claude.ai/artifact/P4yyc6MNzVx91AQSVELCt1 (source `planning/mocks/lookup-upgrade-2026-12-14/`).

**Next:** LOOKUP-SETUP-LIVE right after merge (curl `/bars?t=SPY` on the live worker; if Yahoo refuses Cloudflare, the card shows a Retry line). `node scripts/dev/pwa_smoke.js` on live (release 2026.12.14.4). LOOKUP-THEMES is an owner taste call.

---
## 2026-12-14 — PR 535 post-merge checks (LOOKUP-SETUP-LIVE)

**Status:** safe to close. Notes-only PR (this one) merged on the owner's say-so.

**Checked after PR #535 merged (merge 131e069b on default):**
- CI on the merge commit: Tests (incl. 4 Playwright shards), Deploy Cloudflare Workers (all 3; ticker-lookup new version uploaded, worker vitest 56 passed), PWA smoke on the live app (release 2026.12.14.4, all 10 tabs clear), Live Smoke Check ("0 problems"). One Live Smoke run was cancelled, superseded by the run after the worker deploy.
- `/bars?t=SPY` on the live worker: 252 daily bars 2025-12-12 → 2026-12-11. Yahoo answers Cloudflare egress, so BARS-NEGCACHE's precondition is met.
- Live app, phone width: Lookup NVDA → "This stock" card loaded; "Inside Semiconductors" showed 30% of 40 largest above 21EMA and the member list; tapping AVGO looked it up.

**How:** the cloud session's network blocks `*.workers.dev` and `clarencelam2000.github.io` (both open on 12-11), so both live checks ran in the project's cloud browser. Console messages aren't visible there.

**Next:** BARS-NEGCACHE (now worth doing per its own note), LOOKUP-THEMES (owner taste), PART-STUCK.

---
## 2026-12-14 — Theme radar from the Martin Luk / Qullamaggie article (THEME-RADAR)

**Status:** PR open (owner merges). Safe to close once it merges; then do THEME-RADAR-LIVE.

**Owner ask:** read 8 screenshots of an X article on how themes unfold (Martin Luk, Qullamaggie, Minervini, Bonde, Kell), experiment, implement what's worth it autonomously, write down what was deferred.

**Landed (one PR, no CSV schema change, new DERIVED JSON only):**
- `scripts/theme_radar.py` → `data/themes/radar_recent.json` (136 industries + 40 themes, 130 sessions, 139 KB gz): per group counts of bursts ($100M+/day, +4% in 3, above 21EMA), Leading/Lagging (50 & 150 EMA), +15% in 10, 2× volume up-day surges; basket index; per-name facts today. Step in `theme_breadth.yml` (`continue-on-error`, ~1.5 min Yahoo).
- PWA Strength → Radar view (`renderRadar`, `radarFacts`, `radarWaveText`), "New burst waves" strip, sort pills, expand = chart + members by list. Lookup Inside card gets "Radar today" + the stock's own list + "Radar ›". Guide `theme_radar`. Release 2026.12.14.5, sw v143.
- Study `scripts/analyze_theme_radar.py` (+ `--picks`) → `knowledge/theme-radar-study-2026-12.md`. Headlines: 5+ volume surges beat the average group +1.1 to +1.5pp at 10 sessions in all three samples; the article's fast scan alone does not; picks whose group started a burst wave ≤5 sessions ago +2.06pp at 10 sessions (43 dates, both regimes); a stock's own burst −0.63pp.
- Tests: `test_theme_radar.py` (13), `test_analyze_theme_radar.py` (3), `test_pwa_theme_radar.py` (7, Node + Playwright).
- Owner preview: https://claude.ai/artifact/WbwPM1cuRiw5C9c3iPNbJ4 (source `planning/mocks/theme-radar-2026-12-14/`).

**Checks:** 1,817 non-browser tests pass; radar/participation/lookup/guide browser tests pass; smoke clean on all tabs. `test_functional_playwright.py::test_lookback_selectbox_options` (Streamlit) fails in this sandbox on the base commit too, not from this PR.

**Open question for owner:** default Radar sort ◆ surge instead of ⚡ burst (recommended, mild).

**Next:** THEME-RADAR-LIVE (first Actions run), THEME-RADAR-PICKS (owner yes needed), THEME-RADAR-AI, THEME-RADAR-FEED, THEME-RADAR-PIT.

**Follow-up in the same PR (owner "Sure yes", 2026-12-14):** Themes tab after Today (Radar + Participation moved off Strength; Strength keeps Sustained / All Green), intro card with trader attribution, trader pills (picking one shows only that trader's columns and sort; burst-wave strip only where ⚡ shows), saved sort/trader/sub-view (`RADAR_PREFS_KEY`), a Today "New burst waves" line (`radarNewWaves()`, nothing when none). Default sort stays ⚡ (R test ranked fresh bursts above surges). Kind toggle now reads "Industries / Finviz themes" so "Themes" isn't used twice. Tour says 11 tabs; `smoke_live.py` TABS gained `themes`. Today now lazy-loads `radar_recent.json` (~630 KB) for the line.

---

## 2026-12-14 — Review of PR #538 (theme radar) + follow-up: Today file size, Yahoo politeness, stale radar

**Status:** follow-up PR open, safe to close once it merges.

**Review of #538 (merged):** sound overall; no ground-truth CSV, facts-only UI. Issues found: (1) Today
pulled the full 630 KB radar file; (2) the file is rewritten and committed daily (~150 MB/yr of history);
(3) the "+2.1pp" headline in the PR rests on few dates with overlapping windows and flips sign in
2018/2020/2022 of the 10-year rerun (evidence for THEME-RADAR-PICKS, not enough to change scoring);
(4) the radar step had never run on Actions; ~2,300 unpaced Yahoo calls, and a failed fetch kept the old
file silently (exit 0, no stale marker in the app). Minor: `basket_index` drops the return across a
member's missing bar.

**Follow-up PR (this branch):**
- RADAR-TODAY-SIZE: `radar_waves.json` (burst counts only, ~54 KB) written by the same run; Today reads it.
- RADAR-YAHOO: shared `Throttle` (gap 0.12 s + jitter across workers), 429/403 → all workers pause
  (Retry-After, ≤120 s), stop after 5; 404 not retried; `MIN_SYMBOL_SHARE` 0.9; exit 1 when the old
  files are kept so the step shows red.
- RADAR-STALE: `coverage {symbols, priced}` in the file (schema 2); Themes shows stocks priced and an
  amber line when the radar's last date is before the newest snapshot date; Today line adds "as of M/D".
- The existing `radar_recent.json` was left as-is (no invented coverage); `radar_waves.json` derived from it.

**Next:** THEME-RADAR-LIVE (check tonight's run: step green, `generated_at`, `coverage`); RADAR-FILE-SIZE;
RADAR-INCREMENTAL only if Yahoo starts limiting.

---
## 2026-12-14 — Lookup week-rank chart (LOOKUP-CHART)

**Status:** PR open (owner merges). Safe to close once it merges; then LOOKUP-CHART-LIVE.

**Owner ask:** the Lookup "Week rank · last 30d" sparkline is too short, hard to read, tap targets hard to hit; annotations/signals on it would be cool; work autonomously.

**Found:** 48px SVG auto-ranged to the window's own min/max (so #22–#143 filled the height), circles/text squashed by `preserveAspectRatio="none"`, no `touch-action` so iOS took any drag as a scroll and cancelled the scrub, and the tip hid on finger lift (a tap showed nothing).

**Landed (one PR, no CSV change):**
- `rankChartModel()` (pure) + `rankSparkline(name, groupKey, n, rangeKey)`: 120px plot, fixed 1..n scale, shaded top ¼ band, grid labels + last-rank pill in a gutter, dashed month rank, "best #N" marker, date axis, daily beat-S&P (1mo) strip (tall cell = `rs_new_high`, which can be true while still behind S&P), counts line. 1M/3M/6M pills (saved, `fvt_rank_chart_range_v1`), re-render only the chart block.
- Scrub: `touch-action:pan-y`, reading stays after lift, tap elsewhere clears; tip shows date, week rank, day change, month rank, vs S&P; **drag-to-measure** (rank move between two sessions + RS then/now).
- Guide `rank_chart` (+ moaty-metrics), README + docs/CLAUDE.md constants, release folded into 12-14 (now 2026.12.14.5), sw v143.
- Tests: `tests/test_pwa_rank_chart.py` (3 Node + 3 Playwright, touch context). Full suite green except the Streamlit lookback test that can't start in the sandbox (same on base). Local smoke all clear.

**Next:** LOOKUP-CHART-LIVE (real iPhone: tap/drag/scroll feel), LOOKUP-CHART-REUSE (owner taste).

---
## 2026-12-14 — Merged #537 (rank chart); radar burst days on the rank chart (RANK-CHART-RADAR)

**Status:** PR open (owner tier), safe to close once it merges; then LOOKUP-CHART-LIVE on a real iPhone.

**Landed:** #537 merged after resolving conflicts with #538 (one 12-14 release entry). Then, in one PR:
- Lookup rank chart, industries only: amber burst-day row from the theme radar, ⚡ + faint line on
  new-wave days, tip "N bursting", drag shows burst days in range, counts line "burst days N/M".
  Pure `rankChartBursts()`; reuses `state.radarData` (Lookup already loads it) or `radarWaves`.
- PART-STUCK: `fetchSide()` puts a 20 s `AbortSignal.timeout` on participation / members / radar loads.
- Release folded into 2026.12.14.8, sw v146. Guide `rank_chart` rewritten to fit the 420-char cap.
- Study `knowledge/rank-chart-radar-waves-2026-12.md` (research only): ⚡ sits on a week-rank spike
  that already happened; week rank then falls back mechanically; month rank is the follow-through line.

**Checks:** full suite 1,893 passed (Streamlit lookback test deselected, sandbox-only). Browser tests
ran here by symlinking `/opt/pw-browsers/chromium_headless_shell-1259` → `-1243` (sandbox only).

**Next:** LOOKUP-CHART-LIVE, RANK-CHART-RADAR-STUDY, LOOKUP-CHART-REUSE (owner taste).

---
## 2026-12-14 — Lookup themes, card rank lines, Picks ⚡ wave chip (owner yes on backlog ideas)

**Status:** PR open (owner tier), safe to close once it merges. #541 and #542 merged by owner request.

**Landed (one PR, no CSV change):**
- **LOOKUP-THEMES:** Lookup lists the stock's Finviz themes (smallest first, each theme's % above the
  21EMA, tap → Radar). Owner asked "why ≤ 5?": it was an unmeasured guess in the backlog note. Data
  (953 $1B+ theme stocks): 594 in 1, 187 in 2, 81 in 3, 44 in 4, then a tail to 21 (MSFT 18, NVDA 17).
  Built with no hiding: ≤ 3 open, more behind "In N Finviz themes", 3 = `THEME_MAX_SHARED` (theme
  breadth already drops 4+-theme stocks; the block says so). Guard test keeps the two equal.
- **CARD-RANK-SPARK:** small rank line on Movers (chosen rank over the window) and Momentum (month rank,
  21 sessions; week rank zigzagged at 56 px) cards. Captions added.
- **THEME-RADAR-PICKS (chip only):** "⚡ wave M/D" on Picks rows whose Industry started a new burst wave
  in the last 5 radar sessions. No chip today (only Airlines has a fresh wave; no Airlines picks).
- Release folded into 2026.12.14.9, sw v147.

**Checks:** full suite 1,906 passed (Streamlit lookback deselected); local smoke all clear.

**Next:** LOOKUP-CHART-LIVE (iPhone), RANK-CHART-RADAR-STUDY, a Focus input for the wave (needs owner yes).

---
## 2026-12-14 — Participation on the Lookup rank chart and Movers/Momentum cards

**Status:** PR open (owner tier), safe to close once it merges. #543 merged by the owner.

**Landed (one PR, no CSV change, display only):** owner asked to "integrate participation data and
metrics into what you've been working on".
- **RANK-CHART-PART:** under the Lookup week-rank chart, a panel of % of the group's largest stocks
  above the 21EMA (`breadth_recent.json`; sectors member-weighted across their industries), fixed
  0–100, dashed 30/70 thrust lines, ▲ on thrust days (industries only). Tap reads it, drag shows
  "above 21EMA a% → z%". Same x axis as the rank line, so rank vs breadth reads at a glance
  (e.g. Technology week rank #4 with only 29% of its stocks above the 21EMA).
- **CARD-PART:** Movers and Momentum card sublines add "NN% >21EMA" (loads the breadth file once).
- `LOOKUP_THEMES_OPEN` stays a literal 3: `PART_THEME_MAX_SHARED` is declared later in the IIFE
  (TDZ); a test keeps them equal.
- Release folded into 2026.12.14.10, sw v148. Guide `rank_chart` rewritten (380/420 chars).

**Next:** LOOKUP-CHART-LIVE (iPhone), RANK-CHART-RADAR-STUDY, a Focus input for the wave (needs owner yes).

---
## 2026-12-14 — Theme ranks (Themes → Ranks) + radar basket-index fix (THEME-RANKS)

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Safe to close once it merges; then THEME-RANKS-LIVE.

**Owner ask:** use the theme/industry → stock maps more; work autonomously; surprise with something high-confidence.

**Where the maps were already used:** Lookup "Inside <industry>" (members, participation, radar), Lookup Finviz themes,
Themes → Radar/Participation, rank chart breadth + bursts, Movers/Momentum card %>21EMA, Picks ⚡ wave chip, AI brief participation.
Gap: Finviz ranks industries but never its 40 themes, and nothing in the app ranked them.

**Landed (one PR, no CSV change):**
- **Themes → Ranks** (third sub-view): every Finviz theme (or industry) ranked by its radar basket return over
  1W/1M/3M, rank change vs 5/10/20 sessions (▲ = up), Climbers/Fallers sorts, 40-session rank line, ⚡ for a new wave,
  tap → Radar. Pure `basketRankSeries()`/`basketRankRows()`. Prefs saved (`fvt_theme_rank_prefs_v1`).
- **Bug fix found on the way:** radar `idx` compounded the MEAN daily move, so one bad Yahoo bar swung a basket:
  SPWR unadjusted ×43 reverse split put Energy-Renewable at +47% for the month (median stock −12.5%); AGXI's stale
  quote put Electrical Equipment & Parts at +45.5% for a week (Finviz −1.8%). Now the MEDIAN daily move (radar
  schema 3). Against Finviz industry `perf_week` (12 dates): corr 0.835 → 0.856, max error 47 → 40pp.
  The Radar chart line uses the same index, so it's fixed there too.
- Ranks show a wait line until a schema-3 radar file exists (tonight's run after merge), so no wrong ranks ship.
- Guide `theme_ranks` (+ moaty-metrics), README/CLAUDE.md constants, release folded into 2026.12.14.11, sw v149.
- Tests: `tests/test_pwa_theme_ranks.py` (3 Node + 2 Playwright), `test_basket_index_ignores_one_bad_bar`.
  Full suite 1,894 passed (Streamlit lookback deselected, sandbox only).

**Next:** THEME-RANKS-LIVE, RADAR-BAD-BARS (per-name flags), THEME-RANKS-PICKS (theme + its rank on Picks rows).

---
## 2026-12-15 — Themes → Leaders: bottom-up Minervini screen → groups (LEADERS)

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Safe to close once it merges; then LEADERS-LIVE.

**Owner ask:** use the theme/industry → stock maps more; screeners; a bottom-up view (stocks meeting criteria → which
groups they're in, like Minervini); work autonomously, surprise with something high-confidence.

**Landed (one PR, no CSV change):**
- Radar schema 4: per stock RS rating (2·r63+r126+r189+r252, percentile vs the ~2,300 radar stocks), Minervini trend
  template 0–8 (`TT_*`), % below 52-week closing high, new-high flag; per basket per session `tt`, `tt_n`, `nh`.
  No new Yahoo calls (reuses the 2y bars), ~10 s extra compute, file 634 → ~800 KB (165 KB gzip).
- **Themes → Leaders:** screen pills (template, new high, ⚡, ★, ◆, RS ≥, off high ≤, $ vol ≥; AND), groups by passing
  count/share with ticker chips (RS, % off high), Δ + 40-session line + Rising sort for template-alone / new-highs-alone,
  Stocks mode (passers with industry + themes), market line (passing count + new highs per day). Prefs saved.
- Lookup "Radar today": the stock's RS, template N of 8, distance from the 52-week high.
- **RADAR-THIN-LAST fix:** Yahoo served 12-14 with null closes for 2,298 of 2,306 names at ~20:40 ET; the radar would have
  written a 12-14 session with every count ~0. Trailing sessions under 50% priced are now dropped.
- Study `scripts/analyze_leaders.py` → `knowledge/leaders-bottom-up-2026-12.md` (research only).
- Guide `leaders` (+ moaty-metrics), README/CLAUDE.md constants, release 2026.12.15, sw v150.
- Tests: `tests/test_pwa_leaders.py` (6 Node + 2 Playwright), `tests/test_theme_radar.py` (+7), `tests/test_analyze_leaders.py`.

**Follow-up (owner questions, same PR):**
- Radar name fields `ttm` (which of the 8 checks pass, bitmask) and `tts` (sessions in a row passing). Leaders: "What's the
  trend template?" panel with a count per check, "Trend template ≥ Any/6/7/8" and "Passing ≤ 5/10/20d" pills (replaces
  the on/off toggle; saved prefs from the first version fall back to 8 of 8), "/8" column + passing-streak in Stocks,
  amber "Nd" on chips for fresh passers. Lookup names the missed checks. sw v151, one bullet folded into 2026.12.15.
- History Dec 2022 → Dec 2026 of the market line vs SPY/QQQ/IWM (5y Yahoo fetch, today's members = survivorship):
  owner Artifact + `knowledge/leaders-bottom-up-2026-12.md` § Market line history. Tracks IWM (r 0.77) more than QQQ (0.49).

**Next:** LEADERS-LIVE (tonight's run: schema 4, Leaders fills, check for the thin-session warning), LEADERS-TAPE (owner yes),
LEADERS-PICKS, LEADERS-IPO.

---
## 2026-12-15 — Trend template on Today and Picks (LEADERS-TAPE, LEADERS-PICKS) + radar study speed-up

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Owner said yes to LEADERS-TAPE and LEADERS-PICKS
after #548 merged. Safe to close once it merges.

**Landed (one PR, no CSV change):**
- `radar_waves.json` now also carries `market` {tt, tt_n, nh} (summed over industries; themes overlap so never summed)
  and each industry's last-session `tt_now` [passing, with a year of prices]. Only the last session per industry: full
  series for 145 industries would have tripled the file (~54 → ~170 KB). `validate_data` checks `market` lines up with `dates`.
- Today: "Trend template" line (`renderTodayLeadersLine`): count passing, % of members read, new highs, change vs 5/10/20d,
  40-session spark (`TODAY_LEADERS_SPARK`); tap → Themes → Leaders. Nothing until a schema-4 file.
- Picks: display-only `TT n/m` chip per row (`pickIndustryTemplate`), hidden under `LEADERS_MIN_NAMES` (5) members read.
- `name_flags(C, V, template=False)`; `analyze_theme_radar.py` uses it (it never read the template; #548 made it slower).
- Release bullet folded into 2026.12.15, sw v152. Tests: `tests/test_pwa_leaders_today_picks.py` (2 Node + 2 Playwright),
  +3 in `test_theme_radar.py`, +1 in `test_validate_data.py`.

**Next:** LEADERS-LIVE (first schema-4 radar run tonight: Leaders, the Today line and Picks chips fill in; check the
thin-session warning). LEADERS-IPO stays an idea.

---
## 2026-12-15 — Closest ETFs for every industry and Finviz theme (BASKET-ETF)

**Status:** PR open (owner tier: workflow + `docs/`). Safe to close once it merges; then BASKET-ETF-LIVE.

**Owner ask:** leverage the theme/industry → stock maps more, e.g. find ETFs per group; autonomous.

**Landed (one PR, no CSV change):**
- `scripts/basket_etfs.py`: for each radar basket, Pearson r + beta of ~150 hand-listed ETFs' daily moves vs the basket
  `idx` over 60 sessions (≥ 50 overlap, ≥ $5M/day), top 3 + SPY's r → DERIVED `data/themes/basket_etfs.json` (20 KB).
  New step in `theme_breadth.yml` after the radar (`continue-on-error`). Data-measured, not a hand map: picks
  SOXX/XSD for Semis (r .99), GDX Gold (1.0), XBI Biotech (.96), JETS Airlines (.98), BUG Cyber (.93), UFO Space (.91).
- PWA: `basketEtfFit()` (pure) shows ETFs with r ≥ `BASKET_ETF_MIN_R` 0.8 AND > SPY's r. Ranks rows "ETF X"; Radar
  detail + Lookup Inside <industry> chips (r, β, ETF 1M %; tap → Lookup). 133 of 176 baskets get one.
- Guide `basket_etfs` (+ moaty-metrics), README/CLAUDE.md constants, release 2026.12.15, sw v150.
- The committed `basket_etfs.json` was built from a local schema-3 radar run (median idx); the radar files themselves
  were NOT committed (Yahoo had no 12/14 close yet at 20:40 ET → that day read 0 bursts). Tonight's run rebuilds both.

**Checks:** `tests/test_basket_etfs.py` (3 Python + 1 Node) pass; guide/repo guards pass; Node Playwright on a
local server with live data: Ranks (35 ETF mentions), Radar block, Lookup block render, no page errors. Python
Playwright tests can't launch here (sandbox browser revision), same failure on the base commit.

**Next:** BASKET-ETF-LIVE, BASKET-ETF-PICKS, BASKET-ETF-UNIVERSE.

---
## 2026-12-15 — Radar order: weak groups no longer on top (RADAR-ORDER)

**Status:** PR open (owner tier: `docs/`). Safe to close once it merges; then RADAR-ORDER-LIVE.

**Owner ask:** why are Semiconductors (very weak) near the top of the Themes tab, same for Insurance - Life
"in the other tab"; improve the rankings/displays there; autonomous.

**Cause:** Radar sorted by today's raw count (⚡/◆/★). On 12/14 no industry had a burst day, so the top was 1–2
names of noise and big baskets won: Semis #2 on ⚡ with 2 movers (1M −12.6%, 32/38 Lagging), Life Insurance #2
on Oliver Kell ◆ with 2 "up day" volume surges from crashed names (LNC, BHF; 14/14 Lagging). "Other tab" read
as the Kell pill (assumption).

**Landed (one PR, display only, no pipeline/CSV change):**
- `radarOrder()` + `basketReturn()`: rows show the basket's 1M return; on ⚡ ◆ ★ Leading %, groups with 1M under
  the median AND > 50% Lagging (owner's "fails both RS and trend" rule) sort after the rest under a divider;
  ties → 8+ stock groups, then better 1M; Leading % and new 1M sort put < 8-stock groups last.
  Constants `RADAR_RET_SESSIONS` 21, `RADAR_WEAK_LAG_SHARE` 0.5, `RADAR_SORT_MIN_NAMES` 8 (README, docs/CLAUDE.md, CLAUDE.md).
- Removed the stale duplicate `theme_radar.py` row in root CLAUDE.md (the newer row kept).
- Release 2026.12.15.1, sw v154. Tests: `tests/test_pwa_radar_order.py` (7 Node); `test_pwa_theme_radar.py` sort list updated.
- Checked on a locally built schema-4 radar (2,306/2,306 priced, not committed): Ranks and Leaders already
  order Semis correctly (Ranks #35 of 40 themes). Cybersecurity #1 (+27% 1M, 6 stocks) is a real 12/03 move.
- Python Playwright runs here with `PLAYWRIGHT_BROWSERS_PATH` = a dir of symlinks to `/opt/pw-browsers` plus
  `chromium_headless_shell-1259 → …-1243` (the pinned version wants 1259).

**Open:** RADAR-SURGE-TREND (◆ counts downtrend bounces; needs study rerun + owner yes).
`knowledge/investigations/radar-weak-groups-on-top-2026-12-15.md`.

**Next:** RADAR-ORDER-LIVE, LEADERS-LIVE, RADAR-SURGE-TREND (owner call).
