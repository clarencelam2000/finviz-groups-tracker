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
