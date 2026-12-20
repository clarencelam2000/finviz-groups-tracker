## 2026-12-20 — Price chart scrub no longer jumps (PC-READ-STEADY)

Status: PR open, safe to close once merged.

Landed: the scrub read above every price chart (`.pc-read`) wrapped 1–5 lines depending on the day's MA tags, gaps and RS read, pushing the plot up/down while scrubbing (owner screenshots, LFST/QQQ). Now range pills float right and the read wraps around them; `pcReadHold(read, m, i)` measures every day's read once (after render via setTimeout, or on first scrub for hidden charts) and reserves the tallest as min-height (`PC_READ_MIN_LINES` 3 = initial reserve). Checked with a Playwright drag on QQQ: plot top constant across 60 positions.

Next ideas (SPRINT CHART-POLISH-NEXT): taller plot on phones, crosshair price label on the y-axis, move the long gap text out of the read into a second line only when tapped.
Cloud note: python Playwright needs `ln -s chromium_headless_shell-1243 chromium_headless_shell-1260` in /opt/pw-browsers.
