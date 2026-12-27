# Rested-leg label: what separates its winners from its losers (STOCKBEE-RESTED-LEG, 2026-12-20)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Research only. Nothing here goes into app copy as a verdict (root CLAUDE.md § The app shows facts).
Code: `scripts/analyze_rested_leg_features.py` (features, winners vs losers, fifths, hill climb,
walk-forward, simple cuts), `scripts/rested_leg_examples.py` (the owner's per-year examples page).
Outputs: `knowledge/rested_leg/rl_out.txt`, `rl_results.json`, `examples_out.txt`. Parent study:
`knowledge/stockbee-momentum-rank-2026-12.md` § 5 (the label).

Follow-up (same day): `knowledge/rested-leg-robustness-2026-12.md` puts these findings and Gemini's
addendum through cuts other than the two halves, picks thresholds walk-forward, and has the full
replication recipe. Read it before relying on any number here.

Owner ask (2026-12-20): bifurcate the rested-leg label's winners and losers, build a wide feature matrix
(RS, market, industry and theme strength, moving averages, tightness to the MAs, tightness in ATR) and
hill-climb to make the label better, using cached data.

> **Price rows are hindsight (found 2026-12-23):** Yahoo divides old prices by later splits, so later winners look cheap. Don't quote them; see `feature-library.md` § Traps.

## Headline

**1. A greedy hill climb over 76 features (105 with the addendum's) fits noise.** In sample it lifts Top 20 RS label trades from
+3.27R to +12.94R (120 trades, four thresholds: price ≤ $16.41, 6-month gain ≥ 94%, up days ≥ 4 of 10,
template 8/8). Run walk-forward (each test year's rule climbed on the earlier years only), the climbed
rules made **−0.43R over 186 trades vs +1.69R for the plain label** in the same years (2021–2026); the
label over every RS rank: −0.29R vs +0.78R. The label has 38 10R+ trades in Top 20 RS, in 21 stocks, and
AXTI, NIO and RIOT carry most of the R, and a climb over that many features finds whatever those few shared.

**2. One feature holds up: volume drying up during the rest.** Prior-close 3-day average volume ≤ 0.7×
its 50-day average, inside label & Top 20 RS: **+7.89R over 114 trades vs +1.98R for the rest of the
label**, both halves (+6.81 / +9.22), 7 of 9 years, and +2.35R vs +0.77R with AXTI, NIO and RIOT taken out.
It is a dose curve (≤ 0.5 +15.5R on 31, ≤ 0.6 +8.7R, ≤ 0.8 +4.8R) and it beats the plain label in every
year 2021–2026 (small yearly counts: 3–24 trades). It does nothing outside the label: Top 20 RS without
the label, 5-day / 50-day volume ≤ 0.7: +0.36R. So it is a fact about the flag, not about the stock: a
rest on light volume, as in O'Neil's and Bonde's flags.

**3. The tape matters, as before.** Label & Top 20 RS with QQQ above its 200-day: +3.57R (477); below:
+0.04R (45). Volume dry-up and QQQ above its 200-day: +8.29R (107), halves +6.94 / +10.16.

**4. The label does not work every year.** Per year in Top 20 RS (U&R, 50SMA exit), labelled vs other
trades: 2024 +0.66R (77) vs +1.02R (500); 2025 +6.03R (104) vs +0.94R (542); 2026 +0.61R (92) vs
−0.55R (702). By the close 20 sessions after the first label day: 2024 mean +18.5% but median +1.8%;
2025 +9.6% / +0.9%; 2026 +11.3% / +8.2% (control, every Top 20 RS name-day: +7.0 / +2.4, +4.9 / +0.8,
+0.8 / −2.5). The average is a few big runs; the typical setup is close to the list.

## Data and definitions

- Label (row 111): at the prior close, in the ledger gate, 40-day high ≥ 1.9× 40-day low, ≥ 3 sessions
  since the 10-day high, no single day ≥ 60% of the 40-day log move. Taken here over every gated name
  (1,075 trades, 2018-07 to 2026-12) so RS rank can be a feature; Top 20 RS is RS rank ≤ 20 (522 trades,
  matches ledger row 111 exactly).
- Trades: the ledger's (any U&R, EMA9 & EMA21 rising, stop ≤ 1 ATR, exit close < 50SMA, 0.02 ATR a side,
  re-entries count). Every feature read at the prior close.
- Features (76): stock (RS, RS rank, RS 20-day change, 1/3/6-month returns, leg size, length and speed,
  rest, depth, tightness over 3/5/10 sessions in ATR, range, volume 3/5/10-day vs 50-day, ATR %, ADR,
  distance to EMA9/10/21, SMA50/200 in ATR and %, MA slopes, SMA50/SMA200, 52-week high distance, template
  count, $ volume, price, C/SMA20/40/120 and ranks, gap and spike reads), industry (median-member basket
  1w/1m/3m returns, their rank among industries, share of members above the 50SMA, Picks v6 proxy
  selection), best theme (same), market (SPY/QQQ above EMA21/SMA50/SMA200, stage 2, 1-month return,
  distance to SMA50, universe breadth above SMA50/SMA200 and its 10-day change, the owner's market states),
  trade (setup type, stop in ATR and %).
- Winner = 10R+; loser = stopped out at about −1R.

## What else the tables say (`rl_out.txt` § a, b)

- Biggest winners-vs-stop-outs gaps (in all-trade standard deviations): the theme's 1-month rank was
  LOWER for winners (0.64 vs 0.78: the best runs were not in the hottest theme of the month), SMA50 further
  above SMA200 (+0.52 vs +0.39), volume trend and dry-up lower, a slightly wider stop (0.48 vs 0.42 ATR).
- Fifths with the widest spread are the same few runs seen from different angles: RS 98–99, price far
  above the 200-day, big 3/6-month gains, low price, fast legs. With AXTI, NIO and RIOT out, most of them
  shrink to +0.2 to +0.5R (e.g. 3-month gain ≥ 100%: +4.36R → +0.18R; RS rank ≤ 10: +4.43R → +0.47R).
- Things the owner might expect that did not separate: industry strength and breadth (non-monotone),
  straight path (efficiency ratio: no gap), tightness in ATR (tight3/tight5 small or wrong way), market
  breadth.

## Owner's call (not built)

The examples page shows every 2024–2026 setup by year. If a label ever goes into the app, the measured
options are: (a) the label as is (row 111, +3.27R); (b) the label with "volume dry" (ledger row 119, +7.89R on
114 trades, about 13 a year); (c) nothing in the app. The volume read needs one more radar field (3-day /
50-day average volume) on top of the three the label needs. Recommendation: (c) until the owner has looked
at the examples, then (b) if the volume-dry setups look right by eye.

## Limits

Survivorship (today's member lists). 1,075 trades and 60 10R+ trades: the tail is a few dozen trades. The
hill climb's in-sample numbers are not evidence; the walk-forward is the read. The examples page's
"20 days after" is a close-to-close change with no stop, not a trade.

## Rerun

```bash
git fetch origin research-data:refs/remotes/origin/research-data && git archive origin/research-data bars10y | tar x -C /tmp && cat /tmp/bars10y/bars10y.tar.gz.part-* | tar xz -C /tmp   # frozen copy in the repo (knowledge/findings-index.md § Data); same file as the quant channel's cache
# or, from the quant channel folder: tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp     # the 10-year bar cache (no fetching)
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg > knowledge/rested_leg/rl_out.txt
python3 scripts/rested_leg_examples.py --bars-cache /tmp/bars10y --trades /mnt/project-files/stockbee/momrank/triage_trades.pkl --years 2024 2025 2026 --out /tmp/page
```
Check figures: "label & RS rank <= 20" n 522, +3.27R; "volume dry" n 114, +7.89R. The trade pickles are
not committed (copies in the project files folder, `stockbee/momrank/`). Who ran what: all numbers by the
main session's scripts; no subagents.
