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

**Deep reviews (owner ask 13:45 UTC, 4 reviewers: PWA code, trader use, data, alerts table)**
- Radar data (`theme_radar.py`): new name fields `s10`, `s200`, `dh` (sessions since the 52w closing high), `ins`, `nr7`, `stk` (10 > 21 > 50 > 200); EMAs null under 63 closes; ADR uses (H−L)/C; `validate_data.check_radar_shape` now checks every names row has one value per field.
- App: 10/200 SMA distance on Picks and Leaders; "sessions since high" range; last-bar facts (all must hold); Picks 9/21 EMA rolled one session forward when the radar is a day older than the card's price (was a day behind); lists/flags sorted so click order doesn't change a scan; a unit with no number no longer changes a scan/preset; wrong "both rising/falling" Leading/Lagging copy fixed; inputs keep focus after a redraw; Leaders scan matching cached; confirm before deleting a scan/preset; "N not in the radar" count on Picks; old radar files switch off flags/dh, no RS line switches off RS-line distance.
- Alerts design revised (`planning/scan-alerts.md`): evaluate in GitHub Actions with the PWA's own code, worker diffs + compare-and-set, baseline on first run, coverage gate, one combined push, alert off by default, tombstones, no cron backstop. Still waits on his yes for migration 0008.
- Deferred to SPRINT: SCREEN-CORE-MODULE, SCREEN-INTRADAY-GUARD, SCREEN-NEW-SINCE, SCREEN-VALUES-ON-ROWS, LAB-ATR-DIST, RADAR-FILE-SIZE, SCREEN-MORE (up/down volume, market cap, RMVP for all).
- Note: these fields need the next radar run (schema 6 isn't on the live file yet); until then the new filters show as unavailable.

## 2026-12-17 (later) — Scan alerts built (SCAN-ALERTS)

**Status:** second PR open on `claude/project-thread-ejjdsx`, waiting on the owner's merge. (Update 2026-12-19: the table is now applied to production D1, 16:14 UTC, after he reconnected Cloudflare and said "Go ahead"; schema checked against `0009_saved_scans.sql`. PR 597 took number 0008 for `peak_r`, so this migration is now 0009. PR 594 waits only on his merge.) Earlier: migration 0008 was NOT applied: this session had no Cloudflare credentials (no `CLOUDFLARE_API_TOKEN` in env, the Cloudflare connector's sign-in had expired). His yes is given ("Add the table", 17:43 UTC); a session with Cloudflare access runs `wrangler d1 execute finviz-positions --remote --file migrations/0009_saved_scans.sql`.

**What landed**
- Worker `worker-positions/src/scans.js` + routes: owner `GET /scans`, `PUT|DELETE /scans/:id`; service `GET /scans/defs`, `POST /scans/results` (coverage gate 0.98, baseline first night, compare-and-set on `last_date`, one combined push, gone subscriptions pruned). Tests `test/scans.test.js` (17, run through a vitest shim locally: `npm ci` needs his yes in this container; CI runs real vitest).
- `scripts/scan_alerts.js` after the radar step in `theme_breadth.yml` (only on radar success, `continue-on-error`), extracting the PWA's screen code by markers. Tests `tests/test_scan_alerts.py`.
- PWA: bell per saved scan (`leaderScanBell`, `posPushEnsure`, `posPushSubscribe` extracted from `posEnableAlerts`), server sync once per app open (`syncLeaderScans` → pure `mergeServerScans`), delete also DELETEs on the server, `#themes/leaders` hash, sw.js `notificationclick` follows the push's own url (`OPEN_URL`). Release 2026.12.17.9, CACHE v183.

**Decisions taken (mine):** no auto-apply of D1 migrations on merge (auto mode blocked it and it's a production write); coverage gate 0.98; up to 5 names per scan in the push text; first night is a baseline (no push); push opens Leaders, not the scan itself.

**Not verified locally:** browser tests (no Chromium), real vitest, a live push. CI covers the first two.

**Review (PR 594, reviewer subagent):** no blocking issues. Fixed: baseline also resets when the bell goes back on or a deleted scan comes back (+ test); the bell shows what the server holds after a PUT; an existing push subscription is re-sent to the worker; GET /scans retries only on a network/sign-in error (not every render while the table is missing); `setup-node` can't fail the job; doc corrections (two meanings of "new", undelivered names gap, delete while signed out). Left as is: cap message shows as a plain HTTP 400 (local cap is the same 12); Back after a cold open on `#themes/leaders` can reopen Leaders.


**Update 2026-12-20:** owner asked "Anything specific that is risky... If not then merge this pr". Nothing beyond the push rules already walked through on 12-19; merged PR 594 on his word. Follow-up ideas on SPRINT: SCAN-ALERTS-RICHER, SCAN-ALERTS-REPING. First push can come the second trading night after a bell is turned on (~2:25 PM PST).
