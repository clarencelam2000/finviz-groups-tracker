# Leader-greens: shared brief for every sub-study (2026-12-24)

You are one part of a research study for the owner (a US swing trader) on "green flags" for RS leaders: the long-only
flip of an earlier study on signs that a leader has topped. Research only. Write only under your own folder
`/mnt/project-files/leader-greens/<your option>/`. Do not edit the shared code in `code/` (copy what you need into your
folder and change the copy). Do not touch any git repository and do not call any `mcp__hearthbot__` tool.

## The owner's framing (his words; this rules everything)
"Evaluations and metrics and success criteria are very very important - our results are heavily dependent on how good
these are." What we test are "only heuristics of what appears on charts / alpha", so he does not want results "marked as
false negative because of our own criteria / lack of creativity / our own understanding or limitations".
So: measure with every metric family below, add more if you think of them, and never write "no edge" unless every family
is flat. End with a coverage table: each family, what was measured, best result, flat or not.

Other owner rules (repo `knowledge/alpha-study-working-agreement.md`, read rules 7, 9, 10, 11 there if you have time):
- Long tails are the point. Never cap or trim winners, never call a tail-driven mean a weakness. Report win %, avg win,
  avg loss, 5R+/10R+ share, median, max.
- Tight stops are real. Main read uses every stop, no floor; add a check run with stops >= 0.1 ATR; show a stop-width table.
- Tune openly (grid / hill climb are fine). Use the halves 2017-21 / 2022-26 and years as a CHECK, not a veto.
- Lists (where to look) are tested THROUGH ENTRIES in managed R, not as buy-and-hold.
- He risks less than 0.5% of account per trade (his words); use that in any portfolio sim.
- Label every definition, threshold and tuning as OURS unless it is his rule. His rules: the U&R stop 0.1 ATR under the
  entry day's low; he also asked for the prior-day low as a stop option.

## Data and code (already built, reuse it)
- Panel: `/mnt/project-files/leader-greens/panel/{o,h,l,c,v}.parquet` (sessions x tickers, split-adjusted Yahoo daily bars,
  2016-12-19..2026-12-18, 2,308 of today's radar names incl. SPY and QQQ), `vix.parquet`, `industry_members.json`
  (Finviz industry -> tickers, today's members), `theme_members.json` (Finviz themes). Survivorship: today's members only;
  state it once.
- `code/lg_core.py`: `D = g.base(g.load())` gives frames O,H,L,C,V,A (ATR14 Wilder),TR,DV50,liq (50d $vol >= $20M and
  price >= $5; ours),RS (the app's RS rating 1-99: weighted 63/126/189/252 return 2/1/1/1, ranked across names),
  s10..s200 SMAs, e9/e10/e21/e50 EMAs, hi252/lo252 closing highs/lows, qqq, spy. `g.industries()` -> (ind dict, t2i).
  `g.r_menu(i, entry, H, L, C, O, A, e21, s50)` (1-D numpy arrays for one ticker) returns R for 9 stops x 4 exits plus
  breakeven-after-1R and a 10-session time stop (see `g.STOPS`, `g.EXITS`); slippage 0.02 ATR per side.
  `g.dist(r)` = EV notes (n, mean, median, win, avg win/loss, p10/p90, min/max, skew, 5R+/10R+ share, profit factor).
  `g.auc`, `g.lift_top`.
- `code/lg_features.py`: `read(D, rows, cols)` -> ~135 own features at (session row, ticker col); `group_features(...)`
  -> 6 industry-peer features; `library(D, rows, cols)` -> the repo's 160-feature shared list (slow: ~90 s, call once).
  Set `D["VIX"]` first (see build_opt1.py) to get the VIX features.
- `code/build_opt1.py` and `code/analyze_events.py` are the worked example (option 1). `analyze_events.py EVENTS OUTDIR
  --lib LIB --labels a,b --cont c,d --main-r COL` gives the feature scan (AUC/IC by half, quintiles), walk-forward
  LightGBM by year (AUC, lift@10/20%, calibration), a points score trained on one half and tested on the other, and a
  hill climb. Outcome columns must start with one of its OUT_PREFIX strings (e.g. "lbl_", "y_", "fwd", "E2_") so they are
  not mistaken for features. Feel free to call it on your own event table.
- Python: pandas, numpy, scipy, lightgbm, scikit-learn, yfinance are installed. 4 CPUs shared with 4 other jobs: keep
  memory under ~3 GB (do not hold hundreds of full sessions x tickers frames at once; read features at event rows).

## Metric families (ours; use all, add more)
1. Path: new high within 20/60/120/250 sessions; half / all of a drawdown won back; +X ATR before -Y ATR races; squat.
2. R outcomes through entries, under the stop menu (0.1 ATR under day low [his], prior-day low [his ask], day low,
   swing low, 7%/8%, 1/1.5/2 ATR) and exits (21EMA close, 50SMA close, 3-ATR chandelier, 60-session time), plus
   breakeven after +1R.
3. Distribution: min/median/mean/max, skew, odds of a 2x leg, worst drawdown before the win.
4. Time and opportunity cost: days to the target, return per day held, excess vs QQQ, vs the liquid universe median,
   vs the median top-RS name (the "next-best leader").
5. Leadership itself: still RS >= 90 (or 80) 21/63/126 sessions later; RS line new high before price.
6. Trader side: entries available after the flag; cost of a false alarm vs a missed winner in R.
7. Ranking quality: AUC, top-decile lift, precision@k, calibration; by regime (QQQ above/below 200SMA); walk-forward.
8. The rule: no "no edge" unless every family is flat; coverage table of what was and wasn't tested.

## Deliverable
In your folder: your scripts (rerunnable, with a docstring Rerun block), result tables (csv/json), and `REPORT.md`:
short headline first (what works, with numbers and n), then method (definitions, every choice marked ours), full EV
notes for the main R reads, the halves/year/tape checks, the coverage table, things you could not test (gaps), and up to
3 "surprises" you are confident in. Your final message back: the headline in <= 12 lines plus the path of REPORT.md.
Aim to finish within about 75 minutes of work; depth over breadth, but cover every family.
