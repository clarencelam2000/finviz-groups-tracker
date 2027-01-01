# Two entry risks: earnings gaps through the stop, and Picks that are the same bet (ENTRY-RISK, 2027-01-01)

**Short answer.** A breakout bought with an earnings report due within about two weeks is **5.6 times as likely to gap clean through its stop** as one with no report due: 5.4% of those
entries lost 1.5R or more on an open below the stop, against 0.96% of the rest (296,270 entries, 2010–24). Those entries are 18% of all entries and hold **55% of all such gaps**. Within 5 days
of the report the rate is 7.5%. When it happens the average loss is **2.6R** (median 2.0R, one in ten 4.2R or worse), so at 0.5% risk a trade costs about 1.3% instead of 0.5%. Once the earnings date is known, a 13-input model sorts no better than a 3-input rule (the date, the stock's own
average overnight gap, the stop width). Without a report due, that rule still sorts some: its riskiest fifth has about 1.7 times the rate of the rest. The earnings dates are saved in
the repo (135,773 dates, 1,921 companies, from SEC filings) so this and later studies don't pull them again.

Second, smaller: Picks that moved together over the last 60 days also lose together. When one of them closed 1 ATR under its entry within 10 sessions, a name in its own group did too 75–79%
of the time against 53–57% for a name outside it (lift 1.38–1.41 on older Picks and a rule-free list). On the current selector (v4–v10) the lift is 1.19 over only 11 dates, under our own bar
of 1.3, so the "same bet" badge was **not built** (owner 2027-01-01: "Maybe not yet then"). Recheck it as v10 days come in.

## Finding 1: the earnings landmine

**The concept.** A stop is a price you get out at only if the market trades there. Overnight news can open the stock below it, and the one piece of overnight news that is on a calendar is the
earnings report. A breakout stop sits close (about 0.8 ATR here), so the usual earnings move of several ATRs goes straight through it. The risk is known the evening before, which is why it
is worth showing: it changes how big to buy, not whether the setup is good.

**What was run** (plan fixed before running, `knowledge/entry_risk/landmine_plan.md`):
- **Stocks:** 2,153 US common stocks listed today (a survivorship caveat), price $5+, 20-day median dollar volume $20M+, one setup date a week, 2010–26. 2025–26 is kept unread.
- **Trade, from price only** (not his picks or the app's exits): buy the next session's break of the setup day's high (at the open if it opens over), stop 0.1 ATR14 under the setup day's low,
  the app's stop geometry. 397,948 entries. 14% touched the stop the same day; daily bars can't say whether that came before the entry, so those stay in the count as
  non-landmines (without them the rates are 6.27% vs 1.11%).
- **Landmine:** the first stop in sessions 2–11 came on an open at or below entry − 1.5R, so the fill was half an R or more past the stop. Also recorded: how far past, in R.
- **Earnings:** an SEC 8-K item 2.02 ("results of operations") filed within 15 calendar days after the setup. Companies file it on or a day after the report, and announce the date ahead, so
  this is close to what was known on the evening. Foreign filers (6-K) have no dates and are left out of these rates.
- **Models:** B0 = earnings soon alone; B1 = a logistic rule on earnings soon, the stock's own average overnight gap in ATRs, and stop width in ATRs; M = LightGBM on 13 inputs. Walk-forward,
  test years 2017–24, each trained on the years before.

**Results** (entries with known earnings, 2010–24, no cap on any loss):

| Report due | Entries | Landmine | Stopped within 10 sessions | Average R lost when stopped |
|---|---|---|---|---|
| Within 5 days | 16,395 | 7.5% | | |
| 6–10 days | 19,334 | 5.2% | | |
| 11–15 days | 17,524 | 3.5% | | |
| **Within 15 days** | 53,253 | **5.37%** | 53.3% | 1.21R |
| 16–30 days | 48,094 | 0.87% | | |
| 31–60 days | 88,751 | 1.00% | | |
| Later than 60 days, or no later filing | 106,172 | 0.96% | | |
| **Not within 15 days** | 243,017 | **0.96%** | 47.2% | 1.04R |

- **Every year and era:** 2010–16 5.3% vs 1.05%; 2017–20 5.6% vs 1.0%; 2021–24 5.5% vs 0.87%. In each test year the earnings-soon rate was 3.4–8.0% against 0.6–1.7%.
- **The rule beats the model:** B1's top fifth had 2.1–9.4 times the landmine rate of the rest, at or above 2 in 8 of 8 test years (pre-set bar: 6 of 8) and both halves. LightGBM's lift was
  no larger (B1 got 114% of it, so per the plan B1 is what to ship). On entries with no report due, both still sort (top fifth vs rest: B1 0.8–3.4 times, median 1.7; the model 1.1–2.4),
  but the model's Brier skill against B1 there was negative in 6 of 8 years. The plan's "positive skill ex-earnings" test therefore failed: the model adds nothing over the rule, and most
  of the rule's work is the date. (First run: the model's top fifth was cut at a tied value; the review of the PR caught it, and these are the rerun figures.)
- **The same holds for any big overnight drop** (a trigger-free version: an open 1 ATR or more under the prior close within 10 sessions): 20–37% with a report due vs 4–16% without.
- **What a landmine costs:** 5,190 landmines, average 2.57R lost, median 2.02R, worst tenth 4.18R. Across all entries with a report due, the gaps add about 0.07R of loss per trade over the
  same setup without one (5.4% × 1.6R extra vs 1.0% × 1.6R).

**How to trade it.** This study measured the loss side only: with a report due, the tail is fatter. Whether the setup also pays less is not tested here. Two ways to keep the 0.5% risk rule true: size so that a 2.6R loss (or 4.2R, to be safe) is 0.5%,
which means about two-fifths to a quarter of the usual size, or wait until after the report. The app already shows the date ("E next" on charts); it doesn't yet say what the date means for the
stop.

**Not proven:** calibration of B1's rates in each year (not checked); 2025–26 (locked, unread); names without SEC filings; R per trade and win rate with and without a report due, so
whether skipping these entries costs more in missed winners than it saves; a split by market tape. The $5 floor uses split-adjusted prices (mild look-ahead on which names are in).

## Finding 2: Picks that are the same bet

**The concept.** A list of names can be far fewer bets if they trade in groups (the lists tested held 194–300 names a date, in 73–143 groups). If one falls, its group-mates tend to fall with it, so the real risk is per group, not per name.

**What was run** (`knowledge/entry_risk/same_bet_plan.md`, fixed before running, one addendum written before its run): groups from 60-day correlation of returns after taking out SPY,
cut at 0.5 (0.4 and 0.6 below). Event: a close 1 ATR14 or more under the entry close within 10 sessions. Lift = P(a group-mate also lost | one lost) ÷ P(a name from another group also lost). Week-block bootstrap.
Lists: his logged Picks history by selector version, and a rule-free top 300 by 126-day return.

| List | Dates | Same group | Other group | Lift (95% range) |
|---|---|---|---|---|
| Rule-free top 300 | 98 | 74.9% | 53.4% | 1.40 (1.30–1.50) |
| Picks v1–v2 | 40 | 78.7% | 55.7% | 1.41 (1.36–1.46) |
| Picks v3 | 47 | 79.3% | 57.4% | 1.38 (1.21–1.59) |
| Picks v4–v10 | 11 | 78.2% | 65.5% | 1.19 (1.14–1.23) |

At cuts 0.4 and 0.6 the lifts are 1.33–1.43 on the older lists and 1.16 / 1.22 on v4–v10. The v4–v10 range comes from 11 dates in 3 weeks with overlapping
10-session windows, so it is narrower than what it knows.

The first event picked (a touch of the stop) hit a ceiling because 80% of names touched it, so no lift above 1.25 was possible; that was a design fault, fixed in the addendum before running it.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| A breakout with a report due within 15 days loses 1.5R+ on an open below the stop 5.6× as often | 5.37% vs 0.96%; 2.6R average when it happens | Passed: every era, 8 of 8 test years, both halves, rule as good as the model. Failed: model skill over the rule without earnings. Not run: calibration, 2025–26, missed-winner side | Task EARN-LANDMINE (the rate and the loss beside "E next" on charts and Picks); alpha register | 2027-01-01, chat |
| Same-group Picks lose together | lift 1.38–1.41 on older Picks and rule-free; 1.19 on v4–v10 (11 dates) | Passed on older lists; failed our 1.3 bar on the current selector | Parked: not built, owner "Maybe not yet then"; recheck with more v10 days | 2027-01-01, chat |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | No. The earnings date shows on charts ("E next"), not what it does to the stop. Task EARN-LANDMINE |
| Pitched, with names and prices? | Not yet. EARN-LANDMINE puts "Report in N days: 5% of breakouts lost 1.5R+ on an open below the stop (1% without)" beside the date |
| Better or earlier? | Yes once shown: the size decision, the evening before the entry |
| Where the stock is? | Charts have the date today; Picks and Lookup rows are part of EARN-LANDMINE |
| Lives on? | The dates file (`knowledge/entry_risk/sec_8k_item202_dates.csv.gz`) and this rerun block |
| Delight? | The one-line size for a report week (two-fifths of normal keeps an average 2.6R gap at 0.5%) |

## Rerun

```bash
python3 scripts/entry_risk/sec_earnings.py tickers.txt         # SEC 8-K item 2.02 dates (generic User-Agent, <= 5 requests a second)
python3 scripts/entry_risk/landmine_build.py                   # entries and labels from a daily price panel
python3 scripts/entry_risk/landmine_model.py                   # walk-forward B0 / B1 / LightGBM -> landmine_results.json
python3 scripts/entry_risk/same_bet.py                         # same-bet lift -> same_bet_results.json
```
The scripts were run outside the repo on a frozen yfinance panel; their input paths are that machine's. Results: `knowledge/entry_risk/*.json`.
