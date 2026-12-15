# Session Notes

Session notes now live in **`.session/notes/`**, one file per session or PR (NOTES-PER-PR, 2026-12-15).
A shared file that every PR appended to caused most merge conflicts between parallel sessions.

- **Start of a session:** read the newest five (`ls .session/notes | tail -5`), then grep
  `.session/notes/` for the area you're about to touch.
- **End of a session:** add a NEW file `.session/notes/YYYY-MM-DD-<topic>.md` (ET date, a few
  words of topic in lowercase with hyphens). It starts with `## YYYY-MM-DD — <workstream>` and
  holds status, what landed, blockers and next steps. Edit only your own file; never edit
  another session's.
- Don't add entries to this file: `tests/test_repo_guards.py` fails if it grows past this pointer.

Entries moved out of the old shared file earlier are in `.session/archive/session-notes-archive.md`.
