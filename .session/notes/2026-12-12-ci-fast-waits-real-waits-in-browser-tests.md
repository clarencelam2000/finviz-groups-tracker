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
