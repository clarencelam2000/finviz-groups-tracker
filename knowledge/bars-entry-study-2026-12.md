# 30-minute bar entry study and weekly scoreboard (2026-12)

Research log for BARS-SCOREBOARD. Owner ask (2026-12-05): now that the `bars` branch holds
30-minute bars, find which of his entries and app signals pay. The owner then picked a weekly
scoreboard that reruns the study on each new week of bars (2026-12-06). Code:
`scripts/bars_scoreboard.py`. This is research output; nothing here feeds the PWA's picks,
ranks or flags (facts-not-advice rule in CLAUDE.md).

## Data and method (fixed; change only with a `STUDY_VERSION` bump)

- **Bars:** every `30m/YYYY/*.csv.gz` on `bars`, de-duplicated on (ticker, ts_et), latest
  `fetched_at` wins. 13 bars a day, 09:30..15:30 ET. Yahoo, split-adjusted.
- **Universe:** every (pick date D, ticker) in the picks history whose next session E has bars.
  ATR = the picks row's Finviz ATR(14) on D. Prior low/close from the picks row and Yahoo daily.
- **Daily bars:** Yahoo chart endpoint, 1y daily (forward 10 sessions; 21EMA/50SMA as of D).
- **Bars per day:** only days whose bars are the session's slots in order from 09:30 (the 15:30
  bar may be missing). A day with a missing slot is skipped, since trigger windows count bars.
- **Levels:** the prior-day low and close come from Yahoo daily (split-adjusted, same basis as the
  bars). The Finviz ATR is rescaled when Finviz's price on D and Yahoo's close differ by more than
  `SPLIT_TOLERANCE` (a split after D).
- **Bars vs daily scale (`STUDY_VERSION` 4):** archived 30m bars are write-once, split-adjusted
  as of their fetch; Yahoo daily is re-fetched every run. When a day's last 30m close and Yahoo's
  close differ by more than `BAR_SCALE_TOLERANCE` (a split after the archive), every daily price
  used (prior low/close, 21EMA, 50SMA, forward path) is rescaled to the bars before use.
- **Path inside a bar:** green bar O-L-H-C, red bar O-H-L-C (assumed; 30-minute bars can't show
  the order). A stop or target crossed by a gap fills at the open (bug found by the skeptic
  review on 2026-12-05: filling at the stop on a gap-down made stopped exits ~0.04-0.05 ATR too
  good).
- **Entry gaps:** an entry level crossed by a gap between bars fills at the next bar's open,
  same rule as stops (fixed in v3; v2 filled at the level).
- **10:05/15:30 reads:** the path is the read price, then the rest of the bar in progress
  (its low, high, close), then later bars. v2 skipped the rest of the 10:00 bar.
- **Paper trade:** stop = entry day's low up to the entry minus 0.1 ATR; exit after 10 sessions
  or at the stop (`paper10`, in ATR). `race` = +1 ATR reached before -1 ATR.
- **Baseline ("basket"):** every pick bought at the 10:00 bar open on E with the same stop rule.
  `edge10` = per-date mean of (entry's paper10 − basket paper10), then averaged across dates.
  Split into `selection` (the same names bought at 10:00 vs the basket) and `entry` (own fill vs
  10:00 on the same names). For the 10:05/15:30 triggers the baseline is every name in that
  read, entry at the read price.
- **Tape:** SPY 10-day efficiency ratio, median split over the window's dates (chop/trend).
- **Phases:** runs of ≥10 sessions where SPY's 10-session change keeps one sign (up/down).
- No row pooling: always per date first.

## Entry definitions (entry day E)

| Key | Rule |
|---|---|
| `ur_pdl` (PDL2) | Low goes under D's low, starting by the 11:00 bar; buy the first trade back up through D's low; dip ≤ 1 ATR. |
| `ur_ma` (URMA) | Same as `ur_pdl` at D's 21EMA (else 50SMA), when D closed and E opened above that MA. Added 2026-12-06. |
| `orb` (ORB2) | Break of the 09:30 bar's high, filled by the end of the 10:30 bar. |
| `ema21` (EMA21b) | Rising 21EMA, D close and E open above it; a bar's low within 0.1 ATR of it; buy a break of that bar's high before 14:00. |
| `vwap` (VWAP2) | First hour closes above VWAP; a later close below it while holding D's low; a close back above by the 11:30 bar; buy a break of that bar's high. |
| `pullback` (REV2) | Undercut D's low; at 15:30 price is above D's close and in the top half of the day's range; buy the 15:30 open. |
| `pdh` | App's 10:05 read status `triggered` (above D's high), entry at the read price. |
| `pdh_late` | App's 15:30 read status `triggered`. |

## Grades (fixed rubric, `grade()`)

Order: too few (< 10 dates or < 50 trades) → `-`; then D if edge10 ≤ −0.05 ATR, or < 45% of
days better, or the top 5 tickers made > 100% of the gain; C if |edge10| < 0.05 ATR (a small
negative edge is a wash, not a D); A if edge10 > 0, ≥ 60% of days better, and the same holds
inside at least one rising and one falling SPY phase with ≥ 5 scored days each; B if edge10 > 0,
≥ 60% of days, positive in both chop and trend; else C.

Departures from the first draft spec (main chat, 2026-12-06), and why:
- `edge10` is measured against the 10:00 basket, not "10:00 buy of the same names": the
  same-names comparison is only the entry part (and for ORB/PDL a fill-price identity). Both
  parts are kept as `selection` and `entry`.
- A needs one rising and one falling phase, not any two: two legs of one correction are the same
  kind of market.
- Added the `-` minimum sample and a fixed D > C > A > B precedence, so every entry gets
  exactly one grade. D needs edge10 ≤ −0.05 (not < 0) so a −0.004 ORB reads as a wash.
- `pdh` is scored with the same low-of-day stop as every other entry (the hand run used no
  stop). The no-stop number is kept as `hold10` and shown in the caveat when it differs.
- Graded on `paper10` (stop + 10-session exit), so v2 grades are not comparable with the
  hand-filled 2026-12-05 values.

## Findings, 2026-12-05 (hand run, 36 pick days, 2026-09-11..12-03)

SPY 758 → 690 → 728 (one correction): about five independent 10-session windows.

1. **Undercut & rally at the prior-day low** (`ur_pdl`): race 60% vs 55% for the basket;
   +0.11 ATR over 10 sessions; better on 72% of days, both tapes, +0.13 without Oct 7-13; the
   edge is the entry (+0.12), not the names (≈0). Waiting for a 30-minute close back above the
   low gave away about half (race 56%). n = 2,732.
2. **10:05 triggered** beat that morning's other names by +0.56 ATR, 70% of 30 days (+0.22 with
   the best 5 names removed). Triggers first seen at 15:30: race 49% vs 61%.
3. **Focus top 25** led the rest by ~0.2 ATR in 4 of 5 windows; the absolute gain was mostly
   five energy names in Oct 7-13.
4. **Low-of-day stops** on 30-minute entries sit 0.2-0.4 ATR away and are hit within 10
   sessions 75-88% of the time. Fixed 0.5-0.75 ATR stops earned the most per unit of risk.
5. **Distance above the day's low at entry:** no difference between 0.6 and 1.0 ATR; worse only
   past ~1-1.5 ATR (n = 89/49).

Did not pan out: ORB as a filter (selection +0.13, entry −0.13); VWAP reclaim and 21EMA tap (no
edge, ~350 trades each); pullback reversal (good names, the 15:30 fill gives half back, top 5
names > 100% of gain); 3-up burst names; gaps > 0.5 ATR (race 45% vs 55%).

## Findings, 2026-12-06 (first scripted run, `STUDY_VERSION` 2)

Bars 2026-09-11..12-04, 1,393 tickers, 37 pick days, 29 scored days (the newest two weeks have
no 10-session result yet). SPY 764 → 690 → 728.

| Key | Grade | edge10 | Days better | n | Note |
|---|---|---|---|---|---|
| ur_pdl | B | +0.11 | 72% | 2,291 | entry +0.12, names −0.02; top 5 names 28% of gain |
| ur_ma | B | +0.21 | 76% | 846 | new; chop +0.10, trend +0.30; +0.23 on 72% of days with the PDL overlap removed |
| pdh | C | +0.32 | 50% | 286 | with the study stop; no stop +0.56 (the hand run's B); top 5 names 69% |
| pullback | D | +0.17 | 59% | 691 | top 5 names 113% of the gain |
| orb | C | 0.00 | 48% | 2,529 | |
| ema21 | D | +0.10 | 38% | 302 | top 5 names 334% |
| vwap | C | +0.06 | 48% | 306 | |
| pdh_late | D | +0.05 | 55% | 447 | top 5 names 199% |

Only one SPY phase ("up from 2026-09-21") has ≥ 5 scored days: the falling leg lost its days to
the picks outages, so no entry can reach A yet.

### v3 rerun, same day (PR 471 review fixes)

Four fill fixes from Clarence's review of PR 471 (gap fills on entries, full bar sets only,
split-safe levels, reads see the rest of their bar). Grades did not change. Edges moved by
0.01-0.02 ATR (ur_pdl +0.10 on 69% of days, ur_ma +0.20 on 76%); the 10:05 trigger rose from 50%
to 57% of days better, still C. Trades: 17,830 (was 17,933).

## Scoreboard runs

See the `history` array of the cockpit page's `scoreboard/latest` document; each weekly run
appends `{as_of, study_version, grades, edges}`.
