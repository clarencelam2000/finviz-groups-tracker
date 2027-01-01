## 2027-01-01 — Spacing pass over every view (SPACING-PASS), after #790 merged

**Status:** PR open (app change: owner-tier merge).

- #790 merged and passed the live check.
- Audit: a scratch Playwright walk of every tab, sub-view and panel at 320, 390 and 844×390, flagging overflow / overlap / truncation; screenshots read by eye.
- Fixed: Radar / Ranks / Legacy card names cut off; sub-tab pills spilling; Picks Mo column off a 320px screen; chart H/L split; Lab finding titles spaced out; header title wrapping.
- Left alone: the Themes explainer is a full screen tall until its title is tapped closed (remembered); the chart flipper in landscape shows little chart above its button bar (full screen ⛶ is the landscape view).
