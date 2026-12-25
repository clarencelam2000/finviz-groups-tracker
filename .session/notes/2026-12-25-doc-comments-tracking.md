## 2026-12-25 — Owner's new comments on the leader docs, and a check that no finding is left without a home (DOC-COMMENTS)

- Owner ask: *"I commented on our two earlier Leaders docs … and the how to hold leaders docs - take a look"*. 21 comments in 19 threads, each answered in its own thread.
- Untracked until now: ex-leader half back (FALLEN-HALF-BACK), two more green flags (HEALTH-FLAGS-MORE), earnings surprise and gap at a break (EARNINGS-REACTION-LINE), QQQ stretched
  (QQQ-STRETCH-21), same-day re-entries, health × group stack, and the surfacing ideas, which sat in one sprint line with no ids. All have rows now (SPRINT, DOC-COMMENTS).
- `tests/test_findings_tracked.py`: every findings-index row must point at app code that exists, an open task, or a plain verdict; hidden findings need an open task and a register row; the
  register can't wait on a finished task. First run caught 16 stale rows.
- "If the R is so much better why aren't we making more?": `knowledge/r-to-account-2026-12.md`. Idle cash and trades that make nothing; separately, R and account were both read on today's names: 5–6 checks +0.46R,
  not +1.15R, on names that were $1B+ on the day, and 0.00R without 2020. The app's checklist line is still the old one: CHECKS-DATED (owner tier, with DATED-UNIVERSE-RERUN).
- Best lead: QQQ as the base with 10% slices in 6-of-6 names, 24.7% a year vs QQQ 17.9% (2018–26), 17.3% vs 14.9% (2003–26); thin without 2020. QQQ-BASE-SIX.
- Position caps from 5 to 50% made the same return when every signal is bought; losses past 0.55% of the account went from 0.5% to 12.6% of trades.
- Reviewer (fresh context) found the wrong cause for the dated gap, the 2020 dependence, a misleading baseline on the two extra flags and holes in the new test; all fixed.
- No app change here.
