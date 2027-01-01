---
name: pwa-check
description: Use whenever a change touches docs/ (the PWA: index.html, sw.js, releases.json), before opening that PR, after it merges, when the owner reports something looks wrong in the app, or when asked to check, screenshot or verify the app. Runs the real app in headless Chromium against live data and reports JS errors, NaN/undefined text, overflow and failed requests per tab, with screenshots.
---

# PWA check

Tests in `tests/` run the app against fixture data. This checks what the owner actually sees:
the real page, real data, today's date, on a phone viewport. It found a bug fixture tests
missed on its first run (AI phase history dropping today, 2026-12-11).

## When

| Moment | Command | What to look at |
|---|---|---|
| Before opening a `docs/` PR | `python3 -m http.server 8000 --directory docs &` then `node scripts/dev/pwa_smoke.js http://127.0.0.1:8000/` | `all clear`; open the screenshot of the tab/sub-view you changed (`/tmp/pwa_smoke/<tab>.png`, `<tab>_<view>.png`, `lookup_<query>.png`) with Read and check it shows what you meant. `/tmp/pwa_smoke/index.html` is every screenshot on one page |
| After merge (~2 min for Pages) | `EXPECT_RELEASE=<current> node scripts/dev/pwa_smoke.js` (CI sets it automatically) | `release` equals `docs/releases.json` `current`; `all clear` |
| Owner says "X looks wrong" | same, live | reproduce before reading code |
| Need to poke at one element | chrome-devtools MCP (`list_pages` → `new_page` → `take_snapshot` / `list_console_messages` / `evaluate_script`) | interactive debugging the script doesn't do |

CI runs the same script (`.github/workflows/pwa_smoke.yml`) on every `docs/` PR, on the live app
after every `docs/` push to the default branch, and each weekday evening after the EOD data, so a red check there means the same thing: run it locally to see the details.

## Reading the output

- `console errors` / `pageerror`: a JS bug. Always fix or explain.
- `text: "...NaN..."`: a value rendered from missing data. Find the field; decide whether the
  data is missing (pipeline) or the code doesn't guard it (PWA).
- `overflows Npx`: something is wider than the phone screen.
- `<tab>@320  off the screen: N`: text is clipped past the edge on a 320px phone, even though the page
  doesn't scroll sideways. Open `<tab>_320.png`. Wrap or shrink it; an "…" on purpose doesn't count.
- `request: 404 ...`: a file the app asked for doesn't exist. Check whether the app guessed a
  name it should have looked up (that was the phase-history bug).
- An empty-looking tab (`chars` very low) with no errors: open the screenshot; raise
  `TAB_SETTLE_MS` if it's still loading.

- `N small tap target(s)` / `unlabeled button(s)`: accessibility warnings, never failures. Worth
  fixing when the control is one the owner taps often; list is in `index.html`.
- A new sub-view switch that isn't swept: it uses an attribute outside `VIEW_SELECTOR`; add it there.

## Rules

- Report what you ran and the result; attach a screenshot when the change is visual.
- Fixes to `docs/index.html` still need `releases.json` + `sw.js` in the same PR.
- First-visit intro screens are skipped automatically; the service-worker 404 on localhost is
  expected and ignored.
