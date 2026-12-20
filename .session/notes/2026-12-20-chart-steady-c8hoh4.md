## 2026-12-20 — Price chart scrub no longer jumps (PC-READ-STEADY)

Status: PR open, safe to close once merged.

Landed: the scrub read above every price chart (`.pc-read`) wrapped 1–5 lines depending on the day's MA tags, gaps and RS read, pushing the plot up/down while scrubbing (owner screenshots, LFST/QQQ). Now range pills float right and the read wraps around them; `pcReadHold(read, m, i)` measures every day's read once (after render via setTimeout, or on first scrub for hidden charts) and reserves the tallest as min-height (`PC_READ_MIN_LINES` 3 = initial reserve). Checked with a Playwright drag on QQQ: plot top constant across 60 positions.

Next ideas (SPRINT CHART-POLISH-NEXT): taller plot on phones, crosshair price label on the y-axis, move the long gap text out of the read into a second line only when tapped.
Cloud note: python Playwright needs `ln -s chromium_headless_shell-1243 chromium_headless_shell-1260` in /opt/pw-browsers.

Follow-up (same PR #625, PC-GUTTER, owner: RMVP labels block bars): price charts get a right price gutter (`PC_GUTTER_REM` 2.6rem padding on `.pc-plot`); live RMVP levels (blue), last close (white) and view high/low sit there, spread by pure `pcGutterLabels(items, PC_GUTTER_LABEL_PCT)` with a 3px tick at the true level when moved. Scrub index and cursor use the width minus the gutter. Tests `tests/test_pwa_chart_gutter.py` (Node). `test_pwa_quick_watch.py::test_lookup_ticker_result_has_working_watch_button` flaked once in a full run, passes alone.

PR #625 merged (owner said merge). Follow-up PR: PC-TALL (price plot 160 → `PC_PLOT_PX` 200 px, gutter label gap derived from it) + PC-CROSS (`.pc-cur-price` gutter tag = scrubbed day's close at its height, hidden on mouse leave).
