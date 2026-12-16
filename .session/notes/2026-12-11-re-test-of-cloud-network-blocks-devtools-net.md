## 2026-12-11 — Re-test of cloud network blocks (DEVTOOLS-NET)

**Status:** safe to close once this PR merges.

**What landed:** `curl` from a cloud session got HTTP 200 from `clarencelam2000.github.io/finviz-groups-tracker/` (696 KB), `cdn.tailwindcss.com` (302 → 200, 407 KB) and a `cdnjs.cloudflare.com` script. The 2026-12-08 "blocked" note was stale. Updated CLAUDE.md (data-access table + DevTools note), README DEVTOOLS-NET callout, SPRINT (DEVTOOLS-NET → Done). Not changed: `knowledge/investigations/playwright-cloud-session-testing.md` route-stub pattern (still useful for offline/deterministic tests).

**Real browser:** headless Chromium (Node Playwright, no proxy options) loaded the live app fully: Tailwind + PapaParse present, live Dec 10 data, no console errors, no failed requests. So the "Chromium can't reach the internet, stub the CDNs" finding in `knowledge/investigations/playwright-cloud-session-testing.md` is stale; added an update block there and in `docs/CLAUDE.md`. Python `playwright` isn't preinstalled; Chromium is now rev 1243.

**DevTools MCP failure (DEVTOOLS-RACE), fixed:** not transient. The SessionStart hook and the MCP launcher both ran the installer at 07:37:23; parallel `useradd` left the Chrome user's home owned by the wrong uid, launcher `mkdir` failed, server died. Would recur whenever the MCP starts before the hook finishes. Added `flock` in the installer and an owner repair in the launcher; server now answers `initialize`.

**Smoke check (DEV-SMOKE):** added `scripts/dev/pwa_smoke.js` (every tab, phone viewport, errors/NaN/overflow/4xx, screenshots) and put it in the session-end checklist. First run on the live app found 16 404s on the AI tab: `loadPhaseHistory` guessed 30 calendar days instead of reading `ai/index.json`, and walked oldest-first with a 14 cap, so the 15th file in the window (today's, due 2026-12-11 EOD) would have pushed today off the strip. Fixed + release 2026.12.11.5 + sw v134 + `tests/test_pwa_phase_history.py` (3 of 4 fail on old code). Local smoke run on the fix: all clear.

**Env note:** full `pytest` here has 22 failures + 6 collection errors on the default branch too (lxml/greenlet won't build, so not all requirements install); unrelated to this PR.

**Next:** after merge, run `node scripts/dev/pwa_smoke.js` on the live app (expect all clear, release 2026.12.11.5), and confirm in a fresh session that the chrome-devtools MCP connects on its own.

**Follow-up (same day, enforcement):** PR #502 merged. Added `.github/workflows/pwa_smoke.yml` (runs the smoke script on every `docs/` PR against the PR's code, and after every Pages deploy against the live app; JS errors / bad text / overflow fail, request 404s only warn) and the `pwa-check` skill. The chrome-devtools MCP reconnected later in this session after the race fix, so DEVTOOLS-RACE is confirmed live. **Next:** check the first `PWA smoke` run after the next Pages deploy went green; if the `workflow_run` trigger on "pages build and deployment" doesn't fire, switch it to a `schedule:` after EOD.
