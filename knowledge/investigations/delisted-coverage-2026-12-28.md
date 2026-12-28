# How complete is our price history? Form 25 filings against the defeatbeta file (DELISTED-CHECK, 2026-12-28)

**The prices are right; the list of companies isn't complete.** Almost every company that left an exchange before late 2024 is absent from the file, at every size. A higher market-cap floor cuts the
hole by about a third, it doesn't close it. The owner asked for the Form 25 check and the floor idea; the method is ours.

## What was checked

| Question | Answer |
|---|---|
| Are the prices right? | Yes. 59 of 60 random radar names loaded from Yahoo; over 10 years no close was more than 0.5% off and no day was missing. Both sides come from Yahoo, so this shows a faithful copy, not a second opinion. |
| Are delisted companies in it? | Only from late 2024. TWTR, ATVI, SIVB, FRC, CELG, XLNX, SPLK and PXD are absent; HES, DFS, WBA and JNPR are there. |
| Anything wrong inside it? | Reused symbols. ANSS runs to $374.30 on 2025-07-17, then continues at $15.22 on 2026-11-23 as another company. 19 of 4,282 liquid symbols have a hole of 45+ days, most of them this. The panel builder (`build_wide_panel.py`) doesn't split them. |

## Form 25 against company size

Form 25 is what an exchange or company files when a security leaves. 10,354 were filed from 2017 to 2026-12, but one also covers a single bond, a preferred share or an exchange move, so a company counts as gone
only when its own reports stop around the filing. Size = the June value of shares held by the public, from its 10-K.

| Size in June | Gone within a year, 2017–24 | Went bankrupt within a year | Missing from our file: 2018 | 2021 | 2023 |
|---|---|---|---|---|---|
| $1B+ | 3.5% | 0.06% | 30% | 21% | 14% |
| $5B+ | 2.2% | 0.04% | 19% | 12% | 8% |
| $10B+ | 1.6% | 0.06% | 16% | 9% | 6% |

- About 95% of the ones that left were bought (or moved to a new company number, such as Core Laboratories in 2023). Failures are few but come late: of the $1B+ companies in June 2021, 15 were bankrupt within three years, 3 of the $5B+ ones.
- **The owner's floor idea is right about each year and not enough over many.** 2% a year adds up to 19% of the 2018 list.
- **Which way it pushes our results isn't known.** Bought companies usually end on a jump, failed ones on a fall, and both are missing. The larger error, using today's stock list for past years, is what PR 737 fixes.
- PR 739 already ran the floors on market cap: the Top 30 edges hold or improve at $5B, early leaders lose about two thirds of their names. A higher dollar-volume floor hasn't been run.

## What would close it

Form 25 gives the names and dates, not the prices, and Yahoo answers "may be delisted" for these. Sharadar lists end-of-day prices back to December 1997 with delisted companies at $39 a month or $299 a year for full history,
personal use (https://sharadar.com/subscribe, read 2026-12-28 from search results, not signed up). Norgate and EODHD also sell delisted history. The Form 25 list is the answer key: before trusting any vendor, count how many of
`knowledge/delisted/gone.csv` it holds, with the last date near the filing. Raw vendor data can't go in this public repo; results can.

## Gaps

Banks that report to a bank regulator instead of the SEC (First Republic) and foreign companies filing 20-F have no size here. Public float is smaller than market cap. A few filers typed the wrong unit; values 20x their own median are dropped, single ones over $300B too.
"Bought" is read from merger filings, not checked by hand.

## Rerun

`scripts/delisted/`: `form25.py`, `public_float.py`, `submissions.py`, `coverage.py`, `price_check.py`, `ticker_reuse.py`, in that order with `OUT` set (about 8 minutes; needs `tickers.json` and `prices.parquet` from the Hugging Face dataset, see each
docstring; the last two need pyarrow). Output: `knowledge/delisted/coverage.csv`, `gone.csv`. Check figure: $5B+ in June 2018, 629 companies, 19.1% missing. No subagent work.
