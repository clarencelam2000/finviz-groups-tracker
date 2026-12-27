# Leader green flags: resumes after a pullback, early emergence, groups, second waves, entries (LEADER-GREENS, 2026-12-24)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

The long-only flip of the leader-tops study (quant-2 channel, 2026-12-24: signs a top RS leader has topped). Research only:
nothing here changes the app. Every definition, threshold, list size and tuning is **ours** unless marked **owner**.

**Owner's framing (rule 16 of `alpha-study-working-agreement.md`, his words):** evaluation metrics and success criteria are
*"very very important"*, *"our results are heavily dependent on how good these are"*, the patterns we test are *"only
heuristics of what appears on charts / alpha"*, and he does not want results *"marked as false negative because of our own
criteria / lack of creativity / our own understanding or limitations"*. So every option was measured on eight metric
families (the families and their measures are ours, not the owner's) (path, R through entries under 9 stops x 4 exits, distribution, time and opportunity cost, leadership
persistence, trader side, ranking quality, and the coverage rule), and no "no edge" claim is made unless every family is
flat.

Owner rules used: the U&R stop 0.1 ATR under the entry day's low; the prior-day low as a stop option (his ask 2026-12-24);
risk under 0.5% of account per trade in any portfolio sim.

## Headline

1. **Option 1, a leader's 15% pullback: four green flags, the tops study's red flags flipped at its own thresholds
   (not re-tuned here, but chosen on the same 10 years of data), split resumers from final tops on the path, R,
   distribution and leadership families.** Excess return vs QQQ is the one family where the split is weak. 4,989 breaks (1,453 tickers, 2018–26).
   With all 4 green vs none: new high within 120 sessions 72% vs 37%; the break was the final top 14% vs 44%;
   a 2x leg within a year 33% vs 9%; still RS ≥ 90 three months later 58% vs 7%; median 32 vs 132 sessions to a new high;
   first honest U&R of the prior-day low after the break +0.96R vs +0.27R. Both halves hold (new high 75% / 71% vs 38% / 37%).
   The flags: close > 10% above the 200SMA; 6-month return ≥ 30%; break-day volume < 2x the 50-day average; industry
   peers' median RS ≥ 75.
2. **The stop decides the trade more than the flag.** On the same U&R after the break, a stop ≤ 0.5 ATR made +1.26R and a
   wider one −0.23R. Three or more green flags and a stop ≤ 0.5 ATR: **+1.63R, n 1,346, 9 of 9 years positive, halves
   +2.39 / +1.31R, 10R+ 4.2%** on daily bars. **Review correction:** the daily read measures the stop from the entry
   day's full low, which a trader only knows at the close, and can't stop out on the entry day. Walked on hourly bars
   (2024-02 on, 1,041 fills), the same cell reads +1.68R vs +1.98R daily on those dates, and **+1.36R (n 462) when the
   ≤ 0.5 ATR filter uses the stop width a trader can see at the fill** (the low so far). So the cell is about 15–30% lower
   than the daily figure and still strongly positive. With a resting order and a fixed 0.5 ATR stop the floor is +0.24R,
   and the flag order still holds there (−0.04R with 0 flags up to +0.41R with 4).
3. **Option 2, early emergence:** a walk-forward model flags future 2x leaders a median 64 sessions before their first
   RS ≥ 90 day (fired early on 91% of 57 such runs). Flagged names beat same-RS-bucket names on every entry: prior-day-high
   break +0.51R vs +0.29R (honest fill), close-bought +0.18R vs −0.06R. Buying the close of the first RS ≥ 90 day ≈ 0R.
4. **Option 3, group ignition:** groups do turn up together at the group level (the slope of the group index's 200-day
   average ranks groups best, rank IC +0.115 at 63 sessions). **Review correction:** the member-entry lift after an
   in-group breadth thrust (+0.31R same-date gap, +0.62R in the first 5 sessions) came from the hindsight U&R fills; on the
   close-bought entry the gap is +0.06R (−0.07R in the first 5 sessions). So the thrust is a where-to-look group fact,
   not shown to improve member entries. Late "already leading" milestones read worse on entries in both.
5. **Option 4, second waves:** ex-leaders that fell 35%+ come back as leaders more often than names that never led
   (47.6% vs 36.1% per episode; 2x legs 14.8% vs 7.0%). Buying the 200SMA reclaim +0.45R (n 1,612, halves +0.46 / +0.45)
   vs −0.11 to +0.10R for never-leaders on the same trigger.
6. **Option 5, best entry inside a leader:** level entries (prior-day low, 21EMA, 50SMA, prior-day high, inside/NR7 high)
   read far above close-bought entries. **Review correction:** that gap is not settled. Option 5's hourly walk fills a
   bar that dips under and closes back above at the level with that bar's low as the stop, which the repo's MA-CROSS
   study calls the best-case reading (46–61% of crosses are such bars); MA-CROSS found the prior-low cross about equal to
   the close (+0.29R vs +0.31R). A 5-minute or the owner's own fills would settle it. The robust part: tighter stops
   (≤ 0.5 ATR, measured at the fill) do better on every level entry.

**Surprise, corrected after review (2026-12-24).** The first version said the daily-bar U&R fill "used in many studies"
overstates R about 2x and that the app's published U&R figures might be double. **That was wrong.** The hindsight fill
("close back above the prior low, filled at the prior low", +2.0R vs about +1R on an hourly walk of the same 2024–26
days) was only in this study's own shared entry E1 (and the quant-2 tops study). The repo's published U&R figures buy at
the close with the stop at the day's low (`lab_trades.py`, `analyze_radar_stages.setup_triggers`, the entries-exits,
reclaim and rested-leg studies, the ledger default) or walk intraday bars (`analyze_r_expectancy` 30m / 5m, MA-CROSS);
`entry_uar_daily` already names the level fill as hindsight. Issue #710's recheck (`knowledge/leader_greens/fills_RESULT.md`):
the Lab rebuilt from the same cache reproduces its checks (headline 219 positions +3.19R vs published 217 / +3.40R;
rested 526 / +3.23R vs 522 / +3.27R; dry-up 252 / +5.93R exact). On 2024–26 with the owner's 0.1 ATR stop, the whole
Lab list reads +0.79R bought at the close, +2.12R on option 5's hourly walk and +0.89R on a conservative hourly walk
(a dip-and-reclaim bar bought at its close). Nothing published was inflated; whether close fills understate the owner's
cross entry depends on the one bar-reading rule that hourly bars can't settle.

## Data, universe, look-ahead

- 10-year daily Yahoo bars (split-adjusted o/h/l/c/v), 2016-12-19 → 2026-12-18, for today's 2,308 radar names incl. SPY/QQQ
  (the quant channel's `bars10y.tar.gz` cache). **Survivorship:** today's members only; names that died are missing, so
  comeback and resume rates lean high. Stated once (rule 9).
- Liquid (ours): 50-day average dollar volume ≥ $20M and price ≥ $5. RS = the app's `theme_radar.rs_rating`
  (63/126/189/252-session returns weighted 2/1/1/1, ranked 1–99 across the panel). ATR = Wilder 14.
- Decisions at a session's close use rows ≤ t only; fills at t's close or later, outcomes from t+1. Slippage 0.02 ATR per
  side (repo `SLIPPAGE_ATR`). Halves 2017–21 / 2022–26 (option 1 events start 2018: a year of history is needed).
- Features: 135 generic stock-day features (`lg_features.py`: RS, trend, volatility, volume, candle, market, relative),
  6 industry-peer features, the repo's shared 160-feature list (`scripts/feature_library.py`), plus each option's own
  event features (option 1: 35 pullback-shape features). 334–384 features per option.

### Stop and exit menu (`lg_core.r_menu`)

Stops: 0.1 ATR under the entry day's low (**owner**), the prior-day low (**owner ask**), the day's low with no buffer,
the 10-session swing low − 0.1 ATR, 7% and 8% under entry (O'Neil style), 1 / 1.5 / 2 ATR under entry (ours).
Exits: close below the 21EMA, close below the 50SMA, 3-ATR chandelier on closes, 60-session time exit (ours); plus
breakeven after +1R and a 10-session no-progress time stop on three of the stops. A stop gapped through fills at the open.

**What "0.1 ATR stop" means (the owner asked):** ATR is the stock's average daily range (14 sessions). If a stock trades
at $100 with a $4 ATR and the U&R day's low is $97, the stop is $97 − 0.1 × $4 = $96.60, so the risk on a $98 entry is
$1.40 (0.35 ATR). One R is that $1.40; a move to $112 is +10R.

## Option 1: pullback health check

**Event (ours):** a liquid name with RS ≥ 90 closes at a 252-session closing high (a "qualifying high"); later, within 126
sessions of it, it closes DEPTH% below its highest close since then. One event per depth per qualifying run, re-armed
by the next qualifying high. Depth 15% is the main read (the tops study's break), 10% and 20% are checks.
n: 6,816 (10%), 4,989 (15%), 3,751 (20%).

**Base rates (15%):** new high in 20 / 60 / 120 / 250 sessions 17.5% / 41% / 58% / 72%; final top (no new high in 250)
28%; half the drop won back in 60 sessions 64%; +2 ATR before −1 ATR in 20 sessions 37%; still RS ≥ 90 at +63 36%;
a 2x leg in 250 sessions 20%. Median 120-session excess vs QQQ about −5%: the typical 15% leader pullback lags the index
over the next six months, though most make a new high.

**Entries after the break (first within 40 sessions), owner stop, 50SMA exit:**

| Entry | n | R/trade | median | win | avg win | avg loss | 10R+ | max | halves | years + |
|---|---|---|---|---|---|---|---|---|---|---|
| E0 buy the break close | 4,989 | −0.04 | −1.00 | 29% | | | | 77 | +0.16 / −0.15 | |
| E2 first close back above the 21EMA | 4,710 | +0.07 | −0.40 | 31% | | | | 81 | +0.07 / +0.07 | |
| **E5 U&R of the prior-day low, "p" fill** | 4,986 | **+0.56** | −1.00 | 35% | +3.54 | −1.02 | 2.0% | 230 | +0.68 / +0.49 | 9 / 9 |
| E6 prior-day-high break, fill max(open, prior high) | 4,988 | +0.28 | −0.77 | 33% | +2.73 | −0.92 | 1.6% | 125 | +0.38 / +0.23 | 7 / 9 |
| E1 U&R, hindsight daily fill (close above prior low, filled at it) | 4,985 | +1.38 | | 49% | | | | 297 | | (hindsight, not used) |

Best exit on E5: the 60-session time exit +0.83R, chandelier +0.76R, 50SMA +0.56R, 21EMA +0.38R (the 21EMA exit is worst,
as option 5 found). E5 with the day-low stop (no buffer) reads +1.25R, but a daily bar can't show whether the low printed
before the fill, so it is optimistic. E5 trades end at the stop 52% (−1.18R) and on a 50SMA close 47% (+2.46R); median
hold 1 session, 10R+ winners a median 60 sessions. Median stop 0.47 ATR. Tape: QQQ above its 200SMA +0.57R (n 4,111),
below +0.49R (n 875).

**Stop width (E5, owner stop, 50SMA exit):** 0.1–0.25 ATR +2.40R (n 1,020, 10R+ 4.9%); 0.25–0.5 +0.54 (1,611); 0.5–1
−0.14 (1,756); 1+ −0.49 (599). The owner stop is never under 0.1 ATR, so the ≥ 0.1 ATR check run equals the main run.

**The green-flag count** (`scripts/leader_greens/opt1_green_flags.py`, csv in `knowledge/leader_greens/`):

| Green flags (of 4) | n | new high ≤ 120 | final top | 2x leg | RS ≥ 90 at +63 | days to new high | median excess vs leaders, 120 | E5 R | E5 R halves |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 368 | 37% | 44% | 9% | 7% | 132 | −4.1% | +0.27 | +0.15 / +0.35 |
| 1 | 1,039 | 48% | 37% | 8% | 11% | 104 | −1.6% | +0.35 | +0.30 / +0.38 |
| 2 | 1,060 | 56% | 31% | 22% | 32% | 65 | −0.9% | +0.28 | +0.37 / +0.23 |
| 3 | 1,774 | 65% | 23% | 27% | 49% | 41 | −1.4% | +0.74 | +1.22 / +0.49 |
| 4 | 748 | 72% | 14% | 33% | 58% | 32 | +5.4% | +0.96 | +0.90 / +0.98 |

Each flag alone, on vs off (new high ≤ 120 / E5 R): G1 above 200SMA by 10% 64% / 45%, +0.64 / +0.37; G2 6-month return
≥ 30% 64% / 50%, +0.72 / +0.34; G3 volume < 2x 61% / 50%, +0.63 / +0.32; G4 peers' median RS ≥ 75 66% / 55%, +0.79 / +0.47.
Two new flags (thresholds ours, near the median): the pullback gave back ≤ 30% of the run from the 252-day low, and RS
still ≥ 85 at the break; with all six the new-high rate is 72% and the final-top rate 13%. At the 10% depth the 4-flag
split is 78% vs 46% new highs.

**Single features (scan of 334):** the strongest, stable in both halves (|AUC − 0.5| ≥ 0.04 each half): share of the
run given back (AUC 0.39 for a new high, low is good), distance above the 200SMA in ATR (0.61), RS points lost since the
peak (0.40), RSI 50 (0.60), distance above the 50EMA (0.60). 129 features are stable for the 120-session new high,
229 for the 2x leg, 208 for RS ≥ 90 at +63. Short-run return features predict reaching new highs but not excess return
(IC with 120-session excess vs QQQ near 0), the same split option 2 found.

**Ranking quality (walk-forward LightGBM, train on earlier years, test each year 2019–26):** new high ≤ 60 AUC 0.60
(0.57–0.64 every year); ≤ 120 0.58; final top 0.56 with 1.36x lift in its top decile; RS ≥ 90 at +63 0.80 (2.3x lift);
2x leg 0.66. Through E5: the 20% each year the model rates least likely to be final made +0.97R vs +0.34R for the 20% it
rates most likely. A points score from 8 features picked on one half: AUC 0.63 / 0.65 for new high ≤ 60 on the other half.
The model adds little over the four flags; the flags are the readable version.

**Hill climb (1–3 threshold rules, train one half, test the other):** machine-found rules shrink hard out of sample
(e.g. E2 +1.86R train → +0.37R test, base +0.07). Reported in `opt1/an15*/results.json`; none is proposed.

## Option 2: early emergence

`knowledge/leader_greens/opt2_REPORT.md`. Stock-weeks 2018–26 (248,996; liquid, RS 40–89, no RS ≥ 90 in the prior 63
sessions), 347 features, labels: reaches RS ≥ 90 / a leader high within 63 sessions / then a 2x within a year.
- Walk-forward AUC for the 2x model-book leader 0.83 (raw RS alone 0.66; 0.80 within one RS bucket). For merely reaching
  RS 90, raw RS is as good at the top of the list.
- Through entries, flag = top 10% a week vs unflagged in the same RS buckets and weeks: PDH break +0.51R vs +0.29R,
  21EMA reclaim +0.16 vs +0.03, close at the flag +0.18 vs −0.06. On the old daily U&R fill +1.66 vs +1.26R (absolute
  levels overstated, see Surprise; the gap holds). By year the flag led in 4 of 7 on U&R.
- Early: fired before the first RS ≥ 90 day in 91% of 57 2x runs, median 64 sessions early, median +39.5% still ahead.
  NVDA 2023-01-11 (19 early), PLTR 2023-02-16 (63), HOOD 2023-08-17 (124), DELL 2023-05-30 (66), MU 2025-06-11 (68),
  HPE 2025-11-24 (123). SNDK can't be scored (listed 2026). APP/PLTR/HOOD 2024–25 were already leaders (option 1's ground).
- What predicts reaching RS 90 does not predict returns: short-term momentum and volatility raise the odds but not the
  forward excess. The return tells are group strength and an RS line holding up better than price.

## Option 3: group ignition

`knowledge/leader_greens/opt3_REPORT.md`. 162 groups (122 Finviz industries, 40 themes), today's members.
- Best group-level forecaster: slope of the group index's 200-day average (rank IC +0.115 at 63 sessions, +0.154 at 126,
  positive on 73–75% of weeks, both halves). The walk-forward model ranked groups worse than that one feature.
- First 252-day index high after a 63-session base: new high in 63 sessions 60% vs 36% for same-return groups. *(Corrected 2026-12-25, `entry-proofs-2026-12.md` § 5: against same-return groups also at a high there is no edge, +1.21 vs +1.31 points at 63 sessions.)*
- In-group breadth thrust: member entries in the next 63 sessions +1.83R vs +1.09R outside (old U&R fill), +0.31R matched
  by date, +0.62R in the first 5 sessions; up tape only; by year positive 4 of 9 (2024–25 big).
- Late milestones hurt: first top-10 group rank −0.18R, index high after a year-long base −0.40R.
- Leaders of the leading group: top 3 by RS stay leaders (27% still RS ≥ 90 at +63 vs 11%); top 3 by ATR% double (23% vs 12%).
- **Review:** the member-entry figures in this section use the hindsight U&R fills (E1 / E3). On the close-bought entry the
  thrust gap is +0.06R matched by date and −0.07R in the first 5 sessions.
- A false negative avoided: group breadth has rank IC −0.20 with trade R, yet its top quintile averages 1.40R vs 1.04R with
  64% more 10R+ trades. A rank-IC screen alone would have dropped it.

## Option 4: second-wave leaders

`knowledge/leader_greens/opt4_REPORT.md`. Ex-leader = a leader run, then a 35%+ fall and RS < 50.
- Second wave (RS ≥ 90 at a 252 closing high within 252 sessions): 47.6% per ex-leader episode (n 1,500) vs 36.1% for
  never-leaders (n 2,478); same trigger, same month: 7–12 points higher on every trigger.
- Through entries (trigger close, owner stop, 50SMA exit): 200SMA reclaim +0.45R (n 1,612), half the decline won back
  +0.61R, RS up through 80 +0.56R; never-leaders −0.11 to +0.10R; random stock-days −0.08R. Bursty by year (2020, 2025).
- Best tuned cell: RS up through 80 on a 50%+ faller, QQQ above its 200SMA, first PDH break: +2.10R (n 546), halves
  +2.25 / +2.04; +0.68R with the prior-day-low stop.
- Ranking: walk-forward AUC 0.69 (0.60 → 0.80 by year), 1.74x top-decile lift. Strongest single signal: the RS line's
  recovery from its post-peak low (AUC 0.70 both halves).

## Option 5: best long entry inside a leader

`knowledge/leader_greens/opt5_REPORT.md`. Top 20 / Top 30 by RS among liquid names, and all RS ≥ 90, 2018–26.
- Level fills beat close-bought entries by +0.45 to +0.6R a trade. Hourly-checked 2024–26 (331 tickers): U&R prior-day
  low +0.97R (n 6,765, win 19%, 10R+ 4.3%), U&R 50SMA +0.96R, U&R 21EMA +0.83R, PDH +0.68R, inside/NR7 +0.56R, any close +0.18R.
- Take a level entry only when the stop is ≤ 0.5 ATR: hourly U&R +1.17R, PDH +1.44R; daily 2018–26 ("p" fill) U&R +1.32R
  (n 15,336, 9 / 9 years, halves +1.30 / +1.33, +0.80R with QQQ under its 200SMA), PDH +1.92R (n 5,054, 9 / 9).
- Best pairs: owner stop with a 60-session hold or the 50SMA exit; the 21EMA exit is worst for every level entry.
- **Review:** the ≤ 0.5 ATR filter here is measured from the entry day's full low and the entry day can't stop out; on the
  same 2024–26 days daily vs hourly reads U&R +1.54 vs +1.17R, PDH +2.14 vs +1.44R, U&R 21EMA +1.76 vs +1.05R. The level-vs-close
  gap rests on the best-case reading of dip-and-reclaim bars (see Headline 6). Treat the CAGRs below as upper bounds.
- Account sim (0.5% risk a trade, 10 slots, 20% position cap; all ours; survivorship inflates CAGR, read against the
  control): U&R with the stop filter +95% CAGR, max drawdown −48%, 9 / 9 years up; PDH with it +115% / −49%; U&R without
  it +30% / −63%; any close with it +12% / −88%.

## Model-book list (for the app later)

`knowledge/leader_greens/model_book.csv`, built by `scripts/leader_greens/build_model_book.py`; the app's copy is `data/research/model_book.json` (`export_model_book.py`, MODEL-BOOK-LAB 2026-12-24).
A run = an up-leg on closes cut by a 35% fall (zigzag), kept at a 100%+ gain, RS ≥ 90 on some day of the leg (panel runs)
and $20M+ daily dollar volume at the peak. 3,176 runs: 2,965 from the 2017–26 panel, 211 classics 1995–2016 from Yahoo
full history for 57 past model-book names (AAPL, NFLX, CMG, LULU, ISRG, QCOM, MNST, …; no RS, as there is no universe).
`core` = $100M+ at the peak, 100%+ from the first 52-week high, no 2.5x one-day jump: 797 runs (711 panel, 86 classic).
Columns: ticker, industry, source, start / first 52-week high / first RS 90 / peak / end dates and prices, gain from each,
days, bases (15%+ pullbacks inside), deepest pullback, peak RS, ATR% at start, dollar volume at the peak, tier, ongoing,
data_jump, core. Counts after the review fix (the leg finder started at row 0, so the 651 names listed after March 2017,
incl. PLTR, APP, HOOD and SNDK, had no runs): **3,176 runs (2,965 panel, 211 classic), 797 core (711 panel, 86 classic).**
**How it could slot in:** a Lab section or its own tab: a sortable table of runs (filter by year, industry, gain, tier),
each row opening the price chart with the leg shaded and markers at the first 52-week high, the first RS ≥ 90 day, each
15% base and the peak, plus the option 1 green-flag count at each 15% pullback inside the run. **Built 2026-12-24 (MODEL-BOOK-LAB):** Lab section `model-book`: filter by the year a run was under way, industry, core or all; sort by gain, peak RS, fewest sessions, latest peak; a tap opens the chart from before the start to after the peak with the start and peak lines and the first 52-week high and first RS 90 dates in the note. Not yet: the leg shading, base markers and green-flag counts on the chart.
Gaps: the 35% zigzag merges multi-year runs into one leg (LLY 2016–26, SMCI +7,335% with 30 bases) and lets very short legs
in (SMCI, 12 sessions in Feb 2025); a tighter cut (25%), a minimum length or a time cap would fix both. A leg's start is the
zigzag low, not always the base low (NVDA 2017).

## Review (2026-12-24): what changed and what still stands

Three outside reviews (subagents): a cold rerun of option 1 (`knowledge/leader_greens/review_replication.md`), a method
critique (`review_method.md`) and the U&R fill recheck for issue #710 (`fills_RESULT.md`).
- **Stands:** every option 1 number the rerun checked matched exactly (event files identical, check figure n 748 / 0.718 /
  +0.956); its own code from the doc's definitions gave the same 4,989 events and the same green-flag split. The four-flag
  path, leadership and halves results don't depend on any fill. Flag-vs-control gaps hold in direction where both sides
  use the same fill.
- **Corrected above:** the Surprise claim; the +1.63R cell (live-knowable stop width +1.36R); option 3's entry lift
  (+0.06R on honest fills); option 5's level-vs-close gap (not settled); the E6 row; the model-book counts.
- **Known issues, not yet rerun:**
  - New-high rates count late events that hit but drop late misses: with only events that have 120 sessions left, the
    4-flag rate is 70.4% (not 71.8%) and the base 57.1% (not 58.1%). The final-top rate has the same lean: on breaks
    with 250 sessions after them, 4 flags 18.7% (not 13.7%), none 44.7%, all breaks 31.6% (not 28%). The app card uses
    the corrected figures (`knowledge/leader_greens/card_numbers.json`, below).
  - Split-adjusted price is used as a feature (`price_log`, `lib_price`); the repo's feature-library rule says the price
    must be split-undone. In option 2 it carries signal (AUC 0.33 on the 2x label), so option 2's model AUCs may lean on
    it. The $5 floor on adjusted prices also drops early NVDA and SMCI sessions.
  - `analyze_events.walk_forward`'s purge line is a no-op: labels whose 250-session window ends in the test year are
    trained on (mild leakage for `final250` / `leg2x_250`).
  - The universe is today's largest members per industry, selected on later size, not only survival (biases option 4's
    comeback rates up).
  - Option 2's headline still leads with the hindsight E1 numbers (+1.66R vs +1.26R); read its PDH (+0.51 vs +0.29R) and
    close (+0.18 vs −0.06R) rows instead. "Fired early on 91% of runs" has no base rate beside it.
  - Option 4's +2.10R is the best of 7,794 grid cells with no shuffle rank.
  - Rule 15 floors (drop the top 1 / top 3 trades, the noise line) are not reported; the 10% and 15% depths overlap, so
    "both depths" is not an independent check.
  - Scripts import from `/mnt/project-files/leader-greens/` paths (change `PANEL` / `sys.path` to rerun elsewhere).
  - The owner's 0.1 ATR stop is measured from the low so far in `bars_scoreboard.py`; the daily studies here use the full
    day's low.

## The leader-health score (LH, follow-on study 2026-12-24)

Owner's pick from the follow-on menu (2026-12-24, item 3 "one calibrated leader-health score"). Every definition,
threshold and test here is **ours**; the owner rule used is the U&R stop 0.1 ATR under the entry day's low. Full report:
`knowledge/leader_greens/score/REPORT.md`; numbers `knowledge/leader_greens/lh_score_card_table.json`.

**The score.** Five facts read at any session's close, the same rules at the break and on every later night, range −2..+3:
+1 close ≥ 10% above the 200SMA (G1's test, ≥); +1 industry peers' median RS ≥ 75 (G4, same peers: the other members of
the stock's first Finviz industry, 3+ of them); +1 close above the 50SMA; −1 close under the 200SMA; −1 RS rating under 80.
An input with no read scores 0.

**Concept and why it might make money.** A leader's pullback ends with institutions defending it (holds the long average,
takes back the 50-day, keeps RS, its group stays strong) or distributing it (loses the 200-day, RS fades, the group rolls).
Those footprints show up during the pullback, not only on the break day, so re-reading the chart each night should say more
than the break-day snapshot. For a U&R trader the money is in the tail: at +3 only 15% of next-session U&R trades won, but
the winners averaged +13.2R, because a healthy leader that resumes runs for months while the 50SMA exit keeps you in.

**Method.** `scripts/leader_greens/score/build_states.py`: every session from each of the 4,989 15% breaks (day 0) to +126
while no close has exceeded the old peak (384,052 rows; the 10% depth, 6,816 breaks, as a check), inputs at each close
only. Labels from each row: new high within 120 / 250, final top (none within 250), the quant-2 final, a 2x leg within
250, RS ≥ 90 63 sessions later. R: E5 (the prior-day-low U&R, honest "p" fill, owner stop, 50SMA exit, 0.02 ATR a side):
at the break the first fill within 40 sessions (reproduces option 1's E5 exactly); during the pullback the fill on the next
session only (tonight's score, tomorrow's order), so each trade appears once. `analyze_score.py`: each candidate input alone
and in both halves (`inputs_onoff.csv`); kept inputs that point the same way alone and in both halves on new high ≤ 120 and
final top and don't flip R; picked the fewest inputs with a monotone dose on the pullback AUC. Picked on the full sample
(not out of sample); checks: notch tests, halves, years, tapes, walk-forward calibration (isotonic on the level, trained on
rows whose label window closed before the test year), a walk-forward LightGBM ceiling (700+ features at the break, 42 state
features in the pullback).

**Evals and results.** Labels are read only on rows with their whole window of bars after them, hit or miss
(correction 2026-12-24 after review: the first run kept late rows' hits and dropped their misses, so new-high rates read
about a point high and final-top rates 2–6 points low; old → new and the reason: `knowledge/leader_greens/score/REPORT.md`
top. R never depended on the labels and is unchanged. At the break the "all" rates now equal option 1's corrected
57.1% / 31.6%.)

| Read | During the pullback (any session) | At the break |
|---|---|---|
| New high ≤ 120 by level −2 → +3 | 18% → 33% → 49% → 56% → 66% → 76% (all 42%) | 30% … 72% (all 57%) |
| Final top (none within 250) | 64% → 17% (all 44%) | 49% … 18% (all 32%) |
| RS ≥ 90 three months on | 5% → 45% (all 19%) | 5% → 63% |
| New-high AUC, LH vs the 4-green count | 0.722 vs 0.55 (halves 0.717 / 0.725; every year 0.71–0.76 walk-forward) | 0.606 vs 0.607 (tie); 2x leg 0.679 vs 0.649; RS 90+ later 0.750 vs 0.717 |
| Tested R, top vs bottom level | next-session E5: +3 **+1.09R** (n 7,940, win 15%, avg win +13.2R, 10R+ 4.7%, without the best 3 +0.74R, halves +1.26 / +1.02, 6/9 years) vs −2 +0.35R (n 51,746); all +0.57R | first E5: +3 **+1.29R** (n 523, halves +0.88 / +1.44, without the best 3 +0.72R) vs 4 of 4 green +0.96R |
| Calibration (walk-forward) | new high Brier skill +15%, slope 0.76, levels within 0–4 points | new high skill +4%, slope 0.31 (weak); RS 90+ later skill +18%, slope 0.91 |
| LightGBM ceiling | new high 0.711 vs LH 0.720; final top 0.634 vs 0.676 | new high 0.549 vs LH 0.600 (model overfits); RS 90+ later 0.801 vs 0.745 (model wins) |

Notch tests: every threshold moved a notch either side (200SMA 5 / 15%, peers 70 / 80, the 50SMA ±2%, the 200SMA ±2%,
RS 75 / 85) keeps the sign, the monotone dose and the AUC within 0.005. The split by days since the break holds at every age.

**What failed (weak spots, shown on the card).** With QQQ under its 200SMA, +3 pullback sessions made +0.03R (n 1,690) vs
+1.37R above it; the path ranking held in both tapes (AUC 0.708 / 0.721). R top-minus-bottom was negative in 3 of 9 years
during the pullback (2022 −0.95, 2024 −0.51, 2026 −0.26R) and at the break (2019, 2021, 2022). At the break R by level is
not monotone below +3 (−2 +0.43, −1 +0.23, 0 +0.34, +1 +0.43, +2 +0.67, +3 +1.29R): the bottom level's U&R trades win
often on small moves. The 2x-leg label barely ranks in the pullback. Pullback rows of one break are correlated (the
breaks, not the rows, are the independent units). Survivorship (today's names). Daily bars: hourly checks read U&R
results about 15–30% lower. A heavy-volume penalty (−1 if break-day volume ≥ 2x) lifts the break's top level to +2.09R
(n 234) but hurts the pullback's top level, so it is left out.

**Where it goes (built 2026-12-24, branch `claude/leader-health-card`).** `scripts/leader_health.py` `lh_score`
(`LH_SCORE_*`) adds to every listed item its score at the break (`sb`), tonight's score, inputs and values (`sc`, `si`,
`sv`) and the tested entry's score at the close before the fill (`se`); the live log records `lh_break` / `lh_entry` and
the live tally is scored by level (`live.by_lh`, `live.trades_lh`). Parity: `scripts/leader_greens/parity_score.py` runs the
app's code on the panel for all 384,052 state rows: equal on every row (2026-12-24 run, 100.000%, day 0 and later); the
real-break fixture test compares it with the study's `score_rules.py` every session. PWA (rule 15 level 3): the
leader-health card shows "Health score now n (at the break m)", the five inputs, tonight's level's tested rates beside all
sessions, the next-session U&R with its payoff shape, halves, years and 60-session exit, the break level's line, a level
table and the weak spots above; the Picks chip and card badge show `health n`; Today counts by score; Guide
`leader_health_score`; Lab `leader-health-score`. Numbers: `LEADER_HEALTH_SCORE` =
`scripts/leader_greens/lh_score_constant.py` on the card table (a test checks they're equal). No sizing, sell or skip.

**Rerun.** From the study folder with the panel and option 1's events (step 2 below):
`python3 -I score/build_states.py && python3 -I score/analyze_score.py && python3 -I score/score_rules.py` (about 15 min;
score_rules' self-check reproduces 20 / 20 sampled rows; the 2026-12-24 full-window rerun rebuilt the states and gave
byte-identical outputs to `analyze_score.full_window` on the earlier states). Then copy `card_table.json` to
`knowledge/leader_greens/lh_score_card_table.json`, `regimes.csv` to `lh_score_regimes.csv` and `summary.json`,
`calibration.json`, `robustness.json` to `knowledge/leader_greens/score/` (REPORT.md there is the hand write-up), run
`python3 -I lh_score_constant.py` and paste its line over `LEADER_HEALTH_SCORE` in `docs/index.html`, and run
`python3 -I parity_score.py` (the app's code against the new state rows).

## Coverage table

| Family | Option 1 | Option 2 | Option 3 | Option 4 | Option 5 |
|---|---|---|---|---|---|
| 1 Path | new high 20/60/120/250, half back, races, squat: **not flat** (green count 72% vs 37%) | reaches RS 90 / leader high: not flat | group new high 60% vs 36%: not flat | second wave 47.6% vs 36.1%: not flat | MFE/MAE E-ratio, races: not flat |
| 2 R through entries | 6 entries x 9 stops x 4 exits + BE + time stop: **not flat** (+0.96 vs +0.27R; +1.63R with stop ≤ 0.5) | flag vs control on 6 entries: not flat | member entries after thrust: not flat | trigger entries: not flat | 25 entry variants x menu: not flat |
| 3 Distribution | min/median/mean/max, skew, 2x leg 33% vs 9%: not flat | 2x leg, −30% odds: not flat | doublers by ATR%: not flat | 2x leg 14.8% vs 7.0%: not flat | full EV notes: not flat |
| 4 Time / opportunity | days to new high 32 vs 132: not flat; excess vs QQQ: weak (mostly flat-negative); vs leaders not flat | early premium +19%; forward excess: not flat | excess vs median group: not flat | excess vs QQQ: weak | excess over the hold: not flat |
| 5 Leadership | RS ≥ 90 at +63 58% vs 7%: not flat | RS 90 within 63: not flat | top-3 RS stay leaders: not flat | RS back to 90: not flat | — (list is already leaders) |
| 6 Trader side | entries available 99%; buy-the-break ≈ 0R vs U&R +0.56R: not flat | RS-90-day close ≈ 0R: not flat | first 5 sessions best: not flat | false alarm vs miss in R: not flat | fill rate 79%, same-day stop 22%: not flat |
| 7 Ranking | walk-forward AUC 0.56–0.80 by label, lift, calibration, points score, by tape: not flat | AUC 0.83 for 2x, precision@20: not flat | rank IC +0.115 (200-day slope): not flat | AUC 0.69, lift 1.74x: not flat | quintiles of features: not flat |
| 8 Rule | no "no edge" claim anywhere | same | same | same | same |

Not tested (gaps): fundamentals, earnings dates and float (Yahoo bars have none; big gap-ups on 2x volume stand in);
point-in-time membership (survivorship); intraday fills before 2024 (the "p" rule is calibrated on 2024–26 hourly bars);
the owner's own fills (a trade log would settle fill realism); market-cap history (dollar volume stands in); a portfolio
sim for options 1–4.

## The case for each finding (posted to the owner 2026-12-24 15:09 UTC)

The owner asked (2026-12-24): *"Talk about your findings and also the concept being each one and logically how each one
might be producing more alpha - in more detail. Pitch me and convince me and talk about the evals"*, and then that
*"all of the good findings that you told me in the write up and here"* be committed so that nothing is lost. Below is
that post, lightly edited (a few phrases reworded, the next-steps list condensed and the later dynamic-sizing ask added), so the reasoning lives next to the numbers. The "why it pays" lines are our
reasoning (a hypothesis about the mechanism), not a tested fact; the evals are the tested part.

**1. Pullback green flags (strongest)**
- **What it is:** a leader drops 15%. On the chart, a shakeout and the end of the run look the same. Four signs tell them
  apart: still more than 10% above the 200SMA, a 6-month return of 30%+, break-day volume under 2x, and peers' median RS
  of 75+.
- **Why it pays:** funds build positions in leaders over months. A drop on light volume, with the long trend intact and
  the group still strong, looks like profit-taking, not funds leaving. Most traders sell the scary −15%, so you buy from
  people who are scared, not people who know something.
- **Evals:** odds of a new high within 120 sessions go from 37% to 72%, and odds that the break was the final top go from
  44% to 14%. The first U&R after the break makes +0.96R vs +0.27R. With 3+ signs and a tight stop it makes +1.36R,
  positive 9 of 9 years. A cold rerun matched every number. The thresholds come straight from quant-2 and weren't tuned
  here, so overfitting risk is low.
- **Correction to the post (ours, FINDINGS-AUDIT 2026-12-24):** two figures in that sentence come from different reads.
  "+1.36R" is the hourly walk on 2024-02 onward with the stop width known at the fill (n 462); "9 of 9 years" belongs to
  the daily read of the same cell, +1.63R (n 1,346). And the thresholds were not tuned here, but quant-2 picked them on
  the same 2017–26 bars, so "not tuned on this data" is not true; the out-of-sample evidence is the halves and the years.
  Headline 1–2 above have the exact numbers.

**2. Early emergence**
- **What it is:** a model flagged future 2x leaders a median of 64 sessions before their first RS 90 day.
- **Why it pays:** leaders get built before the rankings show it, so lead time is what you'd be paid for.
- **Evals:** this is a watchlist lead, not a trade yet. Buying the close of the RS 90 day made about 0R. The open question
  is how many flagged names fail. That needs precision, and R on entries in flagged names, before calling it alpha.

**3. Group ignition**
- **What it is:** early breadth surges inside a group helped member entries, and late "already leading" signals hurt.
- **Evals:** the entry gain disappears when you buy at the close (+0.06R). What holds is the warning that chasing a group
  late hurts. So it tells you when not to buy, not yet when to buy.

**4. Second-wave leaders**
- **What it is:** past leaders come back as leaders more often than names that never led, 47.6% vs 36.1%, and a 200SMA
  reclaim made +0.45R.
- **Why it pays:** the stock's shareholder base and story are already known, and the base work clears out the sellers
  left from the first run.

**5. Entries**
- **What it is:** a stop of 0.5 ATR or less at a real level matters more than which pattern you buy.
- **Why it pays:** small losses with full-size wins add up. Whether to buy at the level or at the close is still unsettled.

**The next steps, each with its case and how it will be judged (same post; work in thread "Build on the leader
green-flag study", task u18106d1558c501c032bd41d750891907):**
1. **Leader health card:** the green-flag count beside the red flags at the moment a leader breaks 15%. Why: that's when
   a good leader gets sold or the re-entry skipped. Eval: rule 15's bar for "more than a fact line", and its live hit rate
   against the backtest's 72%.
2. **Live tally:** logs every signal from today onward. Why: it adds no alpha itself, but it's the only test a backtest
   can't overfit. Eval: forward hit rates with confidence ranges; no verdict until enough signals come in.
3. **One leader-health score:** red and green flags combined into one read. Why: each set catches a different failure.
   Eval: calibration, lift, walk-forward and splits by regime.
4. **Portfolio sim at the owner's 0.5% risk** (and, his ask 2026-12-24, dynamic sizing between 0.2% and 0.5%). Why:
   per-trade R isn't account growth, because leaders move together and overlap. Eval: CAGR, max drawdown, worst month,
   open risk and the result against QQQ.
5. **Model-book tab.** Why: trains the eye the O'Neil way, as a study tool more than a signal. Eval: judged by use, not R.
6. **Level vs close on 1-minute bars.** Dropped by the owner 2026-12-24 15:12 UTC ("the other ones not as much").
7. **Fundamentals and 13F fund buying.** Why: IBD's thesis is that earnings growth and fund buying cause leadership, and
   price-only features can't see causes. Eval: does adding them raise lift over the price-only baseline out of sample?
8. **Chart-reading model.** Why: tests the owner's point that our features are only heuristics of what's on a chart.
   Eval: walk-forward against the hand-built features, plus a look at what it attends to.

Paid point-in-time data with delisted stocks would remove the survivorship bias in every result so far; it costs money,
so it waits on the owner (dropped from the list on 2026-12-24 15:12 UTC with item 6).

## Where each finding goes

| Finding | Baseline | Checks passed | Where it goes | Told the owner |
|---|---|---|---|---|
| Option 1 green-flag count at a 15% break | all breaks +0.56R / 57% new high (corrected) | halves, years, two overlapping depths, thresholds from the tops study (same data); hourly check on 2024–26; without the best 3 trades 4 flags +0.56R, 0 flags +0.18R | Results card + Picks chip (level 3), owner yes 2026-12-24: LEADER-HEALTH (`scripts/leader_health.py`, Today / Lookup / Picks, live record `data/themes/leader_health_signals.csv`), Lab `leader-greens` | 2026-12-24 |
| Leader-health score (LH −2..+3, re-read every close) | all pullback sessions 42% new high, +0.57R next-session U&R; 4-green count AUC 0.55 | halves, years (AUC 0.71–0.76 walk-forward), notch tests, tapes, walk-forward calibration (skill +15%), LightGBM ceiling; fails: QQQ-down tape R, top < bottom R in 3 of 9 years, break R not monotone below +3 | Score on the leader-health card, Picks chip, Today counts (level 3; built 2026-12-24 with the card, owner merge), live tally by level, Guide `leader_health_score`, Lab `leader-health-score` | with this branch's report (main session) |
| Stop ≤ 0.5 ATR on level entries (width at the fill) | same entry, all stops | halves, 9 / 9 years, tapes; hourly size about 15–30% under daily | Lab finding; on the leader-health card under the tested entry (`leaderHealthStopWidthHtml`, issue #716): this fill's width, every width's R, the hourly read, the fill-order and Lab Top 30 caveats, and that it doesn't pass rule 15 (numbers `scripts/leader_greens/stop_width_numbers.py` → `knowledge/leader_greens/stop_width.json`) | 2026-12-24 |
| Published U&R figures and the hindsight fill | Lab rebuild | issue #710 recheck | nowhere: nothing published was inflated; level-vs-close needs 5-minute or owner fills | 2026-12-24 |
| Early-emergence flag | same RS bucket | halves, tapes, every entry; 4 of 7 years | Lab; needs a live score pipeline first | 2026-12-24 |
| Group breadth thrust | same-date members | entry lift gone on honest fills (+0.06R) | group fact only, not an entry filter | 2026-12-24 |
| Ex-leader second wave (200SMA reclaim, RS through 80) | never-leaders, random days | halves; bursty years | Lab | 2026-12-24 |
| Model-book list | — | data checks (jump flag) | Lab section `model-book` (owner's vision), built 2026-12-24 | 2026-12-24 |

## Rerun

All code is in `scripts/leader_greens/` (copied from the session's `/mnt/project-files/leader-greens/code/`, paths inside
point there; change `PANEL` in `lg_core.py` to your copy). Inputs: extract the 10-year bar cache (frozen on the `research-data` branch, `bars10y/`, see `knowledge/findings-index.md` § Data; the same file as the quant channel's `bars10y.tar.gz`), convert with
`build_panel.py` to `{o,h,l,c,v}.parquet`, add `vix.parquet` (yfinance ^VIX close) and today's `data/themes/industry_members.json`
/ `theme_members.json`. Then, in order:
1. `python3 -I build_opt1.py` (~3 min events + ~4 min library features) → `opt1/events_{10,15,20}.parquet`, `lib_{10,15}.parquet`
2. `python3 -I addon_opt1_fills.py` → `events_{15,10}b.parquet` (honest E5 / E6 entries)
3. `python3 -I analyze_events.py opt1/events_15.parquet opt1/an15 --lib opt1/lib_15.parquet --labels nh60,nh120,final250,rs90_at63,race_2_1,half_back60,leg2x_250 --main-r E2_R_st_01atr_daylow_x_s50` (and `events_15b` with `--main-r E5_R_st_01atr_daylow_x_s50`)
4. `python3 -I opt1_green_flags.py` → check figure: 15% depth, 4 greens, n 748, new high ≤ 120 0.718, E5 R +0.956.
5. `python3 -I build_model_book.py` → 3,176 runs, 797 core (after the review fix; 2,372 / 655 before it).
6. The app's numbers and its nightly code (LEADER-HEALTH, 2026-12-24): `python3 -I card_numbers.py` →
   `knowledge/leader_greens/card_numbers.json` (per green count: corrected new-high and final-top rates, the E5 trade's
   full EV notes, without the best 1 / 3, halves, years, the ≤ 0.5 ATR cell; copied into the PWA's `LEADER_HEALTH_HISTORY`). `python3 -I stop_width_numbers.py --write` →
   `knowledge/leader_greens/stop_width.json` (E5 R by stop width 0.1–0.25 / 0.25–0.5 / 0.5–1 / 1+ ATR, ≤ 0.5 vs wider, 3+ green ≤ 0.5,
   plus the reviews' hourly, fill-order, reclaim (with its group edges, `rhi`) and Lab Top 30 figures with their sources);
   paste its line over the PWA's `LEADER_HEALTH_STOP_WIDTH` (issue #716). The card (2026-12-25 review) leads with the reads
   that know the width at the fill: this fill's group by the width seen at the fill (the nightly `ur.sf` = prior low − open
   + 0.1 ATR when the fill day opened under the prior low, `ur.ou`), the hourly cell, the account test and the Lab Top 30
   reversal; the daily table follows under its own subhead, plain. **Ours:** the daily table stays, de-emphasised.
   `python3 -I parity_live.py` runs `scripts/leader_health.py` on the panel: all 4,989 breaks, their four flags and their
   E5 entry day, stop width and R equal the study's (2026-12-24 run: 4,989 / 4,989, every column 1.0000). It ranks RS
   with `theme_radar.rs_rating` over the panel's universe and full history; the nightly job uses the radar's own `_rs`
   (`trend_template`'s RS over the radar's ~2,300 $1B+ names and its 2 years of bars), so a name's RS, and with it the RS
   90+ high that starts a run, its peers' median RS (G4) and the score's RS-under-80 input, can differ by a point or two
   live. Parity checks the code, not the universe: a break near a threshold can land on the other side of it nightly.
   `make_lh_fixture.py` writes the real-break test fixture; `make_lh_block_fixture.py` the PWA tests' block.
7. The leader-health score: see § The leader-health score, Rerun (`score/`, `lh_score_constant.py`, `parity_score.py`).
Options 2–5: each `optN/` folder's scripts carry their own Rerun block (see the copied REPORTs).

**Who ran what:** option 1, the shared code, the model-book list and this write-up: the main session (Claude, default
effort). Options 2–5: four subagents (same model), each briefed with `knowledge/leader_greens/BRIEF_COMMON.md` and a
one-paragraph design; the main loop read each report, re-read option 2's entry table to separate the honest-fill
results from the old U&R fill, and adopted option 5's "p" fill for option 1 after options 4 and 5 both flagged the old fill.
