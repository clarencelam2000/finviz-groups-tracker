## 2026-12-22 — What's New: topics, pictures, demos, Catch me up (WHATS-NEW-2)

Status: PR open, waiting for the owner's merge (owner tier: new feature release).
- Owner's ask: bullets sit with the wrong section, the "fill 6 bullets first" rule causes it, a Charts tag, let agents move and merge bullets, screenshots that load on tap, small interactive widgets, plus 3+ ideas of our own.
- Rules (docs/CLAUDE.md § Writing What's New): one entry per topic; a bullet joins the last 7 days' entry on its topic wherever it sits; free to move / merge / reword if nothing is lost (`scripts/dev/whatsnew.py`); max 4 entries a day replaces "fill 6 first".
- App: tags Charts / Guide / App / Fixes / What's New, several tags per bullet, topic filter, `why` pitch, `shots` (tap to load, before/after slider), `demo` (`WN_DEMOS`, the real chart), `go` (exact screen), Catch me up story, "+N NEW" from per-bullet hashes (`fvt_seen_notes_v1`).
- Dec 18–22 entries re-sorted by topic (2026.12.18.3 and 2026.12.20.11 merged away). Two older leads reworded so they tag.
- Tried and dropped: a "this bullet may belong elsewhere" guesser; 44 suggestions, nearly all wrong, because a topic isn't a tab.
- Fixed on the way: scrolling up inside the hub sheet could trigger pull-to-refresh.
- Gotcha: the app is one closure; browser tests can't call its functions. Pictures need `--ls` / `--click`, not app calls.
- Independent review: 8 findings, all fixed. The two that mattered: swiping on a Catch me up slide did nothing on a phone (`touch-action` must be set on the scroller itself), and an older entry that gained a bullet in a merge kept its old version, so the bullet never showed NEW (`merge_drivers.py` now puts it on top, renumbered, and warns when both sides moved the same bullet).
- Gotcha: Tailwind is blocked in browser tests, so a touch test must set the overlay and scroller styles itself or it passes without the fix.
Next: owner feedback on the phone; more demos as features ship.
