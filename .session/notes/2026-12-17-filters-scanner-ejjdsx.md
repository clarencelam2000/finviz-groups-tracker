## 2026-12-17 — Custom filters and a scanner (MA distance, radar ranges, saved scans)

**Status:** PR open on `claude/project-thread-ejjdsx`, waiting on the owner's merge. Alerts are designed, not built (need his yes for a D1 migration).

**Owner ask (thread, 2026-12-17 12:49 UTC):** extension from the 21 EMA, 50 MA and 9 EMA, mostly ATR multiples, % too, free-form; filters on Picks and Leaders at least; radar criteria from plan § 4; scanner on open and as scheduled alerts (timing ours); build autonomously and list every decision.

**What landed**
- `scripts/theme_radar.py` schema 6: name fields `c`, `atr` (Wilder 14), `adr` (ADR % 20 sessions), `e9`, `e21`, `s50` (`level_facts()`, `LEVEL_*` constants, 5 significant digits). Checked against Yahoo/Finviz: ATR within a cent, 50 SMA matches.
- PWA SCREEN core (`docs/index.html`, `// ── SCREEN core`): per-MA min/max/unit, radar ranges, lists, saved-scan bookkeeping (`scanAdvance`).
- Picks/Morning filters: `ext` (9/21 EMA, 20/50 SMA) replaces `maxExt20/50` (old saves migrate to the same rule), radar ranges + lists, presets.
- Leaders: typed RS / off high / $ vol / passing (old pill values as suggestions), MA distance, ADR, ranges, lists under "MA distance, ranges, lists", saved scans with "N new", Today "Your scans" line.
- Guide entry `screens`, moaty-metrics section, docs/CLAUDE.md § Pick filters, README rows, release folded into 2026.12.17.7, CACHE v181.

**Not verified locally:** browser tests and the smoke run (no Chromium in this container); CI `playwright-test` and `pwa_smoke.yml` cover them.

**Next:** SCAN-ALERTS after his yes on migration 0008 (`planning/scan-alerts.md`); SCREEN-MORE ideas on SPRINT.

**Review + CI (PR 591):** reviewer subagent found nothing serious; fixed its 4 small points (radar-date note on Picks, unit change clears bounds, own-key checks on saved prefs, junk template → 8). CI: two fixes (scan code moved below `openThemesView` so the radar tests' code grab stays window-free; screen inputs call `window.<fn>` for the inline-handler guard). All checks green incl. browser shards and smoke. Tier: owner.
