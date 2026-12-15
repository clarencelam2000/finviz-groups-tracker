## 2026-12-10 — REPO-GUARDS review/merge + REPO-GUARDS-2 engine parity test

Status: PR open, safe to close after merge.
- Reviewed #487 (REPO-GUARDS). No code issues; only blocker was a session-notes merge conflict with #486, resolved on its branch. CI all green incl. the new `pr-guards` job; merged (squash, 7984f4cb).
- Picked REPO-GUARDS-2 next (agreed with the implementer): a wrong engine port silently skews every "engine"-exit R study, the costliest silent failure of the five.
- Built: `worker-positions/test/parity/{gen_engine_parity.mjs,fold.mjs}` folds the real `advance()` over 240 seeded bar paths (regimes trend/stall/chop/fade/crash, young listings with no SMA50, feed-gap bars) into `tests/fixtures/engine_parity.json` (320 KB, one case per line). `engine_parity.test.js` (vitest) pins JS; `tests/test_engine_parity.py` pins `_manage_engine` and checks `ENGINE_*` == `ENGINE_CONFIG` defaults.
- Result: Python and JS agree on all 240 (exit bar, reason, blended R to 1e-7). Mutation check on the port: trail-widen, breakeven-on-close, trim-of-initial bugs fail 7 / 4 / 136 cases.
- Env note: this container needed `pip install -r requirements.txt` + `playwright` (pytz/playwright missing) before the full suite would collect.
- Next: REPO-GUARDS-3 (cron property test over 2027 ticks), then -5 (golden deltas), -4, -6.
