# Two entry risks: earnings gaps through the stop, and Picks that are the same bet (ENTRY-RISK, 2027-01-01, audited 2027-01-02)

**Short answer, on his own list.** On the app's Top 30 trades (2018–26, prior-day-high breaks and U&Rs, app exits), **a report due within
15 days nearly doubles the chance of a 1.5R+ loss: 5.9% of those trades against 3.2%**, and costs about **0.12R a trade** (+0.11R vs +0.23R,
4,211 vs 21,980 trades; a report filed on the entry day itself is already out at the fill, so those 452 trades are kept apart). The cost is the
gap, not the winners: the win rate (13.5% vs 14.0%) and the average win (+7.4R vs +7.5R) are about the same, and a 1.5R+ loss averaged
−2.9R against −2.6R. It is concentrated before 2022 (2018–21 −0.14R vs +0.21R); **since 2022 report-due trades made +0.27R vs +0.25R**.
The gap costs more R when the stop is tight: under 0.1 ATR of stop, report-due trades averaged −2.3 to −7.5R against −0.9 to −2.5R (40 vs 271 trades).

On the broad panel the loss side is sharper: a breakout on 2,153 stocks (setups from 2009-01 to 2024) with a report due gapped clean through its stop
**5.6 times as often** (5.37% of 53,253 entries lost 1.5R+ on an open below the stop, against 0.96% of 243,017), and those entries
held 55% of all such gaps. When it happens the average loss is 2.6R (median 2.0R, worst tenth 4.2R+). A 3-input rule (the date,
the stock's own gap history, the stop width) sorts it as well as a 13-input model. The earnings dates are saved in the repo
(135,773 dates, 1,921 companies, SEC filings).

**Same bet.** On the Top 30 (2,124 days, 2018–26), trades in the same 60-day correlation group stop out together only a little more
(80% vs 73%, lift 1.09), because most trades stop anyway. **They win together more: when one made 2R+, a same-group trade from the
same day also did 24% of the time vs 17% for another group's (lift 1.45, both halves, 7 of 9 years).** The badge stays unbuilt (owner
2027-01-01, "Maybe not yet then"); the readings above answer the "not enough dates" doubt that parked it (rule 1).

Rules audit (2027-01-02): `knowledge/investigations/rules-audit-2027-01-02.md`. The first version of this doc measured the loss side
only, on a broad panel, and the same-bet test bought every name at the close; both broke working agreement rules 8, 10 and 14. The
Top 30 reads below are the main read now.

## Finding 1: the earnings landmine

**The concept.** A stop is a price you get out at only if the market trades there. Overnight news can open the stock below it, and the one piece of overnight news that is on a calendar is the
earnings report. A breakout stop sits close (about 0.8 ATR here), so the usual earnings move of several ATRs goes straight through it. The risk is known the evening before, which is why it
is worth showing: it changes how big to buy, not whether the setup is good.

**What was run** (plan fixed before running, `knowledge/entry_risk/landmine_plan.md`):
- **Stocks:** 2,153 US common stocks listed today (a survivorship caveat), price $5+ (split-adjusted close), 20-day median dollar volume $20M+ on the setup day. Tickers with under 400 bars are skipped. **Setup dates:** every 5th bar of each ticker's own history, from its bar 260 (so a year of history is there) to its bar n − 12; with the panel starting 2008-01-02 the first setups fall on 2009-01-13. The walk-forward models test 2017–24, each trained on every earlier setup; the pooled table below uses every setup through 2024 (so it includes 2009). 2025–26 is kept unread.
- **ATR14:** Wilder's average true range (exponential, alpha 1/14), read at the setup day's close. **Floor:** entries with R under 0.2 ATR14 are dropped (9 of 397,957; rule 7 says no floor, the effect is nil).
- **Trade, from price only** (not his picks or the app's exits): buy the next session's break of the setup day's high (at the open if it opens over), stop 0.1 ATR14 under the setup day's low,
  the app's stop geometry. 397,948 entries. 14% touched the stop the same day; daily bars can't say whether that came before the entry, so those stay in the count as
  non-landmines (without them the rates are 6.27% vs 1.11%).
- **Landmine:** the first stop in sessions 2–11 came on an open at or below entry − 1.5R, so the fill was half an R or more past the stop. Also recorded: how far past, in R.
- **Earnings:** the next SEC 8-K item 2.02 ("results of operations") filed 1 to 15 calendar days after the setup date (a filing on the setup date itself is already out that evening and doesn't count). Companies file it on or a day after the report, and announce the date ahead, so
  this is close to what was known on the evening. Foreign filers (6-K) have no dates and are left out of these rates.
- **Models:** B0 = earnings soon alone; B1 = a logistic rule on earnings soon, the stock's own average overnight gap in ATRs, and stop width in ATRs; M = LightGBM on 13 inputs. Walk-forward,
  test years 2017–24, each trained on the years before.

**Results** (entries of tickers with any 8-K 2.02 in the file, setups 2009-01-13 to 2024, no cap on any loss; `scripts/entry_risk/landmine_pooled.py`):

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

- **Every year and era:** 2009–16 5.1% vs 1.01% (2010–16 5.3% vs 1.05%); 2017–20 5.6% vs 1.0%; 2021–24 5.5% vs 0.87%. In each test year the earnings-soon rate was 3.4–8.0% against 0.6–1.7%.
- **The rule beats the model:** B1's top fifth had 2.1–9.4 times the landmine rate of the rest, at or above 2 in 8 of 8 test years (pre-set bar: 6 of 8) and both halves. LightGBM's lift was
  no larger (B1 got 114% of it, so per the plan B1 is what to ship). On entries with no report due, both still sort (top fifth vs rest: B1 0.8–3.4 times, median 1.7; the model 1.1–2.4),
  but the model's Brier skill against B1 there was negative in 6 of 8 years. The plan's "positive skill ex-earnings" test therefore failed: the model adds nothing over the rule, and most
  of the rule's work is the date. (First run: the model's top fifth was cut at a tied value; the review of the PR caught it, and these are the rerun figures.)
- **The same holds for any big overnight drop** (a trigger-free version: an open 1 ATR or more under the prior close within 10 sessions): 20–37% with a report due vs 4–16% without.
- **What a landmine costs:** 5,190 landmines, average 2.57R lost, median 2.02R, worst tenth 4.18R. Across all entries with a report due, the gaps add about 0.07R of loss per trade over the
  same setup without one (5.4% × 1.6R extra vs 1.0% × 1.6R).

**How to trade it.** On the broad panel the tail is fatter with a report due; the Top 30 read below adds the win side. Two ways to keep the 0.5% risk rule true: size so that a 2.6R loss (or 4.2R, to be safe) is 0.5%,
which means about two-fifths to a quarter of the usual size on the broad panel's numbers (about a third on his list's −2.9R), or wait until after the report. The app already shows the date ("E next" on charts); it doesn't yet say what the date means for the
stop.

**On his Top 30 trades, in managed R** (`scripts/rules_audit/top30_rereads.py` section A; 26,643 of 32,740 trades have SEC dates;
report due = the next 8-K 2.02 filed after the entry day and within 15 calendar days of the prior close; 452 trades whose filing fell on the entry day
itself (the report was out at the fill) are kept apart: +0.40R, 1.5R+ losses 9.7%; 6,097 trades have no SEC dates (foreign filers or no match)
and 632 come after the ticker's last filing in the file, counted as no report due; app exits `r_eng_no2c`, 50-day close exit beside it):

| Trades | Report due | n | R a trade | Win | Avg win | Avg loss | 5R+ | 10R+ | 1.5R+ loss | 2018–21 / 2022–26 | Years positive | 50-day exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All | yes | 4,211 | +0.11 | 13.5% | +7.42 | −1.03 | 5.6% | 2.5% | 5.9% | −0.14 / +0.27 | 5/9 | +0.19 |
| All | no | 21,980 | +0.23 | 14.0% | +7.51 | −0.95 | 5.2% | 2.9% | 3.2% | +0.21 / +0.25 | 5/9 | +0.26 |
| Prior-day-high break | yes | 2,715 | +0.09 | 16.3% | +5.65 | −0.99 | 6.0% | 2.3% | 4.5% | −0.03 / +0.17 | 5/9 | +0.14 |
| Prior-day-high break | no | 13,938 | +0.16 | 16.1% | +5.75 | −0.91 | 5.2% | 2.6% | 1.4% | +0.18 / +0.15 | 6/9 | +0.19 |
| U&R prior low | yes | 1,056 | +0.06 | 8.2% | +12.94 | −1.10 | 4.6% | 2.8% | 9.4% | −0.45 / +0.41 | 3/9 | +0.25 |
| U&R prior low | no | 5,874 | +0.32 | 9.8% | +12.52 | −1.01 | 5.3% | 3.4% | 6.2% | +0.30 / +0.34 | 5/9 | +0.38 |
| 21EMA U&R | yes | 440 | +0.36 | 9.1% | +14.99 | −1.11 | 5.7% | 3.4% | 6.6% | −0.03 / +0.57 | 6/9 | +0.41 |
| 21EMA U&R | no | 2,168 | +0.43 | 11.4% | +11.79 | −1.02 | 4.8% | 2.6% | 6.6% | +0.17 / +0.64 | 5/9 | +0.39 |

- **By days to the report** (all kinds): 1–5 days +0.06R, 1.5R+ losses 10.4% (860 trades); 6–10 days +0.23R, 5.7%; 11–15 days +0.02R, 3.9%; 16–30 days
  +0.19R, 3.2%; 31–60 +0.29R, 3.6%; later or none +0.20R, 2.8%. The loss rate rises toward the report (3.2% at 16–30 days is the floor); R a trade doesn't follow it.
- **By stop width** (rule 7: main read unfloored; check run at stops ≥ 0.1 ATR: +0.14R vs +0.25R), R a trade: 0–0.05 ATR −7.49R (6 trades) vs −2.47R
  (69); 0.05–0.1 −2.35R (34) vs −0.85R (202); 0.1–0.25 +0.12 vs −0.04; 0.25–0.5 +0.28 vs +0.36; 0.5–1 +0.07 vs +0.25; 1+ ATR +0.21 vs +0.23.
- **By tape** (QQQ vs its 200-day at the prior close): above +0.14R vs +0.35R (1.5R+ losses 6.4% vs 3.1%); below −0.03R vs −0.18R.
- **By year**, report due vs not: 2018 −0.42 / −0.12, 2019 −0.07 / +0.19, 2020 +0.42 / +1.15, 2021 −0.39 / −0.24, 2022 −0.25 / −0.49,
  2023 +0.35 / +0.51, 2024 +0.85 / +0.71, 2025 +0.47 / +1.21, 2026 +0.00 / −0.35. Worse in 6 of 9 years. Not explained: why the cost fell
  away after 2022 (2022 and 2026 were down years for the list, when a report-week gap up helped more than it hurt; a guess, not tested).

What this changes: the broad-panel rate is a fact about the stop; on his list, the report costs about a tenth of an R a trade through the
gap and nothing through the winners, with the recent era flat. So the finding is a sizing line for report weeks (what a gap costs at
his size), not a "skip" line: on his list a 1.5R+ loss with a report due averaged −2.9R, so about a third of the usual size keeps it at 0.5%. The app shows facts, not advice (root `CLAUDE.md`).

**Not proven:** calibration of B1's rates in each year (not checked); 2025–26 on the broad panel (locked, unread); names without SEC filings;
dated history (rule 20, sprint DATED-PANEL-ALL); the report flag is not yet a feature-library feature (sprint FEATURE-LIB-2027-01). The $5 floor uses split-adjusted prices (mild look-ahead on which names are in).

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

**On his Top 30 trades, through his entries** (`top30_rereads.py` section C; rules 8 and 10). Method, exactly:
- **Days:** each entry date of the saved Top 30 trades. A stock with two entries that day keeps one, in the order prior-day-high break,
  U&R of the prior low, 21EMA U&R (14.6% of date–stock pairs have more than one; the headline moves from 1.44 to 1.49 depending on which is
  kept). Days need 4+ such stocks in the price panel: 2,124 days, 11.9 stocks a day on average.
- **Groups, at the prior close** (the previous session in the panel's calendar): the last 60 daily log returns; each stock's beta to SPY =
  cov ÷ var over those 60 days with missing days as 0; residual = return − beta × SPY return, no intercept; a stock needs 55+ of the 60
  returns. Correlation of residuals (missing = 0), distance 1 − correlation, average linkage, cut at distance 1 − 0.5 (also 0.4 and 0.6).
- **Events:** stopped = the trade ended at −0.9R or worse under the app's exits; won = +2R or better.
- **Lift:** over all ordered pairs of stocks on the same day, pooled over days: P(B had it | A had it, same group) ÷ P(B had it | A had it,
  other group). Range: 1,000 resamples of ISO weeks.

| Event | Cut | Same group | Other group | Lift (week-block range) | 2018–21 / 2022–26 | Years above 1 |
|---|---|---|---|---|---|---|
| Stopped | 0.4 | 78.0% | 73.3% | 1.06 (1.02–1.11) | 1.07 / 1.06 | 9 of 9 |
| Stopped | 0.5 | 79.8% | 73.3% | 1.09 (1.05–1.13) | 1.09 / 1.09 | 9 of 9 |
| Stopped | 0.6 | 82.1% | 73.4% | 1.12 (1.08–1.16) | 1.12 / 1.12 | 9 of 9 |
| Won 2R+ | 0.4 | 22.2% | 16.4% | 1.36 (1.14–1.59) | 1.46 / 1.31 | 9 of 9 |
| Won 2R+ | 0.5 | 23.9% | 16.5% | 1.45 (1.15–1.84) | 1.60 / 1.40 | 7 of 9 |
| Won 2R+ | 0.6 | 24.0% | 16.7% | 1.44 (1.10–2.03) | 1.84 / 1.33 | 6 of 8 |

Why the two differ (ours): with a 14% win rate, about three in four trades stop anyway, so a shared stop-out can't rise far above that
base (the most it could read is about 1.36). Winners are rarer and cluster when a group's story is working. What isn't tested: whether a
second name in a group that already has a winner is a better entry (the winner isn't known on the entry day); that is the actionable
version (sprint SAME-GROUP-WINNERS).

The first event picked (a touch of the stop) hit a ceiling because 80% of names touched it, so no lift above 1.25 was possible; that was a design fault, fixed in the addendum before running it.

## On dated history (rule 20, 2027-01-02)

Both Top 30 reads were rerun on the dated $1B+ panel, with the app's own list rule rebuilt on that day's members and the 50-day exit (`investigations/dated-rereads-2027-01.md`):
- **Report weeks:** 1.5R+ losses were 5.6% against 2.5% (2.2×, the same at $5B+). When one happened it averaged −2.8R (−2.6R at $5B+, −3.0R at $10B+), so a third of the usual size still fits. R a trade: +0.17R against +0.11R, so no cost per trade overall; 2018–21 +0.03R vs +0.17R, 2022–26 +0.25R vs +0.06R. The SEC dates cover today's names only, so the companies that are gone aren't in this read.
- **Same-bet winners:** lift 1.68 (1.40–1.97) at $1B+ and 1.77 (1.49–2.09) at $5B+, above 1 in both halves and in 9 of 9 years at $1B+. Losses barely cluster (1.07).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| A breakout with a report due within 15 days loses 1.5R+ on an open below the stop 5.6× as often (broad panel) | 5.37% vs 0.96%; 2.6R average when it happens | Passed: every era, 8 of 8 test years, both halves, rule as good as the model. Failed: model skill over the rule without earnings. Not run: calibration, 2025–26, dated panel | Task EARN-LANDMINE (the rate and the loss beside "E next"); alpha register | 2027-01-01, chat |
| On his Top 30 trades a report due nearly doubles 1.5R+ losses and costs about 0.12R a trade, all before 2022 | +0.11R vs +0.23R (4,211 / 21,980); 1.5R+ 5.9% vs 3.2%; win rate and average win about the same; 2022–26 +0.27 vs +0.25R | Passed: loss rate every kind and both tapes. Failed: R gap in 2022–26 (eras disagree), worse in only 6 of 9 years. Not run: dated panel | EARN-LANDMINE shows the loss rate and its cost in R, not a skip | not yet |
| Under 0.1 ATR of stop, a report-week gap costs far more R | −2.3 to −7.5R a trade vs −0.9 to −2.5R (40 vs 271 trades) | Passed: both bins. Not run: years (too few) | EARN-LANDMINE line for tight stops | not yet |
| Same-group Top 30 trades stop out together only slightly more | 79.8% vs 73.3%, lift 1.09; older Picks on a close-loss event 1.38–1.41 | Passed: 9 of 9 years, both halves, three cuts | Parked badge stays parked (owner 2027-01-01) | 2027-01-01 (Picks), not yet (Top 30) |
| Same-group Top 30 trades win together | 2R+ 23.9% vs 16.5%, lift 1.45 (1.44–1.49 by which duplicate trade is kept) | Passed: both halves, three cuts. Failed: 2 of 9 years under 1. Not run: an entry that uses it | Sprint SAME-GROUP-WINNERS (test the second-name entry) | not yet |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | No. The earnings date shows on charts ("E next"), not what it does to the stop. Task EARN-LANDMINE |
| Pitched, with names and prices? | Not yet. EARN-LANDMINE puts "Report in N days: on Top 30 trades 6% lost 1.5R+ (3% without), about 0.1R a trade; −2.9R on average when it happens" beside the date |
| Better or earlier? | Yes once shown: the size decision, the evening before the entry |
| Where the stock is? | Charts have the date today; Picks and Lookup rows are part of EARN-LANDMINE |
| Lives on? | The dates file (`knowledge/entry_risk/sec_8k_item202_dates.csv.gz`), this rerun block and `knowledge/rules_audit/top30_rereads.json` |
| Delight? | The one-line size for a report week (about a third of normal keeps an average −2.9R report-week loss at 0.5%) |

## Who ran what

Claude (Opus 5.5), one thread in the Google AI Pro channel, 2027-01-01 (both findings) and 2027-01-02 (rules audit, Top 30 rereads).
Plan v2 reviewed by the Antigravity CLI (Gemini Neon) in three rounds before running. A fresh-context Claude reviewer on PR 796 found
the tied-value cut in the model's top fifth (fixed, rerun). A fresh replication reviewer (2027-01-02) first got 52,601 entries at 5.49% and a winners lift of 1.39 from this doc; the setup grid, Wilder ATR, the R floor, the 2009 start, and the same-bet grouping details and duplicate rule were missing. All are written above now; with them it got 53,253 at 5.37% exactly.

## Rerun

Inputs: the daily panel (yfinance `auto_adjust=True`, 2,153 US common stocks listed today, 2008–26, pulled 2027-01-01, sha256
`0c21d48a8178be64…`, not committed: raw Yahoo data; `scripts/vol_forecast/own_model_data.py` refetches it, close but not byte-identical);
the SEC dates in `knowledge/entry_risk/sec_8k_item202_dates.csv.gz`; the Picks history in `data/picks/history/`.

```bash
python3 scripts/entry_risk/sec_earnings.py tickers.txt         # SEC 8-K item 2.02 dates (generic User-Agent, <= 5 requests a second)
python3 scripts/entry_risk/landmine_build.py                   # entries and labels from the panel (as panel.parquet) -> rows.parquet
python3 scripts/entry_risk/landmine_model.py                   # walk-forward B0 / B1 / LightGBM -> landmine_results.json
ROWS=rows.parquet python3 scripts/entry_risk/landmine_pooled.py   # the pooled table by days to the report
python3 scripts/entry_risk/same_bet.py                         # same-bet lift on Picks -> same_bet_results.json
PYTHONPATH=scripts python3 scripts/rules_audit/top30_rereads.py   # Top 30 rereads, sections A (earnings) and C (same bet)
```
The first four scripts were run outside the repo; their input paths are that machine's. Check figures: pooled "within 15 days"
53,253 entries at 5.37%; `landmine_results.json` `B1_share_of_M_lift` 1.14; `top30_rereads.json` `A_earnings_top30.all.due.mean`
0.1096 and `C_same_bet_top30["won|0.5"].lift` 1.449.
