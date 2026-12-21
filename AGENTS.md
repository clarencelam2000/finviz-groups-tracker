# AGENTS.md

Instructions for any coding agent (Claude or otherwise) working in this repo.

**Read `CLAUDE.md` first: it is the source of truth.** Subdirectory `CLAUDE.md` files
(`scripts/`, `docs/`, `worker*/`) apply when you touch those directories, and
`.claude/rules/` holds the branch, commit and data-pipeline rules. **`OPS.md`** says which PRs
need the owner (merge tiers), the checks every PR runs, the review step, and what to do when a
check fails.

Owner directives that apply to every task (full text in `CLAUDE.md` § Session continuity):

- **Don't ask the owner questions they don't need to answer.** If their answer wouldn't change
  the outcome in a way only they can judge, decide yourself, avoid side effects, and say what
  you decided in one line. Mechanics (branches, PR shape, file layout, naming) are yours.
- **The app shows facts, not advice.** No sizing, stop or entry advice in UI copy. A study result
  reaches a trading screen only if it passes the bar in `knowledge/alpha-study-working-agreement.md`
  rule 15 (FACT-BAR, owner 2026-12-21), and no Thaddeus Young stats as fact lines (CLAUDE.md § facts);
  otherwise it stays in `knowledge/` and the Lab tab.
- **Ground-truth CSV schema changes need explicit owner approval first**
  (`.claude/rules/data-pipeline.md`).
