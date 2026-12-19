## 2026-12-18 — Positions tab: worry-free tracking (POS-HUB)

**Status:** PR open, safe to close once merged.

**What landed**
- PWA `docs/index.html`: summary strip (open, P&L, open risk $ + R, locked in), broker to-do (un-acked stop moves with ✓ Updated, Copy stops), "Closed · your record" (win rate, avg/total R, $, best/worst, hold) + cumulative-R curve, `＋ Log a trade` header button, Enter signs in + password-manager hints, sliding sign-in (`posMaybeRefreshToken`, `POS_TOKEN_REFRESH_DAYS` 1).
- Worker `worker-positions`: `POST /auth/refresh` (valid token → fresh 30-day token). Deploys on merge via deploy-workers.yml; until deployed the PWA's refresh call 404s and is ignored.
- Pure functions + `tests/test_pwa_pos_hub.py` (Node); worker tests in `test/index.test.js`. Existing positions/manual-entry/card-chart Playwright tests pass (64).
- Release 2026.12.18.3, sw CACHE v187.

**Notes**
- Record panel only appears after expanding Closed (lazy load kept: a test pins "no fetch until expanded").
- Cloud Playwright: symlinked `/opt/pw-browsers/chromium_headless_shell-1259` → `-1243` to run tests.

**Next:** POS-HUB-2 in SPRINT backlog.
