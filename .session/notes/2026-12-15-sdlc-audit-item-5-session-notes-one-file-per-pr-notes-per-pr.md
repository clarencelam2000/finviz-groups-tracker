## 2026-12-15 — SDLC audit item 5: session notes one file per PR (NOTES-PER-PR)

**Status:** in PR #552 (owner merges). Safe to close once it merges.

**What landed:** the 68 entries of the shared `session-notes.md` moved to `.session/notes/`, one file each, text unchanged. `session-notes.md` is now a pointer; a repo-guard test fails if an entry is added to it or a notes file is misnamed. CLAUDE.md and `branch-commit-discipline.md` say: read the newest five files plus grep the folder at start; add your own new file at the end.

**Evidence:** 14 of 15 conflicted default merges since Dec 1 hit `session-notes.md`. Cold-session recall test: shared file 8/8, per-PR files 8/8, no notes 6/8 (`knowledge/investigations/session-notes-per-pr-2026-12-15.md`).

**Heads-up:** open PRs #539, #545, #549, #551 append to the old file and will conflict once; move their entry into a new file in `.session/notes/`.

**Next:** SPRINT-SPLIT (SPRINT.md still conflicts; untested).
