# Rested leg: every entry other than the U&R, how to replicate it (2026-12-21)

Owner ask (2026-12-21): "add the full methodology and findings and results and everything needed to replicate,
basically everything that another Claude can review and replicate for these new trades that we've been testing
since after the undercut and rally ones."

This page is the index. Each entry has its definition, the script and function that builds it, the command, the
ledger row and a check figure. Findings and reasoning live in the study docs it links. Research only.

## 1. Shared set-up (every row below)

| Item | Definition | Code |
|---|---|---|
| Bars | 10 years of Yahoo daily bars for ~2,300 radar members (today's lists: survivorship), split-adjusted, cached at `/mnt/project-files/stockbee/cache/bars10y.tar.gz` → `/tmp/bars10y` | `analyze_momentum_rank.build` |
| ATR | simple 14-session mean true range at the prior close p | `analyze_momentum_rank` (`A`) |
| Gate | 0 < (close − SMA50) ÷ ATR ≤ 4 at p, $-volume floor, near the 52-week high, close > SMA50 | `analyze_picks_sources.build_sets("base")` |
| Top 20 RS | the 20 highest RS among the pre-filter names, then the gate | `analyze_momentum_rank_triage.build` (`Lf["rs20"]`) |
| RS rank | rank of RS among the pre-filter names (1 = strongest), same session | `amr.G["rank_rs"]` |
| Rested-leg label | at p: Top 20 RS; 40-day high ÷ 40-day low ≥ 1.9; ≥ 3 sessions since the 10-day high; no single day ≥ 60% of the 40-day log move | `analyze_rested_leg_entries.build_globals` (`lab`) |
| Trade day | j = p + 1; every trigger is its own trade (working agreement rule 6) | |
| Exit | first close under the 50-day SMA (`s50`, main) or 21-day EMA (`e21`); max hold 120 sessions | `analyze_radar_stages.exit_trade`, `next_below` |
| Stop fill | a low at or under the stop fills at min(open, stop); an intraday entry with that day's low at the stop counts as stopped that day | `exit_trade(check_entry_day=True)` |
| Costs | 0.02 ATR slippage a side; R = (exit − slip − (entry + slip)) ÷ (entry + slip − stop) | |
| EV notes | `eval_harness.distribution(r, years=, dates=)`: mean, median, win %, average win and loss, 5R+/10R+ share, halves, years positive, worst year | `scripts/eval_harness.py` |
| Ledger row 111 | U&R (low under, close over the prior low / EMA9 / EMA10 / EMA21 / SMA50 of p), close entry, stop = that day's low ≤ 1 ATR, EMA9 & EMA21 rising | 522 trades +3.27R (this study rebuilds 524, +3.25R) |

## 2. The entries, rows and commands

| Rows | Entry | Stop | Script → where | Check figure |
|---|---|---|---|---|
| 115–116 | Flag breakout: buy stop over the 5-session high | the 5-session low | `analyze_momentum_rank_triage.py` → `work()` `flag_bo`, `flag()` | 115: 326 trades +1.07R |
| 124 | Row 111 bought at the next open (skip if it opens at or under the stop) | trigger day's low | `analyze_rested_leg_robust.py` | 473, +3.36R |
| 128–131 | Row 126 filled at close + 10 bps; next open; buy stop over the trigger day's high (fills 57%); sold at the next close if the next day doesn't trade over the trigger high | trigger day's low | `analyze_stockbee_v2.py` → `section_f` | 130: 129, +4.60R; 131: 228, +5.92R |
| 132–135 | Row 111 with a wider stop: entry − 1 / 1.5 / 2 ATR; lowest low since the 10-day high | as named | `analyze_rested_leg_price_vs_r.py` → `sim_stop` (PR #631) | 132: 522, +1.79R; 135: 522, +2.01R |
| 136–145 | Prior-day-high, N-day-high (high set K+ days back), swing-high, RMVP, pocket-pivot and next-open entries; close-confirmed forms; 12 stops, 5 exits, 73 features | as named | `analyze_rested_leg_entries.py` (PR #632) | 136: 1,069, +1.21R; 145: 436, +2.01R |
| 146–147 | Cool-offs and up-day skips (section J) | as the row they cut | `analyze_rested_leg_entries.py` → `cool_off`, `first_per_setup` | 146: 290, +1.89R; 147: 504, +3.39R |
| 164–169 | Row 145's rule (and row 111's) by RS rank band, label on the top 30 by RS for ranks 21–30 | as named | `analyze_rested_leg_entries.py build --rs-top 30`, then `bands` | 1–10: 436, +2.01R; 11–20: 239, +0.26R; 21–30: 168, −0.30R |

Commands (bars from the cache; nothing is fetched):

```
tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee          # rows 101-117
python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg       # 118-121
python3 scripts/analyze_rested_leg_robust.py --triage knowledge/stockbee/triage_trades.pkl \
    --label knowledge/rested_leg/rl_trades.pkl                                                         # 122-125
python3 scripts/analyze_stockbee_v2.py --bars-cache /tmp/bars10y --label knowledge/rested_leg/rl_trades.pkl  # 126-131
python3 scripts/analyze_rested_leg_price_vs_r.py --bars-cache /tmp/bars10y \
    --triage knowledge/stockbee/triage_trades.pkl --label knowledge/rested_leg/rl_trades.pkl                # 132-135 (PR #631)
python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --out /tmp/rle/entries.pkl
python3 scripts/analyze_rested_leg_entries.py report --trades /tmp/rle/entries.pkl \
    --json knowledge/rested_leg/entries.json > knowledge/rested_leg/entries_out.txt                         # 136-147 (PR #632)
python3 scripts/analyze_rested_leg_entries.py build --bars-cache /tmp/bars10y --rs-top 30 --out /tmp/rle/entries30.pkl
python3 scripts/analyze_rested_leg_entries.py bands --trades /tmp/rle/entries30.pkl \
    > knowledge/rested_leg/rs_bands_out.txt                                                                 # 164-169
```

Each script's docstring has its exact flags; outputs are committed next to each study doc, so a rerun can be
diffed line by line.

## 3. The entries in `analyze_rested_leg_entries.py`, exactly

Levels use bars up to p; the trade is on j = p + 1.

| Name | Fires when | Fill | Kind |
|---|---|---|---|
| `uar` | low[j] < line < close[j] for any line of p (prior low, EMA9, EMA10, EMA21, SMA50) | close[j] | close |
| `open` | always (every label day) | open[j] | intraday |
| `hiN_aK` | high[j] > the N-session high to p, set ≥ K sessions before j (N = 1, 2, 3, 5, 7, 10, 20; K = 1–5; `hi1_a1` = prior-day high) | max(open[j], level) | intraday |
| `swW` | high[j] > the latest swing high above close[p], a pivot with W bars each side, confirmed by p (W = 2, 3, 5; look back 80) | max(open[j], level) | intraday |
| `rmvp` | high[j] > the nearest live RMVP level above close[p] (`rmvp.rmvp_levels` on the last 320 bars) | max(open[j], level) | intraday |
| `…_cc` | close[j] > the same level | close[j] | close |
| `pp` | up close, volume[j] > the biggest down-day volume of the 10 sessions before j, close > EMA10 | close[j] | close |

Stops: `dl` low[j] (close entries only); `pdl` low[p]; `low3/5/10` lowest low of N sessions to p; `rest` lowest low
since the 10-day high; `swl2/3/5` latest confirmed swing low under the fill; `coil` the RMVP level's coil low;
`atr1/1.5/2` fill − K × ATR. A stop at or above the fill is no trade. Caps: none, ≤ 1, ≤ 2 ATR.

Managed exits (`managed_exit`): `be2` breakeven once the high reaches +2R; `stg` that plus an EMA10 close exit
from +5R and only the 50SMA exit from +10R; `t5` out at day 5's close if the high never reached +1R. A close
entry's own bar high doesn't count toward the high.

Cool-offs (`cool_off`, per stock, entry order): skip a trigger within K sessions of the last taken entry; skip
while a taken trade is open; skip 1..K sessions after a taken trade's stop-out exit (R ≤ −0.9; only exits behind
the entry bar count). `first_per_setup`: the first trade of each setup, a setup ending after the label is off
more than `gap` sessions. Up-day skips: `uprun` = consecutive up closes ending at p, `uprun_atr` = that run's
move in ATR, `mvN_atr` = the last N sessions' move in ATR.

Features (73, at p unless named `j_*`): listed in the study doc's set-up section; `j_*` (the breakout day's
volume, close location, range and return) only for close entries.

## 4. What a reviewer should check first

1. Section 0 of `entries_out.txt` rebuilds row 111 (524 trades +3.25R; two boundary trades differ from 522).
2. No read uses bars after p except the fill bar's own fields for close entries and the exit path.
3. Section I's figures match the study doc; ledger rows 136–147 match `entries_out.txt`.
4. The walk-forward sections pick on earlier years only (sections B, D, F, G).
5. Section J's stop-out cool-off only counts exits before the entry bar.

## 5. Where the findings are

- `knowledge/rested-leg-entries-2026-12.md`: catching setups that never dip; breakouts; the search; features;
  stacks; managed exits; books; the app card's population; cool-offs and up-day skips.
- `knowledge/rested-leg-price-vs-r-2026-12.md` (PR #631): why the price rises but the R doesn't; wider stops.
- `knowledge/stockbee-v2-harness-2026-12.md`: fills, buy stop over the trigger high, next-close check.
- `knowledge/rested-leg-robustness-2026-12.md`: volume dry-up, next-open fills, robust climbs.
- `knowledge/stockbee-momentum-rank-2026-12.md` § 5: the label and the flag breakout.
- Charts: the examples artifact (Examples by year, Missed winners, Alternate entries, All findings).
