## 2026-12-10 — REPO-GUARDS-2 merge + REPO-GUARDS-3 (cron year property test)

**Status:** safe to close once the REPO-GUARDS-3 PR merges.

- Reviewed and merged PR #488 (REPO-GUARDS-2, Python engine port pinned to advance.js). CI green, no blocking issues.
- REPO-GUARDS-3: `worker-cron/test/routing_year.test.js` runs every 5-minute tick of 2027 through `computeEtNow` → `jobsInWindow` → `jobsForTick` with dispatch recording. Every job fires exactly once per weekday at its exact ET target across both DST switches, never on weekends, never outside its window; self-heal after a dropped tick checked. Holiday list is read from `scripts/collect.py` so it can't drift. Mutation-checked.
- **Finding:** the dispatcher has no holiday calendar and fires on NYSE holidays (downstream rolls the date back). Pinned in the test, opened REPO-GUARDS-7 to decide.

**Next:** REPO-GUARDS-4 (runtime assertions in collect/compute_deltas), then 5, 6, 7.
- **Same session, later:** merged #492 (REPO-GUARDS-3). REPO-GUARDS-4 shipped: `scripts/pipeline_checks.py` called by collect.py and compute_deltas.py before any write. Found and fixed that `collect()` evicted today's snapshot rows before the fetch (a failed/bad scrape erased the earlier capture). Validated against all 128 historical dates. Next: REPO-GUARDS-5 (golden compute_deltas test), 6, 7.
- Merged #493 (REPO-GUARDS-4). REPO-GUARDS-5 golden test: current code reproduces production sector deltas for 12/07–12/09 exactly; fixture is those real rows.
- REPO-GUARDS-6 banned-phrase lint added (`tests/test_ui_copy_lint.py`); app copy clean today. Remaining: REPO-GUARDS-7 (owner decision on holiday dispatch).
