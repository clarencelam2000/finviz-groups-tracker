## 2026-12-23 — Lab tab: the trades behind each finding (LAB-LIVE)

Status: #676 merged and live. LAB-LIVE-2 in a second PR, waiting on the owner's merge.

What landed
- `scripts/lab_trades.py`: one row per undercut and rally of a Top RS name, 10 years. `lab_trades.json` (closed history),
  `lab_live.json` (since the cut + tonight's list). Nightly step in `theme_breadth.yml` reads the charts the radar just fetched.
- `lab.json`: 11 sections got `trades.where`, the rule as data. Python (`match`) and the PWA (`LAB_OPS`) read the same spec; a test
  checks they count the same trades.
- Worker `/bars` takes `from` / `to` (past window, splits already adjusted), so a 2020 trade draws on its own dates.
- PWA: Right now card, Meet it now, past trades (dots, years, winners/losers/random), cutoff boxes, trade charts with that day's facts,
  practice on hidden setups. Chart hooks: `opts.title`, `opts.note`, `opts.range`, `opts.lab`, `bars.bench`, `m.noYear`.

Know before editing
- Rebuilt numbers differ a little from the published ones (member lists refresh weekly); `lab_trades.py check` prints both.
  First pullback and QQQ overheated differ more: the studies had no 9/21EMA trend filter, the table does. Each section says so.
- 150 past trades redrawn from the worker's bars: R matched the table on all of them once slippage is counted the same way.
- Full pytest in a cloud session: Playwright here wants a newer Chromium folder; symlink it and set PLAYWRIGHT_BROWSERS_PATH.

LAB-LIVE-2 (second PR, same day; owner: do all past trades really use U&R + the 50MA exit?)
- Yes, in #676. Now: `lab_pdh.json` (prior-day-high breaks, loaded on tap) and exits 21EMA / QQQ's 50SMA / divergence string.
- All findings have trades; table rows and chart bars with a rule are tappable; bands view, running total.
- Study: `knowledge/lab-entries-exits-2026-12.md`, ledger rows 189-201. U&R beats the break in R mostly because its stop is half as wide.
- The table starts Feb 2018 (a stock needs a year of prices); studies with 2017 hold more trades. #676's note blamed only the trend filter.
- Fixed: closing a trade chart while the next was loading made it pop open again.

Next: LAB-THROTTLE-REPLAY, OVERHEAT-EXIT, the rest of SIGNAL-TALLY (#630) in SPRINT.
