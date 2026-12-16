## 2026-12-16 — Merge conflicts between parallel PRs: causes + merge drivers (MERGE-DRIVERS)

**Status:** PR open (owner tier: `.claude/settings.json`, `.gitattributes`, `scripts/check_pr_guards.py`). Safe to close once it merges.

**Owner ask:** conflicts keep costing back-and-forth (session notes was one cause); find the others and fix them autonomously without hurting knowledge transfer.

**Found (replay of every 2-parent merge on any remote branch since 11-01 with `git merge-tree`):** 17 conflicted merges, 44 files.
Since NOTES-PER-PR (12-15) the top file is `docs/releases.json` (7 of 9), then SPRINT.md, sw.js, docs/CLAUDE.md, CLAUDE.md/README rows.
All "shared head every PR writes": prepend/fold What's New, CACHE vN→vN+1, Backlog/Done rows, constants rows, one 3,329-char CLAUDE.md row.
Open PRs today: 6 of 8 conflict with default. Hidden bug: two PRs bumping CACHE to the same number merge with NO conflict and ship no bump
(#573 vs merged #574 both v170; #572 too).

**Landed:**
- `scripts/dev/merge_drivers.py` (`lines` for `*.md` incl. row-by-first-cell + word-level row merge, `releases`, `swcache`; `install`; `sync`).
  `.gitattributes`; SessionStart hook runs `install` (copies script to `.git/`, attributes to `.git/info/attributes` so old branches work too).
  `.session/session-notes.md` stays plain text merge (an old-style append should conflict).
- `check_pr_guards.check_release_above_base`: CACHE and `current` must sort above the base tip's.
- Docs: `knowledge/investigations/merge-conflicts-2026-12-16.md`, OPS.md § 3b, CLAUDE.md (session continuity line + Key scripts row),
  branch-commit-discipline session-start step, docs/CLAUDE.md release step 3. SPRINT: MERGE-DRIVERS, SPRINT-SPLIT updated, 3 ideas.
- Tests: `tests/test_merge_drivers.py` (37, incl. end-to-end git merges in a temp repo), +4 in `test_check_pr_guards.py`. Non-browser suite 1,641 passed.

**Verified:** replay 17 merges: 44 conflicted files → 13 = 5 code/data files + 1 SPRINT hunk + the retired notes pointer (now a
deliberate plain-text conflict); open PRs 6 → 3 (#572 real index.html overlap; #545/#539 still append to the old notes file).
Resolved files match hand merges or differ in row order / a version one higher. The replay caught 3 bugs in my first version
(blank line eaten after CACHE; repeated table header dropped as a "duplicate"; fold into an old entry moved to the top) — fixed + tested.
`sync` dry run on a local copy of #573: merged, set CACHE 170→171 (identical bump), tests + guards passed. Nothing pushed to other PRs.

**Review (subagent):** 5 bugs fixed + tests (worktree git dir / fail-safe driver command, release entry duplicated after a squash-merge,
sync bumping a no-release PR, moved bullet's child re-attached, attributes not removable); CRLF kept; pr-guards no crash on odd versions.
Rebase puts upstream's release entry on top (documented: use `sync`).

**Decided myself:** drivers only resolve when at most one side rewrote a line; anything else stays a normal conflict. Fold placement rules
copied from the two hand merges (59f42822 on top, ed215c3b in place). Didn't touch other sessions' PR branches.

**Next / owner:** offer to run `sync` on #573/#570/#549/#545/#539 (their branches; needs a yes). Ideas MERGE-AUTOSYNC, CACHE-AUTOBUMP, CLAUDE-ROWS-TRIM in SPRINT.

### Follow-up (owner: "run it on 549 and 573")
- Ran `sync` on #573: drivers merged releases.json, CACHE 170 → 171 (the identical bump), tests + guards passed, pushed.
- #549: first run hit a SPRINT conflict because of a bug in my review fix: on an old branch, `install` read default's
  `.gitattributes`, found none (this PR isn't merged yet) and switched the drivers off. Hand-merged that one hunk
  (default's 3 new rows + #549's LEADERS-LIVE Done + LOOKUP-NULL-CLOSE rows), pushed. Fixed: install keeps the block
  when default has no `.gitattributes`; only a default `.gitattributes` without the lines turns them off. Test added.
- #570 left alone (owner getting a separate review).
