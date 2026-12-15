## 2026-12-12 — Merge PR #520 (CI-FAST); branch ruleset blocked data pushes

**Status:** safe to close.

- Merged #520 (shared Chromium for browser tests, slimmer shards). All 13 checks were green.
- **Incident:** the owner turned on the "Dec 2026 CI" ruleset (06:24 UTC today) on the default branch, with required status checks and an empty bypass list. That rejected the Daily Picks backstop's `data/api/` push (GH013). Every data workflow pushes straight to the branch, so Monday's collection would have failed too. GitHub Actions can't be added as a bypass actor on this personal-account repo. Fix: the owner removed **only** "Require status checks to pass" and kept "Restrict deletions" and "Block force pushes". The failed backstop run was rerun after the change.
- **Rule for later:** don't re-add required status checks on the default branch unless the data workflows push with a token that can bypass the rule (see CI-AUTOMERGE).
- Sprint: closed CI-PORTS (done in #516) and removed the duplicate CI-FAST-WAITS row.

**Next:** CI-FAST-WAITS, file by file, starting with `test_pwa_positions.py` (51 sleeps). Each sleep needs a real wait condition, and each file needs a local browser run before its PR.
