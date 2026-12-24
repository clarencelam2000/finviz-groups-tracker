# Option 5: the best long entry inside a leader (leader-greens, 2026-12-24)

Every definition, threshold, fill rule, list size, cap and filter below is **ours** unless marked **owner**. Owner rules
used: the U&R stop 0.1 ATR under the entry day's low; the prior-day low as a stop option; risk < 0.5% of account per trade.

## Headline

1. **On Top 30 RS leaders the entry's value is where it fills, not the pattern.** Entries that fill intraday at a level
   (the owner's U&R of the prior-day low, U&R of the 21EMA / 50SMA, the prior-day-high break, the inside-day/NR7 break) with
   the owner's stop beat buying any close on the same list by +0.45 to +0.6R a trade. Every entry bought **at the close**
   (U&R bought at the close, 21EMA tap, 9EMA reclaim, 20-day breakout, 3-down-day reversal, 10% pullback, gap-up) lands on
   top of buy-any-close: +0.15 to +0.26R vs +0.19R (owner stop, 50SMA exit, 2018-2026).
2. **Fills checked on hourly bars (2024-02 to 2026-12, Top 30):** the owner's U&R of the prior-day low, filled when price
   trades back up to the prior low after undercutting it, with the stop 0.1 ATR under the low so far: **+0.97R a trade
   (n = 6,765, win 19%, 4.3% of trades 10R+, max 261R)** with the 50SMA exit, against +0.18R for buying any close on the same
   list and dates. PDH break +0.68R (n = 4,438), U&R 21EMA +0.83R, U&R 50SMA +0.96R, inside/NR7 break +0.56R.
3. **The one rule that matters most: take the level entry only when the stop is at most 0.5 ATR.** Hourly-checked:
   U&R prior low **+1.17R (n = 5,277)**, PDH break **+1.44R (n = 1,966)**, inside/NR7 +1.28R, U&R 21EMA +1.05R, U&R 50SMA
   +1.06R; with a wider stop the same entries make −0.13 to +0.45R. Buying any close with a stop ≤ 0.5 ATR makes +0.15R,
   so it is the level fill plus the tight stop, not the tight stop alone. Over 2018-2026 on daily bars (fill rule
   calibrated on the hourly check): U&R prior low +1.32R (n = 15,336, 9 of 9 years positive, 2018-21 +1.30R / 2022-26
   +1.33R, QQQ under its 200SMA still +0.80R); PDH +1.92R (n = 5,054, 9/9).
4. **The usual daily-bar backtest of the U&R overstates it about 2x.** "Low under the prior low, close above it, filled at
   the prior low" made +2.0R on the same 2024-26 days where the hourly walk made +0.97R: 21% of undercut days never trade
   back to the prior low, and 22% of the fills are stopped out the same day. The daily-bar fill rule that matches the
   hourly answer is "every day that trades under and over the prior low is a fill" (our "p" variant).
5. **Best stop and exit:** the owner's stop (0.1 ATR under the day's low) is the right stop for every level entry (the bare
   day low scores higher in R, but only from stops under 0.1 ATR; at stops ≥ 0.1 ATR the two are equal, +1.90 vs +1.89R); the best
   exit is to hold 60 sessions on the initial stop or sell on a close under the 50SMA (about equal); the 21EMA close is the
   worst exit for all of them. For close-bought entries the prior-day low stop with a 60-session hold is best.
6. **Account level (0.5% risk, 10 open trades, position cap 20%, gross ≤ 100%, Top 30, 2018-26):** the U&R with stop
   ≤ 0.5 ATR and the 50SMA exit made +95% CAGR, max drawdown −48% (marked to market), 9 of 9 years up, 18 trades a month;
   the PDH break with the same filter +115% / −49%; the same U&R without the filter +30% / −63%; buying any close with the
   same filter +12% / −88%. The filter is what turns the U&R into an account-level edge (account R per trade 0.05 → 0.41),
   because the position cap shrinks tight-stop winners while wide-stop trades lose at full risk. Survivorship (today's
   names only) inflates every absolute CAGR; read the rows against the control.

Report path: `/mnt/project-files/leader-greens/opt5/REPORT.md`. Every table is a csv in the same folder.

## Ranking (Top 30, owner stop, 2018-01..2026-12, fills as calibrated)

Event R, owner stop 0.1 ATR under the day's low. "≤0.5" = only trades whose stop is ≤ 0.5 ATR under the fill.
Hourly = the hourly-bar fill check 2024-02..2026-12 (same list, same stop).

| # | Entry (fill) | 50SMA exit, all stops | hold 60 | ≤0.5 ATR, 50SMA | hourly 2024-26 all / ≤0.5 | best stop x exit |
|---|---|---|---|---|---|---|
| 1 | PDH break after a lower high (max(open, prior high)) | +0.67 (n 14,695) | +0.87 | **+1.92** (n 5,054, 9/9 yrs) | +0.68 / **+1.44** | owner stop, hold 60 or 50SMA |
| 2 | U&R prior-day low, owner's main (prior low) | +0.64 (n 27,897) | +0.76 | **+1.32** (n 15,336, 9/9) | +0.97 / **+1.17** | owner stop (or day low), hold 60 / 50SMA |
| 3 | Inside day / NR7 break (prior high) | +0.66 (n 9,125) | +0.79 | +1.86 (n 3,483, 9/9) | +0.56 / +1.28 | owner stop, hold 60 |
| 4 | U&R 21EMA (yesterday's 21EMA) | +0.75 (n 7,697) | +0.86 | +1.48 (n 4,378, 9/9) | +0.83 / +1.05 | owner stop, 3-ATR chandelier / hold 60 |
| 5 | U&R 50SMA (yesterday's 50SMA) | +0.72 (n 3,374) | +0.87 | +1.39 (n 1,943, 9/9) | +0.96 / +1.06 | owner stop, hold 60 |
| 6 | U&R 50SMA bought at the close | +0.26 (n 1,683) | +0.32 | +0.25 | — | prior-day low stop, hold 60 (+0.48) |
| 7 | 9EMA reclaim after 1-10 closes under | +0.24 (n 4,905) | +0.35 | +0.32 | — | owner stop, hold 60 |
| 8 | 21EMA tap (close) | +0.26 (n 6,342) | +0.29 | +0.31 | — | day-low stop, hold 60 (+0.39) |
| 9 | Gap-up ≥ 1 ATR on 2x volume (close) | +0.26 (n 569) | +0.17 | −0.47 | — | 1.5 ATR stop, 50SMA (+0.55) |
| 10 | 3 down days then close over prior high | +0.21 (n 1,083) | +0.29 | −0.19 | — | day-low stop, chandelier (+0.33) |
| 11 | Close 10% under the 50-day high | +0.21 (n 3,479) | +0.48 | +0.19 | — | day-low stop, hold 60 (+0.67; 2022-26 −0.02) |
| 12 | U&R 21EMA bought at the close | +0.19 (n 3,890) | +0.23 | +0.06 | — | prior-day low stop, hold 60 (+0.41) |
| 13 | U&R prior-day low bought at the close | +0.17 (n 13,755) | +0.27 | +0.15 | — | prior-day low stop, hold 60 (+0.45) |
| 14 | 20-session closing high breakout (close) | +0.16 (n 5,797) | +0.13 | +0.16 | — | 7% stop, 50SMA (+0.24) |
| — | **Control: buy any close** | **+0.19** (n 67,530) | **+0.28** | **+0.18** | +0.18 / +0.15 | prior-day low, hold 60 (+0.34) |

Ranks 1-5 are close together and their order changes with the stop filter; read them as one family ("level fill + owner
stop"). Their full EV notes (win %, avg win / loss, 5R+/10R+ share, max, profit factor, halves, years, tape, ATR captured,
holds) are in `main_ev.csv`; all 45 stop x exit variants for every entry x list are in `ev_all.csv`.

## Full EV notes, main reads (Top 30, owner stop, 50SMA exit)

| Entry | n | mean | median | win | avg win | avg loss | 5R+ | 10R+ | max | PF | 2018-21 | 2022-26 | yrs + | QQQ>200 | QQQ<200 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U&R prior low, p (calibrated) | 27,897 | +0.64 | −1.0 | 19% | +8.1 | −1.09 | 6% | 3% | 312 | 1.73 | +0.68 | +0.60 | 8/9 | +0.72 | +0.30 |
| same, stop ≤ 0.5 ATR | 15,336 | +1.32 | −1.0 | 21% | +10.5 | −1.16 | 8% | 5% | 312 | 2.45 | +1.30 | +1.33 | 9/9 | +1.44 | +0.80 |
| U&R prior low, worst case (pS) | 27,897 | +0.33 | −1.0 | 13% | +9.6 | −1.06 | 4% | 3% | 310 | 1.36 | +0.31 | +0.35 | 7/9 | +0.40 | +0.04 |
| U&R prior low, confirmed (optimistic) | 13,755 | +1.68 | −1.0 | 26% | +9.6 | −1.13 | 9% | 6% | 310 | 3.01 | +1.63 | +1.71 | 9/9 | +1.86 | +0.98 |
| PDH break | 14,695 | +0.67 | −1.0 | 19% | +7.9 | −1.04 | 6% | 4% | 524 | 1.80 | +0.90 | +0.49 | 7/9 | +0.80 | +0.18 |
| PDH, stop ≤ 0.5 ATR | 5,054 | +1.92 | −1.0 | 25% | +11.2 | −1.14 | 9% | 6% | 524 | 3.24 | +2.39 | +1.51 | 9/9 | +2.15 | +0.93 |
| U&R 21EMA, p | 7,697 | +0.75 | −1.0 | 17% | +10.2 | −1.11 | 6% | 4% | 555 | 1.81 | +0.92 | +0.62 | 7/9 | +0.79 | +0.60 |
| U&R prior low at the close | 13,755 | +0.17 | −1.0 | 20% | +4.8 | −1.00 | 5% | 3% | 147 | 1.21 | +0.18 | +0.15 | 4/9 | +0.25 | −0.14 |
| Buy any close (control) | 67,530 | +0.19 | −1.0 | 18% | +6.3 | −1.10 | 5% | 3% | 363 | 1.21 | +0.34 | +0.07 | 6/9 | +0.26 | −0.07 |

By year (`years_main.csv`, owner stop x 50SMA): the U&R (p) was positive in every year but 2022 (−0.26R; buy-any-close
−0.51R) and best in 2020 (+2.06R), 2023-25 (+0.79 / +1.18 / +0.88R). 2026 to date: U&R +0.44R, buy-any-close −0.15R.

Stop widths (owner stop, U&R prior low p, 50SMA): ≤0.25 ATR +2.29R (n 6,111) · 0.25-0.35 +0.97R · 0.35-0.5 +0.44R ·
0.5-0.75 −0.05R · 0.75-1 −0.20R · >1 ATR −0.45R (n 3,079). The owner stop is never under 0.1 ATR, so the check run at
stops ≥ 0.1 ATR equals the main read for it. For the no-buffer day-low stop the check matters: the U&R (confirmed) with the
day-low stop and hold 60 makes +3.45R on every stop and +1.90R on stops ≥ 0.1 ATR; stops under 0.05 ATR lose −1.8R on
average (gaps through the stop) while making +10.7R overall from their winners (`stopwidth.csv`).

How trades end (`shape.csv`): with the 60-session hold, ~90% end on the stop (mostly within 1-3 sessions) and the ~10% that
reach the 60th session average +35 to +50R for the U&R family (day-low stop) (hold median 2 sessions; the 10R+ trades are held the full 60).
With the 50SMA exit the big winners are held a median 58-62 sessions. E-ratio (MFE/MAE over 20 sessions from the fill):
1.30 for the calibrated U&R vs 1.32 for any close; the U&R's edge is the stop position, not a better price path (its
20/60-session path stats are the same as buying any close of the list, `families.csv`).

## The list: Top 30 vs Top 20 vs RS ≥ 90 vs non-leaders (owner stop, 50SMA)

| Entry | Top 20 | Top 30 | RS ≥ 90 | non-leaders (RS < 90, liquid) |
|---|---|---|---|---|
| U&R prior low (p) | +0.63 | +0.64 | +0.55 | +0.38 |
| PDH break | +0.79 | +0.67 | +0.52 | +0.29 |
| U&R 21EMA (p) | +0.85 | +0.75 | +0.64 | +0.57 |
| Buy any close | +0.21 | +0.19 | +0.15 | −0.03 |

The list adds +0.2 to +0.5R to every entry, and in price terms it is large: on Top 30 any close has a 30% chance of a 2x
leg within a year (non-leaders 7%), new closing high within 60 sessions 66% (34%), 60-session excess over QQQ +4.5% (−1.9%).
Leadership persists: 74% of Top 30 names are still RS ≥ 90 63 sessions after any entry day, 77% after a 20-day breakout,
70-72% after a 10% pullback or a 50SMA undercut.

## Fill realism (the hourly check), method

Daily bars cannot tell whether a day that undercut the prior low and closed back under it ever traded back up to it, or
whether the day's low came before the fill. `hourly_fill.py` walks Yahoo 60-minute bars (331 tickers, 2024-02..2026-12) on
every Top 30 day that touched the level: fill on the first bar back at the level after the undercut (or the undercut bar
if it closes above), stop 0.1 ATR under the low so far, same-day stop-out if a later bar trades under it; from the next
session on, the same daily simulator. Results on the same days (owner stop, 50SMA):

| Daily-bar fill rule | U&R prior low | U&R 21EMA | U&R 50SMA | PDH | Inside/NR7 |
|---|---|---|---|---|---|
| confirmed: low < level < close, fill at level | +2.01 | +2.32 | +2.40 | — | — |
| certain crosses (adds opens under the level) | +1.63 | — | — | — | — |
| p: every touch of the level is a fill | +0.79 | +0.89 | +0.79 | +0.77 | +0.70 |
| pS: p plus a same-day stop on every failed day | +0.48 | +0.66 | +0.55 | +0.40 | +0.37 |
| **hourly walk (closest to real)** | **+0.97** | **+0.83** | **+0.96** | **+0.68** | **+0.56** |
| hourly fill rate / same-day stop rate | 79% / 22% | 79% / 25% | 79% / 28% | 99.5% / 26% | 99% / 29% |

So the "p" rule is the honest daily-bar stand-in (within ±0.2R of hourly). The 2018-2026 numbers in this report use it.
The hourly walk still has one-bar ambiguity (an hour's bar does not show its own order of high and low).

## Portfolio

Rules (ours, `portfolio_opt5.py` / `portfolio_filt.py`): $100k, risk 0.5% of yesterday's marked-to-market equity per
trade (owner's ceiling), shares = risk / (fill − stop + slippage), one position capped at 20% or 50% of equity, gross
exposure ≤ 100% (no margin), 10 or 20 open trades at most, one trade per ticker, best RS score first when signals exceed
slots. Top 30 list, 2018-01..2026-12. Drawdowns are daily mark-to-market (they include open profit given back before the
exit fires). "Account R" = P&L per trade ÷ 0.5% of equity; it sits below the event R when the position cap binds
(a 0.3-ATR stop is ~1% of price, so 0.5% risk would need a 50% position).

| Combo (owner stop unless noted) | slots / cap | trades / month | CAGR | max DD | worst month | years + | account R | event R | cap binds |
|---|---|---|---|---|---|---|---|---|---|
| U&R prior low (p), stop ≤ 0.35 ATR, 50SMA | 10 / 20% | 15.7 | +118% | −44% | −17% | 9/9 | 0.52 | 1.63 | 79% |
| U&R prior low (p), stop ≤ 0.35 ATR, 50SMA | 10 / 50% | 13.0 | +125% | −45% | −34% | 9/9 | 0.59 | 1.44 | 23% |
| PDH break, stop ≤ 0.5 ATR, 50SMA | 10 / 20% | 12.6 | +115% | −49% | −24% | 9/9 | 0.60 | 1.70 | 60% |
| **U&R prior low (p), stop ≤ 0.5 ATR, 50SMA** | 10 / 20% | 18.0 | **+95%** | **−48%** | −25% | 9/9 | 0.41 | 1.16 | 68% |
| U&R prior low (p), stop ≤ 0.5 ATR, 50SMA | 20 / 20% | 18.2 | +95% | −43% | −23% | 9/9 | 0.40 | 1.13 | 67% |
| U&R prior low (p), stop ≤ 0.5 ATR, hold 60 | 10 / 20% | 12.4 | +77% | −53% | −23% | 9/9 | 0.49 | 1.23 | 71% |
| U&R prior low worst case (pS), stop ≤ 0.5 ATR, 50SMA | 10 / 20% | 20.2 | +64% | −51% | −26% | 9/9 | 0.23 | 0.91 | 68% |
| U&R 21EMA (p), stop ≤ 0.5 ATR, 50SMA | 10 / 20% | 11.9 | +51% | −52% | −26% | 9/9 | 0.31 | 1.09 | 69% |
| U&R prior low (p), any stop, 50SMA | 10 / 20% | 24.2 | +30% | −63% | −30% | — | 0.05 | 0.48 | 47% |
| U&R prior low (p), any stop, hold 60 | 10 / 20% | 14.9 | +32% | −64% | −26% | — | 0.13 | 0.73 | 49% |
| U&R prior low bought at the close, 50SMA | 10 / 20% | 20.1 | +16% | −62% | −21% | — | 0.03 | 0.22 | 28% |
| PDH break, any stop, 50SMA | 10 / 20% | 21.3 | +18% | −65% | −29% | — | 0.01 | 0.29 | 33% |
| Control: any close, stop ≤ 0.5 ATR, 50SMA | 10 / 20% | 24.9 | +12% | −88% | −30% | 5/9 | −0.04 | 0.22 | 70% |
| Control: any close, any stop, 50SMA | 10 / 20% | 27.8 | +5% | −80% | −24% | — | −0.04 | 0.11 | 47% |

Read it this way: (1) without the stop filter the level entries barely clear the control at account level, because the
cap shrinks the tight-stop winners while the wide-stop trades (the losers, per the stop-width table) take the full 0.5%;
(2) with the ≤ 0.5 ATR filter the U&R and PDH are far ahead of the control under every slot / cap setting, in every year,
and even under the worst-case fill rule (+64%). The absolute CAGRs are inflated by survivorship (today's names only) and
the drawdowns by our 100%-gross, no-trim construction; we did not tune exposure, so treat the absolute rows as relative.
20-slot and 50%-cap rows for every combo are in `portfolio.csv` / `portfolio_filt.csv` (ignore their `max_dd_realised`
column: it is computed on realised-only equity and is not meaningful).

## Features that separate the 10R+ winners inside the U&R

Set (ours): the U&R of the prior-day low on RS ≥ 90 names, every certain fill with strict same-day stops (URPDLxS),
68,631 trades; features read at the prior close (the fill is intraday) plus what is known at the fill (stop width, the
open vs the prior low); 308 features (~135 own, 6 industry-peer, 160 library, 9 entry-time). Label: R ≥ 10 under the owner
stop with the 50SMA exit (5% of trades). Full scan: `feat/features.csv` (AUC and IC by half, quintile R). 87 features clear
|AUC − 0.5| ≥ 0.04 in both halves with the same sign.

| Feature (ours unless library) | AUC 10R+ (2018-21 / 2022-26) | mean R, lowest → highest quintile |
|---|---|---|
| stop width in ATR at the fill (= undercut depth + 0.1) | 0.36 (0.36 / 0.37) | +2.48 → +1.73 → +1.07 → +0.45 → −0.30 |
| stop width in % of price | 0.37 (0.39 / 0.36) | +1.98 → … → −0.05 |
| opened under the prior low (gap-down undercut) | 0.42 (0.44 / 0.41) | opened above: better; opened below: +0.17 to +0.30 |
| ATR% now vs its 63-day average (volatility contraction) | 0.43 (0.43 / 0.43) | lowest quintile +1.97, others +0.83 to +0.89 |
| sessions since the last 20-day high (library) | 0.43 (0.43 / 0.42) | +1.56 (just made one) → +0.81 |
| market: new-lows breadth | 0.43 (0.42 / 0.45) | +1.77 → +0.52 |
| 21-session return | 0.59 (0.60 / 0.59) | +0.78 → +1.36 |
| distance above the 20SMA / 50SMA | 0.59 (0.59 / 0.59) | +0.78 → +1.41 / +0.85 → +1.55 |
| RSI 14, RS-line slope 21, up/down volume 20 | 0.58 (both halves) | about +0.78 → +1.38 |
| RS rank inside RS ≥ 90 (Top 30 or not, rank, rating) | 0.49-0.50 | flat inside RS ≥ 90 |

The winners' profile: a shallow undercut (tight stop) that opens above the prior low, in a name that is strong and
extended into the dip (21-day return, distance over the 20/50SMA, RS line rising), with volatility contracting, in a
market without a pile of new lows. Inside RS ≥ 90 the exact RS rank does not matter for this entry. Walk-forward LightGBM,
the points score and the hill climb (`feat/results.json`) were still running when this report was written; rerun the
command in `features_opt5.py` to produce them.

## Coverage table (metric families)

| Family | What was measured | Best result | Flat? |
|---|---|---|---|
| 1 Path | new closing high 20/60/120/250, days to it, drawdown before it, +2/+3 ATR before −1 ATR races (20 sessions) | 20-day breakout: new high in 60 sessions 85% vs 66% any close; U&R (p) 60% | not flat (list effect large; level entries ≈ any close on path) |
| 2 R outcomes | 9 stops x 4 exits + breakeven at 1R, 10-session time stop, 21EMA+BE, on 25 entry variants x 4 lists; check run ≥ 0.1 ATR; stop-width bins | PDH ≤0.5 ATR +1.92R, U&R ≤0.5 +1.32R; hourly +1.44 / +1.17R | not flat |
| 3 Distribution | min/median/mean/max, skew, 5R+/10R+ share, 2x leg in 250 sessions, worst drawdown before the new high | 10R+ share 5-6% for ≤0.5-ATR level entries vs 3% any close; 2x leg 30% on Top 30 vs 7% | not flat |
| 4 Time / opportunity | hold, return per day held, excess vs QQQ over the hold and at 20/60/120, vs the liquid median and the RS ≥ 90 median | U&R (confirmed) +3.5% over QQQ per trade over the hold; level entries ≈ any close at fixed horizons | partly flat (fixed-horizon excess is a list effect) |
| 5 Leadership | RS ≥ 90 at +21/63/126 | 20-day breakout 77% still RS ≥ 90 at 63 sessions; 10% pullback 72% | small differences |
| 6 Trader side | entries available (n per list), fill rate, same-day stop rate, position-cap binding, account R vs event R | ≤0.5 ATR U&R: account R 0.41 vs 0.05 unfiltered | not flat |
| 7 Ranking quality | AUC / IC by half, quintiles, walk-forward LightGBM by year, points score, hill climb (inside the U&R) | stop width AUC 0.36 (tighter = better), 21-day momentum 0.59 both halves | not flat |
| 8 Rule | no "no edge" verdicts below | — | — |

Close-bought entries are flat **against the buy-any-close control** on families 2-4 (they still make money on the list);
that is the one "nothing extra" result here, measured with all 45 stop x exit variants (17-32 of 45 variants beat the control,
mean difference −0.01 to +0.02R).

## Gaps (not tested)

- Intraday detail before 2024: the fill calibration is 2024-26 only; 2018-23 rests on the "p" stand-in.
- 5-minute or tick fills; the hourly walk still guesses the order inside one bar. The owner's own fills (trade log) would settle it.
- Adds / pyramiding on re-triggers inside one open trade (the portfolio takes one trade per ticker at a time).
- Partial sells (e.g. 1/3 at +3R), the app's live exit rules, and exits on a close under the prior-day low.
- Weekly entries, earnings-gap entries (no earnings dates in the panel), and entries on the first day a name joins the list.
- Names that died or were delisted (today's members only): survivorship lifts every absolute number, most of all the CAGRs.

## Surprises (high confidence)

1. **Daily-bar U&R backtests are about 2x too rosy.** On the same 2024-26 Top 30 days, "close back above the prior low,
   filled at the prior low" = +2.0R; the hourly walk = +0.97R. One in five undercut days never trades back up to the
   prior low, and one in five fills is stopped the same day.
2. **Stop width at entry is the strongest single feature of the owner's U&R**, stronger than any chart or market feature
   (AUC 0.36 for the 10R+ label in both halves; Q1→Q5 of stop width: +2.5R → −0.3R). The rule "skip the U&R if the stop
   would be more than 0.5 ATR" doubles the trade's EV, holds in 9 of 9 years and in both halves, and is confirmed hourly.
3. **On leaders, buying the close on a pattern buys nothing extra.** Nine close-bought entries from the trader's toolbox
   sit within ±0.07R of buying any close of the Top 30 under the same stop and exit; the level fill is where the edge is.

## Files and rerun

- `build_opt5.py` (events, ~1 min; `python3 -I build_opt5.py check` cross-checks the numba simulator against
  lg_core.r_menu: 0 mismatches in 13,500), `analyze_opt5.py` (ev_all, rank, stop width, shape, families, years),
  `tables_extra.py` (main_ev, years_main), `fetch_hourly.py` + `hourly_fill.py` (hourly check),
  `portfolio_opt5.py` / `portfolio_filt.py` (account sims), `features_opt5.py` + `code/analyze_events.py` (features in `feat/`).
- Data note: Yahoo daily bars, today's ~2,300 radar names only (survivorship), slippage 0.02 ATR a side, lists read at the
  prior close.
