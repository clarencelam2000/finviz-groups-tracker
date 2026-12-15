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
