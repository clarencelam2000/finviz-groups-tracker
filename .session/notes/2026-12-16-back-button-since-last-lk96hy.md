## 2026-12-16 — Back button + deep links (NAV-HISTORY) and "Since you last looked" on Today (SINCE-LAST)

**Status:** PR open (owner tier: `docs/`). Safe to close once it merges; then check the live app on a phone (Back gesture, the Today card the morning after).

**Owner ask:** autonomous, pick the highest-value feature / UI / navigation work, surprise me.

**What I saw on the live app first:** no browser history at all. On a phone (PWA standalone) Back left the app
instead of going back a tab or closing a sheet, and nothing could be linked (only `#positions` from the push
notification worked). Lookup's empty state and the rest of the tabs looked fine; smoke check all clear except the two
bench-json 404s from RS-TODAY (files appear after tomorrow's 10:05 run; CI doesn't fail on 404s).

**Landed (one PR, no CSV change, no pipeline change):**
- NAV-HISTORY: `switchTab` / `doLookup` (ticker) / `doGroupLookup` push `#tab`, `#lookup/SYM`, `#lookup/<kind>/<name>`
  (`navPush`; pure `navHashFor`, `navParse`, `navStep`). The bare `#lookup` that `switchTab('lookup')` pushes is replaced
  by the result, so one Back = one screen. `popstate`: close the top sheet and re-push (stay put), else replay the route
  with `_navRouting` set (no pushes during replay). Unknown hashes are ignored. Boot routes any hash.
- SINCE-LAST: `#today-since-last` above the tape. `sinceLastAdvance` keeps `{seen, prev, hid}` in `fvt_since_last_v1`;
  `sinceLastModel` compares the last data date ≤ prev with today's: SPY compounded `perf_day` (checked: 12/9→12/15
  −4.99% = 724.75→688.57 price), tape label, top 10 by `rank_month` In/Out, top 3 climbers, % above 21EMA, trend
  template. Re-renders when participation / radar waves land. First visit shows nothing.
- Release: folded into the earlier 12/16 entry (2 per date cap), now 2026.12.16.5 on top; sw v170. README +
  docs/CLAUDE.md rows. Tests: `tests/test_pwa_nav_history.py` (4 Node + 2 Playwright), `tests/test_pwa_since_last.py`
  (3 Node + 1 Playwright).

**Review (subagent, PR comment posted):** fixed 2 bugs (unreplayable Lookup text pushed an entry; group sheet / Guide link
ran doGroupLookup before switchTab → bare #lookup + extra entry) and 4 nits (stale async push, re-tapping the shown tab,
300 ms sheet close swallowing Back, lagging side file showing N → N). CI all green after the fix.

**Decided myself:** 1-month rank for "top 10" (the month is the swing horizon; week too noisy, YTD reset in Jan);
card shows even after one session (closable); Back from the very first entry still exits (can't trap it without
breaking Back entirely).

**Next:** NAV-HISTORY-VIEWS, SINCE-LAST-PICKS (ideas in SPRINT).
Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed).
