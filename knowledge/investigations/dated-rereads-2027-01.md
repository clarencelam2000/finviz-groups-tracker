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
