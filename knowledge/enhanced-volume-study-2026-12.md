# Enhanced Volume (TraderLion's TradingView script) on our entries — 2026-12-22

Owner ask (2026-12-22): "take a deep look at this https://www.tradingview.com/script/yzjhAo0E-TraderLion-s-Enhanced-Volume/
And tell me your thoughts, and see if you can build something like this, and show me interactively in Artifact,
and then see if worth building into our app?"

Script: `scripts/analyze_enhanced_volume.py` (study), `scripts/dev/enhanced_volume_page_data.py` (demo page data).
Demo page: claude.ai artifact "Enhanced volume, rebuilt" (owner-private). Setup ledger rows 180–187, source [q].

## 1. What the script is (read vs inferred)

The script is **protected source**: no Pine code is public. Read from its page (last update 2022-04-07):
lime bars for high relative volume when the close is in "the high part of the bar's range"; orange bars for low
relative volume; labels HVE (highest volume "ever", which TradingView caps at ~10 years), HV1 (highest in over a
year), HVIPO (highest since the IPO); an SMA on volume; average $ volume (20 or 50 days); up/down volume ratio
(20 or 50 days on dailies; green > 1.5, red < 0.8); % change of volume vs its average (100%+ highlighted); a data
table; a time-of-day "Rel Vol Run Rate"; alerts above a "High Relative Volume Threshold".

**Inferred (ours):** every threshold the page doesn't give. Average = prior 50 sessions, the day left out; heavy =
2× (the 100% highlight is the closest number the page gives); strong close = close at or above the bar's
midpoint; light = ≤ 0.5×; HVE = most volume in up to 2,520 sessions; HVIPO = most volume since the first bar
for names with less than 10 years of bars (20-bar warm-up). The run rate on the demo page is linear in time
(ours); TraderLion's uses a time-of-day profile we can't rebuild from daily bars.

## 2. What the app already shows about volume

Lookup/card price chart has a plain volume strip (`PRICE-CHART`); Morning shows Rel volume and sorts by it;
Picks cards show volume ÷ 50-day average and the B-3 Rel Volume sparkline; $ volume chips (`TOP-RS-CHIP-FACTS`);
the radar counts Kell volume surges (2× and an up close, `VOL_SURGE_X`); the rested-leg card splits quiet vs
heavy volume in the rest (`vdu`, ledger rows 119/122). Up/down volume was already tested on the rested leg
(ledger rows, `rested-leg-robustness-2026-12.md`: ≥ 1.2 did nothing). Not in the app: bar colours by volume
and close, HVE/HV1 labels, up/down volume.

## 3. Method

Trades: `radar_trades_topn.pkl` (built by `analyze_overheat_twin_sweep.radar_trades_topn`): radar Top 10 / 20 /
30 RS (deployment replica of the `top_rs` bucket, ranked on the prior day's RS among names above their 50 SMA,
$15M+/day, within 20% of the high), 2017-01 → 2026-12-18, two entries: **pdh** (prior-day-high break, bought on
the break, stop = prior low) and **uar_pdl** (undercut and rally of the prior day's low, bought at that day's
close, stop = its low); exits close under the 50 SMA (`r_sma50`, main) and 21 EMA; 0.02 ATR slippage a side; no
stop floor, no cap. Added: **pdh bought at the breakout day's close** (`rc_*`, stop = that day's low) so the
breakout day's own volume and close are known at entry. Do not read intraday +0.11R vs close +0.24R as "the close
entry is better": the close entry's average rests on its tail (the top 10 trades are most of its R, the best +941R on a
0.07 ATR stop, some stops are 0 ATR so risk is slippage only), so its reads are always checked with stops ≥ 0.1 ATR
and without the top 10.

Every read is taken at the prior close, except the "entry day" block (known at entry for U&R and for the close
version of pdh; look-ahead for the intraday pdh, shown only to expose the illusion). Edge = R with the read
minus R without, same list/entry/exit. Noise line: 200 shuffles of the read's labels within each year, 5th/95th
percentile of the edge (`NOISE_SHUFFLES`, `NOISE_SEED` 7). Halves 2017–21 / 2022–26. Pillar 1 via
`eval_harness.distribution`.

## 4. Results (Top 20 RS, 50 SMA exit unless noted)

| Read (prior close unless noted) | Breakout: n, R with / without | U&R: n, R with / without |
|---|---|---|
| All trades | 15,885, +0.11 | 7,070, +0.21 |
| **Prior day heavy (≥ 2×) with a weak close** | **174, −0.79 / +0.12** | **271, −0.34 / +0.23** |
| Prior day lime (heavy, strong close) | 455, +0.09 / +0.11 | 69, +1.85 / +0.20 (one trade; −0.69 without the top 3) |
| Lime bar in the last 10 sessions | 4,193, +0.14 / +0.10 | 1,890, +0.18 / +0.22 |
| U/D volume 50d > 1.5 | 6,383, +0.04 / +0.16 | 2,778, +0.16 / +0.25 |
| HV1 down day in the last 20 | 708, −0.26 / +0.13 | 307, −0.01 / +0.22 |
| HVE / HVIPO in the last 20 | 958, −0.23 / +0.13 | 431, +0.23 / +0.21 |
| HV1 up day in the last 20 | 1,542, +0.25 / +0.09 | 724, +0.84 / +0.14 |
| 2+ light (≤ 0.5×) days of the last 3 | 1,163, +0.36 / +0.09 | 477, +0.85 / +0.17 |
| Entry day lime, bought at that close | 638, +0.12 / +0.24 (close entry, all +0.24) | 167, +0.24 / +0.21 |
| [look-ahead] entry day lime, bought on the break | 639, +1.06 / +0.07 | — |

**Headline: the reads the script colours green (heavy volume, strong close; U/D > 1.5; lime bars recently; a lime
breakout day) add nothing to our entries. Heavy volume with a weak close the day before — a bar the script leaves
plain, by our reading of its description — cuts both entries.**

The weak-close read:
- Dose (edge, breakout / U&R, close in the lower half at ≥ X× volume): 1× −0.19 / +0.01; 1.25× −0.22 / −0.14;
  1.5× −0.48 / −0.44; 2× −0.91 / −0.58; 2.5× −0.73 / −0.42; 3× −0.82 / −0.73. Gets worse with volume up to 2×,
  then stays there (n 174 → 52 for breakouts).
- Neighbours keep the sign: close under 40% / 60% of the range, 1.75× / 2.25× volume (breakouts −0.95 / −0.29 /
  −0.70 / −0.80; U&R −0.51 / −0.05 / −0.57 / −0.51, the 60% one near flat with halves −0.76 / +0.61).
- Both halves negative on every Top 20 cell (breakout edge −1.31 / −0.56; U&R −0.72 / −0.45); breakout better in
  0 of 10 years, U&R 2 of 10. Outside the noise line in 5 of 6 Top 20 cells (not the 21EMA close-entry cell).
- Every list and entry: Top 10 breakout −1.09 vs +0.22, U&R −0.43 vs +0.19; Top 30 breakout −0.51 vs +0.10, U&R
  −0.03 vs +0.23 (weakest). 21 EMA exit: breakout −0.50 vs +0.02, U&R −0.18 vs +0.15.
- Shape: breakouts win 16%, average win +1.5R, **no 10R+ trade** (control 2.6%): the tail goes away. Worst trade
  GERN 2018-09-24 −25.2R (gap through a 0.26 ATR stop); without it −0.65R. Stops ≥ 0.1 ATR: −0.78 vs +0.12 (U&R
  −0.29 vs +0.27); without the top 10 trades −1.01 vs +0.06 (U&R −0.74 vs +0.08). Its stops are wider (median 1.19
  ATR vs 0.86 for breakouts, 0.72 vs 0.55 for U&R). Close-bought breakouts: −0.73 vs +0.25, stops ≥ 0.1 ATR −0.66
  vs +0.30, negative in every stop-width bin. Winners exist (CLS 2024-01-31 +4.1R, AEHR 2026-04-08
  +4.3R; U&R ABVX 2025-10-07 +13.7R, PRAX 2025-11-21 +13.8R).
- It is not just a weak close (weak close on < 1× volume: breakout −0.07, U&R +0.21) nor just a down day on
  volume (down day ≥ 2×: breakout −0.08).

The look-ahead illusion: intraday breakouts whose day ends as a lime bar read +1.06R, 9/10 years. That needs the
day's close and volume, known only after the entry. Bought at that close instead, the same lime breakouts read
+0.12R vs +0.24R for all close-bought breakouts (stops ≥ 0.1 ATR: +0.12 vs +0.30; without the top 10: −0.14 vs
+0.03): the "volume confirmation" is the strong close you already paid for. Lime days have much wider stops (median
1.39 ATR vs 0.47), so part of the lower R is mechanical; in the 1+ ATR bin they match the rest (+0.28 vs +0.27).
On close-bought breakouts any heavy prior day hurts (≥ 2×: −0.42 vs +0.27, 0/10 years), the lime one too (−0.30),
the weak-close one most (−0.73). This is the main thing traders use the indicator for.

Other reads, not robust: HV1 up day in the last 20 helps U&R on the 50 SMA exit (+0.84, both halves, 7/10 years)
but not on the 21 EMA exit (+0.12), not at 5 or 60 sessions (−0.19, +0.03), and not on breakouts' 21 EMA exit
(−0.24); dry-up (2+ light days of 3) helps only in 2017–21 on the U&R and intraday-breakout cells (2022–26 edge −0.36 U&R,
−0.17 breakouts; the close-bought breakout keeps both halves) and the app already shows a dry-up read on the rested leg; HV1-down / HVE in the last 20 hurt breakouts (1/10 years
better, outside noise on intraday cells) but not U&R.

## 5. Gaps and decisions (ours)

- All thresholds in § 1 are ours; the script's defaults are unknown.
- Survivorship: today's radar members, as in every radar study; it hits the control too.
- Rested leg not rerun: its 10-year bar cache sits in another channel's folder. Its own studies already tested
  dry-up (holds), up/down volume (nothing) and biggest-volume-day-up (unstable).
- Run rate (time-of-day relative volume) not tested: needs intraday bars; the bars archive has 30m/5m only from
  2026.
- Bars from the radar breadth cache (Yahoo, split-adjusted), 1,365 of the radar names with bars from 2015.

## 6. App display (rule 15)

- **Weak-close heavy volume**: passes the floors (both halves, noise in 5/6 cells, survives dropping the worst
  trade; drop-top-3 −0.88) and most of the checklist (dose to 2×, neighbours mostly hold, most years, Top 10 and Top 20 on both
  entries, pieces point the same way on their own: heavy alone and weak close alone are both mildly
  negative on breakouts). Fails: the dose flattens past 2×; Top 30 U&R is near flat (−0.03 vs +0.23); the U&R
  neighbour at a 60% close is near flat. So: both entries on Top 10 and Top 20, breakouts on Top 30. Earns **level 3**
  (results card + a marker on Picks rows whose prior day was such a bar), stated as the tested result by entry
  type, never as "skip". Plain direction (heavy selling into the close the day before = worse entries).
- **Chart colours + HVE/HV1 labels** on the existing volume strip: display, not a study result; the colours'
  direction is plain to a momentum trader. Green bars carry no tested edge, so they must not be presented as a
  signal.
- U/D volume, lime counts, HVE as a buy read, dry-up on these lists: **not on the trading screens** (Lab only).
- Nothing is built yet: the owner decides.

## Rerun

```bash
mkdir -p /tmp/bc && tar xzf /mnt/project-files/breadth-study/cache/bars_daily_2000_2026-12-18.tar.gz -C /tmp/bc
# trades pickle (only if missing): analyze_overheat_twin_sweep.py --cache /tmp/bc/bcache ... (see its docstring)
cd scripts && python3 analyze_enhanced_volume.py --cache /tmp/bc/bcache \
    --trades /mnt/project-files/breadth-study/twin_sweep/radar_trades_topn.pkl --out /tmp/ev_out --rebuild   # ~70 s
python3 scripts/dev/enhanced_volume_page_data.py --out /tmp/evpage/bars.json   # demo page data, Yahoo
```
Check figures: Top 20 RS uar_pdl r_sma50 all → n 7,070, +0.213; prior day weak heavy breakout → n 174, −0.79.
Every number above comes from the script's report (`OUT/enhanced_volume.md`), including the doses, neighbours,
controls and the stop-width checks. Written by the main loop; one reviewer subagent (Opus, default effort, prompt:
check look-ahead and alignment, reproduce the headline numbers, flag overstated claims) reproduced the headline
figures on 400 sampled trades and found no look-ahead; its should-fix items (close-entry tail, ad hoc numbers,
stale cache, tests) are applied.
