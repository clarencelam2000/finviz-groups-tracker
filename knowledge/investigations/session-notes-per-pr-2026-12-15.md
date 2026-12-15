# Session notes: one file per PR instead of one shared file (NOTES-PER-PR, 2026-12-15)

SDLC audit item 5. The owner green-lit the test with "ship only if per-PR files keep recall".

## Why

- Every PR was required to append to `.session/session-notes.md` and edit `.session/SPRINT.md`.
- `git merge-tree` over the 16 "merge default into ..." commits since 2026-12-01: 15 conflicted,
  14 of them on `session-notes.md`, and 6 conflicted on nothing but notes/SPRINT files
  (6c33284d, f927e1dd, ea1a0a8d, dadfcfbf, b13ae6a9, 61f14040). `releases.json`/`sw.js` came next (~7).
- On default the file was 1,135 lines / 118 KB (66 entries) against a "last 4 entries" rule; SPRINT.md is 249 KB.
- On 2026-12-15 all four other open PRs (#539, #545, #549, #551) edit both files.

## Recall test

Three copies of the default branch (2026-12-15, `data/` left out, no `.git` so commit messages
couldn't give answers away):

- **A:** files as they were.
- **B:** the 66 entries split into `.session/notes/<date>-<slug>.md`, text unchanged; `session-notes.md` a pointer.
- **C:** notes removed (SPRINT and `knowledge/` kept).

One cold general-purpose subagent per copy, told to orient as usual and answer 8 questions about
past work whose answers sit in the notes (TDZ reason for `LOOKUP_THEMES_OPEN`, the SPWR bad bar,
the Radar default-sort question, how PR 535's live checks ran, why `radar_waves.json` exists, the
July ticker repair, the 10SMA gap bug, the PART-STUCK fix). Answers marked against a key written first.

| Arm | Correct | Tool calls | Tokens | Time |
|---|---|---|---|---|
| A shared file | 8 / 8 | 11 | 207k | 50 s |
| B one file per entry | 8 / 8 | 6 | 205k | 38 s |
| C no notes | 6 / 8 (Q3 decision and Q4 method not found; Q1 inferred) | 32 | 225k | 131 s |

Reading: splitting the file loses nothing on recall; the notes do carry facts nothing else holds
(C missed two and needed 3× the tool calls).

## Limits

- One run per arm and 8 recall questions, not the 6 full tasks the audit proposed. A real task
  might read notes differently; tokens and times are single samples.
- SPRINT.md was left as one file in all arms; it still conflicts (tracked as SPRINT-SPLIT).
- Within one date, `ls` orders files by name, not by time.

## What changed

- The branch's shared file held 68 entries (default's 66 plus PR #552's CTRL-BYTES and FRESHNESS
  entries). All 68 moved to `.session/notes/` with text unchanged (checked: same characters apart
  from whitespace and `---` separators), plus a new file for this change.
- Cleanup found on the way (content change, flagged): 7 entries were byte-identical copies left by
  union merges (deleted; their pair stays); the 2026-12-06 PICKS-SPLIT entry had lost its heading and
  sat inside the CI-FAST-WAITS entry (now its own file with its heading restored; the complete
  CI-FAST-WAITS copy kept). 62 files after cleanup.
- Names: `YYYY-MM-DD-<topic>-<branch tail>.md`, the last 6 characters of the branch name so two
  parallel sessions on the same date and topic can't collide (the move itself needed `-2` suffixes).
- One file per session; a session that ships several PRs updates its own file. No archiving.
- `session-notes.md` is a pointer; `tests/test_repo_guards.py::test_session_notes_are_one_file_per_pr`
  fails on a dated heading there, if it passes `NOTES_POINTER_MAX_LINES` (30), or if a notes file is
  misnamed or doesn't start with its date heading.
- CLAUDE.md § Session continuity and `.claude/rules/branch-commit-discipline.md` § Session handoff updated.
- Open PRs that append to the old file will conflict once on it; resolve by moving their entry
  into a new file in `.session/notes/`.
