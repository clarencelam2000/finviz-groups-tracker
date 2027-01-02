## 2027-01-01 — Spacing pass over every view (SPACING-PASS), after #790 merged

**Status:** PR open (app change: owner-tier merge).

- #790 merged and passed the live check.
- Audit: a scratch Playwright walk of every tab, sub-view and panel at 320, 390 and 844×390, flagging overflow / overlap / truncation; screenshots read by eye.
- Fixed: Radar / Ranks / Legacy card names cut off; sub-tab pills spilling; Picks Mo column off a 320px screen; chart H/L split; Lab finding titles spaced out; header title wrapping.
- Left alone: the Themes explainer is a full screen tall until its title is tapped closed (remembered); the chart flipper in landscape shows little chart above its button bar (full screen ⛶ is the landscape view).

**Follow-up (#791 merged as ba9398b4):** process lessons. Smoke check gains a 320px cut-off pass (fails on the pre-#791 app with 54 hits on Picks, clean after). `docs/CLAUDE.md`: page `<style>` loses to Tailwind classes. OPS.md § 3: after a merge, check the Tests run too.
**Proposed, not built (owner's call):** `merge_green.py --merge` also waits for the Tests run on the merge commit; smoke opens the sheets and chart views at 320px too.

**MERGE-AFTER-RUNS** (owner asked, #794 merged): `merge_green.py --watch` (background, the merge itself does not wait) checks the runs on the merge commit. Measured on 199 default-branch Tests runs: 18 red, median 4.5 min, p90 6.2; real run on #794's merge: 6.1 min, all green. Replaces the "proposed, not built" first item above.
