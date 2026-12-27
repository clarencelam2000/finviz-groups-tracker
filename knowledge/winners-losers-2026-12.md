# Winners vs losers: what sets them apart in the reclaims and 21EMA undercuts (WINNERS-LOSERS, 2026-12-23)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Owner ask: "look at what makes winners vs losers within these new findings - any features that separate win vs loss? And
similarities between winners and differentiation vs losers? … I wonder if we can keep a long running features list."
The list is `knowledge/feature-library.md` + `scripts/feature_library.py`.

## Headline

1. **The strongest stock in its own industry wins more on the Top 30.** Highest RS score in its Finviz industry vs the rest,
   the app's exits: Top 30 21EMA U&R **+0.91R vs −0.17R**; off-list reclaims **+0.42R vs +0.11R**. It held on two sets it wasn't
   found on (off-list 21EMA U&R +0.94 vs +0.14R, luck 2%; ranks 31–50 +0.73 vs +0.11R, luck 17%).
2. **It isn't high RS under another name.** At the same RS rating the #1 stock still made +0.93R more on Top 30 U&Rs and +0.28R more on
   off-list reclaims. It holds in industries of 15+ stocks, with winners capped at 10R, and in ATR.
   **Against the same day's other trades** it holds on Top 30 U&Rs (+0.92 vs −0.23R) and off-list U&Rs (+0.94 vs +0.25R), **not on off-list
   reclaims (+0.44 vs +0.37R)** or ranks 31–50 (+0.17 vs +0.35R): there the gap is mostly about which days. So the app marks it on the
   Top 30 only, not on the reclaim card.
3. **Stocks that move with SPY did better on the Top 30, and only there.** Closest fifth +1.40R, least-linked −0.38R on 21EMA U&Rs. Nothing
   on off-list stocks (+0.05R gap) or ranks 31–50. Against the same day's other trades the gap shrinks to +0.60R (22% luck), so it may be about
   which days, not which stocks. Lab only.
4. **Picking a bundle of features blind didn't work.** Best features of earlier years, scored on the next year: off-list reclaims kept +0.13R
   vs +0.28R for the rest; all four reclaim tests kept the worse half. On Top 30 U&Rs it kept the better half, within luck (+0.44 vs
   +0.36R, 34%; 50-day exit +0.70 vs +0.28R, 14%). So no points score.

## Winners next to losers, off-list reclaims

Full table: `entries_exits/feature_split.md`. Big winner = 5R+, stopped = −0.8R or worse; medians.

| | Big winners | Stopped out |
|---|---|---|
| Stop width | 3.6% of price | 3.1% |
| ATR | 5.7% of price | 5.0% |
| Beat SPY on the entry day by | 2.8 points | 2.5 points |
| Correlation with SPY, 60 days | 0.41 | 0.38 |

**What looks the same on both sides** (a coin flip, 0.48–0.52): RS rating, dollar volume, volume on the entry day and the days before, how
deep the pullback was, how many closes it spent under the average, Chaikin money flow, sessions since it left the list. No single
feature sorts trades well: the widest is 0.56 on a scale where 0.50 is a coin flip.

## Method

- 165 features in 10 families, 18,991 trades: off-list reclaims 10,279, Top 30 reclaims 4,966, Top 30 21EMA U&Rs 3,746 (2018–26).
- Fifths cut inside each year. Gap = R/trade, top fifth minus bottom. Luck counts across all 165 features (20,000 shuffles, whole
  stretches of days slid, each feature against its own shuffles).
- **Pass rule, written before the run:** luck over all features ≤ 5%, same sign before 2022 and since, blind test beats taking every trade.
- By that rule `corr60` passes on Top 30 U&Rs (1–3%). `since_hi60` reaches 5% on off-list reclaims with the 50-day exit, but
  picking features blind loses on that set.
- Luck is counted inside one trade set and one exit. There are six such tables; nothing is corrected across them.
- `corr60` on Top 30 U&Rs, other readings: winners capped at 10R +0.26R (10% luck), 120 sessions +0.75R (11%), before 2022 +0.44R.
- **How #1-in-industry got here.** The library had the stock's rank inside its industry (`ind_leader`): same direction and own luck of 1–2%
  on all three sets, but 67–86% over all features. Asked as a yes/no question on fresh trades it held, so it was added as `ind_first`; that
  row reads 4.8% over all features on Top 30 U&Rs. The step came after the first tables were seen, so it rests on the fresh sets and
  the checks below.
- **Ties.** RS ratings stop at 99, so stocks can share the top rating. #1 = highest unrounded score (`theme_radar.rs_score`). Stocks that only
  tied with #1 made −0.12R on Top 30 U&Rs: they are not #1.

## Checks on #1 in its industry (`entries_exits/market_link.md`)

- Dose, Top 30 U&R: #1 +0.91, #2–3 −0.13, #4 or lower −0.24R. #1 leads on all six sets.
- Before 2022 / since: ahead in both on all six sets (off-list U&R +0.28 / +1.16; ranks 31–50 +0.14 / +1.01).
- Years ahead: 7/9 Top 30 U&R, 6/9 off-list U&R, 6/9 off-list reclaims, 3/9 ranks 31–50.
- 5R+ share: 6.2% vs 4.4% on Top 30 U&Rs; 5.5% vs 3.9% on off-list reclaims.
- Other entries: prior low / 9EMA / 50-day U&R +0.71 vs −0.07R; prior-day-high break +0.27 vs −0.08R.

## Two errors caught on the way

- **Share price was hindsight.** Yahoo divides old prices by later splits. "Cheapest fifth" looked like the best feature of all
  (−0.79R gap); with the price that was on the screen it is −0.47R and fails before/since. Older docs with a price result carry a note.
- **2,000 shuffles couldn't pass anything.** With 164 features the lowest possible luck was about 8%. Now 20,000. Caught by a planted-signal test.

## Limits

- "#1 vs the rest" leaves out trades whose industry has under 5 stocks with prices (1,391 off-list, 515 Top 30 U&R).
- The adjusted-price gap (−0.79R) and the 2,000-shuffle floor come from earlier runs of the same scripts, before the fix.
- Industries are today's Finviz lists and today's listed stocks: a failed industry leader that delisted is missing, which flatters #1.
- 44% of trades have no theme reading. No fundamentals, earnings dates, float or news (library § Ideas).
- The three sets share dates; the Top 30 sets share stocks. Off-list trades share no stock-day with them.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| The #1 RS stock of its industry does better | +0.91 vs −0.17R (Top 30 21EMA U&R); +0.42 vs +0.11R (off-list reclaims) | Passed: same day's others on both 21EMA U&R sets, same RS rating, 15+ stock industries, capped, ATR, before / since. Failed: same day's others on off-list reclaims and ranks 31–50. Not run: industry lists as they stood then | App: marked on Top 30 rows in Picks (RECLAIM-CARD); not on the reclaim card; Lab | 2026-12-23, chat |
| Top 30 stocks that move with SPY do better | +1.40 vs −0.38R (Top 30 21EMA U&R) | Passed: luck over all features, every Top 30 entry. Failed: both fresh sets, the same day's others (22% luck), winners capped (10%), 120 sessions (11%) | Lab | 2026-12-23, chat |
| QQQ stretched above its 21EMA | Top 30 reclaims −0.35R in the most stretched fifth vs +0.82R in the least | Same direction as the Billboard's QQQ overbought sign. Failed: luck over all features | Lab doc only; the Billboard already shows the tested sign | 2026-12-23, chat |
| A points score from many features | +0.13R kept vs +0.28R left out (off-list reclaims) | Failed: kept the worse half on all four reclaim tests; on U&Rs the better half, within luck (34%, 14%) | Nothing to show | 2026-12-23, chat |
| Cheap share price | Later splits made winners look cheap: −0.79R gap, −0.47R once undone | Failed: before / since | Notes in the older docs | 2026-12-23, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --cache /tmp/bars10y --out /tmp/ee/top30            # and --top 50 --out /tmp/ee/top50
python3 scripts/analyze_feature_split.py read   --cache /tmp/bars10y --out /tmp/ee/top30           # ~50 s
python3 scripts/analyze_feature_split.py report --out /tmp/ee/top30 --md knowledge/entries_exits/feature_split.md --log   # ~45 s
python3 scripts/analyze_market_link.py --cache /tmp/bars10y --out /tmp/ee/top30 --md knowledge/entries_exits/market_link.md   # ~50 s
```

Check figure: Top 30 21EMA U&R, #1 in its industry **+0.91R on 1,640 trades**, the rest −0.17R on 1,591. No subagent work.
