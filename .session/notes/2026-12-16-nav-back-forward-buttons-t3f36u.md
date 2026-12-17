## 2026-12-16 — Back / Forward buttons for the installed app (NAV-BUTTONS)

**Status:** PR open, safe to close once merged.

**What landed** (extends NAV-HISTORY, PR #574):
- `#nav-pill` floating ‹ › bottom-left. Shown only in standalone (installed PWA) and only when
  there is a screen behind or ahead; disabled side dims. localStorage `fvt_nav_buttons` `'1'`/`'0'`
  forces it on/off (tests use `'1'`; useful in a browser tab too).
- Forward needs a can-go-forward read the History API lacks: `navPush`/popstate now stamp
  `history.state.navI` and keep `_navLog` (sessionStorage `fvt_nav_log`, survives reload).
  The overlay-close re-push truncates the log like the browser does.
- Surprise: hold (or right-click) ‹ → History list of every screen this session with
  "N back / here / N fwd"; a row jumps there with `history.go`.
- Body gets bottom padding while the pill shows.
- Tests `tests/test_pwa_nav_buttons.py` (pure helpers + Playwright). Release folded into
  2026.12.16.8 (Back bullet rewritten), sw v173. README + docs/CLAUDE.md rows.

**Next:** NAV-HISTORY-VIEWS (sub-views in the hash) still open in SPRINT. Owner may want the pill
on the right if it covers anything; it's one class change (`left-3` → `right-3`).

Cloud sandbox note: Playwright here wanted `chromium_headless_shell-1259`; symlinked
`/opt/pw-browsers/chromium_headless_shell-1243` to it to run browser tests.
