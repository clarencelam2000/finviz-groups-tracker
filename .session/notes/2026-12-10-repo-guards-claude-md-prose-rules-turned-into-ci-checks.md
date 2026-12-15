## 2026-12-10 — REPO-GUARDS: CLAUDE.md prose rules turned into CI checks

Status: PR open, safe to close after merge.
- Owner shared a post on pushing agent judgment into deterministic checks; agreed to a first PR.
- New `tests/test_repo_guards.py` (Playwright ignore-list sync, TODOs must cite an ID, `delta_config.py` tunables need a README row) and `scripts/check_pr_guards.py` run by a new `pr-guards` job in `tests.yml` (index.html → releases.json + sw.js, waiver label `no-release`; ground-truth CSV header change → label `schema-approved`). PR trigger now also fires on labeled/unlabeled.
- Fixed the two existing violations: README row for `LOOKBACK_BASIS` (label only, no code reads it), one bare "TODO" in a test docstring.
- Backtest over 27 merged PRs: only hit was #466 (owner-approved `or_high`/`or_low`), i.e. a true positive.
- Trimmed matching prose in CLAUDE.md and `.claude/rules/` to point at the checks.
- Next: REPO-GUARDS-2..6 in SPRINT (engine differential test, cron property test, runtime assertions, golden deltas test, banned-phrase lint).
