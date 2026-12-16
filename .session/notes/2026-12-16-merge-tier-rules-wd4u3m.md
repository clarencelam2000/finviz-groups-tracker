## 2026-12-16 — Merge-driver follow-ups: PR #577 merged, #545/#539 unstuck, merge-tier rules

**Status:** safe to close once this PR merges.

**What landed:**
- Reviewed and merged #577 (MERGE-DRIVERS).
- #545 and #539: moved their entries out of the shared notes pointer into their own `.session/notes/` files, merged default in (the new drivers resolved the SPRINT and CLAUDE.md row overlaps) and fixed their own lint failures (unused imports / variable). Both merged after going green.
- `scripts/merge_tier.py`: named owner rules for `.gitattributes`, `scripts/dev/merge_drivers.py` and `scripts/check_pr_guards.py` (they were owner only by deny-by-default). Test in `tests/test_merge_tier.py`.

**Not done, on purpose:** CACHE-AUTOBUMP and MERGE-AUTOSYNC (SPRINT). Both need a workflow to push commits to PR branches. Pushes made with `GITHUB_TOKEN` don't trigger CI, so the PR would sit with stale checks, and an auto-merge into someone else's branch can land a silent bad merge with no session watching it. They need a design decision (a PAT or GitHub App token, and whether to post a comment instead of pushing), not a quick build.

**Next:** spot-check auto-merged `CLAUDE.md`/`OPS.md` hunks for misplaced lines over the next ~2 weeks (narrow `*.md` to `.session/**` + `knowledge/**` if any look off).
