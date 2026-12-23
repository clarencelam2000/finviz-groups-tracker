# Top RS trades: what winners have that losers don't (2026-12-17)

Owner ask (2026-12-17): split the Top 20 RS trades into winners and losers and find what
sets them apart, and find out why 2021 lost money all year. Entries are listed in
`knowledge/setup-ledger.md` rows 35–43.

> **Price rows are hindsight (found 2026-12-23):** Yahoo divides old prices by later splits, so later winners look cheap. Don't quote them; see `feature-library.md` § Traps.

## Headline

- **Two facts at entry split the trades in both halves of the 10 years.**
  - **RS rating.** 98–99 earns **+1.00R** a trade. Below 98 (still on the Top 20 list after
    the pre-filters) loses **−0.19R**, and it loses in both halves (−0.14 / −0.27).
  - **Dollar volume.** At **$125M+/day**, **+1.55R**. Under $125M, **−0.02R** in both
    halves (−0.04 / −0.00).
  - Both rows use the best rule: U&R, 9/21 rising, stop ≤ 1 ATR, close < 50SMA exit, market
    = my_up and up-or-FTD. Every row in this doc is on that base (6,110 trades, +0.61R)
    unless it says otherwise.
- **Two list or market facts hold up well in both halves:**
  - the name is not crowded and not stale (+0.99R; halves +1.41 / +0.63);
  - breadth is rising: the universe's share above its 50SMA is up 10pp or more in 10
    sessions (+1.09R; halves +1.59 / +0.74).
- **Stacking the cuts** (RS ≥ 98, $125M+, ≥ 0.45 ATR above the 21EMA, stop ≥ 1.5%) gets
  **+2.23R** on 1,256 trades. Most of that comes from 2017–21 (+5.69 there vs +0.55 in
  2022–26), and only 4 of 9 years are positive. Use it as a ranking, not a gate.
- **2021 was not a bad tape. Winners just didn't run.**
  - The win rate was 10% (22% in 2020) and the average winner was +4.0R (+18.8R in 2020).
    The stop rate was the same as other years.
  - The list was thin and rotational: 69% of trades were under $125M a day (41% in 2020),
    and 32% were energy, shipping or uranium.
  - **No filter we tried rescues 2021.** Even the $125M+ trades lost (−0.82R). 2018 and 2022
    have the same shape. This is the cost of trading the strategy, not a missing filter.

## Method

- **Trades.** Every entry trigger on a Top 20 RS name from 2017-01 to 2026-12: 31,206 trades
  (`knowledge/picks-sources/exits.py`, the same data as round 2 of
  `knowledge/rs-entry-conditions-2026-12.md`). R is measured after 0.02 ATR of slippage per
  side.
- **Features** (`feat.py`). About 45 facts per trade, all known at the entry bar or before.
  The list itself uses the prior session's RS.
  - Stock: stop in ATR and %; ATR %; distance above the 9/21/50 lines in ATR; RS rating and
    rank on the list; returns over 5/20/60/120 sessions; ADR; 5-day range; volume vs the
    50-day average; $ volume; price; close position in the day's range; entry-day change;
    gap; undercut depth; trend template score.
  - List: days on the Top 20 in the last 20 sessions ("stale" = 17+); Top 20 names in the
    same industry that day ("crowded" = 3+); the list's median 20-day return; the share of
    the list under its 21EMA; the list's realised 10-day forward return from 10–20 sessions
    ago.
  - Market: SPY/QQQ distance from the 50SMA, 20-day return and drawdown. Breadth of the
    ~2,300-name radar universe: % above the 50SMA and its 10-day change, % passing the trend
    template 8/8, % at a new 52-week closing high.
- **Scoring** (`feat_an.py` → `feat.json`, `feat_rank_*.csv`):
  - AUC of big winners (≥ 5R) against stopped trades (≤ −0.8R);
  - R by quintile;
  - whether the best and worst quintiles agree in the 2017–21 and 2022–26 halves.
- **Combinations** (`feat2.py` → `feat2_out.txt`). Each cut was scored three ways: in any
  market, in "both", and in up-or-FTD.
- **Cutoffs** ($125M, RS 98, 0.45 ATR, 1.5%) were read off these same 10 years' quintiles; the halves columns are the check.
- **Bases:** "any market" = 10,799 trades; "both" (my_up AND up-or-FTD) = 6,110.
- **Reruns.** The scripts read the 10-year cache and pickles from the session scratchpad.
  The scripts set `OUT` to a scratch folder: point it at your own. Run `fetch10y.py` first, then `exits.py`, then `feat.py`.

## Feature quintiles (best rule, "both" market, 6,110 trades)

| Feature | Worst side | Best side | Halves agree |
|---|---|---|---|
| $ volume/day | < $125M: +0.27 / +0.03 / −0.33 (Q1–Q3) | $125–505M +1.38, > $505M +1.69 | yes |
| 20-day return | Q1 −0.20 | ≥ 31%: +1.94 (+3.04 / +1.23) | yes |
| ADR % | Q1 +0.12 | ≥ 8%: +1.63 | yes |
| RS rating | 92–97: −0.29 (negative in both halves) | 98–99: +0.9 to +1.3 | yes |
| Stop % | < 1.5%: −0.16 (both halves) | Q5 +1.15 | yes |
| Distance above 21EMA | < 0.45 ATR: −0.36 | 1.05–1.42 ATR: +1.40 | yes |
| Distance above 50SMA | < 2.25 ATR: ~0 | 2.83–3.37 ATR: +1.39 | yes |
| Breadth change, 10 days | Q1 +0.31 | ≥ +17.6pp: +1.63 (+2.54 / +1.09) | yes |
| Price | | < $17.6: +2.50 | yes |
| Crowded (3+ list names in the industry) | −0.17 (2022–26 −0.76) | | no |
| Stale (17–20 of 20 days on the list) | −0.06 (2022–26 −0.58) | | yes |
| % of universe at new highs; % passing the template | high = worse | low = +1.68 / +1.59 | no |

What this says about the trade: **winners are names already moving hard and liquid,
entered with some room above the 21EMA and a stop that isn't razor thin.** A stop under
1.5% or a close sitting right on the 21EMA tends to get shaken out. That fits the R-study
finding that tight U&R stops have high R when they work but rarely work.

Features that did **not** separate winners from losers (AUC near 0.5, quintiles flat or
flipping between halves):

- undercut depth;
- the volume multiple on the entry or the prior day;
- the 5-day range;
- the trend template score (almost every Top 20 name is 8/8);
- days since the 52-week high;
- SPY/QQQ distance from the 50SMA once the market rule is applied.

## Combinations

| Cut (on the best rule) | Market | Trades | R/trade | Avg win | 10R+ | Halves | Years + |
|---|---|---|---|---|---|---|---|
| base | both | 6,110 | +0.61 | 15.2 | 3.9% | +1.05 / +0.23 | 5/9 |
| U&R prior low only | both | 2,002 | +0.66 | 14.0 | 4.6% | +0.67 / +0.66 | 6/9 |
| RS ≥ 98 | both | 4,087 | +1.00 | 17.5 | 4.7% | +2.04 / +0.38 | 5/9 |
| RS < 98 | both | 2,023 | −0.19 | 9.5 | 2.4% | −0.14 / −0.27 | 2/9 |
| $vol ≥ $125M | both | 2,447 | +1.55 | 18.1 | 5.9% | +3.03 / +0.54 | 4/9 |
| $vol < $125M | both | 3,663 | −0.02 | 12.0 | 2.6% | −0.04 / −0.00 | 3/9 |
| not crowded & not stale | both | 4,216 | +0.99 | 16.3 | 4.9% | +1.41 / +0.63 | 5/9 |
| breadth +10pp in 10d | both | 2,144 | +1.09 | 17.2 | 5.2% | +1.59 / +0.74 | 5/9 |
| RS ≥ 98 & $vol ≥ $125M | both | 1,775 | +1.86 | 19.9 | 6.3% | +4.41 / +0.57 | 4/9 |
| refined (RS 98, $125M, ext21 ≥ .45, stop ≥ 1.5%) | both | 1,256 | +2.23 | 20.0 | 6.6% | +5.69 / +0.55 | 4/9 |
| refined & U&R prior low | both | 425 | +1.55 | 15.2 | 6.6% | +3.22 / +0.83 | 5/9 |
| not crowded & not stale | any market | 7,214 | +0.73 | 13.5 | 4.3% | +0.79 / +0.68 | 6/9 |
| RS < 98 | up-or-FTD | 2,691 | −0.28 | 8.3 | 2.0% | −0.21 / −0.39 | 2/9 |

How to read it:

- RS < 98 and under $125M are the two cuts that lose in both halves. They are the cleanest
  "skip" findings in this study.
- The stacked cuts look large mostly because of 2020. They are still positive in 2022–26
  (+0.55), but that is about the same as the base rule's +0.66 on U&R of the prior low. They
  rank names; they don't add a new edge in recent years.
- Breadth thrust and not crowded/stale are the most even across halves. Each is cheap to
  check.

## 2021 deep dive

| Year | Trades | R/trade | Win % | Avg win | Reach 3R | 10R+ | Median $vol | Median 120d return |
|---|---|---|---|---|---|---|---|---|
| 2018 | 1,013 | −0.67 | 10 | 4.0 | 5% | 1% | $56M | 63% |
| 2019 | 1,428 | +0.47 | 12 | 12.1 | 9% | 4% | $64M | 63% |
| 2020 | 1,081 | +3.07 | 22 | 18.8 | 14% | 8% | $201M | 111% |
| **2021** | 1,119 | **−0.62** | **10** | **4.0** | 5% | 1% | **$56M** | 115% |
| 2022 | 1,467 | −0.46 | 11 | 5.3 | 5% | 2% | $70M | 72% |
| 2023 | 1,258 | +0.35 | 9 | 16.3 | 6% | 3% | $54M | 85% |
| 2024 | 1,020 | +0.75 | 13 | 13.7 | 11% | 5% | $113M | 108% |
| 2025 | 1,037 | +1.26 | 15 | 15.8 | 10% | 5% | $113M | 149% |
| 2026 | 1,376 | −0.15 | 11 | 8.6 | 5% | 2% | $197M | 160% |

(Best rule in any market; 10,799 trades.)

- **The stop rate is not the problem.** In 2021, 63% of trades stopped within 3 sessions,
  about the same as every year (55–66%). The difference is the right tail. The average
  winner was 4R against 12–19R in good years, and 1% of trades made 10R against 4–8%.
- **What the list held.**
  - Oil & Gas E&P was 225 of 1,119 trades, the biggest group, and roughly broke even
    (+0.16R). Marine shipping (94), biotech (70) and apparel retail (53) followed.
    Energy, shipping and uranium together were 32% of trades.
  - Nearly every industry lost: semis −1.02, uranium −1.16, autos −1.16, capital markets
    −1.39, internet retail −1.35.
  - The list leaned to thinly traded names (median $56M a day vs $201M in 2020).
- **Month by month:** 10 of 12 months were negative.
  - The flat or positive months: May +0.10, Sep +0.37, Oct −0.03.
  - Breadth at entry (median % of the universe above its 50SMA) fell from 79% in January to 35% in December, while SPY rose
    27%. It was a narrow, rotating tape: megacaps carried the index while the momentum names
    that made the RS list kept failing after their first leg.
- **Gates tested on 2021** (R/trade in 2021, and across all years with halves):

| Gate | 2021 | All years | Halves | Years + |
|---|---|---|---|---|
| none | −0.62 | +0.39 | +0.56 / +0.27 | 5/9 |
| $vol ≥ $125M | −0.82 | +0.90 | +1.79 / +0.34 | 4/9 |
| RS ≥ 98 | −0.50 | +0.67 | +1.37 / +0.29 | 5/9 |
| list's recent 10d fwd return > 0 | −0.80 | +0.64 | +1.01 / +0.34 | 6/9 |
| breadth rising (10d chg > 0) | −0.88 | +0.34 | +0.54 / +0.21 | 5/9 |
| 120d return ≥ 100% | −0.66 | +0.75 | +1.22 / +0.49 | 5/9 |

  No gate turns 2021 positive. "The list's recent forward return > 0" is the closest thing
  to a feedback rule. It lifts the 10 years (6 of 9 years positive) but still loses in 2021.
- **Why "so consistently":** the losses come from small, frequent stops with no big winners
  to pay for them. Each trade risks 1R and most stop within days, so a year with no 10R
  winners grinds down evenly. This is the "Martin Luk lost 731 trades in 2025" shape. 2018
  and 2022 look the same: about −0.5R a trade, 10–11% winners, average winner 4–5R.
- **What would have helped in 2021** (not tested here; listed for later):
  - Equity-curve throttling: cut size after N stops in a row, or when the list's last 20
    trades are net negative.
  - An equal-weight or small-cap breadth gate (IWM or RSP vs its 50SMA) in place of
    SPY/QQQ. Tracked as MARKET-BREADTH-GATE.

## Follow-ups (SPRINT)

- **TOP-RS-CHIP-FACTS.** Show the RS rating and $ volume a day as plain facts on the Top RS
  rows, if they aren't there already. Facts only, no verdict colours.
- **MARKET-BREADTH-GATE** (existing). Add the 10-day breadth change and the list's recent
  forward return as candidate market facts. Test an IWM/RSP gate for 2021-type tapes.
- **TOP-RS-THROTTLE.** Test equity-curve throttles (stops in a row, the list's last-20-trade
  R) against the 10 years.
