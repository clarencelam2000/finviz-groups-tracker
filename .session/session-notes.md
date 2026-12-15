# Session Notes

Session notes now live in **`.session/notes/`**, one file per session (NOTES-PER-PR, 2026-12-15).
A shared file that every PR appended to caused most merge conflicts between parallel sessions.

- **Start of a session:** read the newest five (`ls .session/notes | tail -5`; files from the same
  date sort by name, not time), then grep `.session/notes/` for the area you're about to touch.
- **End of a session:** add a NEW file `.session/notes/YYYY-MM-DD-<topic>-<branch tail>.md` (ET date,
  a few lowercase hyphenated words, then the last 6 characters of your branch name, lowercased
  with anything but a-z/0-9 turned into `-`, so two sessions never pick the same name). It starts with `## YYYY-MM-DD — <workstream>` and holds status, what
  landed, blockers and next steps. A session that ships several PRs keeps one file and updates it in
  each PR. Edit only your own file, never another session's.
- Files stay in `.session/notes/`; nothing needs archiving, since sessions read the newest few and grep the rest.
- Only `.md` notes files go in that folder. Don't add entries here: `tests/test_repo_guards.py`
  fails on a dated `## YYYY-MM-DD` heading in this file or if it passes 30 lines.

Entries moved out of the old shared file earlier are in `.session/archive/session-notes-archive.md`.
