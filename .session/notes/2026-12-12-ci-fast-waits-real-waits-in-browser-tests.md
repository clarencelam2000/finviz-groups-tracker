## 2026-12-12 — CI-FAST-WAITS: real waits in browser tests

**Status:** PR open; safe to close once CI is green and it merges.

- Earlier in this session: merged #475 (CI-GATES) after resolving a notes-only conflict; all 13 checks green. My advice to the owner to turn on "require status checks" caused the ruleset incident logged above (data workflows push straight to the default branch). Lesson: check who pushes to a branch before recommending a branch rule.
- This PR: every browser test now waits for what its assertion reads instead of sleeping. New `tests/pw_waits.py` (`wait_app_ready` = first `loadAndRender()` finished: `#refresh-btn svg` not `.spinning` + `ws5ConfirmTakeIt` defined; `wait_html`; `wait_until` for captured requests; `WAIT_MS` 10 s). Short fixed waits remain only behind negative checks, each commented; the WATCHLIST-LOOP regression test keeps 1 s.
- Local: browser suite 452 s → 111 s, 186/186 on 3 full runs; each file also passed 4–5 runs alone. `tests/browser_test_times.json` refreshed so shards stay balanced.
- Local browser runs need `ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1259` (pip playwright now expects rev 1259; session-only).
- Gotcha: Tailwind is stubbed in some tests, so `hidden` has no CSS; wait on `classList.contains('hidden')`, not Playwright `state="hidden"`.

**Next:** watch the PR's shard times (expect ~1 min of tests per shard). If a shard flakes on a `wait_*` timeout, raise that one wait's condition, don't put the sleep back.
