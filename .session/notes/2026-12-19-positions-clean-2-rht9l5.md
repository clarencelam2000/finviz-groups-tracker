## 2026-12-19 — Positions POS-CLEAN-2: one entry row, lock chip

**Status:** PR open. Safe to close once merged.

**What landed**
- `posHeaderHtml()`: one row, ＋ Log a trade (primary) · ＋ Watch · Sign out, now shown in loading, error, empty and loaded states (before, the loading/error states had no header).
- `manualEntryHtml()` / `watchAddHtml()` return '' when closed: the dashed "Log a position manually" / "Add to watchlist" buttons are gone.
- `.pos-lock` is a one-line pill; the separate "lock pending" badge folded into the chip text.
- Empty state copy points at ＋ Log a trade.
- Earnings-null bug: already fixed and live from #602 (`Number.isFinite`, field removed from Log a trade); checked live index.html.
- Tests updated (manual entry / watchlist click the header buttons). Release 2026.12.19 bullet folded, CACHE v189.

**Verification:** 49 Positions/manual/watchlist + preclose/pos_hub/vs_spy + guide/repo-guard tests pass locally (headless shell symlink 1259→1243). Phone-size screenshot checked.

**Next:** POS-SIGNOUT-ALL (tabled), POS-HUB-2 remainder; idea: show RS rating / TT score chip on cards from radar data (not started).

### Update — POS-CLEAN-2 merged (#603); POS-FACTS PR
- #603 merged after a Sonnet reviewer pass (no bugs; stale docs fixed). Release had to become 2026.12.19.1: pr-guards wants a newer version even when folding into a same-day entry.
- POS-FACTS: each live card gets one slate line from `radar_recent.json`: RS rating · TT n/8 · % below 52w high · close vs 21EMA in ATRs (`posFactsModel`/`posFactsHtml`). Lazy `loadRadar()` in `renderPositions`. Tests stub `radar_recent.json` 404 in manual_entry/preclose/watchlist/positions base routes. Release 2026.12.19.2, CACHE v190.

### Update — owner brainstorm round (12+1 ideas) tracked; POS-SNAPSHOT + POS-STOP-DEFAULTS PR
- All ideas in SPRINT backlog (POS-TOOK-TODAY, POS-PASTE-FILL, POS-UNDO-OFFLINE, POS-STOP-DEFAULTS, POS-CLOSE-FROM-TODO, POS-WEEKLY-CARD, POS-EXPOSURE, POS-EXIT-REPLAY, POS-SHARE-CARD, POS-ONE-TAP-NOTE parked, POS-EARNINGS-PUSH, APP-INBOX #605, POS-LOG-STREAK, POS-SNAPSHOT, POS-WRAPPED, MORNING-NO-ADVICE #606).
- Owner notes: #1 goes at the TOP of Today (and Morning), from all sources not only Morning triggers; #4 add LoD; #10 parked (self-tags hard to judge live).
- Built: meta.snapshot on every log (no D1/CSV schema change — meta is a JSON bag); stop chips on the manual form. Release 2026.12.19.3, CACHE v191.
- Same PR: POS-TOOK-TODAY strip on Today. Sonnet review caught a stale "LoD" chip (used yesterday's read / picks Low) — fixed: LoD only from today's newer session read. Two loops found by the full browser suite and fixed: strip re-asking a failed watchlist load; pre-close advisory never fetched when Today loaded positions first.
- Local: 369 browser tests pass (`pytest -n 8`); only the Streamlit test fails (streamlit not installed here).

### Update — weekend LoD, Friday backfill
- Owner (Sat): no LoD chip. Cause: chips required a read dated the calendar day. New pure `posSessionDate()` (today once a trading day opened, else last trading day) for LoD / prior-day low / Today strip; LoD chip shows its date when not today.
- Backfilled meta.snapshot on APG + LFST (entered 2026-12-18) in prod D1 at the owner's ask, from the Dec 18 files (`scripts/dev/backfill_pos_snapshot.py`, `backfilled: true`); only rows with no snapshot were touched; source/widen_enabled checked intact after.

### Update — paste a broker fill (POS-PASTE-FILL)
- #608 merged (weekend LoD). New PR: `parseBrokerFill` + "Paste from your broker" on Log a trade, tested on text from the owner's Fidelity screenshots. No in-app OCR: iPhone Live Text copy from a screenshot gives the text.

### PR: one-tap close + Took-a-trade on Morning (2026.12.19.6)
- Collapsed confirm strip: "Sold at $X" confirms at the modeled fill (POS-CLOSE-ONE-TAP = SPRINT POS-CLOSE-FROM-TODO).
- Took-a-trade strip also on Morning (#morning-took); tookOpen asks before replacing a half-typed form (`manualFormDirty`).

### PR: POS-UNDO (2026.12.19.7)
- Toast "Logged X · Undo" 10 s (`POS_UNDO_MS`) → worker `POST /positions/:id/void` (state 'voided' + event, no delete; only open, never advanced, ≤ `VOID_WINDOW_MINUTES` 15). Voided excluded from every state query.
- Known: a sweep that loaded the row before a void at ~17:30 could write state back (documented in worker-positions/CLAUDE.md). Offline queue half of POS-UNDO-OFFLINE still open.

### PR: POS-EXPOSURE (2026.12.19.8)
- Positions → collapsible Exposure panel under the summary: roster ($, % book, open risk + share, RS), By sector, By industry. Pure `posExposureModel`/`posExposureLookup`/`posExposureHtml`; lazy-loads taxonomy/members/radar on open. Tests `tests/test_pwa_pos_exposure.py`. Facts only: shared industry shows "N in <industry>".

### PR: POS-WEEKLY-CARD (2026.12.19.9)
- "Your week" card for the last completed Mon–Fri ET week: Positions → collapsed "Last week" above Closed; Today (under the took strip) Sat/Sun/Mon before 09:30 ET, × per week (`fvt_week_card_seen_v1`). Pure `posWeekRange`/`posWeekCardShowToday`/`posWeekModel`; lazy `posLoadClosed()` then card-only re-render. Facts only.
- Tests: `tests/test_pwa_pos_week.py` (Node pure + one Playwright for the Positions details). Today card not browser-tested (needs a fixed clock; not supported by the file).
- Not built: push notification, R curve and by-setup inside the card. New backlog line PW-FLAKE-CONFIRM-FILL.

### PR: POS-EARNINGS-PUSH (2026.12.19.10)
- `dispatchEarningsPushes` (push.js) after exit pushes in sweep.js; reads stored `positions.days_to_earnings` (0..`EARNINGS_PUSH_DAYS` 3, open/managing/closing); dedupe via `earnings_notified` event, 7-day window; no migration. Tests `worker-positions/test/earnings_push.test.js`.
- PWA: Activity label "Earnings reminder sent"; release bullet folded into 2026.12.19.10 (dropped the "tapping a name ... asks before replacing" bullet to stay at the 6-bullet cap). sw CACHE v198.
- Known: `days_to_earnings` for a `closing` position is its last advanced value (not refreshed).
