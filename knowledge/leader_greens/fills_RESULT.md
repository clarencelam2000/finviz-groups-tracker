# Issue 710 recheck: the app's published U&R figures under the hourly-calibrated fill (2026-12-24)

Code here: `lab_fills.py` (Lab trades rebuilt under 12 fill modes, imports the repo's `scripts/lab_trades.py`, writes only
here), `compare.py` (the Lab's own `checks()` per mode), logs `run.log`, `compare.log`, `mv.log`, tables
`checks_full.csv`, `checks_hourly_window.csv`, `trades_<mode>.parquet`. Bars: `/home/user/data/bars10y` (ends 2026-12-18);
hourly: `opt5/hourly/hourly.parquet` (331 tickers, 2024-02..2026-12).

## 1. Short answer

- **No published U&R figure used the hindsight fill.** Every app-facing and ledger U&R figure is bought **at the close**
  (stop = day's low), or comes from an explicit intraday walk. The ledger says so as its default
  (`knowledge/setup-ledger.md:27-28`, definition `:310`). The only level-on-confirmed-close numbers are inside the opt5
  report itself (its "confirmed" row, +2.01R), as the thing being debunked. Nothing needs a correction for inflation.
- **Do close fills understate the owner's cross entry? It depends on one assumption the hourly bars can't settle.**
  With opt5's hourly walk (a dip and recovery inside one hourly bar is filled AT the level, stop at that bar's low), the
  owner's cross with his 0.1 ATR stop beats the close by about 1.2-1.4R a trade on the whole list (2024-26: +0.79 → +2.12R)
  and the "p" daily rule tracks it (+2.20R). With the reading `scripts/analyze_ma_cross.py` uses (that bar is bought at its
  close, because the low may come after the cross), most of the gain goes away (+0.89R). 46-61% of cross buys are
  that kind of bar, so this one rule decides the answer.
- In price terms the gap is small either way: ATR gained per trade (whole list, 2024-26) is close +0.40, opt5-walk +0.52,
  conservative walk +0.35, p +0.46. The R gain comes mostly from the tighter stop (median 0.47 ATR → 0.27 ATR). That is a
  real advantage for a trader who sizes by risk, but it is the part most exposed to slippage (r-expectancy: the 5m U&R edge
  is gone at 0.05 ATR slippage).
- **The headline (6/6 + 2 tiebreaks) does not get better with the level fill**: 10y close +3.19R vs p +2.19 / p with the
  owner stop +2.86; 2024-26 close +2.07 vs opt5-walk +1.89 / conservative +1.16. The checklist's "stop ≥ 1%" item reads the
  stop width, so a level fill changes which trades qualify. Only on the Lab's own days (h_conf_b) does it come out level
  (+3.28 vs +2.07, n 98 vs 114).
- The brief's "+0.17R at the close vs +0.97R hourly" is not the Lab's gap. On the Lab's list (Top 30, gate, 9/21 rising,
  ≤ 1 ATR, market "both") the close makes +0.39R over 10y and +0.79R over 2024-26. opt5's +0.17/+0.18 is "any close" on an
  ungated list.
- 5-minute check already in the repo (`knowledge/entries_exits/ma_cross.md:219-233`, 2026-09-30..12-18, 129 stocks, short
  and in a weak tape): prior-low cross −0.59R vs close −0.31R. That points toward the conservative reading. It is too short
  to settle it; the owner's own fills would.

## 2. Reproduction (the Lab's `build` checks, close fill, today's member lists)

Rebuilt from the cache with the repo code unchanged: headline 219 positions +3.19R (published 217, +3.40), rested leg
526 +3.23R (522, +3.27), tested gap 784 +1.01R (751, +1.13), rested + dry-up 252 +5.93R (exact), + QQQ > 200d 228 +6.47R
(exact), Top 20 any market 6,315 +0.48R (6,332, +0.48). The gaps are list refresh / last bar date, as the docstring warns.

## 3. Table

Modes: **p** = every day with low < level ≤ high is a fill at the level (stop = day low, the Lab's stop) / **p+b** = same
with the owner's stop 0.1 ATR under the day low. **hourly** = 2024-02..2026-12 on hourly-covered names, owner's stop, three
columns: close fill on the same window | opt5 walk (h_p_b) | conservative walk (hc_p_b). n / R per trade. Everything else
is the Lab's (list, gate, trend, 1 ATR cap, 50SMA exit, 120 max, 0.02 ATR slippage, one position per stock where the Lab
uses it).

| figure | where | published fill | published value | p-fill value (10y): p / p+b | hourly 2024-26: close / opt5 walk / conservative | verdict |
|---|---|---|---|---|---|---|
| Lab headline 6/6 + 2 tiebreaks | lab.json:69, lab_trades.py:30 | close, stop day low ≤1 ATR (lab_trades.py:14, :307) | 217 pos, +3.40R | 254 +2.19 / 290 +2.86 | 114 +2.07 / 137 +1.89 / 151 +1.16 | not inflated; level fill does not raise it |
| Lab 6/6 + 2 tb, every trigger | lab.json:213 | close | +4.9R a trade | 475 +3.53 / 627 +5.03 | 225 +1.01 / 283 +1.76 / 319 +0.79 | not inflated |
| Lab whole list, market both | lab.json:349 | close | 2,529 pos, +0.46R | 3,313 +3.43 / 3,057 +1.41 | 681 +0.79 / 846 +2.12 / 854 +0.89 | not inflated; understated only under the opt5 walk |
| Lab checklist 6/6 (and Years) | lab.json:490, :628 | close | 273 pos, +2.52R | 334 +1.75 / 364 +2.67 | 149 +1.65 / 186 +2.35 / 197 +1.66 | not inflated; about equal |
| Lab first 21EMA pullback | lab.json:1175 | close | 235 trades, +1.44R | 257 +1.37 / 229 +1.08 | 58 +2.20 / 61 +2.05 / 60 +2.24 | not inflated; about equal |
| Lab tested an up gap | lab.json:1732, lab_trades.py:31 | close | 751 days, +1.13R | 1,062 +3.61 / 1,042 +1.91 | 225 +1.19 / 285 +1.48 / 269 +0.72 | not inflated |
| Lab also top 20 by M40 | lab.json:1915 | close | 1,515 trades, +1.18R | 2,427 +5.00 / 2,380 +2.20 | 368 +2.39 / 564 +4.23 / 551 +2.06 | not inflated; understated only under the opt5 walk |
| Lab rested leg (ledger 111) | lab.json:2089, lab_trades.py:30 | close | 522 trades, +3.27R | 855 +8.36 / 830 +4.46 | 246 +3.11 / 342 +5.18 / 326 +2.84 | not inflated; understated only under the opt5 walk |
| Lab QQQ overheated | lab.json:2329 | close (study had no trend filter or cap) | 555 trades, −0.19R | 383 −0.07 / 368 −0.13 | 51 −0.36 / 75 −0.16 / 73 −0.33 | not inflated; still negative under every fill |
| rested + dry-up (ledger 122) | lab_trades.py:418, ledger | close | 252, +5.93R | 386 +14.48 / 378 +7.25 | 105 +6.54 / 148 +8.32 / 144 +4.09 | not inflated |
| rested + dry-up + QQQ>200d (126) | lab_trades.py:419, ledger | close | 228, +6.47R | 347 +15.80 / 339 +7.95 | 101 +6.80 / 139 +8.91 / 135 +4.41 | not inflated |
| FTD only, one position | lab_trades.py:420 | close | 621, −0.36R | 843 +0.72 / 798 +0.38 | 77 −0.06 / 119 −0.06 / 118 −0.26 | not inflated; the negative reading is fill-sensitive over 10y |
| near a gap, no test | lab_trades.py:421 | close | 841, −0.16R | 1,431 +2.34 / 1,392 +0.89 | 242 −0.21 / 349 +1.67 / 341 +0.28 | not inflated; "≈ 0R" depends on the fill |
| Top 20 RS, any market | lab_trades.py:422 | close | 6,332, +0.48R | 9,991 +3.68 / 9,728 +1.58 | 1,802 +0.64 / 2,574 +1.83 / 2,468 +0.74 | not inflated; understated only under the opt5 walk |
| radar-stages uar_* (ledger rows 1-64 [a]-[e], 156-163 [o]) | analyze_radar_stages.py:16, :112-116 | close, stop day low | e.g. row 6 +0.66R, row 58 +3.31R, row 156 +0.23R | not rerun | not rerun | close fill: not inflated (same class as the Lab) |
| r-expectancy daily `uar_*_close` | analyze_r_expectancy.py:496-502 | close (docstring rejects the level fill as hindsight) | pass-1 ≈ 0 to −0.3R (r-expectancy-2026-12.md:7-11) | not rerun | not rerun | not inflated |
| r-expectancy `uar_*` 30m | analyze_r_expectancy.py:505-532 | first 30-min close above, stop low so far | in passes 1-3 | not rerun | not rerun | not inflated (later than the cross) |
| r-expectancy `uar5_*` 5m | analyze_r_expectancy.py:535-560 | cross at max(open, level), stop low so far incl. the cross bar (low assumed first) | 21EMA +1.01, prior low +0.57 → +0.43, 50SMA +0.85 (r-expectancy-2026-12.md:42-50) | not rerun | not rerun | mildly optimistic: 1m check says it overstates by 0.15-0.25R (:105-109); `_worst` variants exist |
| entries-exits `uar_*` | analyze_entries_exits.py:12, :230-238; check :41 | close, stop day low | uar_pdl now s50 2022-26 +0.21R on 5,577; ledger 189-206 (e.g. 189 +0.31R, 205 +0.57R) | not rerun | not rerun | not inflated |
| reclaim-watch 21EMA U&R | analyze_reclaim_watch.py:16 | close (from entries-exits trades) | +0.71R on 1,369 (2022-26) | not rerun | not rerun | not inflated |
| MA-cross (ledger 211-213) | analyze_ma_cross.py:10-20, :56-71 | hourly walk: cross at max(open, level), one-bar dip and recovery at that bar's close, same-bar stop counted | 21EMA cross −0.02R, 3:30pm +0.28R, close +0.36R; pdl cross +0.29 vs close +0.31 (ma_cross.md:51-63) | — | this is the conservative walk | already a realistic fill; conflicts with opt5's walk (see §1) |
| rested-leg alt entries (ledger 124, 128-131) | rested-leg-alt-entries-replication.md:25-33, :63 | close / close + 10 bps / next open / buy-stop over the trigger high | 124 +3.36R, 128 +6.76R, 130 +4.60R | not rerun | not rerun | not inflated |
| Leader-greens 234-237 (PR 711) | setup-ledger.md:268-271; opt5_REPORT.md:13-26 | "p" fill, owner stop | 237: 15,336, +1.32R; "hourly +0.97R" | (is p) | opt5 walk | relies on the optimistic one-bar reading; under the conservative walk the Lab's list shows p+b +2.20 vs conservative +0.89 on 2024-26 |

The hindsight fill for reference (Lab days, filled at the level, Lab stop at the day's low): whole list +4.67R over 10y,
rested leg +13.74R, Top 20 +5.83R. That is what the Lab would show had it used that fill. It didn't.

## 4. What it means for issue 710 and PR 711

1. Issue 710 can close for the app's figures: nothing published was filled with hindsight.
2. The open question moves to PR 711 / opt5: its "hourly truth" (+0.97R) and the "p rule matches hourly within 0.2R"
   calibration both rest on filling a one-bar dip-and-recovery at the level with the bar's low as the stop. On the Lab's
   list, p+b matches that walk (+2.20 vs +2.12R) and does not match the conservative walk (+0.89R). Before the Lab or
   Picks adopt the p fill, rerun opt5's walk with the conservative bar reading and with `uar5_*_worst`-style ordering on
   the 5m archive (`R-EXP-5M-ARCHIVE`), or calibrate on the owner's own fills.
3. The owner's stop (0.1 ATR under the low) matters a lot for level fills: with the bare day low (the Lab's stop) the
   level fills reach +3 to +16R a trade only because stops shrink to a few hundredths of an ATR (that is the R artifact
   r-expectancy's slippage note warns about). Any level-fill Lab figure should carry the 0.1 ATR stop.

Limits: today's member lists (survivorship), hourly coverage 331 names (about a third of Lab rows in 2024-26 have no
hourly bars and are left out of the hourly window, for all its columns alike), the hourly window is short and mostly a strong tape, and
non-Lab scripts were classified from code and docs, not rerun.
