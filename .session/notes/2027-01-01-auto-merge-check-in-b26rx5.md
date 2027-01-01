## 2027-01-01 — Auto-merge check-in, OPS.md corrected

**Status:** safe to close once this PR merges.

- OPS.md still told the owner to require checks and up-to-date branches. That rule blocked the data jobs on 2026-12-12 and was removed that day. § 2 and § 4 now match the live settings (read from the GitHub API).
- Measured 232 tier-labelled merges: 12 could have merged themselves. Recommendation: drop CI-AUTOMERGE (owner hasn't answered yet).
- New guard: every `tests.yml` job must be named in OPS.md (`pr-guards` was missing).
- Method: GitHub API (PR labels and times, check runs on each head before its merge time, compare head to the merge's first parent, failed job logs).

**Next:** DEPLOY-FAIL-ALERT, TEST-LIVE-DATA, MERGE-GREEN-CHECK (SPRINT). Default is red from #790; #791 carries the fix.
