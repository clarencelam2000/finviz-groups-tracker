# Session notes: one file per PR instead of one shared file (NOTES-PER-PR, 2026-12-15)

SDLC audit item 5. The owner green-lit the test with "ship only if per-PR files keep recall".

## Why

- Every PR was required to append to `.session/session-notes.md` and edit `.session/SPRINT.md`.
- `git merge-tree` over the 16 "merge default into ..." commits since 2026-12-01: 15 conflicted,
  14 of them on `session-notes.md`, and 6 conflicted on nothing but notes/SPRINT files
  (6c33284d, f927e1dd, ea1a0a8d, dadfcfbf, b13ae6a9, 61f14040). `releases.json`/`sw.js` came next (~7).
- The file was 1,135 lines / 118 KB (66 entries) against a "last 4 entries" rule; SPRINT.md is 249 KB.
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

- 68 entries (the 66 above plus this PR's two) moved to `.session/notes/`, text unchanged
  (checked: same characters apart from whitespace and `---` separators).
- `session-notes.md` is a pointer; `tests/test_repo_guards.py::test_session_notes_are_one_file_per_pr`
  fails if an entry is added to it or a notes file is misnamed.
- CLAUDE.md § Session continuity and `.claude/rules/branch-commit-discipline.md` § Session handoff updated.
- Open PRs that append to the old file will conflict once on it; resolve by moving their entry
  into a new file in `.session/notes/`.
