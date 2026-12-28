# Sales growth, share counts and fund buying as early leader signs (FUND-EARLY, 2026-12-25)

Owner, 2026-12-24, on ideas for unlimited resources: only company fundamentals with 13F fund holdings, and the chart-image model, interest him. Owner, 2026-12-25: *"I'll let you make the best choices?"*. The question we set (ours): do company numbers find emerging leaders earlier, or better, than price alone?

**Every definition, cut-off, era and list below is OURS (Claude's), not his.** His own rules used here: the stop 0.1 ATR under the entry day's low, the prior day's low as a stop option, every valid trigger counts as its own trade.

## Headline

**Yes, earlier. Fast sales growth more than doubles the odds that a quiet stock doubles, and it is on file before the price rank notices. A flat share count tells you which of those growers are safer to own. Sales find the names; price still times the buy.**

- **Clean growth** (our name) = sales up 25%+ on a year ago in each of the last two quarters, and diluted share count up less than 10% in the year.
- **Quiet stocks** = RS 40–89, no RS 90 in the last 63 sessions, 0 to 3 of the six early-leader points. With clean growth they doubled within a year **4.6%** of the time against **1.8%** for the rest, 2011–26, on companies worth $1B+ that day. Ahead in all three eras (3.2 vs 0.7, 3.8 vs 2.4, 6.0 vs 2.4), 13 of 15 years, and without 2020 and 2025 (3.3 vs 0.9).
- **How early:** a full year before their breakout (first RS 90 at a 52-week high), 36% of big leaders already had sales up 25%+, against 16% of the market. For the 27 leaders whose flag came while RS was still under 90, it came a median 66 days before the first RS 90 close and 149 days before the breakout, with the price up a median 36% in between. Western Digital: flagged Feb 7 2025 at $48.72, RS 40; breakout Jul 14 at $66.93, then up to 12 times that within a year. Seagate: Jan 31 at $96.36, breakout Jun 18 at $131.30, up to 8.7 times. Robinhood: Aug 10 2023 at $10.73, breakout Feb 14 2024 at $13.38, up to 5 times. These three are the good cases; another 25 leaders had RS 90 already when the flag came (MU, HIMS, SMCI).
- **How far to trust it: as a watch list, yes; as a basket to own instead of QQQ, no.** The average return led only from 2018. In 2011–17, years nobody had looked at, clean growth names trailed the rest.

| $1B+ and $20M+ a day on the date, equal weight, no dividends, 0.2% cost on changes | 2011–17 a year | 2018–21 | 2022–26 | 2018–26 |
|---|---|---|---|---|
| **Clean growth** | 7.8% | 20.8% | 11.9% | **15.8%** |
| Not clean growth | 12.6% | 12.7% | 4.4% | 8.1% |
| Growth paid for with new shares (up 10%+) | 8.1% | 9.0% | −3.6% | 1.8% |
| Clean growth, industry trend rank 0.7+ | −0.5% | 21.6% | 21.8% | 21.7% |
| QQQ | 16.0% | 26.4% | 11.4% | 17.9% |

(`dated_basket.csv`, `dated_years.csv`; deepest fall of the clean growth line −43%.)

## Which universe a number comes from

Three universes, from flattering to strict. Read the label before quoting.

1. **Radar panel**: today's 2,303 radar names, back to 2018, numbers from the 10-Q / 10-K filing date. Most detail, but a company only gets in if it is still $1B+ today, so levels are too high.
2. **Dated panel** (`dated.py`): $1B+ and $20M+ a day **on that day**, 4,020 names, 2011–26 (panel from the early-leaders holding study, PR 727). Companies bought or delisted before late 2024 are missing. Sales are used from 105 days after the calendar quarter ends, later than nearly every filing.
3. **Every US stock, dead ones in** (`survivorship.py`): prices implied by 13F value ÷ shares, quarterly, 2017–26, 3,057 companies of which 1,435 are not in the radar panel.

| Clean growth against the rest | Radar panel | Dated panel | Dead names in |
|---|---|---|---|
| Basket a year, clean / rest | 20.8% / 9.8% (2018–26) | 15.8% / 8.1% (2018–26); 7.8% / 12.6% (2011–17) | 21.2% / 8.9% (2017–26); QQQ 19.4% (from 2018) |
| 126-session gap, same date, volatility and RS | +2.5 points, 8 of 9 years | +0.3 points, 8 of 16 years; 2022–26 +1.3 | |
| 252-session gap, same | +5.4 | +2.1; 2018–26 +3.7 (4.5% of 200 random swaps beat it) | |
| Doubled within a year, same | +3.0 points | **+2.0 points, 13 of 15 years** (3% of random swaps beat it; 2011–17 alone 11%) | |

**This is the correction that matters most:** the radar panel's +2.5 points came mostly from small companies that later grew into today's list. The odds of doubling survive the strict test. The average six-month return does not.

## The findings: concept, why it should make money, evals

### 1. Clean growth is the early watch list

**Concept.** Two quarters in a row of 25%+ sales growth says customers want the product. A flat share count says the company did not have to sell stock to get there, so the growth belongs to the people who already own it.

**Why it should pay.** A price rank can only see a move that has started. Sales are reported before most funds act: big funds build a position over months, small growers have few analysts, and a stock that is flat or falling gets no attention whatever its sales do. RS is backward-looking for a year; the 10-Q is not. When the crowd arrives the name is already on the list.

**Evals.**
- **Before the move is where it helps** (`dated_path.csv`, 2011–26, doubled within a year): RS 40–69 7.2% vs 2.8%; RS 70–89 9.4% vs 4.3%; RS 1–39 8.2% vs 5.5%; RS 90+ 14.4% vs 12.8%, little use. By era at RS 40–69: 3.3 vs 0.9, 7.8 vs 4.1, 8.8 vs 3.5.
- **It is the sales growth that does it** (`dated_quiet.csv`): quiet growers with shares up 10%+ doubled 3.8%, all quiet growers 4.4%, no such growth 1.8%. The share count earns its place in the falls and the average return (finding 3).
- **It leans on repeat names**: 92 companies made all the quiet doubles. Without each side's ten most frequent doublers it is 3.1% vs 1.7%; counted once per company and year, 8.8% vs 6.2%.
- **How early** (`lead_curves.csv`, 432 big-leader starts): a full year before RS 90, 36% already had sales up 25%+, against 16% of the market and 24% of ordinary leader starts. Two quarters running: 26% vs 12%. RS 80+ only rises above its usual rate about two months before.
- **It catches a minority**: 52 of 346 big-leader starts with sales data (15%) were clean growth on the breakout day, against roughly 8% of names on any day. Missed: story stocks with no sales yet (PLUG, RIOT, the quantum names) and turnarounds.
- **Neighbours hold** (radar panel): sales cut 20% to 35%, share cut 5% to 15%, all twelve mixes ahead at 126 sessions (+1.9 to +3.4). Sales up 25–40% earned more at 126 sessions than 40%+ (+3.7 vs +1.5), while 40%+ doubled more.
- **The cost**: these names are wild. 40%+ falls within a year were also more common (+2.0 points for the same volatility and RS; none since 2022). It is a long tail, so own the list or wait for a trigger, never one favourite.

### 2. The buy: a prior-day-high break while the industry's trend is strong but not extreme

**Concept.** Company growing, industry trend ranked 0.7 to 0.9 on the 200-day slope already in the app, then the next break of the prior day's high within 20 sessions. Out on a close under the 50-day.

**Why it should pay.** One grower can be a one-off product. A grower inside a rising industry has its customers spending more too. Above 0.9 the industry's move is usually old: everybody owns it.

**Evals** (`dated_trades.csv`, owner stop / prior-day-low stop):

| Next prior-day-high break | Trades | All years | 2011–17 | 2018–21 | 2022–26 | Years up |
|---|---|---|---|---|---|---|
| **Clean growth + strong group** | 8,897 | **+0.71R / +0.32R** | +0.20 / −0.01 | +0.36 / −0.03 | **+1.09 / +0.62** | 7 of 16 |
| Strong group only | 114,655 | +0.35 / +0.04 | +0.46 / +0.11 | +0.27 / −0.03 | +0.33 / +0.04 | 12 of 16 |
| Clean growth, any group | 51,327 | +0.40 / +0.09 | +0.55 / +0.21 | +0.40 / +0.03 | +0.35 / +0.07 | 14 of 16 |
| Every name with sales data | 635,561 | +0.34 / +0.03 | +0.46 / +0.12 | +0.32 / +0.01 | +0.27 / −0.02 | 13 of 16 |
| Clean growth, group rank over 0.9 | 5,287 | +0.12 / −0.10 | +0.31 / +0.13 | +0.29 / +0.02 | −0.01 / −0.23 | 8 of 16 |
| RS 90+, clean growth + strong group | 2,282 | +1.38 / +0.92 | +0.58 / +0.26 | +0.17 / −0.13 | +2.31 / +1.72 | 9 of 16 |
| RS 90+, strong group only | 11,541 | +0.53 / +0.19 | +0.61 / +0.22 | +0.10 / −0.17 | +0.79 / +0.43 | 12 of 16 |

- **Exciting, and carried by a few winners.** Win 26%, average win +5.7R, average loss −1.0R. Without its three best tickers it is +0.39R against +0.31R for strong group only. The reviewer's rebuild put 38% of all R in WDC and FTAI, and the big years at 2024 and 2025; in 2011–17 it trailed. So log it every night, and don't lean on it yet.
- **Which names it belongs to: see "Read the way the app reads it" below.** The cell above takes any RS. Split up, it is the RS 90+ names in strong industries; quiet growers' breaks are no better than other quiet stocks'.
- **With QQQ over its 200-day** +0.81R, under it +0.32R (strong group only +0.35 / +0.39).
- **Harshest reading of the prior-low stop** (a touch of the prior low on the entry day counts as stopped): +0.08R against −0.10R.
- Radar panel, same rule: +0.69R / +0.35R vs +0.34R / +0.02R; at most 0.5% of random swaps beat it. For RS 90+ 6.5% to 10% of whole-history swaps do, so that cell is unproven.
- The owner-stop column is a little kind (the day's low can print after the fill). One trade per stock at a time, radar panel: +0.42R vs +0.34R (owner stop).
- Buying at the close instead also works for the stack (+0.46R, prior-low stop, radar panel).

### 3. Red flag: growth paid for with new shares

**Concept.** Sales up 25%+ twice, but the share count is up 10%+ too.

**Why it should matter.** The company is selling stock to fund the growth. Each share owns less of it, and every rally invites the next offering.

**Evals** (dated panel, `dated_gap.csv`): **40%+ falls within a year 6.5 points more often** than names of the same date, volatility and RS, 13 of 15 years, all three eras (+4.3, +10.5, +5.0). A year later 6.7 points behind the same peers, behind in all three eras. They still double more often than the average stock, which is why people buy them. On the early-leaders list, any name with shares up 10%+ (whatever its sales) fell 40%+ 43% of the time against 10% for shares up under 3% in 2018–21, but no more often since 2022, so on that list it is a caution, not a filter.

Read on the filing day and with the basic share count it holds in 14 of 15 years, and on breakouts too: the tables under "Read the way the app reads it".

### 4. Once a name is on the early-leaders list, price has already done the job

**Concept.** The list needs a stock up 60%+ from its low with strong peers. By then the market has read the 10-Q.

**Evals** (radar panel, `early_splits.csv`, `early_ranks.csv`): clean growth on the 5+ list became big leaders 14.0% vs 11.9%, R mixed by era. Adding 79 fundamental inputs to the 347-input price model: AUC 0.816 to 0.818. Mixing a fundamentals-only rank into the points: 0.846 to 0.859 (90% range +0.003 to +0.025), top of the list unchanged. What does sort the list is **industry trend rank 0.7–0.9: +1.36R / +1.33R against +0.88R / +0.47R** (1,604 of 7,437).

### 5. Promising, needs a second pass

| Sign | Why it might pay | Evals (radar panel) | Doubt |
|---|---|---|---|
| **Backlog growing faster than sales** (contracted work not yet delivered) | next year's sales are already signed | +2.2 points at 126 sessions, +3.1 at 252; basket 14.6% vs 9.4%; on the 5+ list +1.25R vs +0.96R | no lift in doubling, slightly fewer big leaders (2.3% vs 2.6%); only 9–21% of filings report it, from 2019 |
| **First profit after four losing quarters** | many funds can't own a loss-maker; the first profit opens the door | becomes a big leader 9.8% vs 2.0%, 6 of 7 years | trades flat; about 11 names a night |
| **Funds with a record of finding leaders early** (13F) | skill persists more in finding than in timing | the best fifth's new buys doubled 11.1% vs 5.5%, ahead in 38 of 38 quarters; big-leader start 4.6% vs 1.8% | no gain in R; data 49 days old |

### 6. What failed, and could it be a false negative?

- **Sales speeding up** (the classic O'Neil read): no lead time beyond the market rate until the last month or two. We tested the change in growth between quarters, two quarters running, and with margins. Untested: against analyst estimates, which we have no history for.
- **Net new fund holders (13F)**: doubled more often (+2.8 points, 7 of 8 years), but trades add 0 and returns were level before 2022. Quarterly data 45 days late may simply be too slow; daily fund-flow data would be the fair test.
- **Insider buying clusters**: −1.6 points at 126 sessions, also flat among beaten-down names. We kept open-market buys only and three or more people in 90 days. The size of a buy against the insider's own pay is untested.
- **Press-release date instead of filing date**: almost the same result, so waiting for the 10-Q costs little.
- **What the market pays for changes**: losing-money growers led in 2018–21, profitable ones since 2022. Clean growth is the version that worked in both, but the 2011–17 miss says a third regime exists.

## Why 2011–17 failed (our reading, not tested)

Clean growth was only about 20 to 40 names a day then. Oil and gas producers were a large part of the average return shortfall (E&P names −10 points at 126 sessions) and fell with crude in 2014–16. Without commodity industries the matched one-year gap was still −2.6 points against +5.4 since 2018, so oil is part of it and not all of it (run by hand, before the split fix, no script kept). The odds of doubling were still ahead (3.2% vs 0.7%), but there 11% of random swaps do as well, so that era alone proves nothing.

## Method

- **Sales, margins, cash, shares**: SEC company facts, first-filed value per quarter, usable from the session after the filing date (never the period end). Median lag 36 to 38 days. Sales growth on 90–93% of 96,000 filings. Banks and lenders use total revenue tags. Share falls over 40% in a year are treated as missing (usually a unit error). The frames file used by the two strict tests shows shares as last filed, so a later split is undone when it sits on one side of the pair (`share_growth` in `survivorship.py`); jumps over 900% are missing there.
- **13F**: 48 quarters since 2015, snapshot 49 days after the quarter ends. **Insiders**: Forms 3/4/5. All from SEC bulk files.
- **Eras** 2011–17 / 2018–21 / 2022–26. The third era on the dated panel was run last, after the rule was fixed on 2018–26.
- **Noise**: each stock takes another stock's flags, same volatility third: its quarter, or its whole history. 200 swaps each. The whole-history version is the harsh one.
- **Trades**: `edges/common.py` honest entries, 0.02 ATR slippage a side, fill at max(open, prior high).
- Coverage by input: `build_fund_coverage.csv`. All 112 inputs scored alone and against price: `scan.csv`.

## Reviews

Two fresh reviewers, before the dated test. **Rebuild from raw files**: baskets 21.3% vs 9.8% (ours 20.8 / 9.8), +2.8 points at 126 sessions, 8 of 9 years. It also found the daily deepest fall is −45% (we had printed a monthly −34%), that industry mix explains about a third of the gap, that the top 10 tickers give a third of the excess, and that against QQQ the lead is not secure (5 of 9 years). **Attack on look-ahead**: 297 rows re-derived, none found; asked for the dead-names test (done), one-trade-at-a-time and worst-case stop readings (in the tables), bank interest income out of sales (fixed), share-count gaps filled from the cover page (fixed). A **third reviewer** read the dated test and every number here: matched the baskets and doubling rates to the decimal and found no look-ahead (19 of 50,348 company-quarters used before filing, none flagged). It caught the split problem above (fixing it raised the result), an overstated "179 days before RS 90" line (half the leaders had RS 90 already), the trade stack's dependence on a few tickers, and that sales growth, not the share count, drives the doubling. Numbers here are after the fixes.

## Gaps

- No history of analyst estimates, so no surprise or revision reads.
- Foreign filers (20-F / 6-K) mostly missing: about 7% of names have no quarterly sales.
- The dated panel has no filing dates or margins, so findings 4 and 5 rest on the radar panel and their levels are too high.
- 1,335 $1B+ companies, mostly bought out, are missing from the dated panel (count from PR 727).
- Hold times and the exit mix of the trades were not tabulated.
- The "strong group" cut and the 25% / 10% cuts were chosen on 2018–26.

## Read the way the app reads it (added 2026-12-25, `filed.py`; these are the numbers in the app)

Two reviews of the app cards found that the numbers above don't fit every stock a card would show them beside. So the rules were rerun the way the nightly job applies them: each report from the evening it was filed, with what that filing said (the job's own reader, `scripts/sec_growth.py` `history()`), on the dated panel's names and evenings (586,172 rows, 1,599 companies, 2011–26). Two things changed on principle, before looking at which was better: the share count is the **basic** one (the diluted count also jumps when a company turns profitable, because options are left out of it during losses), and "fell 40%+" means **at any close within a year** (above it was the close a year later). Ranges are 5–95% from redrawing whole companies 2,000 times. The diluted-count rows are in the same files.

**Quiet growers, doubled within a year: holds.** 4.6% vs 1.8%, 14 of 15 years, every era (4.4 vs 0.7, 2.7 vs 2.4, 6.1 vs 2.4); same date, volatility and RS +2.0 points (+1.1 to +3.1); without each side's ten most frequent names 2.9 vs 1.6. They also fell 40%+ more often, 13.8% vs 8.0%.

| Next prior-day-high break, owner stop (`filed_trades.csv`) | Trades | Growers | Others in the same group | Same evening | Years ahead |
|---|---|---|---|---|---|
| **RS 90+, industry rank 0.7–0.9** | 2,450 | **+1.45R** | +0.57R | +0.64 (−0.10 to +1.52) | 10 of 16 |
| RS 90+, industry rank under 0.7 | 4,696 | +0.41R | +0.48R | +0.10 (−0.23 to +0.48) | 7 of 16 |
| RS 90+, industry rank 0.9+ | 2,652 | +0.07R | +0.35R | −0.16 (−0.38 to +0.05) | 7 of 16 |
| Quiet, any industry | 11,807 | +0.35R | +0.33R | +0.20 (+0.06 to +0.36) | 10 of 16 |

So the break is worth a price only for RS 90+ growers in strong industries: +1.45R vs +0.57R (prior-day-low stop +0.98R vs +0.22R), without each side's three best stocks +0.62R vs +0.35R, by era +0.57 vs +0.73, +0.25 vs +0.06, +2.34 vs +0.78. The range still touches zero: promising, logged live, not proven. Everywhere else at RS 90+ the sales growth adds nothing to a break.

**The same growth with 10%+ new shares: holds as a warning.** Fell 40%+ at some close within a year (`filed_reads.csv`):

| Stocks | With new shares | Others | Same date, volatility and RS | Years higher |
|---|---|---|---|---|
| All | 27.5% | 12.4% | +5.2 points (+3.0 to +7.3) | 14 of 15 |
| RS 90+ | 33.8% | 18.9% | +6.1 (+1.3 to +10.9) | 12 of 15 |
| RS 40–69 | 14.8% | 9.2% | +1.6 (−0.5 to +3.8) | 9 of 15 |
| Early leaders, 4+ points | 39.9% | 19.5% | +10.8 (+4.0 to +18.4) | 8 of 14 |

On RS 90+ breaks +0.17R over 2,844 trades against +0.50R for other RS 90+ stocks, same evening −0.29R (−0.57 to 0.00), behind in 10 of 16 years; the exception is 2018–21 (+0.53 vs +0.36). It is fewer big winners, not more losers. By new shares in the year (`filed_steps.csv`): under 0% +0.70R, 0–5% +0.47, 5–10% +0.61, 10–20% +0.07, 20–50% +0.34, 50%+ +0.14. On the later, 105-day read of `dated.py` the same trade looked worse (+0.05R): Western Digital carried the flag from its October 2024 filing, which that read dates later.

## Where each finding goes

| Finding | Result vs baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Clean growth, quiet stocks (RS 40–89, no RS 90 in 63 sessions, 0–3 points) | doubled 4.6% vs 1.8%; any RS, same risk and RS +2.0 points | 3 of 3 eras; 13 of 15 years; noise 3%; 3.1 vs 1.7 without the top 10 names | **In the app (2026-12-26): Today → Sales growers**, "Still quiet, to watch", without a price; a card on Lookup and in the open Picks row; live log | yes |
| Clean growth + strong group break | +0.71R / +0.32R vs +0.35 / +0.04 | 2024–25 and a few tickers carry it; trails in 2011–17 | In the app only where it held: RS 90+ growers in strong industries (+1.45R vs +0.57R), same card, with tonight's high and its own trade log | yes |
| Growth paid for with new shares | 40%+ falls +6.5 points, 13 of 15 years; on the filing day +5.2 points, 14 of 15 years; RS 90+ break +0.17R vs +0.50R | 3 of 3 eras; same evening −0.57 to 0.00 | In the app (2026-12-26): Picks chip, a card on Lookup and in the open Picks row, the RS 90+ names on Today → Sales growers, a mark on Today's early leaders | yes |
| Early list sorted by industry rank 0.7–0.9 | +1.36 / +1.33R vs +0.88 / +0.47R | radar panel only, both eras | Order and a mark on the Today early-leaders card. Sprint EARLY-GROUP-SORT | yes |
| Backlog faster than sales | +2.2 points, 126 sessions | thin coverage, radar panel | Lookup fact once retested. Sprint BACKLOG-LEAD | yes |
| First profit after four losing quarters | big leader 9.8% vs 2.0% | 6 of 7 years, trades flat | In the app: a "first profit" tag on the same card | yes |
| Leader-finding funds | doubled 11.1% vs 5.5% | 38 of 38 quarters, no R | Lab first. Sprint LEADER-FINDER | yes |
| Acceleration, net new holders, insiders, big model | no lift | above | Lab, "tested, nothing to act on" | yes |

A nightly growth list needs only data.sec.gov (sales, share counts, filing dates), which answers without a contact email, from our session and from GitHub's runners (tried 2026-12-25); the 13F and insider files and the ticker list on www.sec.gov want one. The nightly port: `scripts/sec_growth.py` (its quarter rules gave the study's own sales growth on every one of 1,804 names, and `filed.py` tests the rules on its own rows) and `scripts/growth_list.py`; card numbers `growth_card_numbers.py` → `card_numbers.json`.

## Follow-ups from the owner's Dec 28 doc comments

`scripts/leader_greens/fundamentals/followups_dec28.py`, dated panel, quiet names, one row per name a week, 2011–26; tables `leader_greens/fundamentals/followups_*.csv`. Cuts are OURS.

- **True and false positives.** 11,782 flagged rows, 544 doubled within a year (precision 4.6%); 228,965 not flagged, 4,120 doubled (1.8%). Recall 11.7%, false alarms 4.8% of non-doublers, lift 2.4 on a 1.9% base. Per company and year: precision 11.0%, recall 18.1%, base 6.7%.
- **Bad cases.** Flagged rows end the year down 40%+ more often: 7.5% vs 3.1% raw, 7.4% vs 5.4% against the same date, volatility fifth and RS band. Median 252-session excess +0.1 vs +1.0 points. Worst repeaters: META 2021, UAA 2016, CRTO 2017, SMTC 2021, MTDR 2017, YETI 2021. It fattens both tails, the upper more.
- **By volatility fifth** (calm to wild), doubled / 40% down: 1.4% vs 0.2% / 1.3% vs 1.3%; 2.3 vs 1.1 / 3.4 vs 2.6; 3.3 vs 2.2 / 6.6 vs 3.6; 6.4 vs 4.3 / 10.2 vs 6.0; 10.0 vs 7.5 / 15.3 vs 9.4. In calm names it adds doubles with little extra downside (FUND-CALM-GROWERS).
- **The 92 companies.** 692 companies were flagged quiet growers at some point; 92 of them doubled at least once. 1,574 other companies, 504 doublers.
- **RS 90+ base.** 12.8% of RS 90+ name-weeks without clean growth touched 2x within a year (14.4% with); per company-year 13.9%; 427 of 1,545 RS 90+ companies doubled at some point.
- **Missed leaders.** Of 320 big-leader starts with sales data, the 223 without two 25% quarters had median $3.8B and $49M a day at the breakout, the 97 with them $3.3B and $51M. Same size. The biggest misses were loss-makers with flat sales: GME 2020, PLUG 2020, RIOT 2020, QBTS 2024, RGTI 2024 (STORY-LEADERS).

Tracked: FUND-STACK, FUND-CALM-GROWERS, STORY-LEADERS, TIMESFM-RANK (sprint).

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

Check figures: early-leaders sample n 7,352 at +0.99R (matches the published list); clean growth basket 20.75% vs 9.77% (radar panel), 12.23% vs 9.98% (dated, 2011–26), 21.19% vs 8.89% (dead names in). Tables are written to `$FUND_ROOT`; the small ones are copied by hand to `knowledge/leader_greens/fundamentals/`. Big files (filing history, panels) stay in the channel folder `/mnt/project-files/fundamentals/`, not in this public repo. Names passing on the panel's last date (2026-12-15): `final_tonight.csv`, 184 names, 42 in a strong industry, 12 of those at RS 90+.
