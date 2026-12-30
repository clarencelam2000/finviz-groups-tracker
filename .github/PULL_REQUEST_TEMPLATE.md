<!--
Keep sections that don't apply, but mark them "N/A — <why>" instead of deleting.
An explicit N/A tells the reviewer you considered it; a missing section doesn't.

Title: prefix with feat:/fix:/docs:/design:/chore:/test:/refactor:/data:/ops:/spike:/process:
(same table as commit prefixes — see .claude/rules/branch-commit-discipline.md).
Append a phase in parens if relevant, e.g. "feat: ... (Phase 3d)".
-->

## The pitch

<!-- Owner, 2026-12-29: "Pitch me, convince me, tell me about any alpha found or value added into app, why and how it matters,
     how it lets me make better or earlier decisions or how it's a cool change or delightful change or fixes something that was
     not as good before. Write more if it's a big or cool change! Be excited, optimistic! And Don't bury the lede"
     First sentence = the best thing he gets. Then: what was bad before, what he can do now that he couldn't, with a real example
     (ticker, price, time) and a picture for a visible change. Plain words, no jargon. If he has something to decide, say what,
     what you recommend and why. A typo fix needs one line; a big change needs a story. -->

## Alpha found, and how to trade it

<!-- One block per finding, strongest first; "N/A — no finding" for pure app or ops work. "we should not let alpha be hidden.
     Champion it, track it, tell me how it matters, why it matters, how I can replicate these in my trading".
     - The finding, its result beside its baseline, and the idea behind why it should pay
     - The recipe: where to look, entry, stop, exit, market condition if tested
     - What 10 trades looked like: how many win, average win and loss; how it held across years
     - Where the app shows it, and what tracks it from here (live record, alpha-register row, sprint task)
     - What isn't proven, once -->

## Surface check

<!-- Findings and app changes; "N/A" for pure ops. Owner, 2026-12-30: "Do we surface everything? Champion and pitch to me the user in the app? Is it evident? Does it help my decisions? Anything else that can delight me?" (rule 22)
     - Evident: what he sees on Today without looking for it
     - Pitched: names, trigger, stop and result beside its baseline, where
     - Better or earlier: which decision changes, and when he now knows
     - Where the stock is: Lookup, Picks, Watchlist, Positions
     - Lives on: live record or log. Delight: the thing he didn't ask for
     - To read: the dossier or study on Lab → Reading
     Anything still "no" names its sprint task. -->

## Summary

<!-- 2-4 sentences: what changed and why. Link the SPRINT.md task ID, planning doc, or issue. -->

## Project status: before → after

<!-- One line each. Where does this leave the project relative to the plan?
     e.g. "Before: Picks Focus list ignored HoD basis. After: Phase B shipped; HoD work complete." -->
- **Before:**
- **After:**

## What changed

<!-- Everything, including fixes made on the way and what review caught. -->

<!-- Bullet list by file/area. Call out anything non-obvious a reviewer would otherwise have to reverse-engineer from the diff. -->

## How it was verified

<!-- Be specific: test counts, commands run, manual end-to-end steps. "Tests pass" alone is not enough. -->
- [ ] `python3 -m pytest tests/ -q` passes (state the count; note any pre-existing failures, e.g. Playwright-in-cloud)
- [ ] New/changed logic in `scripts/` has a corresponding test change in `tests/` (house rule — no exceptions)
- [ ] Manual verification performed (describe what you exercised and what you observed):

## What the owner should verify after merge

<!-- The one or two things a human should eyeball to confirm this landed correctly —
     a specific PWA screen, a CSV column, a workflow run. Make it copy-paste checkable. -->

## Release surface (user-facing changes only)

<!-- Hard rule: all three land in THIS PR, never split. Mark N/A for housekeeping/pipeline-only PRs. -->
- [ ] `docs/releases.json` — new entry prepended, `current` bumped
- [ ] `docs/sw.js` — `CACHE` version bumped
- [ ] `GUIDE` glossary updated if a metric was added/changed (synced verbatim with `knowledge/moaty-metrics.md`)

## Ops / operational impact

<!-- Anything that changes how the system runs day-to-day. Mark N/A if pure code. -->
- [ ] No change to schedules, workflows, or secrets — **or** the change is described here:
- [ ] Data schema change? If deltas/snapshots/picks columns changed: migration/backfill story stated
- [ ] Worker (`worker/` or `worker-cron/`) touched? Note that `deploy-workers.yml` auto-deploys on merge
- [ ] New Playwright test file? It runs in CI's `playwright-test` job automatically; it stubs every data file it reads (see `.claude/rules/branch-commit-discipline.md` § Playwright tests)
- [ ] Configurable constants added/renamed? Triple-documented: in-code comment + README § Configurable parameters + CLAUDE.md

## Product / UX check (PWA or dashboard changes)

<!-- Mark N/A for pipeline-only PRs. -->
- [ ] Exercised the changed flow in a real browser (not just unit tests)
- [ ] Empty/missing-data states handled (no fake neutrals, no crashes on header-only CSVs)
- [ ] Existing UI conventions followed (`↗` external / `›` internal nav, silence-is-no-signal, etc.)

## Merge tier and review

<!-- The merge-tier bot labels this PR and comments the tier (OPS.md § 1). -->
- [ ] Reviewer-subagent comment posted on this PR, real findings fixed (OPS.md § 2)
- [ ] Tier is owner? The pitch says what the owner is deciding
- [ ] Reread the chat and the commits: everything told, found or fixed is in this description

## Deferred / leftover items

<!-- Anything discussed but intentionally NOT done here. Each item must be tracked
     (SPRINT.md task ID or issue #) — nothing lives only in this PR description. -->

## What's next (and what comes before it)

<!-- The immediate next step after this merges, and any prerequisite/ordering constraint.
     e.g. "Next: Phase C toggle persistence — but only after PICKS-STATE-PERSIST merges." -->

## Housekeeping

- [ ] Commits are small, focused, imperative-mood (see `.claude/rules/branch-commit-discipline.md`)
- [ ] `.session/SPRINT.md` reflects task state; session notes will land on the default branch (not stranded on this feature branch)
- [ ] No stranded commits: `git log --oneline origin/<default>..HEAD` is fully covered by this PR
