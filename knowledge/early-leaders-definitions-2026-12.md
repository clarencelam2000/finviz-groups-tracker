# Early leaders: what the six checks find, under many definitions of a winner (EARLY-DEFS, 2026-12-28)

**Short answer.** The six checks find big winners: 25% of flags doubled at some point within 18 months against 10% for all qualifying stocks, with more deep falls and fewer ending higher (55% vs 68%).

**Asked by the owner:** our definition of a "big leader" may be too narrow, and the checks and tiebreak might give "some
60% winners in 18 months", which would be very good. He set the size, dollar-volume, ADR and ATR cut levels.
**Every definition, slice and check below is ours**, apart from those cut levels and the 60% / 18-month example.

## Findings

- **A big-winner finder, not a more-winners finder.** 5+ of 6 ended higher 18 months later 55% of the time; all qualifying
  stocks on the same dates 68%. It doubled at some point 25% vs 10%, tripled 8% vs 2%, ended up 50%+ 29% vs 21%, and
  became an RS 90 stock within a year 65% vs 26%.
- **The same checks bring deeper falls.** Fell 30%+ at some point 52% vs 25%; 50%+ 29% vs 9%. Middle result +9%.
- **The same shape at every size.** More doublers, more deep falls and fewer names ending higher than unflagged stocks of
  that size. The size cuts are there to show how the checks behave at each level.
- **New pass marks don't get there either.** Refit year by year to find winners, in recent years every check flips to
  "quiet stock" (in earlier years not all did), and the result only matches the pool (64.5% vs 64.2% ended higher).
- **Holding every flag equally did not beat QQQ**: 11.3% a year vs 15.8% (18-month holds, 2003–26, worst fall −59% vs −53%),
  level with holding every qualifying stock (11.5%).

## How to read the numbers

- **Stocks:** $1B+ and $20M+ a day **on the date** (`build_wide_panel.py`), 2003–26. Qualifying = $5+, RS 40–89, no RS 90
  in the prior 63 sessions: 2.47M stock-days, 2,550 stocks.
- **Flag:** 5 or 6 of the app's six checks with its current pass marks (`leader_edges.EM_*`). "Tiebreak" = the app's
  logistic score; "top 5 a night" sorts by it.
- **First flag:** the first day a stock is on the list after 63 sessions off it. Bought at that day's close; dividends in.
- **Same-date pool:** every qualifying stock that passes the same cut, on each flag's date. All "vs" figures below are that.
- **A stock that stops trading** is held at its last price (0.5% of flags). A flag without enough sessions left is not
  counted for that horizon.
- **Cuts** change only which flags count; RS and industry peers are ranked against all $1B+ stocks.

## The definitions, 5 or 6 of 6 (flag % / same-date pool %)

| Definition | 6 months | 12 months | 18 months | 24 months |
|---|---|---|---|---|
| Ends higher | 55/65 | 58/68 | 55/68 | 54/70 |
| Ends +25% | 30/19 | 41/35 | 41/42 | 40/46 |
| Ends +50% | 15/5 | 26/14 | 29/21 | 30/26 |
| Ends +100% | 4/1 | 10/3 | 13/5 | 16/8 |
| Up 50% at some point | 27/9 | 45/24 | 52/36 | 57/45 |
| Up 100% at some point | 7/1 | 19/5 | 25/10 | 31/15 |
| Beats QQQ | 42/42 | 41/38 | 36/36 | 34/35 |
| Beats QQQ by 20+ points | 23/13 | 28/17 | 26/19 | 25/20 |
| Beats the typical stock | 47/50 | 48/50 | 43/50 | 42/50 |
| Finishes in the top 10% of all stocks | 17/7 | 17/7 | 15/7 | 15/8 |
| +50% before −25% | 25/9 | 37/23 | 40/33 | 42/40 |
| +100% before −35% | 7/1 | 18/5 | 22/9 | 26/14 |
| Never 20% under the flag price | 49/76 | 40/66 | 34/59 | 29/55 |
| Keeps half its best gain | 38/47 | 40/51 | 35/50 | 33/49 |
| Fell 30%+ | 33/11 | 44/19 | 52/25 | 57/30 |
| Fell 50%+ | 10/2 | 21/6 | 29/9 | 35/12 |

Within a year: the old definition ("big": RS 90 at a high within 63 sessions, then +100%) 8% vs 2%; doubled at all 19% vs
5%; RS 90 at some point 65% vs 26%; a new 52-week high 75% vs 84%. Model-book run (+100% before a 35% fall from a peak,
with RS 90) within 24 months 17% vs 9%.

**The app's early-leader card claims the "big" rate at a higher level:** 12.2% vs 1.7% (2020–26, today's radar names). Here, on
stocks as they were, the same definition reads 8% vs 2% over 2003–26, 8.4% in 2020–21 and 11.1% in 2023–26.

At 18 months: average return +27% vs +23% (middle +9%); winners +80% vs +45%, losers −38% vs −23%. It reached +50% sooner
when it got there (148 vs 208 sessions).

## The lists side by side, 18 months

| List | Flags | Ends higher | Up 100% at some point | Ends +50% | Fell 50%+ | Average / middle return |
|---|---|---|---|---|---|---|
| 6 of 6 | 769 | 50/67 | 25/9 | 26/20 | 37/9 | +23% / 0% (pool +21%) |
| 5 or 6 | 2,886 | 55/68 | 25/10 | 29/21 | 29/9 | +27% / +9% (+23%) |
| Exactly 4 | 6,154 | 59/68 | 21/9 | 27/20 | 23/9 | +25% / +13% (+22%) |
| Top 5 a night by tiebreak | 1,669 | 55/70 | 25/8 | 29/20 | 33/9 | +28% / +8% (+22%) |
| Top 5 a night by RS, no checklist | 6,469 | 62/68 | 12/6 | 21/17 | 15/10 | +20% / +13% (+18%) |
| RS 70–89, no checklist | 16,811 | 63/67 | 10/6 | 19/17 | 15/10 | +18% / +13% (+18%) |

The tiebreak adds nothing over "5 or 6" on any of these. Counting every week a stock stays listed gives the same picture
(52/66 ended higher).

## Size, dollar volume and volatility cuts (5 or 6, 18 months)

| Cut | Flags | Ends higher | Up 100% | Fell 50%+ |
|---|---|---|---|---|
| No cut | 2,886 | 55/68 | 25/10 | 29/9 |
| $1–2B | 589 | 58/63 | 35/27 | 33/23 |
| $2–5B | 1,182 | 53/64 | 27/14 | 31/15 |
| $5–10B | 699 | 60/68 | 26/10 | 24/9 |
| $10–20B | 394 | 57/66 | 23/9 | 25/9 |
| $20–50B | 275 | 54/70 | 17/7 | 24/6 |
| $50B+ | 147 | 55/72 | 22/5 | 27/5 |
| $10B+ floor | 742 | 56/69 | 21/7 | 25/6 |
| $100M+ a day floor | 917 | 58/70 | 25/8 | 27/7 |
| $1B+ a day floor | 57 | 56/72 | 26/12 | 26/8 |
| ADR 3%+ | 2,702 | 55/60 | 26/18 | 30/20 |
| ADR 4%+ | 2,121 | 55/58 | 28/24 | 32/27 |
| ADR 7% ceiling | 2,607 | 55/68 | 24/9 | 27/9 |

- **The lift in doublers is largest in big companies**: about 3× the pool at $10B+, 1.3× at $1–2B. Falls stay about 3–5× there.
- **An ADR or ATR floor removes most of the edge**, because the pool becomes volatile too (4% ADR floor: 28% vs 24%).
  Ceilings change little: few flags are above them.
- **ADR and ATR are interchangeable here**: at a 4% floor, up 100% 28% (ADR) vs 29% (ATR), middle return +9% vs +10%.
- **$1B+ a day has 57 flags.** Its +63% average against a +11% middle is a handful of stocks; don't read it.
- The second figure in each cell is a yardstick, not a target: every qualifying stock passing the same cut on the same
  dates. It shows how much of a result is the checks and how much the period.
- Every band, floor, ceiling, floor × ceiling pair and cap × dollar-volume pair is in `early_leaders_defs/cuts.csv.gz`;
  everything for the $10B+ floor in one file: `early_leaders_defs/cap10b_all.csv`.

## Time slices (5 or 6, 18 months)

| Slice | Flags | Ends higher | Up 100% | Fell 50%+ | Average return |
|---|---|---|---|---|---|
| 2003–07 | 132 | 58/68 | 24/6 | 20/10 | +20/17 |
| 2008–09 | 325 | 82/85 | 26/12 | 14/8 | +51/40 |
| 2010–17 | 404 | 55/78 | 19/4 | 23/3 | +20/24 |
| 2018–19 | 186 | 49/63 | 20/5 | 51/24 | +27/15 |
| 2020–21 | 784 | 52/63 | 31/16 | 29/10 | +21/22 |
| 2022 | 217 | 43/60 | 13/4 | 44/8 | +5/12 |
| 2023–26 | 838 | 53/66 | 28/9 | 29/8 | +34/21 |
| QQQ above its 200-day | 2,368 | 55/68 | 26/10 | 28/9 | +27/22 |
| QQQ below it | 518 | 57/71 | 24/9 | 32/9 | +28/25 |
| Washout in the prior 126 sessions | 1,669 | 64/75 | 30/12 | 23/7 | +38/30 |
| No washout | 1,217 | 44/59 | 19/6 | 37/11 | +12/13 |

The extra doublers and the lower win rate both show in every era. After a washout the list is better on every count, and so is
the pool. Washout = 35% or fewer of $1B+ stocks above their 200-day average at some close in the prior 126 sessions.
Every year is in `early_leaders_defs/years.csv.gz`: by year the 100% rate runs from 3% (2014, 2015) to 47% (2025).

## Which check does what (18 months, passing minus failing, same date, percentage points)

| Check | Up 100% | Fell 50%+ | Ends higher | Beats QQQ |
|---|---|---|---|---|
| Daily volatility 2.49%+ | +11.7 | +15.6 | −13.1 | −2.3 |
| 61%+ over its 52-week low | +9.8 | +12.1 | −10.2 | −0.3 |
| RS line 20%+ under its high | +9.5 | +12.5 | −11.2 | −1.2 |
| RS rise 36+ | +5.5 | +6.3 | −6.6 | −0.8 |
| 3+ peers at RS 90+ | +2.1 | +2.3 | −4.1 | −2.9 |
| RS 70+ | +1.6 | +0.4 | −2.0 | −0.1 |

2003–17 and 2018–26 show nearly the same order (`checks.csv`; in 2003–17 the RS line edges out the off-low check on up
100%). "Beats QQQ" changes sign between the halves for volatility and off-low.

## Refit pass marks (walk-forward, 2008–25)

For each year from 2008, each input's cut and direction were chosen on dates whose 18-month result was already over, then
5 of 6 was scored in that year (`defs_refit.py`).

| Pass marks fit to | Flags | Ends higher | Beats the typical stock | Up 100% |
|---|---|---|---|---|
| The app's current marks | 2,754 | 55/68 | 43/50 | 26/10 |
| Refit: ends higher | 6,500 | 65/64 | 50/50 | 6/6 |
| Refit: beats the typical stock | 9,049 | 72/70 | 51/50 | 4/6 |
| Refit: doubles at some point | 1,591 | 55/70 | 41/50 | 27/10 |

For 2025 the "ends higher" fit reads RS ≤ 75, volatility ≤ 0.97%, ≤ 55% over the low, RS line within 15% of its high, RS
rise ≤ 38, ≤ 3 peers. The "doubles" fit reads close to the app's marks. **These six inputs can find outsized winners; they
did not find a higher share of winners.**

## Holding every flag (rebalanced to equal weight daily at no cost, bought the next close, 15 bp charged when a name enters, 2003–26)

| List, 18-month holds | A year | 2003–17 / 2018–26 | Worst fall | Names held (middle) |
|---|---|---|---|---|
| 5 or 6 | 11.3% | 11.9 / 10.3 | −59% | 82 |
| Top 5 a night by tiebreak | 10.5% | 11.9 / 8.1 | −58% | 75 |
| 5 or 6, $100M+ a day floor | 13.8% | 15.4 / 11.1 | −70% | 21 |
| Every qualifying stock | 11.5% | 12.4 / 10.0 | −57% | 756 |
| QQQ | 15.8% | 14.1 / 18.7 | −53% | 1 |

This is every flag held by the calendar, with no washout timing, entry, stop or exit. `early-leaders-hold-2026-12.md` found
a list bought after a washout did beat QQQ; that rule wasn't rerun here.

## Winners caught

Of each year's 50 best stocks, 5 or 6 flagged 19% at some point (from 63 sessions before the year to its end), with a middle
81% of the year's move still ahead; 4 points flagged 27%, the top 5 a night by tiebreak 13%. RS 70–89 flagged 45%, with many
times more names.

## Why it may work this way (our reading, not tested)

The checks ask for a volatile stock, far off its low, whose RS line is still far under its high and whose RS is climbing:
a damaged, fast stock that is turning. That mix has a wide range of outcomes. More of them double, and more of them fail to
hold the turn. So the list is where to look for the outsized move, and an entry with a stop is what decides the losers'
size. That second half needs the owner's own entries and exits, which are parked.

## Checks, and what is missing

- The panel's scores match the app's `leader_edges.em_signal` on 399 of 400 random rows.
- `defs_refit.py` recomputes the outcomes with separate code: app marks 2008–25 ended higher 55.3% vs 68.4%, doubled 25.5%
  vs 9.9%, matching the batch.
- **Not done: a main read through entries in R** (working agreement rule 10; the owner parked "your money" until the entry and
  exit rules match his). So this is no verdict on the list as a place to look for trades.
- RS 90+ stocks are outside the tested pool by design, so nothing here is about current leaders.
- Companies gone before about mid-2024 are still missing from the panel (mostly bought out). Older years and small caps look
  better than they were.
- The app's marks were fit on 2018–25. The 18- and 24-month windows of neighbouring years overlap. No shuffle test.
- A share count is used from its report date, which can be before it was published, and the first
  one is filled back up to 260 sessions, so size cuts and early membership use some later information. Some foreign listings have no size.
- Zero prices in the source (7,800 cells) are treated as missing; in the held-list read a stock's days after a close under $1 count
  as zero (a true sale there reads about the same, 11.25% vs 11.27% a year; with no rule 12.3%).

## Where each finding goes

| Finding | Number | Floors (checks passed, failed or never had) | In the app | Told the owner |
|---|---|---|---|---|
| 5+ of 6 finds more big winners | Up 100% in 18 months 25% vs 10%; RS 90 within a year 65% vs 26% | every era, both halves, caps; refit agrees; no shuffle test | The app's card states 12.2% vs 1.7% on today's names; dated names read 8% vs 2%: EARLY-CARD-ODDS | 2026-12-28 |
| 5+ of 6 ends higher less often, falls further | Ends higher 55% vs 68%; fell 50%+ 29% vs 9% | every era and cut | Not shown: EARLY-CARD-ODDS | 2026-12-28 |
| No pass marks on the six inputs raise the win rate | Walk-forward 65% vs 64% | 2008–17 and 2018–25 | Nowhere (research) | 2026-12-28 |
| Lift in doublers is larger in big companies | $10B+ 21% vs 7%; $1–2B 35% vs 27% | 4 size bands above $5B; survivorship worst in small caps | Not shown: EARLY-CARD-ODDS (a size line) | 2026-12-28 |
| Volatility floors remove the edge; ADR and ATR alike | 4% ADR floor 28% vs 24% | every floor | Nowhere (don't add the floor as a filter) | 2026-12-28 |
| Tiebreak adds nothing on long horizons | Top 5 a night 55/70 vs list 55/68 | all horizons | Nowhere | 2026-12-28 |
| Holding every flag doesn't beat QQQ | 11.3% vs 15.8% a year | both halves trail or level | Not shown: context for EARLY-BASKET-VIEW | 2026-12-28 |

## Rerun

Python 3.12+, numpy, pandas, pyarrow. ~490 MB download, 15 GB memory, about 20 minutes.

```bash
export HF=/tmp/hf/db EL=/tmp/el OUT=/tmp/el/out; mkdir -p $HF $OUT
# download the six files listed in build_wide_panel.py's docstring into $HF
cd scripts/early_leaders_hold
python3 -I build_wide_panel.py && python3 -I patch_ended.py && python3 -I signals.py wide
python3 -I defs_batch.py      # -> knowledge/early_leaders_defs/
python3 -I defs_refit.py      # -> refit.csv, refit_cuts.csv
python3 -I defs_cap_table.py  # -> cap10b_all.csv
```

**Check figures:** `defs_batch.py` prints `qualifying stock-days 2473352 stocks 2550` and, for 5+ at 378 sessions, `up 55.44
68.36`, `hit100 25.43 9.69`. A fresh download shifts these a little, since the dataset is revised.

**Who ran what:** one Claude session wrote and ran everything; a fresh agent reviewed the code and checked the numbers
against the tables (no end-to-end rerun). Its corrections are in.
