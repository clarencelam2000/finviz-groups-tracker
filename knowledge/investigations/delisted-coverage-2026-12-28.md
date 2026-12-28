# How complete is our price history? Form 25 filings against the defeatbeta file (DELISTED-CHECK, 2026-12-28)

**Prices for live names match Yahoo; the list of companies isn't complete.** Most companies that left an exchange before late 2024 have no bars in the file, at every size. Of the $1B+ companies of June 2018, 21% have none;
at $5B+, 12%. The gap is nearly closed from 2024 on. The owner asked for the Form 25 check and the floor idea; the method is ours.

## What was checked

| Question | Answer |
|---|---|
| Are the prices right? | For live names, yes. 60 random radar names (59 loaded on the first run, all 60 on the reviewer's): over 10 years no close was more than 0.5% off and no day was missing. Both sides come from Yahoo, so this shows a faithful copy, not a second opinion, and it says nothing about departed names. |
| Are delisted companies in it? | Only from late 2024. TWTR, ATVI, SIVB, FRC, CELG, XLNX, SPLK and PXD are absent; HES, DFS, WBA and JNPR are there. |
| Anything wrong inside it? | Reused symbols. ANSS runs to $374.30 on 2025-07-17, then continues at $15.22 on 2026-11-23 as another company. 19 of 4,282 liquid symbols have a hole of 45+ days, most of them this. The panel builder (`build_wide_panel.py`) doesn't split them. |

## Form 25 against company size

The full list is saved: `knowledge/delisted/form25.csv.gz`, 21,294 filings from 2003 to 2026-12, one row per filing and company (filed, form, company number, name, filing number). SEC's search has none before 2003. The sizes below start in 2017.

Form 25 is what an exchange or company files when a security leaves. 10,354 were filed from 2017 to 2026-12, but one also covers a single bond, a preferred share or an exchange move, so a company counts as gone
only when its own reports stop around the filing and its symbol doesn't trade on. Size = the value of shares held by the public that it reports once a year. "No bars" = none of the company's symbols (from its filings, and from its report file names, such as `hes-20241231.htm`) has bars from that June.

| Size | Gone within a year, 2017–24 | Went bankrupt within a year | No bars in our file: 2018 | 2021 | 2023 |
|---|---|---|---|---|---|
| $1B+ | 3.1% | 0.03% | 21% | 11% | 4% |
| $5B+ | 2.0% | 0.02% | 12% | 6% | 2% |
| $10B+ | 1.4% | 0.02% | 11% | 4% | 2% |

- About 98% of the ones that left were bought. Failures are few and come late: of the $1B+ companies of June 2021, 12 were bankrupt within three years, 2 of the $5B+ ones.
- **The owner's floor idea holds: $5B cuts the hole by about 40%.** It doesn't close it for the early years, because 2% leave every year and those add up.
- **Which way it pushes our results isn't known.** Bought companies usually end on a jump, failed ones on a fall, and both are missing. The larger error, using today's stock list for past years, is what PR 737 fixes.
- PR 739 already ran the floors on market cap: the Top 30 edges hold or improve at $5B, early leaders lose about two thirds of their names. A higher dollar-volume floor hasn't been run.

## What would close it

Form 25 gives the names and dates, not the prices, and Yahoo answers "may be delisted" for these. Sharadar lists end-of-day prices back to December 1997 with delisted companies at $39 a month or $299 a year for full history,
personal use (https://sharadar.com/subscribe, read 2026-12-28 from search results, not signed up). Norgate and EODHD also sell delisted history. The Form 25 list is the answer key: before trusting any vendor, count how many of
`knowledge/delisted/gone.csv` it holds, with the last date near the filing. Raw vendor data can't go in this public repo; results can.

## Gaps

- Banks that report to a bank regulator instead of the SEC (First Republic) and foreign companies filing 20-F have no size here. Public float is smaller than market cap.
- Wrong units: a size over 100 times the most assets a company ever reported is dropped. A few smaller ones stay (Vintage Wine Estates at $35B, Cypress Environmental at $18B).
- Tickers in report file names start around 2019, so a few companies that changed both number and symbol (Praxair to Linde) count as missing. Publix never traded on an exchange and counts too. The 2018 figures are a little high for it.
- "Bought" is read from merger filings, not checked one by one.

The first version compared company numbers with a ticker list instead of the price bars and read 30% / 19% / 16% for 2018. The PR's reviewer caught it.

## Rerun

Put `prices.parquet` (`stock_prices`) and `filings.parquet` (`stock_sec_filing`) from the Hugging Face dataset `defeatbeta/yahoo-finance-data`, `data/US`, in `$OUT`; needs pyarrow. Then from `scripts/delisted/`, in order: `form25.py`, `public_float.py`,
`submissions.py`, `coverage.py`, `price_check.py`, `ticker_reuse.py` (about 10 minutes). Output: `coverage.csv`, `gone.csv`, `form25.csv.gz`, saved in `knowledge/delisted/`. Check figure: $5B+ in June 2018, 765 companies, 12.2% with no bars. One subagent (Sonnet) reviewed the PR and hand-mapped the 2018 $5B+ list to about 11.8%.
