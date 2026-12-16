## 2026-12-16 — PWA smoke check: sweep sub-views + Lookup (DEV-SMOKE-DEEP)

**Status:** safe to close once the PR merges. Part of a cross-repo testing pass (the same session
ported this sweep to the Distil repo as `scripts/dev/app-sweep.mjs`).

**What landed**
- `scripts/dev/pwa_smoke.js` now clicks every sub-view switch inside each tab (`VIEW_SELECTOR` =
  `button[data-view|data-mview|data-tview]`) and runs `LOOKUP_QUERIES` (NVDA, Semiconductors,
  Energy). 11 → 24 surfaces; 46 s on localhost. Same exit rules as before (`SMOKE_DEEP=0` restores
  tabs-only). Lookup that renders nothing counts as a problem.
- Writes `OUT_DIR/index.html`, a contact sheet of every screenshot with its flags (CI already
  uploads the whole folder as the `pwa-smoke-screenshots` artifact).
- Accessibility warnings (never fail): tap targets < `TAP_MIN_PX` 24 px, buttons with no name.
- Docs: README § PWA smoke check table, root + docs/ CLAUDE.md, pwa-check skill.

**First live run (2026-12-16 03:50 UTC):** all clear on 24 surfaces. 92 warnings, mostly Today's
tape-history strip (10×16 px day cells; backlog DEV-SMOKE-TAPE-TAP, owner taste).

**Observed, not a bug in this repo:** Lookup's "This stock" card read "daily bars to 12/14" at
22:45 ET on 12/15. Yahoo's `range=1y&interval=1d` payload had a null close for 12/15 at that hour
(the `range=5d` payload had it), and the worker drops null-close bars by design. Self-heals when
Yahoo fills the bar.

**Next:** nothing required.
