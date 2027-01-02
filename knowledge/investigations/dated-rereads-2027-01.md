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

## Results (2027-01-02, after the plan above was committed as b5df05f7)

**Headline.**
- **(a) the fresh-low U&R cut:** holds at $5B+ and is a partial pass at $1B+. The gap is 0.23R against the 0.3R bar, though its sign held in both halves.
- **(b) same-bet winners run together:** holds, and is a little stronger on dated stocks (1.45×; 1.64× at $5B+).
- **(c) report weeks:** holds as a loss-rate and size fact. 1.5R+ losses were 2.2× as common (2.4× at $5B+), and a third of the usual size still fits. The cost per trade on the 50-day exit is small (0.02R at $1B+), and it all sits in 2018–21, as on the saved file.

**One change made after seeing results, disclosed.**
- The plan's list (30 highest composite scores) produced 13,919 U&Rs on survivor names, against 8,654 in the saved file. So it was not the owner's list.
- My exit, run on the saved file's own trades with these bars, matched the file's 50-day exit closely (correlation 0.98 for U&Rs, 0.96 for breaks). The list was the difference, not the simulator.
- The rerun therefore uses the app's own list rule (`analyze_entries_exits.py build --app-list`) on dated members:
  - the RS rating ranked among that day's members;
  - close over the 50-day, 20-day dollar volume of $15M+, within 20% of the 52-week closing high;
  - top 30 by rating plus half the dollar-volume percentile;
  - the Focus gate, 0 < extension ≤ 4 ATR.
- On survivor names it gives 9,481 U&Rs and 685 cut trades, against the file's 8,654 and 643.
- The bars are unchanged. The composite-list run is kept in the JSON (`composite_list`): its cut gap was −0.26R at $1B+, +0.19R at $5B+ (one ticker counted twice, ACCH and ACCHD, 243R each) and −0.04R at $10B+.
- The 13 five-letter "…D" copies of a base ticker are now left out.

**Exit for every read:** the 50-day close exit. The app's exits can't be rerun off the app.

### (a) Fresh-low U&R cut

| Run | Cut trades | Cut R | All U&Rs R | Gap | Halves, cut vs U&Rs | Stretches ahead | Stops ≥ 0.1 ATR, cut vs U&Rs | Bars |
|---|---|---|---|---|---|---|---|---|
| Dated $1B+ | 645 | +0.00 | +0.23 | −0.23 | −0.16 vs +0.14 / +0.12 vs +0.30 | 17 of 70 | +0.05 vs +0.23 | partial (gap < 0.3) |
| Dated $5B+ | 680 | −0.29 | +0.20 | −0.49 | −0.30 vs +0.09 / −0.29 vs +0.29 | 13 of 72 | −0.28 vs +0.22 | holds |
| Dated $10B+ | 674 | −0.18 | +0.18 | −0.36 | +0.57 vs +0.23 / −0.73 vs +0.13 | 19 of 73 | −0.33 vs +0.20 | fails (2018–21 ahead) |
| Survivor names $1B+ | 685 | −0.01 | +0.28 | −0.29 | −0.10 vs +0.20 / +0.05 vs +0.35 | 18 of 72 | +0.03 vs +0.28 | partial |

- **By year, the cut at $1B+:**
  - 2018 +0.02, 2019 −0.96, 2020 −0.26, 2021 +0.02, 2022 −0.61, 2023 +0.87, 2024 +7.17, 2025 −0.99, 2026 −0.86.
  - 2024 is a few long winners, SFM among them. They are kept (rule 7).
- **Which way the missing names move it:**
  - At $1B+, the cut trades in names not in today's file made −0.65R (111 trades). The gone names make the cut look worse, not better.
  - The dated gap (−0.23R) is close to the survivor gap on the same bars (−0.29R).
  - So survivorship didn't create the cut. What narrows it at $1B+ is the U&R baseline falling (+0.28R → +0.23R).
- **Verdict by the plan:** partial at $1B+ and holds at $5B+. Per the plan, the warning marker is drafted only if the read holds, so it is not drafted. Whether to draft it anyway is the owner's call.

### (b) Same-bet winners

| Run | Won lift (2R+) | 95% range | Halves | Years above 1 | Lost lift (−0.9R) | Bars |
|---|---|---|---|---|---|---|
| Dated $1B+ | 1.45 | 1.24–1.69 | 1.38 / 1.49 | 7 of 9 | 1.07 | holds |
| Dated $5B+ | 1.64 | 1.42–1.93 | 1.56 / 1.68 | 9 of 9 | 1.08 | holds |
| Survivor names $1B+ | 1.40 | 1.17–1.65 | 1.42 / 1.41 | 7 of 9 | 1.07 | — |

When one trade in a same-bet group reaches 2R, another does 27% of the time at $1B+, against 19% for trades in different groups. At $5B+ it is 33% against 20%.

### (c) Report weeks

| Run | Report due: n, R, 1.5R+ losses | Not due: R, 1.5R+ losses | Loss rate ratio | Average 1.5R+ loss when due | Size for 0.5% | Halves, R due vs not | Bars |
|---|---|---|---|---|---|---|---|
| Dated $1B+ | 3,845, +0.18, 5.7% | +0.20, 2.6% | 2.18 | −2.74R | 0.37 | −0.17 vs +0.24 / +0.41 vs +0.18 | holds |
| Dated $5B+ | 4,201, +0.24, 6.8% | +0.14, 2.9% | 2.36 | −2.91R | 0.34 | −0.00 vs +0.17 / +0.42 vs +0.12 | holds |
| Dated $10B+ | 4,209, −0.05, 7.7% | +0.16, 3.0% | 2.54 | −3.20R | 0.31 | −0.16 vs +0.25 / +0.04 vs +0.08 | holds |
| Survivor names $1B+ | 4,907, +0.20, 5.8% | +0.18, 2.7% | 2.14 | −2.71R | 0.37 | −0.09 vs +0.20 / +0.42 vs +0.16 | — |

- **Coverage:** the SEC dates file covers today's names only. Every dated trade with a report date is a survivor name, so (c) tests the dated list, not the missing companies. 8,537 of the 31,970 dated $1B+ trades have no SEC dates.
- **By kind at $1B+:**
  - Breaks: +0.09R due vs +0.17R not; 1.5R+ losses 4.9% vs 1.6%.
  - U&Rs: +0.43R vs +0.29R; 7.8% vs 5.1%.

## Rerun

```
# the dated panel (about 490 MB download, then 2-3 minutes)
HF=/tmp/hf/db; B=https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/US
mkdir -p $HF; for p in "prices stock_prices" "profile stock_profile" "shares stock_shares_outstanding" "divs stock_dividend_events" "splits stock_split_events" "tsy daily_treasury_yield"; do set -- $p; curl -sL -o $HF/$1.parquet $B/$2.parquet; done
cd scripts/early_leaders_hold && HF=$HF EL=/tmp/el python3 -I build_wide_panel.py && cd -
EL=/tmp/el PF=/mnt/project-files python3 -I scripts/rules_audit/dated_rereads.py          # LIST=composite for the first run
```

- **Check figures** (`knowledge/rules_audit/dated_rereads.json`, under `app_list`):
  - `dated_1B.a_fresh_low_uar.gap_R` −0.2308;
  - `dated_1B.b_same_bet.won.lift` 1.447;
  - `dated_1B.c_report_week.loss_rate_ratio` 2.176.
- **The panel's build printed:** "symbols 12771 kept 4024" and "ended before Dec 2026: 440".

## Who ran what

- **Opus 5.5, main loop:** the plan, the script and every number here.
- **No subagent this round.** A fresh-context review is still owed before PR 797 is called ready (rule 24).
