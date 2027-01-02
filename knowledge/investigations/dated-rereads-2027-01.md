# Dated-panel rereads of three Top 30 findings (rule 20, 2027-01-02)

**Status: plan written and committed before any result was seen.** Results go below the plan. The plan itself doesn't change.

## Why

The rules audit (`rules-audit-2027-01-02.md`) found three reads that changed on the owner's Top 30 trades. All three come from the saved trade file (`knowledge/entries_exits/top30_trades.csv.gz`), which is built from today's radar names. The file leans toward names that survived and grew (rule 20). The owner asked for this rerun on 2027-01-02: "keep the ball rolling" and "note down my thoughts". The coordinator set the order:
- **(a)** the fresh-low U&R cut;
- **(b)** same-bet winner clustering;
- **(c)** the report-week cost and the one-third size.

Value bar (rule 24):
- **(a)** is potential alpha: a cut of a low-EV entry, which makes decisions easier.
- **(b)** is potential alpha: which group-mates to hold or add.
- **(c)** makes decisions easier: a size rule for report weeks.

## Rules read for this plan

- **Working agreement:** rules 7, 8, 10, 13, 14, 15, 16, 19, 20, 21, 22 and 24.
- **Other files:** `eval-metrics-harness.md` § 4 and § 7, `owner-question-patterns.md`, OPS § 2.

How each rule is met:
- **Rule 7:** the main read is unfloored; a check run at stops ≥ 0.1 ATR; a stop-width table.
- **Rules 8 and 10:** the list is read through its entries.
- **Rule 13:** the script and a Rerun block.
- **Rule 15:** by stretch and by year.
- **Rule 20:** cap floors $1B, $5B and $10B, the same years, and which way the missing names move it.
- **Rule 21:** every input read at the prior close, apart from a U&R's own close (it fills at the close).

## Data

- **Panel:** the dated $1B+ panel, from `scripts/early_leaders_hold/build_wide_panel.py` (defeatbeta Yahoo bars, 4,024 symbols kept, 2001–26). On 2027-01-02 it reported "ended before Dec 2026: 440".
- **Membership on a date:** the repo's own gate, as in `signals.py` `load("wide")`:
  - the market cap that day (dated shares × split-adjusted close) must be at least the floor;
  - names with no share count count at $20M+ of 50-day dollar volume;
  - SPY, QQQ and IWM are out.
- **Liquid:** as in `signals.py`: 50-day dollar volume of $20M+ and a raw close of $5+.
- **Bounce data:** the Nasdaq 100 bounce off its pullback low comes from the same bottom-study rows as the audit (`studies/bottom_confirm/data/rows.parquet`, `^NDX`). It is index data, so it has no survivorship.
- **Earnings dates:** SEC 8-K item 2.02 dates (`knowledge/entry_risk/sec_8k_item202_dates.csv.gz`). Coverage of names that are gone will be thinner, and is reported.

## The list and the trades (ours; the app's exact Top 30 can't be rebuilt off the app)

- **The list:**
  - the 30 highest RS scores each session among liquid members at the close;
  - the score is 2×r63 + r126 + r189 + r252 (the score in `toprs_dated.py`);
  - ties go by 50-day dollar volume.
- **Prior-day-high break (pdh):**
  - the stock was on the list at the prior close, and the day's high is above the prior high;
  - it fills at the higher of the open and the prior high;
  - the stop is the prior-day low.
- **U&R of the prior low (uar):**
  - the stock was on the list at the prior close;
  - the low is under the prior low, and the close is back above it;
  - it fills at the close, and the stop is that day's low.
- **Years:** 2018-01-02 to 2026-12, the same as the saved file.
- **Exit:** the stop, then the first close under the 50-day SMA, with 250 sessions at most:
  - a gap below the stop exits at the open;
  - a name that ends exits at its last price.
  - The app's exits can't be rerun off the app. The audit reported the 50-day exit beside them, and it agreed (−0.38R).
- **R:** (exit − fill) / (fill − stop). There is no floor and no cap.
- **Survivor check on the same bars:** the same rule run on members that are also in today's survivor file (the symbols of `data/us_daily_ohlcv_2008_2026.parquet`). The gap between the two runs is the survivorship effect. Neither run is ground truth.

## Reads and pass bars (fixed now)

**(a) Fresh-low U&R cut.** Cut = U&R trades whose prior close fell 1 to 15 sessions after a Nasdaq 100 pullback low, with the index bounced under 1 ATR off it (the audit's bucket "0-1").

Holds if all of these are true on the dated $1B+ list:
1. The cut trades make at least 0.3R less than all U&R trades on the same list.
2. There are at least 200 cut trades.
3. The cut is behind the U&R list in both 2018–21 and 2022–26.
4. Fewer than half of its stretches are ahead of the U&R list.
5. At $5B the gap has the same sign.

**Partial** if the sign holds but the gap is under 0.3R.

If it holds, a display-only warning on Picks and Today is drafted in a separate PR, not merged.

**(b) Same-bet winner clustering.** This is the audit's method unchanged:
- one trade per stock a day;
- 60-day log residuals against SPY;
- average linkage, cut at 0.5;
- "won" means 2R or more;
- the lift is P(another same-group trade won | one won) over the same for different groups;
- a week-block bootstrap.

Holds if the lift is at least 1.2 on the dated $1B+ list and the bootstrap 2.5th percentile is above 1.0. At $5B it must be above 1.0. The "lost" lift (−0.9R or worse) is reported beside it.

**(c) Report-week cost and size.**
- **Report due:** the next 8-K 2.02 comes after the entry day and within 15 calendar days of the prior close. Filings on the entry day are kept apart.
- **Holds if:** on the dated $1B+ list, the 1.5R+ loss rate with a report due is at least 1.5× the rate without.
- **The size line holds if:** the average 1.5R+ loss with a report due is between −2.5R and −3.5R, so that a third of normal size keeps it near 0.5% risk. Outside that range, the new size is the arithmetic from the dated number.
- **The R-a-trade gap:** reported with its halves. It has no bar, since the survivor read already split by era.

## What the missing names would do (stated now)

The panel misses most names delisted before about mid-2024. About 80% of those were bought out (`knowledge/delisted/gone.csv`). For a long entry, a missing buyout is a missing win, so the dated R reads a little low. That matters more at $1B–2B, where failures are commoner. At $5B+, failures are close to nil.

## Results (2027-01-02, after the plan above was committed as b5df05f7; corrected after a fresh review)

**Headline.**
- **(a) the fresh-low U&R cut:**
  - On the owner's own list rule, rebuilt on dated stocks, it holds at $5B+ and $10B+, behind in both halves at each.
  - At $1B+, where the plan judges it, it is a hair short: a gap of 0.297R against the 0.3R bar. It stays behind in both halves, with 19 of 71 stretches ahead. By the plan, that is a **partial** pass.
  - On the list the plan first named (the composite score), it is partial at $1B+ and fails at $5B+.
- **(b) same-bet winners run together:** holds, and is stronger on dated stocks. The lift is 1.68 at $1B+ and 1.77 at $5B+, above 1 in 9 of 9 years at $1B+.
- **(c) report weeks:** holds as a loss-rate and size fact.
  - 1.5R+ losses are 2.2× as common, and a third of the usual size still fits.
  - On the 50-day exit there is no per-trade cost at $1B+: +0.17R with a report due against +0.11R without. Report weeks cost only in 2018–21.

**Changes made after seeing results, disclosed.**
1. **The list.**
   - The plan's list (30 highest composite scores) produced 14,014 U&Rs on survivor names, against the saved file's 8,654, so it was not the owner's list.
   - Run on the saved file's own trades with these bars, the exit matched the file's 50-day exit closely: correlation 0.98 for U&Rs and 0.96 for breaks, over 29,464 matched trades. That check was run inline and isn't saved as a script (gap noted). So the list was the difference, not the simulator.
   - The rerun uses the app's own list rule (`analyze_entries_exits.py build --app-list`) on dated members:
     - the RS rating is the full-history rs_score, ranked among that day's members;
     - close over the 50-day, 20-day dollar volume of $15M+, within 20% of the 52-week closing high;
     - top 30 by rating plus half the dollar-volume percentile;
     - the Focus gate, 0 < extension ≤ 4 ATR.
   - On survivor names it gives 9,445 U&Rs and 680 cut trades, against the file's 8,654 and 643.
   - The bars are unchanged. Both lists are in the JSON (`app_list`, `composite_list`).
2. **Fresh review fixes** (a fresh-context reviewer, 2027-01-02):
   - The first app-list run computed RS returns over member sessions only. That left new $1B names unrated and matched the corrected list on only 65% of stock-days. RS now uses the full price history.
   - A report filed after the prior close and by the entry day, a weekend filing included, is now kept apart as already out at the fill.
   - The 13 five-letter "…D" copies of a base ticker (ACCHD = ACCH) are left out. Before that fix, the composite run's $5B+ cut read +0.19R, from one trade counted twice.
3. **Smaller differences from the app:** ATR is Wilder's (the repo's radar ATR is a 14-day simple mean), and `h52` is a plain rolling window. Both are minor.

**Exit for every read:** the 50-day close exit. The app's exits can't be rerun off the app.

### (a) Fresh-low U&R cut (the owner's list rule)

| Run | Cut trades | Cut R | All U&Rs R | Gap | Halves, cut vs U&Rs (2018–21 / 2022–26) | Stretches ahead | Stops ≥ 0.1 ATR, cut vs U&Rs | Bars |
|---|---|---|---|---|---|---|---|---|
| Dated $1B+ | 650 | −0.16 | +0.14 | −0.297 | −0.26 vs +0.17 / −0.08 vs +0.12 | 19 of 71 | −0.09 vs +0.15 | partial (gap 0.297 < 0.3) |
| Dated $5B+ | 656 | −0.30 | +0.19 | −0.48 | −0.42 vs +0.08 / −0.20 vs +0.27 | 14 of 71 | −0.27 vs +0.20 | holds |
| Dated $10B+ | 678 | −0.56 | +0.17 | −0.74 | −0.29 vs +0.12 / −0.76 vs +0.21 | 15 of 71 | −0.54 vs +0.19 | holds |
| Survivor names $1B+ | 680 | −0.05 | +0.24 | −0.29 | +0.01 vs +0.25 / −0.09 vs +0.23 | 18 of 70 | −0.02 vs +0.23 | partial |

On the composite list (the plan's first list): $1B+ −0.10 vs +0.16, gap −0.26 (partial); $5B+ +0.08 vs +0.17, gap −0.10, ahead in 2018–21 (fails); $10B+ gap −0.33, ahead in 2018–21 (fails the halves bar).

- **By year, the cut at $1B+:** 2018 −0.31, 2019 +0.17, 2020 −0.33, 2021 −0.28, 2022 −0.40, 2023 +1.39, 2024 +1.27, 2025 −0.99, 2026 −0.89. The good years are a few long winners, which are kept (rule 7).
- **Which way the missing names move it:**
  - At $1B+, the cut trades in names not in today's file made −0.55R (152 trades), against −0.04R for survivor names.
  - So the names that are gone make the cut look worse, not better.
  - The dated gap (−0.30R) is the same as the survivor gap on the same bars (−0.29R). Survivorship didn't create the cut.
- **Verdict by the plan:** partial at $1B+, with the $5B+ sign check passing. So, per the plan, the warning marker is not drafted. Whether to draft it anyway (it holds at $5B+ and $10B+) is the owner's call.

### (b) Same-bet winners

| Run | Won lift (2R+) | 95% range | Halves | Years above 1 | P(same group) vs P(different) | Lost lift (−0.9R) | Bars |
|---|---|---|---|---|---|---|---|
| Dated $1B+ | 1.68 | 1.40–1.97 | 1.80 / 1.71 | 9 of 9 | 28% vs 17% | 1.07 | holds |
| Dated $5B+ | 1.77 | 1.49–2.09 | 1.71 / 1.82 | 8 of 9 | 33% vs 19% | 1.09 | holds |
| Survivor names $1B+ | 1.46 | 1.22–1.71 | 1.41 / 1.55 | 8 of 9 | 25% vs 17% | 1.07 | — |

On dated stocks the clustering is stronger than on survivor names.

### (c) Report weeks

| Run | Report due: n, R, 1.5R+ losses | Not due: R, 1.5R+ losses | Loss rate ratio | Average 1.5R+ loss when due | Size for 0.5% | Halves, R due vs not | Bars |
|---|---|---|---|---|---|---|---|
| Dated $1B+ | 3,332, +0.17, 5.6% | +0.11, 2.5% | 2.20 | −2.81R | 0.36 | +0.03 vs +0.17 / +0.25 vs +0.06 | holds |
| Dated $5B+ | 3,973, +0.27, 5.9% | +0.11, 2.7% | 2.18 | −2.60R | 0.39 | −0.14 vs +0.12 / +0.55 vs +0.10 | holds |
| Dated $10B+ | 4,112, +0.07, 6.9% | +0.13, 2.9% | 2.38 | −2.99R | 0.33 | −0.25 vs +0.18 / +0.30 vs +0.09 | holds |
| Survivor names $1B+ | 4,850, +0.18, 5.7% | +0.12, 2.6% | 2.23 | −2.78R | 0.36 | +0.00 vs +0.18 / +0.31 vs +0.06 | — |

- **Coverage:** the SEC dates file covers today's names only, so every dated trade with a report date is a survivor name. This read tests the dated list, not the missing companies.
  - 10,301 of the 30,962 dated $1B+ trades have no SEC dates.
  - 374 were filed by the entry day and are kept apart.
  - 552 come after the name's last filing in the file and count as not due, as in the audit.
- **By kind at $1B+:**
  - Breaks: +0.13R due vs +0.06R not; 1.5R+ losses 4.8% vs 1.6%.
  - U&Rs: +0.27R vs +0.23R; 7.5% vs 4.9%.

## Rerun

```
# the dated panel (about 490 MB download, then 2-3 minutes)
HF=/tmp/hf/db; B=https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/US
mkdir -p $HF; for p in "prices stock_prices" "profile stock_profile" "shares stock_shares_outstanding" "divs stock_dividend_events" "splits stock_split_events" "tsy daily_treasury_yield"; do set -- $p; curl -sL -o $HF/$1.parquet $B/$2.parquet; done
cd scripts/early_leaders_hold && HF=$HF EL=/tmp/el python3 -I build_wide_panel.py && cd -
EL=/tmp/el PF=/mnt/project-files python3 -I scripts/rules_audit/dated_rereads.py              # the app's list
LIST=composite EL=/tmp/el PF=/mnt/project-files python3 -I scripts/rules_audit/dated_rereads.py a   # the plan's first list
```

- **Check figures** (`knowledge/rules_audit/dated_rereads.json`, under `app_list`):
  - `dated_1B.a_fresh_low_uar.gap_R` −0.2971;
  - `dated_1B.b_same_bet.won.lift` 1.675;
  - `dated_1B.c_report_week.loss_rate_ratio` 2.202.
- **The panel's build printed:** "symbols 12771 kept 4024" and "ended before Dec 2026: 440".

## Who ran what

- **Opus 5.5, main loop:** the plan, the script and every number here.
- **Fresh-context reviewer** (Opus 5.5 subagent, 2027-01-02): it reran the script and reproduced the JSON, and spot-checked about 60 numbers.
  - It found four things: the member-only RS history, the stale composite figure, a headline that went past the plan's bars, and the 13,919 vs 14,014 count.
  - It also found the weekend-filing and after-last-filing handling.
  - All of them are fixed above or disclosed. It judged the look-ahead, the earnings join, the same-bet lift and the bars fine.

## Lift sweep: same-group winners by cap and dollar volume (owner's ask, 2027-01-02)

**His words:** *"For the lift, worth a quick check at stocks above 10B and or above 500mil dollar volume? Various dollar volumes?"*

**Method (ours).**
- Trades: the dated $1B+ list's trades, as above, with the 50-day exit. Each trade is kept only if the name's market cap and 50-day average dollar volume at the prior close clear the floor. Names admitted on dollar volume alone (no share count) drop out of the cap rows, which leaves 30,823 trades rather than 30,962.
- Lift: the same method as (b). The groups are formed among the trades that clear the floor that day, and a day needs 4+ of them.
- Counts with each lift:
  - "pairs" is the number of same-group pairs where one trade won 2R+;
  - "hits" is how many of those had the other trade win too.
- `scripts/rules_audit/lift_sweep.py` produces `knowledge/rules_audit/lift_sweep.json`.

| Floor at the prior close | Trades | Days | Winner pairs | Hits | Lift | 95% range | 2018–21 / 2022–26 | P(same) vs P(different) | Lost lift |
|---|---|---|---|---|---|---|---|---|---|
| $1B+ | 30,823 | 2,173 | 2,036 | 572 | 1.66 | 1.38–1.95 | 1.76 / 1.71 | 28% vs 17% | 1.07 |
| $5B+ | 14,703 | 1,671 | 846 | 270 | 1.52 | 1.22–1.92 | 1.50 / 1.64 | 32% vs 21% | 1.08 |
| $10B+ | 8,548 | 922 | 482 | 142 | 1.09 | 0.77–1.54 | 0.67 / 1.44 | 29% vs 27% | 1.09 |
| $25B+ | 4,191 | 334 | 114 | 32 | 0.99 | 0.51–1.67 | 0.64 / 1.54 | 28% vs 28% | 1.12 |
| $50B+ | 2,348 | 127 | 34 | 20 | 2.33 | 1.47–3.60 | 0.00 / 2.91 | 59% vs 25% | 1.18 |
| $20M+ a day | 28,410 | 2,152 | 1,857 | 538 | 1.63 | 1.36–1.93 | 1.73 / 1.70 | 29% vs 18% | 1.07 |
| $50M+ | 19,188 | 1,942 | 1,184 | 354 | 1.55 | 1.25–1.94 | 1.51 / 1.74 | 30% vs 19% | 1.08 |
| $100M+ | 12,688 | 1,435 | 705 | 240 | 1.41 | 1.14–1.78 | 1.17 / 1.72 | 34% vs 24% | 1.07 |
| $250M+ | 6,985 | 708 | 272 | 110 | 1.43 | 1.05–1.93 | 0.78 / 2.01 | 40% vs 28% | 1.10 |
| $500M+ | 4,024 | 329 | 127 | 64 | 2.06 | 1.44–3.12 | 1.23 / 2.37 | 50% vs 24% | 1.07 |
| $1B+ a day | 2,090 | 93 | 76 | 48 | 2.92 | 1.89–9.62 | — / 2.81 | 63% vs 22% | 1.10 |
| $10B+ and $500M+ | 3,644 | 258 | 111 | 58 | 2.38 | 1.50–3.64 | 1.14 / 3.44 | 52% vs 22% | 1.11 |
| $10B+ and $250M+ | 5,886 | 559 | 230 | 90 | 1.33 | 0.82–1.92 | 0.45 / 2.23 | 39% vs 29% | 1.12 |
| $5B+ and $100M+ | 10,948 | 1,228 | 625 | 212 | 1.37 | 1.08–1.73 | 1.23 / 1.56 | 34% vs 25% | 1.07 |

**What it says.**
- **Broad, steady band:** the lift holds from $1B to $5B of cap, and from $20M to $100M a day, at about 1.4 to 1.7. It is above 1 in both halves, with plenty of pairs.
- **$10B to $25B:** it fades to about 1, and the 2018–21 half is under 1 (482 and 114 winner pairs).
- **The most traded names:** at $500M+ a day, and at $10B+ with $500M+, it jumps to 2.1–2.4×. Half of the winners' group-mates win too, against about a quarter across groups. But that rests on 111 to 127 winner pairs, nearly all from 2022–26: the large-cap themes of the last three years, not a steady law.
- **Losses:** they barely cluster at any floor (1.07–1.18).
- **Reading:** this is a fact about where the lift has shown up. It is not a cut to apply. The test that decides whether buying the group-mate pays is sprint SAME-GROUP-WINNERS. It should be run across these floors too.
