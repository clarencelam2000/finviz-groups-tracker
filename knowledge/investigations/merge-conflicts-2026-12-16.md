# Merge conflicts between parallel PRs: causes and the merge drivers (MERGE-DRIVERS, 2026-12-16)

Owner ask: merge conflicts keep costing back-and-forth; find the common causes (session notes
was one) and fix them without hurting what the next session can find.

## What conflicts, measured

Every two-parent merge on any remote branch since 2026-11-01, redone with `git merge-tree`
(no working tree touched). Squash merges and rebases leave no record, so the real number is
higher; the shape is the same.

- **17 merges conflicted, on 44 files.** By file: `docs/releases.json` 9, `.session/session-notes.md` 8,
  `.session/SPRINT.md` 8, `docs/sw.js` 3, `docs/CLAUDE.md` 3, `docs/index.html` 2, README 2,
  root CLAUDE.md 2, then one each for code/test/data files.
- **Since the notes split (NOTES-PER-PR, 12-15) `session-notes.md` stopped conflicting;
  `releases.json` took its place:** 7 of the 9 conflicted merges from 12-15 on.
- **Open PRs on 2026-12-16:** 6 of the 8 recent ones conflict with default (#573, #572, #570, #549,
  #545, #539), almost all on releases.json, SPRINT.md, sw.js, docs/CLAUDE.md, CLAUDE.md.

Why these files: each is a **shared head every PR writes**, not a real disagreement.

| File | What every PR does | Why that conflicts |
|---|---|---|
| `docs/releases.json` | prepends an entry or folds a bullet into the newest one, sets `current` | two PRs insert at the same line, edit the same entry, set the same `current` |
| `docs/sw.js` | `CACHE` vN → vN+1 | same line, different numbers |
| `.session/SPRINT.md` | adds a row at the top of Backlog / Done | adjacent inserts at the same spot |
| `docs/CLAUDE.md`, README, CLAUDE.md | add a constants/script table row; append to an existing row | adjacent inserts; one 3,329-character CLAUDE.md row (theme_radar) gets a sentence from every themes PR |

Hidden twin, found while testing: **two PRs that both bump CACHE v169 → v170 merge with no
conflict** (git sees the same edit twice), so the second ships with the number already live and
phones keep the old cached app until the next bump. Open PR #573 and the merged #574 were in
exactly that state on 12-16 (#572 too, at v170).

## What changed

`scripts/dev/merge_drivers.py` + `.gitattributes` (git merge drivers; GitHub's own merge button
ignores them, local merges/rebases use them):

- `*.md` → **lines**: a conflict hunk where at most one side rewrote base lines is resolved as
  that side + the other side's added runs (runs, not lines: a second table's `|---|` header is not
  a duplicate; the first version had this bug and the replay caught it on README). Then a hunk of
  table rows is matched by first cell and a row both sides edited is merged **word by word**
  (both appended → both kept). Both rewrote the same words → normal conflict markers.
- `docs/releases.json` → **releases**: whole entries compared with base. Ours' new entries go on
  top, renumbered above theirs; a fold (edited entry with a new version) goes on top if its base
  entry is still theirs' newest or the fold is dated as late, else it is edited in place and
  theirs' newest gets the next version (these two rules are what the hand merges 59f42822 and
  ed215c3b did); a same-version edit stays put; an entry both folded into gets both sets of
  bullets and a warning. `current` = newest. Warns past the test caps (6 bullets, 2 per date).
- `docs/sw.js` → **swcache**: both bumped → max + 1 (safe for rebase too, where ours/theirs swap).
- `.session/session-notes.md` stays a plain text merge so an old-style append conflicts instead
  of being unioned into the pointer.
- `python3 scripts/dev/merge_drivers.py sync`: installs, merges default, **fixes the identical
  bump** (CACHE / `current` set above default's and committed), runs `test_guide_releases.py`
  and `check_pr_guards.py`, lists files still needing a hand.
- `install` runs from the SessionStart hook; it copies the script into the shared `.git/` (not a
  worktree's) and the attribute lines into `.git/info/attributes`, so it also works on branches
  cut before this change; taking the lines out of `.gitattributes` on default turns the drivers
  off at the next install. The driver command falls back to git's own marker merge if the copy
  or python3 is missing, so a file is never left holding one side with no markers.

## Review (fresh-context subagent) and fixes

Five bugs found and fixed, each with a test: worktree install pointing at a git dir that goes
away (and a missing script then leaving "ours" with no markers); a release entry duplicated
when a branch went on after its PR was squash-merged; `sync` bumping CACHE/version on a
`no-release` PR; a moved bullet's new indented child re-attached to the wrong parent (now a
conflict); attributes that couldn't be turned off from the repo. Also CRLF / missing final
newline kept, and a non-numeric version no longer crashes pr-guards. Left: in a rebase the
releases driver puts upstream's entry on top (content and `current` still fine; use `sync`,
a merge).
- `check_pr_guards.py` now fails a PR whose CACHE or `current` does not sort above the base
  tip's (the identical-bump case, whenever the PR's checks run after the other PR merged).

## Replay result

Same 17 merges, drivers on: **44 conflicted files → 13**, and those 13 are the 5 code/data
files (`docs/index.html` ×2, two test files, `display_methodology.json`, `replay_picks.py`,
`group_scores.csv`), one SPRINT hunk where both sides rewrote the same status cells, and
`.session/session-notes.md` in the 8 merges from the shared-file era: that file is now a pointer
and is deliberately left to a plain text merge, so an old-style append conflicts and gets moved
to its own notes file. Open PRs: **6 conflicted → 3**: #572 (a real `docs/index.html` overlap),
#545 and #539 (each still appends to the old shared notes file, the intended conflict).

Compared with what people committed: the resolved files match the hand merge or differ only in
row order, a version one higher (always unique and above live), or wording where both sides
reworded the same bullet (the driver keeps both and warns past the cap; the test then fails, so
nothing ships unseen). One hand merge (177a3a72) had left a duplicated theme_radar row in
CLAUDE.md; the driver's result has one.

## Limits / not done

- GitHub's web merge ignores drivers. A PR GitHub shows as conflicted is fixed by `sync` in a
  session (one command, no judgement for these files). Auto-syncing open PRs from a workflow
  would need a non-`GITHUB_TOKEN` push (a `GITHUB_TOKEN` push doesn't rerun the PR's checks):
  idea **MERGE-AUTOSYNC**, owner's call.
- The identical bump is only caught when the second PR's checks run after the first merged.
  A post-merge auto-bump on default would close it fully: idea **CACHE-AUTOBUMP**.
- Long single-line rows in the always-loaded CLAUDE.md still collide when two PRs rewrite the
  same words; trimming them (detail to `scripts/CLAUDE.md`) is **CLAUDE-ROWS-TRIM**, not done
  here because it moves text the next session reads first and would itself conflict with every
  open PR.
- The fold heuristics come from two hand merges; a case they misjudge shows up as a cap warning
  or a version one higher, never as a lost bullet.
