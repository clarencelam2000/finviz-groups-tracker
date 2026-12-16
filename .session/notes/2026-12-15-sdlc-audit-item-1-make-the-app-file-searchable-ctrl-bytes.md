## 2026-12-15 — SDLC audit item 1: make the app file searchable (CTRL-BYTES)

**Status:** PR open (owner tier: `scripts/check_static.py` is CI). Safe to close once it merges.

**Owner ask:** SDLC audit (Cursor prompt). Phase 1 report: `/mnt/project-files/sdlc-audit/phase1-report.md`.
Owner green-lit items 1, 4, 5; skip 2 (required checks); table 3 (Focus de-dup → issue + SPRINT only).

**Landed:** `docs/index.html` had 4 raw NUL bytes (AI group-chip placeholder, ~line 1929). `rg`/`grep` treated the
whole app as binary, so `rg ATR_FROM_LOD_CHASE docs/` found line 1046 but not 9660. Replaced with `\u0000`
escapes (identical string at runtime). `check_static.py` now flags any C0 control byte (except tab/LF/CR) or DEL in
a git-tracked non-binary file, with file:line. No user-facing change → `no-release`.

**Tip for agents:** the cloud shell's `grep` wrapper adds `-I`; before this fix it silently returned nothing on
`docs/index.html`. After it, plain `rg`/`grep` work.

**Next:** audit items 3 (issue only), 4 (stale-data checks), 5 (notes-file experiment).
