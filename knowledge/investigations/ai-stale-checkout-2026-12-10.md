# AI analysis ran one snapshot behind (AI-STALE-SHA, 2026-12-10)

## Symptom

The collect backstop on 2026-12-10 08:35 UTC skipped (no new data), yet `generate_ai.yml`
regenerated `data/ai/2026-12-09.json` at full Gemini cost. The input-diff dedupe
(AI-WALLET) should have skipped it.

## Root cause

`generate_ai.yml` checked out `github.event.workflow_run.head_sha`. That is the commit the
triggering `collect.yml` run **started from**, not the commit it pushed. Run logs, 2026-12-09:

| Run | Checked out | Data it saw |
|-----|-------------|-------------|
| AI after 15:50 ET pre-close collect (20:52 UTC) | `e98c2d47`-era tip | 2026-12-08 EOD (dedupe skipped) |
| AI after 17:00 ET EOD collect (22:03 UTC) | `9bbc5de6` (pre-close data commit) | **2026-12-09 15:50 pre-close** |
| AI after next-morning backstop (08:36 UTC) | `4658c8b1` (tip) | 2026-12-09 EOD — first correct run |

So the evening AI note described the 15:50 data (e.g. Healthcare momentum 0.82 vs 0.80 at
the close, Semiconductors −27 vs −20 spots), and the correct analysis only appeared when the
GitHub backstop fired, 6–20 h later, as a paid regeneration. The dedupe never fired because
the two runs really did see different data.

The original design (`planning/PLAN_decouple_ai_workflow.md`) chose `head_sha` believing it
was "the exact commit collect.yml produced".

## Fix

Check out `github.event.workflow_run.head_branch` (the tip). Data writers share the
`finviz-data-commit` concurrency group, so the tip at job start includes the triggering run's
push. `theme_breadth.yml` already did this. Guard:
`tests/test_repo_guards.py::test_workflow_run_checkouts_use_branch_tip`.

## Expected effect

- The 15:50 pre-close AI run now analyses the pre-close snapshot (it used to see the prior
  EOD and dedupe-skip), and the 17:00 run analyses the close the same evening.
- The next-morning backstop AI run finds identical inputs and dedupe-skips.
- Spend is unchanged at about two paid runs per trading day (~$0.017 each); the paid run moves
  from the morning backstop to 15:50. The gain is correctness, not cost.

## To verify after merge (SPRINT AI-STALE-SHA)

On the next trading day: the EOD `Generate AI Analysis` run log's `git fetch ... origin <sha>`
should be the `data: snapshot` commit, and the next-morning backstop AI run should print
`Inputs unchanged ... skipping regeneration`.
