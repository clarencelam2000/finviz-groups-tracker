# When an RS leader is done: tops, breaks and confirmations (LEADER-TOPS, 2026-12-24)

Research only. Nothing here changes the app. The study ran in the quant-2 channel on 2026-12-23/24 (owner ask: signs that a
top RS leader has topped, will stop leading or has stopped leading; own lists too; 300+ features; hill climb; surprise him).
Its code and report lived only in that channel's folder and a claude.ai page ("When an RS leader is done"); the
FINDINGS-AUDIT (2026-12-24) copied the code into `scripts/leader_tops/`, reran it from scratch on the frozen bar cache, and
wrote this doc. Every definition, threshold and label below is **ours**, not the owner's. The long-only flip of this study
is `knowledge/leader-greens-2026-12.md`; its four green flags are this study's four red flags, reversed.

## Headline

1. **Before the break, nothing we built works.** A 324-feature walk-forward model on current leader-days scored AUC
   0.46–0.58 by year for "−20% before +20%" (0.50 is a coin flip). The classic topping signs (bearish reversals, key
   reversals at a 52-week high, RSI / MACD divergences, upper wicks, weekly reversals, RSI over 80, climax runs, first close
   under the 21EMA) moved the odds of a 20% drop first by 0.87x to 1.09x on 18,240 leader-days, in both halves. They are on
   40–57% of all leader-days, which is why they seem to be at every top.
2. **At the first 15% break, a heavy-volume break is the one flag that held everywhere.** Break-day volume 2x+ its 50-day
   average: final top 42% vs 24% (2017–20 breaks), 41% vs 31% (2022–25). On the app's Top 30 list replica 42% vs 21% and
   41% vs 31%; Top 20 46% vs 25% and 41% vs 31%. A dose curve in both periods (under 1x 24% / 30% … 3x+ 52% / 45%), 7 of
   8 years 2018–25 (2023 a tie), and it isn't only gap-downs.
3. **The four-flag break card weakened out of sample.** Thin cushion (≤ 10% above the 200-day), faded trend (6-month
   return < 30%), heavy break, weak group (10 most-correlated peers' median RS < 75): 14% final with no flags vs 46% with
   3+ on 2017–20 breaks, but only 30% vs 39% on 2022–25 (AUC 0.65 → 0.54). Weak group stopped working (34% either way).
   A train-only search over 12,435 combinations gave 36–42% vs 30–33% out of sample: real but modest.
4. **The best "it has topped" confirmation is a failed retest of the 50-day** (5+ closes under it, the high reaches it,
   the close stays under): +14.3 and +13.9 points above plain drawdown at the same depth in the two periods. It is still
   wrong about half the time (fires in 52% of pullbacks that went on to new highs), and by then a final top is down a
   median 24%. Heavy-volume break, then a failed retest: final 67% (2017–21 peaks, 124) and 52% (2022+, 105) vs 51% / 44%.
5. **For a holder, selling only heavy-volume breaks is the cheapest exit.** It sold about 28% of breaks, cost 5 to 9
   points of mean one-year return against holding, and halved the median worst drop while held (−30% / −24% to −14% /
   −15%). Every exit traded average return for a smaller drop; holding had the best mean (+23% / +25%, median +5%).
6. **Whole-group tops are a blind spot.** MU, SNDK and HPE scored 0 on the card at their 2026 breaks (far above the 200-day,
   groups still strong) and fell 34–68%. Group readings from the app's industry and theme lists didn't separate final tops
   from pullbacks (best AUC 0.42 / 0.46). Low-confidence lead: from 80%+ above the 200-day, more of the theme breaking 15%
   in the same 10 days went with final tops (52% vs 20% 2022–25, 62 breaks).
7. **RS rank is the latest signal of all**: under 70 a median ~52 days after a final top, already −30%.

## Data, universe, labels

| Item | Definition (ours) |
|---|---|
| Bars | Frozen 10-year Yahoo chart cache (claude-is-my-quant channel folder, `stockbee/cache/bars10y.tar.gz`; 2,308 symbols, adjusted OHLCV, 2016-12-21 → 2026-12-18). `load.py` adjusts OHLC by adjclose/close. |
| RS | 0.4 / 0.2 / 0.2 / 0.2 on 3 / 6 / 9 / 12-month returns, percentile among stocks with $5M+ 50-day $ volume. Not the app's formula (the Top 30 check uses the app's 2/1/1/1). |
| Leader | RS ≥ 95, $20M+ 50-day $ volume, close within 15% of the 252-day high (no price floor: split-adjusted prices leak splits). |
| Break | First close 15% under the running peak close, leader within 21 days of the peak, within 252 days of it. |
| Outcome | Final: no new high within 252 sessions of the break and a fall to 65% of the peak or lower. Pullback ("recovered"): new high within 252 and no close under 70%. Mixed: neither. Open: less than 252 sessions after the break. 2,059 episodes: 810 pullbacks, 441 final, 400 mixed, 408 open. |
| Splits | Train 2017–20 (breaks) / Dec 2017–Jun 2021 (leader-days); test 2022+; 6–12 month gaps. Walk-forward by year with the same gaps. |
| Peers | 10 stocks with the highest correlation of daily returns over the prior 126 days. |
| App lists | Top 30 / Top 20 replica: app RS 2/1/1/1, $15M+/day for the $2B floor, within 20% of the 52-week high, above the 50-day, prior day's RS. |
| Survivorship | Today's listed names only; final-top rates likely understated. |

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Heavy-volume 15% break on a leader | Final 41% vs 31% (2022–25), 42% vs 24% (2017–20) | Passed: halves, dose curve both periods, 7 of 8 years, both app lists, not only gaps. Not run: a luck test on R (it is an outcome rate, not R) | Leader health card (red flag beside the green ones), being built in thread "Build on the leader green-flag study" | 2026-12-24, quant-2 chat |
| Four-flag break card | 30% vs 39% out of sample (14% vs 46% in sample) | Failed: out of sample spread small; weak-group flag failed | Its flags feed the green-flag card; the card itself not shown as a score | 2026-12-24 |
| Classic topping candles and divergences | Lift 0.87x to 1.09x | Failed: both halves flat, 18,240 leader-days | Nowhere; worth saying when a chip shows one (FACT-AUDIT) | 2026-12-24 |
| Failed 50-day retest after the peak | +14 points above plain drawdown, both periods | Passed: both periods, depth-matched. Weak: wrong in ~52% of pullbacks; fires late (−24%) | Candidate for the health card's "since the break" line and for Positions on a held name; tracked in issue #716 (FINDINGS-SURFACE) | 2026-12-24 |
| Heavy break then failed retest | Final 67% / 52% vs 51% / 44% | Passed: both periods. Not run: luck test | Same as above | 2026-12-24 |
| Sell only heavy-volume breaks (holder) | −5 / −9 points mean vs holding, median drop halved | Both periods agree; the account column is per position, not a portfolio | Lab; Positions marker is an owner call (exit rules are his) | 2026-12-24 |
| Extension 150%+ above the 200-day | Lagged SPY a median 15% over 3 months, but best gain also 40%+ | Both periods | Lab: extension predicts a wild path, not the end | 2026-12-24 |
| Group-wide break readings | AUC 0.42 / 0.46 at best | Failed | Nowhere | 2026-12-24 |
| Theme breaking together from 80%+ extension | 52% vs 20% final (2022–25, 62 breaks) | Not run: enough cases; would have misfired on MU's May and June 2026 pullbacks | Lab only, sprint row in FINDINGS-SURFACE | 2026-12-24 |

## Rerun

From the repo root (needs pandas, pyarrow, scikit-learn, lightgbm; ~10 minutes on 4 cores):

```bash
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp   # frozen copy (claude-is-my-quant channel folder; sha256 in knowledge/findings-index.md § Data) -> /tmp/bars10y
# no channel folder: python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out /tmp/momrank --prefetch   # refetch from Yahoo: close, not byte-identical
S=scripts/leader_tops; P=/tmp/lt/panel; D=/tmp/lt/data; R=/tmp/lt/results; mkdir -p $D $R
python3 -I $S/load.py /tmp/bars10y $P                              # panels + etfs.txt
python3 -I $S/features.py $P $D/rows.parquet                       # 324 features, 72,282 rows, episodes.csv (~3 min)
python3 -I $S/timeline.py $P $D/episodes.csv $R
python3 -I $S/scorecard.py $D/rows.parquet $D/episodes.csv $R/timeline_events.csv $R
python3 -I $S/top30.py $P $D/episodes.csv $R/break_card.csv $R
python3 -I $S/exits.py $P $D/episodes.csv $D/rows.parquet $R
python3 -I $S/folklore.py $D/rows.parquet $R
python3 -I $S/breaks.py $D/rows.parquet $D/episodes.csv $R
python3 -I $S/cluster.py $D/episodes.csv $D/rows.parquet $R
python3 -I $S/groups.py $P data/themes $D/rows.parquet $D/episodes.csv $R
python3 -I $S/sensitivity.py $P $D/leader_panel.parquet $R
python3 -I $S/analyze.py $D/rows.parquet $R/analyze
python3 -I $S/early_gbm.py $D/rows.parquet $R                      # crashes on its 4th label; see Gaps
python3 -I $S/timeline_depth.py $R                                 # see Gaps: needs R/../data/episodes.csv
```

**Check figures (rerun 2026-12-24, all match the original report):** episodes 2,059 (810 / 441 / 400 / 408); card
2017–20 by flag count 0 / 1 / 2 / 3+ final 13.7% / 30.2% / 28.6% / 46.2%, 2022–25 30.0% / 32.3% / 36.1% / 38.7%; heavy
break 42.2% vs 24.3% and 41.4% vs 30.9%; Top 30 card AUC 0.620 / 0.547, Top 20 0.628 / 0.516; break-day model mean
walk-forward AUC 0.563. Outputs of the rerun are in `knowledge/leader_tops/results/` (small files) and
`knowledge/leader_tops/episodes.csv`.

## Gaps and low-confidence items (ours, FINDINGS-AUDIT)

- **`timeline_vs_depth_halves.csv`** (the "+14 points in both periods" table) was made by a script that was not saved.
  The committed copy in `knowledge/leader_tops/results/` is the original file. `timeline_depth.py` computes only the pooled
  version, and it weights pullbacks by a typed-in 975 where the run has 810, so its pooled +6.9 points for the failed
  retest is off. Rebuilding the halves script is a sprint row (LEADER-TOPS-HALVES).
- `early_gbm.py` crashes on `y_rs_lost63` (NaN labels near the end); the original run crashed at the same place, so the
  report used the first three labels only. Output: `knowledge/leader_tops/results/early_gbm_output.txt`.
- `groups.py` used `data/themes/*_members.json` as of 2026-12-18; the rerun used the 2026-12-24 lists, so group numbers
  can differ a little. Pin the old lists with `git show <commit>:data/themes/industry_members.json`.
- `scan_today.py` (the Dec 23 "today's list") needs a fresh yfinance frame; the script that built it was not saved.
- The report page builder (`build_report.py`, `report_body.html`, `report.css`) stays in the quant-2 folder; it only lays
  out the result files above.
- `load.py` now writes `etfs.txt`; the original pipeline needed it made by hand.

**Who ran what.** Original study: the quant-2 thread session (Claude, default effort), with one reviewer subagent that
checked the code for look-ahead (none found; two small bugs fixed before the report). FINDINGS-AUDIT: the main session
copied the code, reran it end to end, and wrote this doc.
