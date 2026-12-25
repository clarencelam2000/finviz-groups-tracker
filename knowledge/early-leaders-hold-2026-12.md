# How to hold the early leaders: basket, staged buying or swing (EARLY-BASKET, 2026-12-25)

Owner, 2026-12-25: *"did we focus too much on leader breaks? … if we have decent EV or signal or long tails on path (such as distribution of flagged names being 2x leaders) - how might a DCA or equal weight basket or some accumulation do, rather than tight swing entries?"* and *"I'll let you make the best choices?"*

**Every rule, cut-off, slot count and date window below is OURS (Claude's), not his.** His own rule used here: under 0.5% of the account lost on any one trade.

## Headline

**The early-leaders list pays as a one-year basket, but only when it is bought after a market washout, once QQQ is back over its 200-day average.** Bought at any other time it trails QQQ.

| 2003–26, 15 bp a side, dividends in | a year | 2003–17 | 2018–26 | deepest fall | Sharpe |
|---|---|---|---|---|---|
| QQQ | 15.6% | 13.8% | 18.7% | −53% | 0.69 |
| **Washout basket inside his risk rule: 60 slots, 20% stop, idle money in QQQ** | **18.3%** | 14.0% | 25.8% | −53% | 0.75 |
| Washout basket, 20 slots, no stop, idle money in QQQ | 21.4% | 16.2% | 30.6% | −54% | 0.81 |
| Same 20 slots, idle money in T-bills | 15.7% | 8.3% | 29.3% | −29% | 0.82 |
| Same 20 slots, idle money in QQQ only while QQQ is over its 200-day | 18.1% | 12.7% | 27.8% | −35% | 0.80 |
| Swing entries in the same washouts (best honest stop, idle money in QQQ) | 15.5% | 11.9% | 21.8% | −53% | 0.66 |
| The list bought every week of every year, 20 slots | 7.9% | 8.6% | 6.6% | −62% | 0.34 |

- **What to expect from here: 2 to 4 points a year over QQQ, not 6.** The 21.4% is on the history that shaped the rule. With the list's cut-offs chosen on one era and traded on the other, the lead was 2.4 points (2003–17) and 2.9 points (2018–26).
- **Tonight (2026-12-24 close) the switch is one or two steps from on.** QQQ closed at 680.84 against a 200-day of 688.55, 1.1% under. The washout half reads 36.3% (Dec 15) against our 35% line, so it misses by 1.3 points; by three neighbour readings that work as well (QQQ 15% off its high, Nasdaq-100 under 35%, $1B+ stocks under 40%) it is already met.
- **Two published figures were flattered by today's names** (§ What the first pass got wrong): the first-pass basket (21.5% a year) and the app card's +0.99R a trade.

## The rule ("washout basket")

1. **Switch on** on a night when (a) at some close in the last 126 sessions, 35% or fewer of the $1B+ stocks were above their 200-day average, and (b) QQQ closes above its own 200-day.
2. **Buy** at the next open every name on the early-leaders list (5–6 of the six points, `leader-edges-2026-12.md` § 1) whose industry is in the top 40% by 200-day slope rank. Equal slots until the slots are full. Keep adding new names each night the switch stays on.
3. **Hold 252 sessions.** No trim, no trailing exit. Then back to QQQ.
4. **Switch off** = no new buys. Keep what is held.

**Slot size and his risk rule.** 20 slots with no stop puts 5% of the account in each name, and 37 of its 183 names cost the account more than 0.5% (worst −4.4%, TRN 2008). So that version breaks his rule. Versions built to fit it (`risk.csv`):

| Slots / stop on a close | planned loss a name | a year | names that cost over 0.5% | worst name |
|---|---|---|---|---|
| **60 / 20%** (our pick) | 0.33% | 18.3% | 8 of 408 | −0.70% (gap through the stop) |
| 100 / 40% | 0.40% | 18.3% | 5 of 464 | −0.67% |
| 50 / 20% | 0.40% | 17.9% | 21 of 369 | −0.84% |
| 200 / none | 0.50% | 17.4% | 0 of 587 | −0.42% |
| 30 / 15% | 0.50% | 18.9% | 91 of 291 | −1.36% |
| 20 / 10% | 0.50% | 16.9% | 117 of 270 | −1.49% |

Small slots with a wide stop beat big slots with a tight one: same planned loss, better result, because the winners get to live.

## Data

- **Dated universe ("wide panel")**: every US operating company in the Hugging Face dataset `defeatbeta/yahoo-finance-data` (daily bars, share counts, splits, dividends; ODC-By), 2001 to 2026-12-24, 4,020 names that ever traded $20M+ a day. A name counts on a date only if it was worth $1B+ and traded $20M+ **on that date**. 36 symbols (QQQ among them) stopped early in the file and were refilled from Yahoo (`patch_ended.py`).
- **Radar panel**: the 2,308 names in today's app radar, the panel every earlier leader study used.
- **What is still missing.** Of 3,303 companies that ever had $1B+ in public hands (SEC filings, 2009–25), 1,335 are not in the file: 79% were bought, 9% ever went bankrupt. A company worth $1B+ in June went bankrupt within two years 0.1% to 0.7% of the time. Before 2009 we have no count and used the 2011–22 average.
- Signals match the published six points on the radar panel 99.997% of the time.
- Costs 15 basis points a side (ours). Fills at the next open. Dividends in for stocks, QQQ and SPY.

## What the first pass got wrong

| | today's radar names | $1B+ on the date |
|---|---|---|
| List held one year, 2020–25 flags | +41.9% (QQQ +22.6%) | +22.7% (QQQ +21.8%; the rest of the gate +11.3%) |
| Doubled within a year | — | 18.5% vs 2.4% for the rest |
| Next prior-day-high break, stop 0.1 ATR under the entry day's low | **+0.99R vs +0.29R** (published, 2018–26) | **+0.80R vs +0.34R** (2018–26, 8,557); +0.66R vs +0.41R (2003–26, 10,313) |
| Same entry, stop at the prior day's low | +0.66R vs −0.02R (published) | +0.33R vs +0.01R (2018–26); +0.26R vs +0.07R (2003–26) |

A name flagged in 2021 that later sank below $1B isn't in today's radar, so the first pass never saw it. 26% of the 2020–26 flags are on such names; they averaged −2% a year against +35% for the rest. **What survives is the tail:** a flagged name still doubles about eight times as often as an unflagged one. So the list is real and still ahead as a trade; the size was overstated, and by year it rests on 2020 (+2.01R) and 2025 (+2.99R), with 14 of 24 years at or under zero and 2003–17 flat (−0.01R).

**This reaches past this list.** The same check on plain Top RS lists, 2018–26, same weeks, 50-day exit (`toprs_dated.csv`):

| Top 30 by RS | radar names | $1B+ on the date |
|---|---|---|
| Undercut and rally at the close, stop at the prior low | +0.28R | +0.16R |
| Prior-day-high break, stop at the prior low | +0.23R | +0.10R |
| Prior-day-high break, stop 0.1 ATR under the day's low | +0.67R | +0.41R |

Published R levels in the app that rest on the radar names are likely 1.5 to 2.5 times too high for a Top 30 list, more for a Top 20. A comparison between two groups drawn from the same names is hit less than the level. Tracked as DATED-UNIVERSE-RERUN.

## The findings: concept, why it should make money, evals

### 1. After a washout, the list is where the next leaders are

**Concept.** The list finds stocks up 60%+ from their low, very volatile, still well off their old relative-strength high, with strong peers. In a normal market that also describes junk that is bouncing. After a washout it describes the first stocks institutions come back to.

**Why it pays.** In a washout good and bad stocks are sold together by funds that must sell. When QQQ gets back over its 200-day the forced selling is done, and money returns to the companies whose story got better during the fall. They are up the most from the low while nobody trusts the rally yet, so the price still holds the doubt. The buyer is paid for owning wild stocks when wild stocks feel worst. That is also why it fades in a calm uptrend: no doubt left to be paid for, and "up 60% and wild" is mostly late speculation (2021: list −14% in a year, QQQ −4%).

**Evals.** Eleven washouts since 2003. Average one-year return of the names bought, against the rest of the gate and QQQ bought the same days:

| Washout (first buy) | Names | List | Rest of gate | QQQ | Best names |
|---|---|---|---|---|---|
| 2003-01-07 | 23 | +22% | +19% | +15% | ERIC +177%, GEN +89%, ASML +75% |
| 2008-05-01 | 3 | −24% | −29% | −27% | VRTX +17%; TRN −62% |
| 2009-04-30 | 68 | +28% | +23% | +25% | BBWI +163%, ALV +129%, NTAP +88% |
| 2010-07-13 | 4 | +27% | +7% | +13% | BWA +65%, MLCO +53% |
| 2011-09-16 | 11 | +16% | +18% | +11% | DINO +80%, LYB +74% |
| 2014-10-10 | 19 | +29% | +14% | +20% | EXAS +212%, TREE +113%, MU +98% |
| 2018-10-12 | 19 | +27% | −1% | +21% | DXCM +170%, VIPS +142%, ROKU +140% |
| 2020-02-27 | 200 | +57% | +45% | +44% | INMD +354%, W +252%, ETSY +228% |
| 2022-02-02 | 7 | +6% | −7% | −12% | FTI +71%; CLNE −48% |
| 2023-01-26 | 107 | +41% | +17% | +32% | CVNA +640%, HOOD +444%, NVDA +220% |
| 2025-05-12 | 126 | +85% | +19% | +30% | LITE +1195%, WDC +931%, CIEN +674% |
| **Average** | | **+28.5%** | **+11.3%** | **+15.6%** | |

- **The average name beat QQQ in 11 of 11 and the rest of the gate in 10 of 11.** The middle name beat QQQ in 5 of 11, so this is a long-tail bet: own the whole list, never a favourite or two.
- **Random $1B+ names bought on the same nights: 11.5% to 13.2% a year.** RS 90+ names on the same nights: 16.7% with a −67% fall. So the list adds to the timing, and beats buying the obvious leaders.
- **First names are the best names**: the first 10 bought in each washout averaged +41%.
- Buying 21 sessions late still made 20.9%, 42 late 18.2%, 63 late 17.3%.

### 2. The group filter

**Concept.** Of the listed names, buy only those whose industry's 200-day average is rising faster than 60% of industries. **Why.** One wild stock bouncing alone is a story; three in a group with a rising long trend is money moving into an industry, and it takes funds months to finish. **Evals.** With it 21.4% a year, without it 16.3%, both eras better (16.2 vs 14.6; 30.6 vs 19.3). Deciles 8–9 alone (his doc-comment idea, stacked): 20.8%, about the same as the top 40%, so the wider cut is kept. The top 10% alone is worse (15.9%): the steepest groups are late, as `leader-edges-2026-12.md` § 3 found for trades. In 2025 the unfiltered list did as well (+81%), in 2014 the filter saved it (+29% vs −3%).

### 3. Do nothing for a year

**Concept.** No stop inside 20%, no trailing exit, no trim. **Why.** Of the 24 names that at least doubled, 15 fell 25% or more from a high while held (CVNA −53%, ETSY −49%, LITE −29%); an exit that spares you a loser also sells them. **Evals** (20 slots, base 21.4% with idle money in QQQ, 15.7% with T-bills; `variants_park0.csv`, `variants_park1.csv`):

| Change (idle money in T-bills) | a year (base 15.7%) | Sharpe (base 0.82) |
|---|---|---|
| Stop 15% / 25% / 40% under cost | 11.8 / 12.2 / 13.3% | 0.70 / 0.68 / 0.74 |
| Sell 25% / 35% / 50% off the high | 11.5 / 12.0 / 13.9% | 0.74 / 0.70 / 0.78 |
| Sell a close under the 50 / 100 / 200-day (after 21–42 sessions) | 8.6 / 11.3 / 11.6% | 0.62 / 0.73 / 0.64 |
| Trim a third at +50% / +100% / +200% | 14.2 / 15.0 / 15.4% | 0.83 / 0.84 / 0.84 |
| Cut back monthly past 1.5× its slot | 14.1% | 0.81 |
| Sell everything when the switch goes off | 6.3% | 0.52 |

A small trim after a double costs under a point and smooths the ride, so it is a fair choice for comfort. Hold length (QQQ idle): 63 to 189 sessions 18.1–19.2%, 230 sessions 22.2%, 252 21.4%, 275 to 378 17.7–18.9%. The year is near the top of a hump, so read "about a year", not 252.

### 4. When to add: at once, or over a month

**Staged buying in the washout** (idle money in T-bills): 4 weekly parts 15.8% and Sharpe 0.85, same as at once. 4 or 6 monthly parts 12.5% and 10.9%. "Add only if it's up" 13.4% weekly. So spreading over a month is free; spreading over a quarter costs the best part.

**Paying in every week for years (his DCA question).** $1 a week into the list whenever it has names: 16.3% a year from 2003 against 16.5% for QQQ; from 2015 17.2% against 18.8%; from 2022 17.8% against 19.8%. $1 a week into the list only while the switch is on, QQQ otherwise: 0.03 to 0.7 points a year better than QQQ. Dollars put in during on-weeks made 31.6% in their first year against 24.7% in QQQ. So the regular paycheck goes into QQQ, and the list gets it only after a washout.

### 5. Swing entries in the same washouts

Buying the next prior-day-high break with a stop at the prior low, 1 ATR or 7%, out under the 50-day: +0.36 to +0.49R a trade, but the account makes 12.6% to 15.5% (worst same-day order 9.7% to 15.1%). With a 200-day exit +0.9 to +1.1R, accounts 11.7% to 16.6%. **Why the basket wins:** a tight stop is hit in two of three trades before the year-long move, and money sits idle between entries. R a trade looks great and the account doesn't.

**The switch also sorts the swing trade**: prior-day-high break on listed names, prior-low stop: +1.11R while on (rest of gate +0.23R), −0.18R while off (rest +0.02R). This rests on 2020 and 2025: 2003–17 it was −0.20R while on, and without those two years −0.36R. Treat it as a hint, not a rule.

### 6. The four untested ideas

| Idea | Result (20 slots, T-bills idle, base 15.7%) | Verdict |
|---|---|---|
| Size by 1/volatility | 12.6%, Sharpe 0.73 | Worse: it cuts the names that pay |
| Size up the wilder ones | 16.6%, Sharpe 0.85 | Slightly better; not worth a rule |
| Skip names up 30%+ (20%+) in 21 sessions | 13.9% (12.9%) | Worse; only-up-20%+ made 14.9% |
| RS line at a 63-session high / high before price | 12.8% / 8.7% | Worse here; too few names |
| Group 200-day trend, deciles 8–9 | 14.0%; top 40% is the base | Helps against no filter; top 40% kept |

### 7. A sharper list

Volatility and "61% off the low" do nearly all the work: the two alone, in top-40% groups, make 20.2% a year against 21.4% for all six points. All six points needed: 10.2% (T-bills), too few names. 93%+ off the low: 14.3% at a higher Sharpe in 2018–26, lower in 2003–17. We keep 5–6 of six plus the group filter.

**Share of future winners caught.** Of each washout's 50 best one-year $1B+ performers, the list held 26.5% with 10.4% of the names, the filtered list 12.5% with 4.4%. In 2025 it was 64% and 36%.

### 8. Losing years, and other ways to read a washout

- **Switch on any washout gauge works** (`other_switches.csv`): share of S&P 500 above the 200-day under 25–45%: 19.2–20.7%; Nasdaq-100 under 20–45%: 19.7–20.9%; QQQ 15%+ off its high in the last 126 sessions: 20.4%, the simplest. The same shape from four gauges is the best sign that it isn't our number.
- **Losing calendar years, 20 slots**: 2008 −40% (QQQ −42%), 2018 −2% (0%), 2022 −21% (−33%). Trailing QQQ badly: 2004 (+4 vs +10), 2021 (+13 vs +27). With idle money in T-bills the worst year was −6% (2004).
- **The basket doesn't dodge a bear market that starts while it is held**; the −54% is QQQ's own 2008 with idle money in it. The T-bill and "QQQ over its 200-day" versions are the ways to cut that, at 3 to 6 points a year.
- **2× QQQ for the share of money the basket had in the list made 22.8%** with a −59% fall. So a good part of the lead is owning more risk at the right time. The list earns its place by falling less for the same gain.

## How it was checked

| Check | Result |
|---|---|
| 60 runs of the 20-slot version, 30% of names removed at random, order and hold shuffled | 60 of 60 ahead of QQQ; middle run 19.8%, 5th to 95th 17.4–21.9% |
| Look once a week instead of nightly | 18.4–19.6% |
| Costs 50 bp a side | 21.0% |
| Without the 2025 washout / 2020 and 2025 | 18.6% / 18.2% |
| Without its best 3 / best 10 / best and worst 10 of 183 names | 18.8% / 15.5% / 16.5% |
| Missing companies added back, failures three times as common | average washout +23.9% vs QQQ +15.6%; ahead in 10 of 11 |
| 5% / 10% of picks before mid-2024 lose 80% | 19.5% / 17.5% |
| List cut-offs chosen on 2003–16 only, traded 2018–26 | 21.5% vs QQQ 18.7% |
| Today's cut-offs (chosen on 2018–25), traded 2003–17 | 16.2% vs 13.8% |

Ten names of 183 made the whole lead. That is how a leader list pays, and the reason to own all of it.

### Reviews (two fresh agents, 2026-12-25)

1. **Rebuild from the written rule, without reading the code:** 20.2% a year (19.7–20.9 across its own choices), 183 trades, 11 of 11 washouts ahead of QQQ. Its very first build, before it saw any detail on ties and dates, made 20.8% and 10 of 11. Prices of the top trades checked out.
2. **Break it:** no look-ahead found. Its points, all kept above or here:
   - The switch was picked on the history it is judged on. Across all 168 switch settings we ran (with and without the group filter) the middle one made 15.7%, the same as QQQ. With the filter and "QQQ over its 200-day" fixed, the 28 settings made 14.8–21.4%, middle 19.4%, and **ours is the best cell of them**; its neighbours (30–40% line, 126–252 sessions) made 19.6–20.8%.
   - Choosing every setting year by year from 2010 on past data only: 16.7–17.6% vs QQQ 18.3%. With "QQQ over its 200-day, hold a year" fixed: 19.3–20.0%. With the group filter fixed too: 22.3–22.8%.
   - Leave each washout out in turn and re-pick the rule: 19.3% vs 15.6%, ahead in 9 of 11.
   - The same switch shifted in time 31 ways: middle 14.8%, none reached the real one.
   - The swing-entry split by switch rests on 2020 and 2025.
   - It suggested quoting 1 to 4 points a year over QQQ.

### Weak spots

- Eleven washouts, and four of them (2009, 2020, 2023, 2025) hold 85% of the names. 2025 is the best by far.
- The dated universe still lacks companies bought or closed before 2024. Both adjustments above are estimates.
- The six points were chosen on 2018–25 data from today's names. The switch, 126 sessions, 35% and 252 sessions were chosen here.
- Taxes: a 252-session hold is a few days over a year, which matters for long-term gains. Not modelled.
- Not run: an intraday fill, a limit on names from one industry (2025 bought many optical and storage names), a live record.

## Where each finding goes

| Finding | Number | Floors (halves / best names out / other) | In the app | Told the owner |
|---|---|---|---|---|
| Washout switch: 35% or fewer above the 200-day in 126 sessions, then QQQ over its 200-day | List +28.5% a year later vs QQQ +15.6%, 11 of 11; other weeks the list trails QQQ | both eras ahead; best 3 out 18.8%; refit +2.4 / +2.9 points | Not yet: WASHOUT-SWITCH (Billboard sign and the state line on Today's early-leaders card) | Report and Doc 2026-12-25 |
| Washout basket inside his risk rule: 60 slots, 20% stop, one year | 18.3% vs 15.6% a year | 14.0 vs 13.8 and 25.8 vs 18.7 | Not yet: EARLY-BASKET-VIEW (basket since the switch, Lab study) | Report and Doc 2026-12-25 |
| Industry in the top 40% by 200-day slope | 21.4% vs 16.3% a year | both eras | Not yet: WASHOUT-SWITCH (sort and mark the card's names) | Report and Doc 2026-12-25 |
| The card's +0.99R vs +0.29R rests on today's names | +0.80R vs +0.34R on names as they were, same years; prior-low stop +0.33R vs +0.01R (published +0.66R vs −0.02R) | 2003–26 +0.66R vs +0.41R; 2020 and 2025 carry it | Not yet: EARLY-CARD-FIX | Report and Doc 2026-12-25 |
| Swing entry on listed names by switch | +1.11R on, −0.18R off | fails 2003–17; 2020 and 2025 only | Not shown alone; a clause on WASHOUT-SWITCH at most | Report and Doc 2026-12-25 |
| Any washout gauge works; QQQ 15%+ off its high is the simplest | 19–21% a year | four gauges | WASHOUT-SWITCH can name it | Doc 2026-12-25 |
| Weekly DCA into the list | 0.2–2.1 points a year behind QQQ; only while on +0.03 to +0.7 | six start years | Nowhere (says don't) | Report and Doc 2026-12-25 |
| Stops, trailing exits, trims, 1/volatility, spike skip, RS line | none beats holding a year | both eras | Lab study (EARLY-BASKET-VIEW) | Doc 2026-12-25 |
| Top RS lists' published R rests on today's names | Top 30 +0.28R → +0.16R; +0.23R → +0.10R | 2018–26 | Not yet: DATED-UNIVERSE-RERUN | Report and Doc 2026-12-25 |

## Rerun

Python 3.12, numpy, pandas, pyarrow, numba. ~490 MB download, 4 cores, about 25 minutes in all.

```bash
export HF=/tmp/hf/db EL=/tmp/el OUT=/tmp/el/out LG_ROOT=/mnt/project-files/leader-greens   # OUT must exist
cd scripts/early_leaders_hold
python3 -I build_wide_panel.py            # its docstring lists the files to download into $HF
python3 -I patch_ended.py                 # refills symbols that stop early, QQQ among them (Yahoo)
python3 -I signals.py wide; python3 -I signals.py radar          # radar needs LG_ROOT/panel
python3 -I events.py wide; python3 -I events.py radar
python3 -I entries_wide.py wide 2003-01-02; python3 -I entries_wide.py radar 2020-01-01
python3 -I episodes.py
python3 -I playbook.py plain sweep variants luck robust swing dca years caught now haircut states othersw refit stress risk
python3 -I survivorship_split.py; python3 -I toprs_dated.py; python3 -I delisting.py              # delisting: SEC, ~5 min
```

**Check figure:** `plain` prints `PLAYBOOK 20 slots, park1` 21.37% a year, deepest fall −54.04%, 183 trades; `risk` prints `60 slots, 20% stop, idle in QQQ` 18.29%. A fresh download shifts these a little, since the dataset is revised.

Our built panel (304 MB, with the sha256 of every download) is kept in the channel folder `early-leaders/panel/`, not in this public repo. Tables: `knowledge/early_leaders_hold/`. Test of the account engine: `tests/test_early_leaders_hold.py`.

**Who ran what:** one Claude session wrote and ran everything; two fresh agents reviewed (scripts in `knowledge/early_leaders_hold/review/`).
