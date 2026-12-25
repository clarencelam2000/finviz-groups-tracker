# Sales growth, share counts and fund buying as early leader signs (FUND-EARLY, 2026-12-25)

Owner, 2026-12-24, on ideas for unlimited resources: only company fundamentals with 13F fund holdings, and the chart-image model, interest him. Owner, 2026-12-25: *"I'll let you make the best choices?"*. The question we set (ours): do company numbers find emerging leaders earlier, or better, than price alone?

**Every definition, cut-off, era and list below is OURS (Claude's), not his.** His own rules used here: the stop 0.1 ATR under the entry day's low, the prior day's low as a stop option, every valid trigger counts as its own trade.

## Headline

**Yes, earlier. Fast sales growth without new shares doubles the odds that a stock doubles, and it is usually visible about six months before RS 90. It finds the names; price still times the buy.**

- **Clean growth** (our name) = sales up 25%+ on a year ago in each of the last two quarters, and diluted share count up less than 10% in the year.
- Quiet stocks (0 to 3 of the six early-leader points) with clean growth doubled within a year **4.4%** of the time against **1.8%** for the rest, 2011–26, on companies worth $1B+ that day. Ahead in all three eras (3.1 vs 0.7, 3.7 vs 2.4, 5.7 vs 2.4) and 12 of 15 years.
- Big leaders that had it carried it a median **179 days before RS 90**, and by then the price was up a median 26%. Western Digital: flagged Feb 7 2025 at $48.72, RS 90 on Jul 14 at $66.93, then up to 12 times that within a year. Seagate: Jan 31 at $96.36, RS 90 on Jun 18 at $131.30, up to 8.7 times. Robinhood: Aug 10 2023 at $10.73, RS 90 on Feb 14 2024 at $13.38, up to 5 times.
- **How far to trust it: as a watch list, yes; as a basket to own instead of QQQ, no.** The average return led only from 2018. In 2011–17, years nobody had looked at, clean growth names trailed the rest.

| $1B+ and $20M+ a day on the date, equal weight, no dividends, 0.2% cost on changes | 2011–17 a year | 2018–21 | 2022–26 | 2018–26 |
|---|---|---|---|---|
| **Clean growth** | 6.8% | 20.7% | 11.2% | **15.3%** |
| Not clean growth | 12.6% | 12.8% | 4.5% | 8.1% |
| Growth paid for with new shares (up 10%+) | 10.8% | 9.9% | −1.9% | 3.2% |
| Clean growth, industry trend rank 0.7+ | −2.5% | 22.3% | 20.5% | 21.3% |
| QQQ | 16.0% | 26.4% | 11.4% | 17.9% |

(`dated_basket.csv`, `dated_years.csv`; deepest fall of the clean growth line −43%.)

## Which universe a number comes from

Three universes, from flattering to strict. Read the label before quoting.

1. **Radar panel**: today's 2,303 radar names, back to 2018, numbers from the 10-Q / 10-K filing date. Most detail, but a company only gets in if it is still $1B+ today, so levels are too high.
2. **Dated panel** (`dated.py`): $1B+ and $20M+ a day **on that day**, 4,020 names, 2011–26 (panel from the early-leaders holding study, PR 727). Companies bought or delisted before late 2024 are missing. Sales are used from 105 days after the calendar quarter ends, later than nearly every filing.
3. **Every US stock, dead ones in** (`survivorship.py`): prices implied by 13F value ÷ shares, quarterly, 2017–26, 3,073 companies of which 1,446 are not in the radar panel.

| Clean growth against the rest | Radar panel | Dated panel | Dead names in |
|---|---|---|---|
| Basket a year, clean / rest | 20.8% / 9.8% (2018–26) | 15.3% / 8.1% (2018–26); 6.8% / 12.6% (2011–17) | 20.1% / 8.9% (2017–26); QQQ 19.4% |
| 126-session gap, same date, volatility and RS | +2.5 points, 8 of 9 years | +0.1 points, 7 of 16 years; 2022–26 +1.2 | |
| 252-session gap, same | +5.4 | +2.0; 2018–26 +3.7 (4% of 200 random swaps beat it) | |
| Doubled within a year, same | +3.0 points | **+1.8 points, 12 of 15 years** (2% of random swaps beat it) | |

**This is the correction that matters most:** the radar panel's +2.5 points came mostly from small companies that later grew into today's list. The odds of doubling survive the strict test. The average six-month return does not.

## The findings: concept, why it should make money, evals

### 1. Clean growth is the early watch list

**Concept.** Two quarters in a row of 25%+ sales growth says customers want the product. A flat share count says the company did not have to sell stock to get there, so the growth belongs to the people who already own it.

**Why it should pay.** A price rank can only see a move that has started. Sales are reported before most funds act: big funds build a position over months, small growers have few analysts, and a stock that is flat or falling gets no attention whatever its sales do. RS is backward-looking for a year; the 10-Q is not. When the crowd arrives the name is already on the list.

**Evals.**
- **Before the move is where it helps** (`dated_path.csv`, 2011–26, doubled within a year): RS 40–69 7.0% vs 2.8%; RS 70–89 9.3% vs 4.3%; RS 1–39 8.1% vs 5.5%; RS 90+ 14.1% vs 12.9%, no use. By era at RS 40–69: 3.2 vs 0.9, 7.4 vs 4.1, 8.6 vs 3.5.
- **How early** (`lead_curves.csv`, 432 big-leader starts): a full year before RS 90, 36% already had sales up 25%+, against 16% of the market and 24% of ordinary leader starts. Two quarters running: 26% vs 12%. RS 80+ only rises above the market about two months before.
- **It catches a minority**: 52 of 346 big-leader starts with sales data (15%) were clean growth on the day, against roughly 8% of names on any day. Missed: story stocks with no sales yet (PLUG, RIOT, the quantum names) and turnarounds.
- **Neighbours hold** (radar panel): sales cut 20% to 35%, share cut 5% to 15%, all twelve mixes ahead at 126 sessions (+1.9 to +3.4). Sales up 25–40% did better than 40%+.
- **The cost**: these names are wild. 40%+ falls within a year were also more common (+5.6 points, +1.9 for the same volatility and RS). It is a long tail, so own the list or wait for a trigger, never one favourite.

### 2. The buy: a prior-day-high break while the industry's trend is strong but not extreme

**Concept.** Company growing, industry trend ranked 0.7 to 0.9 on the 200-day slope already in the app, then the next break of the prior day's high within 20 sessions. Out on a close under the 50-day.

**Why it should pay.** One grower can be a one-off product. A grower inside a rising industry has its customers spending more too. Above 0.9 the industry's move is usually old: everybody owns it.

**Evals** (`dated_trades.csv`, owner stop / prior-day-low stop):

| Next prior-day-high break | Trades | All years | 2011–17 | 2018–21 | 2022–26 |
|---|---|---|---|---|---|
| **Clean growth + strong group** | 8,822 | **+0.70R / +0.31R** | +0.18 / −0.03 | +0.38 / −0.01 | **+1.07 / +0.61** |
| Strong group only | 115,583 | +0.35 / +0.04 | +0.46 / +0.11 | +0.26 / −0.04 | +0.34 / +0.04 |
| Clean growth, any group | 50,867 | +0.39 / +0.08 | +0.48 / +0.17 | +0.39 / +0.02 | +0.35 / +0.07 |
| Every name with sales data | 641,154 | +0.34 / +0.03 | +0.46 / +0.12 | +0.32 / +0.01 | +0.27 / −0.02 |
| Clean growth, group rank over 0.9 | 5,208 | +0.08 / −0.14 | +0.12 / −0.05 | +0.30 / +0.04 | −0.01 / −0.23 |
| RS 90+, clean growth + strong group | 2,229 | +1.39 / +0.94 | +0.59 / +0.28 | +0.20 / −0.11 | +2.31 / +1.74 |
| RS 90+, strong group only | 11,781 | +0.52 / +0.18 | +0.60 / +0.21 | +0.09 / −0.18 | +0.80 / +0.43 |

- Best stack we found, and **recent**: 2022 on carries it, before 2018 it did nothing. The size is good enough to log every night, not to lean on.
- Radar panel, same rule: +0.69R / +0.35R vs +0.34R / +0.02R; 0 of 200 random swaps beat it. For RS 90+ 6.5% to 10% of whole-history swaps do, so that cell is unproven.
- The owner-stop column is a little kind (the day's low can print after the fill). Harshest reading of the prior-low stop, radar panel: strong-group stack +0.22R vs −0.08R; one trade per stock at a time +0.42R vs +0.34R (owner stop).
- Buying at the close instead also works for the stack (+0.46R, prior-low stop, radar panel).

### 3. Red flag: growth paid for with new shares

**Concept.** Sales up 25%+ twice, but the share count is up 10%+ too.

**Why it should matter.** The company is selling stock to fund the growth. Each share owns less of it, and every rally invites the next offering.

**Evals** (dated panel, `dated_gap.csv`): **40%+ falls within a year 6.6 points more often** than names of the same volatility and RS, 13 of 15 years, all three eras (+4.7, +10.6, +5.0). A year later 6.2 points behind the same peers, behind in all three eras. They still double about as often, which is why people buy them. On the early-leaders list the same tag meant 44% big falls against 10% in 2018–21, but no difference since 2022, so on that list it is a caution, not a filter.

### 4. Once a name is on the early-leaders list, price has already done the job

**Concept.** The list needs a stock up 60%+ from its low with strong peers. By then the market has read the 10-Q.

**Evals** (radar panel, `early_splits.csv`, `early_ranks.csv`): clean growth on the 5+ list became big leaders 14.0% vs 11.9%, R mixed by era. Adding 79 fundamental inputs to the 347-input price model: AUC 0.816 to 0.818. Mixing a fundamentals-only rank into the points: 0.846 to 0.859 (90% range +0.003 to +0.025), top of the list unchanged. What does sort the list is **industry trend rank 0.7–0.9: +1.36R / +1.33R against +0.88R / +0.47R** (1,604 of 7,437).

### 5. Promising, needs a second pass

| Sign | Why it might pay | Evals (radar panel) | Doubt |
|---|---|---|---|
| **Backlog growing faster than sales** (contracted work not yet delivered) | next year's sales are already signed | +2.2 points at 126 sessions, +3.1 at 252; basket 14.6% vs 9.4%; on the 5+ list +1.25R vs +0.96R | only 17–20% of filings report it, from 2019 |
| **First profit after four losing quarters** | many funds can't own a loss-maker; the first profit opens the door | becomes a big leader 9.8% vs 2.0%, 6 of 7 years | trades flat; about 11 names a night |
| **Funds with a record of finding leaders early** (13F) | skill persists more in finding than in timing | the best fifth's new buys doubled 11.1% vs 5.5%, ahead in 38 of 38 quarters; big-leader start 4.6% vs 1.8% | no gain in R; data 49 days old |

### 6. What failed, and could it be a false negative?

- **Sales speeding up** (the classic O'Neil read): no lead time beyond the market rate until the last month or two. We tested the change in growth between quarters, two quarters running, and with margins. Untested: against analyst estimates, which we have no history for.
- **Net new fund holders (13F)**: doubled more often (+2.8 points, 7 of 8 years), but trades add 0 and returns were level before 2022. Quarterly data 45 days late may simply be too slow; daily fund-flow data would be the fair test.
- **Insider buying clusters**: −1.6 points at 126 sessions, also flat among beaten-down names. We kept open-market buys only and three or more people in 90 days. The size of a buy against the insider's own pay is untested.
- **Press-release date instead of filing date**: almost the same result, so waiting for the 10-Q costs little.
- **What the market pays for changes**: losing-money growers led in 2018–21, profitable ones since 2022. Clean growth is the version that worked in both, but the 2011–17 miss says a third regime exists.

## Why 2011–17 failed (our reading, not tested)

Clean growth was only about 22 to 41 names a day then. Oil and gas producers were a large part of the average return shortfall (E&P names −10 points at 126 sessions) and fell with crude in 2014–16. Without commodity industries the matched one-year gap was still −2.6 points against +5.4 since 2018, so oil is part of it and not all of it. The odds of doubling still held.

## Method

- **Sales, margins, cash, shares**: SEC company facts, first-filed value per quarter, usable from the session after the filing date (never the period end). Median lag 36 to 38 days. Sales growth on 92–93% of 96,000 filings. Banks and lenders use total revenue tags. Share falls over 40% in a year are treated as missing (usually a unit error).
- **13F**: 48 quarters since 2015, snapshot 49 days after the quarter ends. **Insiders**: Forms 3/4/5. All from SEC bulk files.
- **Eras** 2011–17 / 2018–21 / 2022–26. The third era on the dated panel was run last, after the rule was fixed on 2018–26.
- **Noise**: each stock takes another stock's flags, same volatility third: its quarter, or its whole history. 200 swaps each. The whole-history version is the harsh one.
- **Trades**: `edges/common.py` honest entries, 0.02 ATR slippage a side, fill at max(open, prior high).
- Coverage by input: `build_fund_coverage.csv`. All 112 inputs scored alone and against price: `scan.csv`.

## Reviews

Two fresh reviewers, before the dated test. **Rebuild from raw files**: baskets 21.3% vs 9.8% (ours 20.8 / 9.8), +2.8 points at 126 sessions, 8 of 9 years. It also found the daily deepest fall is −45% (we had printed a monthly −34%), that industry mix explains about a third of the gap, that the top 10 tickers give a third of the excess, and that against QQQ the lead is not secure (5 of 9 years). **Attack on look-ahead**: 297 rows re-derived, none found; asked for the dead-names test (done), one-trade-at-a-time and worst-case stop readings (in the tables), bank interest income out of sales (fixed), share-count gaps filled from the cover page (fixed). Numbers here are after the fixes.

## Gaps

- No history of analyst estimates, so no surprise or revision reads.
- Foreign filers (20-F / 6-K) mostly missing: about 7% of names have no quarterly sales.
- The dated panel has no filing dates or margins, so findings 4 and 5 rest on the radar panel and their levels are too high.
- 1,335 $1B+ companies, mostly bought out, are missing from the dated panel (count from PR 727).
- The "strong group" cut and the 25% / 10% cuts were chosen on 2018–26.

## Where each finding goes

| Finding | Result vs baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Clean growth, quiet stocks | doubled 4.4% vs 1.8%; same risk and RS +1.8 points | 3 of 3 eras; 12 of 15 years; noise 2% | **Today: "Growing before the crowd" list**, strong industries first, with the price that would trigger; Lookup and Picks chip. Sprint GROWTH-LIST | yes |
| Clean growth + strong group break | +0.70R / +0.31R vs +0.35 / +0.04 | 2022–26 carries it; fails 2011–17 | Same list: the trigger price and a live log, result shown with "since 2022". Sprint GROWTH-LIST | yes |
| Growth paid for with new shares | 40%+ falls +6.6 points, 13 of 15 years | 3 of 3 eras | Red line on Lookup, Picks and the early-leaders card. Sprint DILUTION-FLAG | yes |
| Early list sorted by industry rank 0.7–0.9 | +1.36 / +1.33R vs +0.88 / +0.47R | radar panel only, both eras | Order and a mark on the Today early-leaders card. Sprint EARLY-GROUP-SORT | yes |
| Backlog faster than sales | +2.2 points, 126 sessions | thin coverage, radar panel | Lookup fact once retested. Sprint BACKLOG-LEAD | yes |
| First profit after four losing quarters | big leader 9.8% vs 2.0% | 6 of 7 years, trades flat | A tag on the growth list. Sprint GROWTH-LIST | yes |
| Leader-finding funds | doubled 11.1% vs 5.5% | 38 of 38 quarters, no R | Lab first. Sprint LEADER-FINDER | yes |
| Acceleration, net new holders, insiders, big model | no lift | above | Lab, "tested, nothing to act on" | yes |

A nightly growth list needs only data.sec.gov (sales, share counts, filing dates), which answered our session without a contact email; the 13F and insider files on www.sec.gov refused until one was given. Not tried yet from GitHub's runners.

## Rerun

```bash
export SEC_CONTACT_EMAIL=...        # set your own contact email; SEC asks automated clients for one. Never commit it.
export LG_ROOT=/mnt/project-files/leader-greens FUND_ROOT=/mnt/project-files/fundamentals
pip install pandas numpy pyarrow numba lightgbm scikit-learn statsmodels
sh scripts/leader_greens/fundamentals/run_all.sh fetch      # downloads (~25 min, ~6 GB scratch), then everything
sh scripts/leader_greens/fundamentals/run_all.sh            # analysis only (~25 min, 4 cores)
# the dated test: build the $1B+-on-the-date panel first (PR 727: scripts/early_leaders_hold/build_wide_panel.py, then signals.py wide)
EL=/tmp/el python3 -I scripts/leader_greens/fundamentals/dated.py      # ~1 min
```

Check figures: early-leaders sample n 7,352 at +0.99R (matches the published list); clean growth basket 20.75% vs 9.77% (radar panel), 11.52% vs 10.04% (dated, 2011–26), 20.11% vs 8.94% (dead names in). Tables: `knowledge/leader_greens/fundamentals/`. Big files (filing history, panels) stay in the channel folder `/mnt/project-files/fundamentals/`, not in this public repo. Names passing on the panel's last date (2026-12-15): `final_tonight.csv`, 184 names, 42 in a strong industry, 12 of those at RS 90+.
