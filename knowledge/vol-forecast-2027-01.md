# Forecasting a stock's next-month volatility: our own model vs TimesFM vs ATR (VOL-FORECAST, 2027-01-01, audited 2027-01-02)

**Short answer.** To rank stocks by how much they will move over the next 20 sessions, **the plain 60-day ATR% is as good as anything
we built or borrowed.** On 2,153 US stocks, weekly, 2024–26, its rank correlation with the next month's realized volatility was **0.720**.
Our own 4.8M-parameter transformer, trained from scratch on 2008–22, scored 0.705–0.714 over four runs; 60-day ADR% 0.716; a fitted
HAR blend 0.695. Adding our model to ATR lifted it to 0.730 (ahead in 75% of weeks): real, but small. TimesFM 2.5, Google's
pretrained forecaster, used zero-shot on 147 large US stocks: its forecast band ranked next-month vol at 0.629 (0.56–0.71 every
year 2018–26, ahead of 20-day vol every year), its forecast of the size of daily moves at 0.664; it did not rank next-month
returns (rank IC about 0 at 5, 10 and 20 sessions).

**On his Top 30 trades (rules audit 2027-01-02)** the most volatile fifth by 60-day ATR% (cut on the prior year's trades) made
**+0.76R a trade** against −0.16 to +0.20R for the other four fifths, ahead in both halves (+0.92 / +0.59R) and positive in 6 of 9 years. It is
not a steady climb: the calmest fifth made +0.20R, and +0.56R in 2022–26, nearly level with the top. Survivorship flatters the most volatile
names most (rule 20), so it stays in the Lab until the dated panel rerun (sprint DATED-PANEL-ALL).

What it is for: the stop sits in ATR, so next month's ATR is next month's stop width and position size. The finding is that the
ATR% the app already has is the right number to size from; no model is needed.

## The case for each finding (ours)

1. **60-day ATR% is the vol forecast to use.** Volatility clusters and decays slowly, so the recent level is the best guess; 60 days
   is long enough to average out one news day and short enough to follow a regime. Window length mattered more than formula:
   60-day ATR, ADR, Parkinson and Garman–Klass all scored 0.706–0.720; their 14- and 20-day versions about 0.66.
2. **A learned model adds a little on top (+0.010 IC).** It sees gaps, ranges and volume shifts together. Too small to change a stop.
3. **TimesFM forecasts vol, not direction.** A forecaster trained on many series learns how wide the path is, which is vol
   clustering again; a price series' direction over weeks is close to noise. The repo's TimesFM studies (round 1, round 2,
   `timesfm-dated-2026-12.md`) tested TimesFM reads as entry features in managed R and found no usable entry edge; this study adds
   only the volatility ranking.

## Data

- **Own-model panel:** US common stocks listed today (nasdaqtrader `nasdaqlisted.txt` and `otherlisted.txt`, no ETFs, test issues,
  warrants, rights, units, preferreds, depositary receipts, notes, trusts or funds; alphabetic tickers up to 5 letters), Yahoo daily
  OHLCV via yfinance `auto_adjust=True`, 2008-01-01 to 2026-12-31, pulled 2027-01-01 on a Colab VM. Kept with 1,000+ bars, last-500-day
  median dollar volume $5M+ and last close $3+: **2,153 stocks, 8,347,046 rows**. Frozen copy `us_daily_ohlcv_2008_2026.parquet`,
  sha256 `0c21d48a8178be64…` (same file as the entry-risk panel; not committed: raw Yahoo data, public repo).
- **TimesFM universe:** 147 large US stocks hand-picked by us (the `TICK` list in `scripts/vol_forecast/timesfm_study.py`, 162 tickers) plus 15 ETFs
  (SPY, QQQ, IWM, SMH and the 11 sector SPDRs XLB, XLC, XLE, XLF, XLI, XLK, XLP, XLRE, XLU, XLV, XLY), left out of every eval. Prices: yfinance
  daily `auto_adjust=True` closes. Prices from 2012; forecasts every 5th session from 2018-01-02 to 2026-12-30:
  72,751 rows, frozen `rows.parquet` sha256 `c076353c5fa290c3…`, prices `5b9d01bde39db93e…`.
- **Top 30 trades** for the feature read: `knowledge/entries_exits/top30_trades.csv.gz` (in the repo).

## Definitions

- **Target:** `fvol20`, the standard deviation (population, ddof 0) of the 20 daily log returns from t→t+1 through t+19→t+20. Realized, never clipped in evals.
- **Score:** each week, Spearman rank correlation across stocks between the forecast and `fvol20` (weeks with 30+ stocks); mean over weeks.
  Differences tested on the weekly series (Newey–West, lag 6; a footnote per rule 4), and the share of weeks one forecast beats another.
- **Forecasts:** 20- and 60-day close-to-close vol; EWMA; Parkinson and Garman–Klass over 20 and 60 days; ATR% and ADR% over 14, 20 and 60
  days (ATR = simple mean of true range, ÷ close); HAR ridge (log vol over 5, 20, 60 and 252 days plus the range estimators, fit on
  2008–22); our model; TimesFM band (q90 − q10 of the 20-day forecast path ÷ price) and TimesFM on the absolute daily return series.
- **Our model:** causal transformer, width 256, 8 heads, 6 layers (also 10 layers, and a looped 6 with the middle layers reused 10
  times in all), context 256 sessions, 5 inputs a day (return, gap and range each ÷ 60-day vol, log volume vs its 60-day mean, log
  60-day vol standardized on pre-2023), 2 targets (20-day return ÷ (60-day vol × √20), and log(next-20 vol ÷ 60-day vol)), Huber loss,
  AdamW lr 3e-4, cosine decay, 300 warm-up steps, weight decay 0.05, batch 64, 6,000 steps, fp16. Train on windows closing before
  2023, validate 2023, test 2024–26. 4,806,658 parameters (10-layer 7,965,698). About 437 s a run on one T4.
- **TimesFM:** `google/timesfm-2.5-200m-pytorch`, timesfm 3.0.2, context 512, horizon 20, zero-shot, on log closes.

## What was run, and results (all variants)

| Forecast (2024–26, 2,153 stocks, weekly) | Rank IC with next-20 vol |
|---|---|
| 60-day ATR% | **0.720** |
| 60-day ADR% | 0.716 |
| Our model + 60-day ATR% (rank sum) | 0.730, ahead of ATR in 75% of weeks |
| Our model, 6 layers, four runs (seed 0, 1, 2, 3) | 0.7095, 0.7051, 0.7085, 0.7141 |
| Our model, 10 layers / looped | 0.7051 / 0.7015 |
| Garman–Klass 60 / Parkinson 60 | 0.707 / 0.706 |
| HAR blend | 0.695 (our model + HAR 0.719) |
| 60-day close vol | 0.660 |
| 14- or 20-day ATR / ADR / vol | about 0.57–0.67 |

| TimesFM universe (147 stocks, 2018–26) | Rank IC with next-20 vol | 2024+ |
|---|---|---|
| TimesFM on absolute daily returns | 0.664 | 0.686 |
| TimesFM on absolute returns + 60-day vol | 0.680, ahead of 60-day vol in 90% of weeks | |
| 60-day vol | 0.647 | 0.654 |
| TimesFM band | 0.629 (by year 0.56–0.71; 2018–21 0.60, 2022–26 0.65) | 0.641 |
| EWMA | 0.612 | 0.615 |
| 20-day vol | 0.563 (by year 0.47–0.66) | 0.564 |

TimesFM on direction (same rows): rank IC of its return forecast with the next 5 / 10 / 20 sessions' return −0.009 / −0.001 / +0.001;
its sign matched the 20-day move 50.6% of the time against 55.9% of stocks up; the 12-1 month momentum and 5-day reversal baselines
scored +0.013 to +0.028. Not a "no edge" verdict on TimesFM (rule 16): the dated TimesFM study tested its reads as entry features.

**On his Top 30 trades** (`scripts/rules_audit/top30_rereads.py`, 29,234 trades with ATR% at the prior close, app exits; fifths cut at the
prior calendar year's quintiles of the same measure, 2018 on its own, so each bucket holds a different number of trades): Q1 +0.20R (4,910),
Q2 −0.16 (5,540), Q3 −0.15 (5,566), Q4 −0.01 (5,648), Q5 +0.76 (7,570). By half, Q1 −0.40 / +0.56, Q5 +0.92 / +0.59. Prior-day-high breaks
Q5 +0.61R, positive 6 of 9 years. The top fifth's line (the prior year's 80th percentile) was 4.2% of price for 2018, then 4.6% to 7.2% (cuts in the JSON by year). A related read: calm names (ATR ≤ 4%) beat
bigger movers inside the gap trade's checks (`gap-trend-width-2026-12.md`).

## Assumptions and choices (ours, not his)

- The universe rules, the 147-stock list, the 20-session horizon, weekly scoring and rank IC as the yardstick are ours.
- Ranking across stocks was the question; whether a forecast gets the level right over time (calibration) was not scored.
- Today's listed stocks only (rule 20): the stocks that later failed, and their vol, are missing.
- Our model's seed runs used the training script as committed (`own_model_train.py`; the first run's version is `own_model_train_v1.py`).

## Gaps

- Our model's test predictions (`preds_plain6.parquet`) were lost with the Colab VM; 0.730 for the combination and ATR's 0.720 are printed
  results of `combo_atr.py` / `adr_check.py`, reproducible only by retraining (one T4 run, about 7 minutes; a GPU run in this channel waits
  for a plan the owner has read).
- No dated panel (sprint DATED-PANEL-ALL). No level-calibration score. No test of sizing from a forecast in R.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| 60-day ATR% ranks next month's volatility as well as any model | 0.720 vs our model 0.705–0.714, 20-day vol ~0.57 | Passed: four seeds, two model sizes, 2023 and 2024–26. Not run: by-year IC on the 2,153 panel, dated panel | Nowhere new: the app already sizes from ATR. Findings index only | 2027-01-01, chat |
| Our model adds a little to ATR | 0.730 vs 0.720, ahead in 75% of weeks | Passed: test years. Not run: reproducible copy (predictions lost) | Nowhere (too small to change a stop) | 2027-01-01, chat |
| TimesFM ranks volatility every year, not returns | band 0.56–0.71 by year vs 20-day vol 0.47–0.66; return IC about 0 | Passed: 9 of 9 years, both halves | Lab only | 2027-01-01, chat |
| The most volatile fifth of Top 30 trades made the most | +0.76R vs −0.16 to +0.20R for the other fifths; 2018–21 +0.92, 2022–26 +0.59 | Passed: both halves, 6 of 9 years. Failed: not a steady climb (the calmest fifth +0.56R in 2022–26). Not run: dated panel | Lab only until the dated-panel rerun (sprint DATED-PANEL-ALL) | not yet |

## Surface check

| Question | Answer |
|---|---|
| Evident on Today? | Not needed: ATR% is already on charts and Picks, and that is the number this study backs |
| Pitched, with names and prices? | No new finding to pitch |
| Better or earlier? | No change: the size decision already uses ATR |
| Where the stock is? | ATR% shows on Lookup and Picks today |
| Lives on? | This doc, `scripts/vol_forecast/`, `knowledge/vol_forecast/` results |
| Delight? | None built; the study's value is ruling out a model |

## Who ran what

Claude (Opus 5.5) in the Google AI Pro channel, 2027-01-01, on the owner's Colab T4 (about 1 compute unit for all training); plan and
code reviewed by the Antigravity CLI (Gemini Neon) before the GPU runs; audit and Top 30 reread 2027-01-02. A fresh replication reviewer rebuilt the TimesFM band's 0.6288 from this doc alone; the ETF count and the target's ddof were added after it.

## Rerun

Colab, one T4, in order (scripts copied here as run; paths `/content/...`):
```bash
python scripts/vol_forecast/timesfm_study.py        # TimesFM forecasts, 147 stocks: rows.parquet, summary.json (~1 h)
python scripts/vol_forecast/vol_followup.py && python scripts/vol_forecast/vol_direct.py
python scripts/vol_forecast/own_model_data.py       # the 2,153-stock panel (~20 min of Yahoo downloads)
python scripts/vol_forecast/own_model_train.py '{"name":"plain6","layers":6}'   # also seeds 1-3, layers 10, loop [2,4,3]
python scripts/vol_forecast/baselines.py && python scripts/vol_forecast/adr_check.py && python scripts/vol_forecast/combo_atr.py
PYTHONPATH=scripts python3 scripts/rules_audit/top30_rereads.py   # the Top 30 feature read (section D)
```
Check figures: `knowledge/vol_forecast/res_plain6.json` test `vol_IC_own` 0.7095; `vol_followup.json` pband20 0.6288;
`knowledge/rules_audit/top30_rereads.json` D.all.Q5.mean 0.7608.
