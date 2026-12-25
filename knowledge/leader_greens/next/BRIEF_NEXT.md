# Leader-greens follow-on: shared brief (2026-12-24)

Read `/mnt/project-files/leader-greens/BRIEF_COMMON.md` first: data, code, metric families, owner rules, deliverable format.
Everything there holds. Write only under your own folder `/mnt/project-files/leader-greens/next/<yours>/`.
Do not touch any git repository, do not call any `mcp__hearthbot__` tool, do not buy, sign up for or log in to anything.
Do not install packages (already installed: pandas, numpy, scipy, lightgbm, scikit-learn, pyarrow, numba, yfinance, torch CPU).
Shared folder: other sessions write here too. Re-read a shared file just before changing it; don't edit files outside your folder.

## Context
The study (merged as PR 711 in the app repo; write-up `knowledge/leader-greens-2026-12.md`, copy at
`/home/claude/finviz-groups-tracker/knowledge/leader-greens-2026-12.md`, read it) found:
- Option 1: at a top-RS leader's first 15% pullback ("break"), four "green flags" (the quant-2 tops study's red flags
  flipped at its own thresholds): G1 close > 10% above the 200SMA; G2 126-session return >= 30%; G3 break-day volume
  < 2x the 50-day average; G4 industry peers' median RS >= 75. 4 green vs 0: new high within 120 sessions 72% vs 37%;
  final top 14% vs 44%; first honest U&R of the prior-day low after the break (E5, owner stop 0.1 ATR under the day low,
  50SMA exit) +0.96R vs +0.27R. Events: `/mnt/project-files/leader-greens/opt1/events_15b.parquet` (4,989 rows,
  577 cols incl. features, labels nh60/nh120/final250/leg2x_250/rs90_at63/days_to_nh/xs_qqq120, and E0..E6 R columns,
  e.g. `E5_R_st_01atr_daylow_x_s50`; build script `code/build_opt1.py`). 10% depth: events_10b.parquet.
- The quant-2 tops study (separate channel, definitions ours): red flags at the break = the complements of G1-G4
  (heavy-volume break >= 2x held best out of sample: final 41% vs 31% in 2022-25; volume dose: <1x 30%, 1-1.5x 31%,
  1.5-2x 32%, 2-3x 38%, 3x+ 45%). Post-break confirmations that beat plain drawdown at the same depth: failed 50-day
  retest (5+ closes under the 50SMA, then the high within 1% of the 50SMA and the close under it): +14 points in both
  halves; ten straight closes under the 50SMA (+7/+6); a down week of 7%+ on heavy volume (+8/+6). Heavy break followed
  by a failed retest: final 67% (2017-21) / 52% (2022+). Yellow: 150%+ above the 200SMA = wild path, not the end.
  Its "final" = no new high within 252 sessions and a fall to 65% of peak or lower; "pullback" = new high within 252 and
  no close under 70% of peak. (Our option 1 "final250" = no new high within 250; use ours, report both if cheap.)

## The owner's words that govern every eval (repo rule 16)
"Evaluations and metrics and success criteria are very very important - our results are heavily dependent on how good
these are." What we test are "only heuristics of what appears on charts / alpha", and he does not want results "marked as
false negative because of our own criteria / lack of creativity / our own understanding or limitations".
=> Full metric kit (BRIEF_COMMON's 8 families + add your own), never "no edge" unless every family is flat, coverage
table, every threshold/definition/tuning labelled OURS. His risk rule (his words): risks less than 0.5% of account per
trade, at most; never 1%.

## Deliverable
Rerunnable scripts with a docstring Rerun block, tables (csv/json), `REPORT.md` (headline with numbers and n first,
then method with choices marked ours, full EV notes, halves/years/tape checks, coverage table, gaps, up to 3 surprises),
and for each finding three short paragraphs for the owner: the CONCEPT (what it is), WHY IT MIGHT MAKE MONEY (the logical
mechanism, honestly), and the EVALS (what was measured and what it showed, incl. what failed). Final message: headline in
<= 15 lines + REPORT.md path.
