# Reclaims: when to buy, a watch list, and a fairer luck test (RECLAIM-WATCH, 2026-12-23)

**Read with `dated-universe-rerun-2026-12.md` (2026-12-25).** The R figures here used today's stock list for past years. Rerun on companies as they were, most levels drop; the old and new figures stand side by side there, and the app shows the new ones.

Three owner asks. "Should the rule buy it as it's moving through the MA? Plus some slippage?" · "are we sure about
each part of this methodology" (the shuffle test in U&R-21-BENT) · "Sure proceed with the study" (stocks that slipped
off the Top 30 and reclaim). Follows `knowledge/entries-exits-study-2026-12.md`.

## What we found

1. **On the 21EMA, waiting for the last half hour beat buying the cross; on the 9EMA and prior low it was level or better.**
   37–38% of crosses are back under by the bell, and those lose 0.7–0.9R each (1.0R on the 50-day). Buying at 3:30pm, when it is
   back above, did about as well as the close: 90–91% of those hold the last half hour. Even with the kindest fills the 21EMA cross
   made less (+0.13R vs +0.36R); on the 9EMA and prior low those fills bring the cross level.
2. **The luck test had a flaw, and it was too harsh.** Fixed, the 21EMA reading (closed under the 9EMA first) passes
   with the app's exits (luck matches it 3% of the time, bar 5%) and misses with the 50-day exit (11%). PR #689 published
   10% and 32%. On stocks it was not found on, it points the same way since 2022 but not before, and is
   inside the noise. So: better than reported, still not settled.
3. **Reclaims off the list earn a watch list.** Stocks that left the Top 30 in the last 25 sessions and close back above
   the 9 or 21EMA after 1–10 closes under made +0.20R with the app's exits against +0.04R for any other off-list stock
   bought the same day (10,279 trades, 2018–26). Ahead on the Top 10, 20, 30 and 50.
4. **After 11–20 closes under the 9EMA it stops working**, −0.15R against +0.13R for the same day's other off-list stocks (50-day exit; app's exits
   −0.18R vs 0.00R). It is the worst of the four day-count groups by more than luck over all years (3%), not since 2022 alone (10–13%).

## Buying the cross (MA-CROSS)

Hourly bars, 2024-01-30 to 2026-12-18 (all Yahoo keeps), stocks on the Top 30, stop at the day's low so far, exit on a close under
the 50-day. Every day that crossed counts, whether or not it held. R a trade with 0.05 ATR slippage on the way in:

| Undercut of | On the cross | Cross, best-case fills | At 3:30pm if above | At the close | Crosses that closed back under |
|---|---|---|---|---|---|
| 9EMA | +0.08 (4,131) | +0.22 (4,488) | +0.26 (2,450) | +0.24 (2,545) | 38% |
| 21EMA | −0.02 (2,524) | +0.13 (2,708) | +0.28 (1,541) | +0.36 (1,603) | 37% |
| prior low | +0.17 (4,612) | +0.30 (4,807) | +0.32 (2,812) | +0.23 (2,861) | 38% |
| 50-day | +0.59 (547) | +0.66 (565) | +0.55 (345) | +0.48 (340) | 38% |

- **How the cross is filled matters.** Hourly bars don't show when a dip inside one hour recovered, so 57–61% of the crosses are bought at that hour's close, and a
  day that crossed in its first hour and failed within it is missed. "Best-case" buys those first-hour crosses at the level, with that hour's low as the stop,
  which is kind because the low may have come after the buy. The truth sits between the two columns.
- **Why it feels better than it is.** On the days that do close back above, buying the cross made more than buying the
  close (21EMA +0.66R vs +0.44R at 0.02 ATR slippage). You only know which days those are at the bell.
- **Slippage hits the cross hardest**, since its stop is closer (0.36 ATR vs 0.58 on the 21EMA): from 0.02 to 0.10 ATR the
  21EMA cross goes +0.08 → −0.13R, the close +0.44 → +0.25R.
- **The prior low is the closest call.** At 0.02 ATR slippage the cross made +0.29R vs +0.31R, on more trades (total +1,360R vs +875R).
- **The 50-day row** rests on few trades: without its three best, the cross made −0.44R and the close −0.23R (0.02 ATR).
- **Is it noise?** Only the 21EMA is outside it. Cross (first column) minus close, 5–95% of resampled months: 21EMA −0.72 to −0.07R; 9EMA −0.35 to +0.09R; prior low −0.14 to +0.13R.
- **5-minute bars** (2026-09-30 on, 129 stocks, a losing stretch for every way of buying) agree: 21EMA cross −0.75R (best-case too), 3:30pm −0.46R, close −0.39R.
  Fills are much closer to real there, and the cross looks worse, not better; but it is one bad quarter.
- **An older study said the opposite** (`r-expectancy-2026-12.md`, 38 dates in autumn 2026: buying the cross on 5-minute bars beat a
  30-minute close). It compared fills on days picked for the app, with other exits, and a tenth of the dates. The three-year read replaces it for this question.
- **Which stop?** On days after 1+ closes under the average, the day's low made more R than the low of the whole dip (9EMA at the close +0.18 vs +0.10R),
  the dip low more ATR (+0.19 vs +0.15). That is the 9 and 21EMA on hourly bars; on the 50-day they tie, and in the losing 5-minute stretch the dip low lost less on every row. The chart's "what it did next" keeps the dip low, the stop its big triangle shows, and now says how wide it is.

Tables: `knowledge/entries_exits/ma_cross.md`.

## The luck test, part by part

| Part of the method | Verdict |
|---|---|
| Shuffle inside each year | Right: good and bad years stay put. |
| Deal trades out one by one | Slightly kind to us: neighbouring days move together. Sliding whole stretches instead barely changed it (3% and 3%; 9% and 11%). |
| Keep the best of every cut tried | Right: we did look at 12 cuts and four readings. |
| Compare raw R gaps across cuts | **Wrong.** One cut had 29 trades on one side: a single +100R trade swings it by several R, so it set the line for all. The reading on its own beat 99% of shuffles; 12 tries can raise 1% to 12% at most, yet the test said 59%. Now each cut is compared with its own luck, then the best counts. |
| Score by the worse of two periods | Harsh: it throws away most of the data's say. All years together is the main read; the two periods stay as a separate check. |
| The 5% bar | A convention. "10%" never meant "10% chance it's luck", only "luck alone gets this far one time in ten". |

| Version (list now, 21EMA rising, stop ≤ 1 ATR) | 50-day exit | App's exits |
|---|---|---|
| As published (9 cuts, raw gaps, worse of two periods) | 33% | 9% |
| Planned before running: all years, 12 cuts, raw gaps, stretches of days | 59% | 47% |
| **Corrected: each cut against its own luck** | **11%** | **3%** |
| Corrected, worse of two periods | 28% | 6% |
| Corrected, in ATR instead of R | 5% | 2% |
| Corrected, winners capped at 10R | 0% | 0% |
| Ahead in 9 of 9 years, best of 12 | 3% | 5% |
| This reading alone, as if it were the only one tried | 1% | 0% |
| **Fresh stocks (off the Top 30), nothing searched** | 37% (+0.17R) | 23% (+0.29R) |

The correction came after seeing the planned version fail, so it isn't a blind result; the arithmetic (1% can't become 59%) is why
it was made. The fresh check is the honest tie-breaker and it doesn't confirm: +0.51R since 2022 with the app's exits, 0.00R before.

**Other studies share the flaw.** `search_r_criteria.py` and the two-feature search in `analyze_radar_stages.py` take the best raw mean R
across rules of different sizes, so their noise lines are likely too high and may have hidden good rules: SPRINT NOISE-LINE-FAIR.
The QQQ twin sweep is not affected (each cell has its own line).

## The watch list (off the Top 30, on it within 25 sessions, back above the 9 or 21EMA)

Bought at the close, stop at the day's low, once per stock-day. Baseline: every other close of an off-list stock on the **same day**.

| 1–10 closes under | Trades | R (app's exits) | Same-day baseline | R (50-day exit) | Same-day baseline | Move in ATR (app's exits) |
|---|---|---|---|---|---|---|
| 2018–26 | 10,279 | +0.20 | +0.04 | +0.33 | +0.17 | +0.16 vs +0.04 |
| 2022–26 | 5,821 | +0.08 | −0.16 | +0.15 | −0.11 | +0.11 vs −0.03 |
| 2018–21 | 4,458 | +0.36 | +0.31 | +0.57 | +0.54 | +0.22 vs +0.13 |

- **Noise:** random same-day picks do as well 3–5% of the time in R and 0% in ATR over all years; in R before 2022, 33–40%.
- **Years ahead of the baseline:** 6 of 9 (app's exits), 7 of 9 (50-day). Absolute: 2022 −0.30R and 2026 −0.31R, like everything else those years.
- **Against your main setup:** the U&R of the 21EMA on the Top 30 made +0.25R (since 2022 +0.30R). The off-list reclaim is the smaller one since 2022.
- **Size of the list:** 4–5 names a day. RS still 90+ on 86% of them; the 14% under 90 made −0.13R since 2022 (+0.27R before).
- **Days under:** 1, 2–3 and 4–10 all ran ahead of the baseline in ATR in both periods; 11–20 behind it.
- **Minus the best 3 / 5 trades:** +0.15 / +0.14R (app's exits, all years).

Tables: `knowledge/entries_exits/reclaim_watch.md`.

## On the radar's own list (RECLAIM-CARD, `entries_exits/app_list.md`)

The study ranked on the close two sessions before the entry and broke rating ties alphabetically. The radar ranks on the last close and breaks
ties by dollar volume. Rebuilt that way (`build --app-list`), off-list reclaims after 1–10 closes under, the app's exits:

| Period | Trades | At the close | Same-day baseline | Bought at the next open | Same-day baseline |
|---|---|---|---|---|---|
| 2018–26 | 9,998 | +0.25 | +0.08 | +0.23 | −0.02 |
| 2022–26 | 5,674 | +0.11 | −0.06 | +0.14 | −0.11 |
| 2018–21 | 4,324 | +0.43 | +0.27 | +0.34 | +0.10 |

- **Not exactly Picks' Top 30:** Picks adds a $2B floor and Finviz's filters, so 7–11 of 30 names differ a night. Names in tonight's Picks Top RS
  are left off the card (`drop_picks`); the test didn't leave them out.
- **Why the next open:** the card is read in the evening, after the tested close. 452 opens at or under the stop aren't bought. R at the open
  is worked out from the close's trades, so break-even and trim points are close, not exact.
- **Noise:** random same-day picks do as well 4% of the time over all years in R (since 2022 8%), 0% in ATR. 21% won, +4.6R on average, the rest −0.91R.
- **The card matches the trades:** `theme_radar.reclaims` listed 159 of 161 over 30 recent sessions, none extra (the 2 misses had 21–22 closes under the 21EMA: the study then
  reads the 9EMA, the card doesn't list them), and all 162 next-day reclaims
  were on the evening before's "still under" list (31 names a night, about 1 in 6 reclaims).
- **#1 in its industry is not on the card:** +0.56R against +0.78R for the same day's other off-list reclaims. On Top 30 21EMA U&Rs on this
  list it is +0.91R (1,687) vs −0.15R (1,574), and +1.01 vs −0.24R against the same day's others: marked on Picks.

## Limits

- Hourly bars start in 2024, so the cross test has three years: two up, one down. No earlier check is possible from Yahoo.
- In the bar that crosses, a low at or under the stop counts as stopped, since the order isn't known: a little harsh on the cross (not applied in best-case).
- Days that closed exactly on their low are missing from the day list (about 1%): kind to the cross.
- Only the first cross of the day is bought. Buying again after a stop-out was not tested.
- Member lists are today's, so failed stocks are missing; the baseline carries the same bias.
- The 1–10 day window came from the same data in the first study; the same-day baseline and the noise tests are new.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Buy the cross back over the average, or wait for the close | 21EMA −0.02R (best-case fills +0.13R) vs +0.36R at the close (0.05 ATR slippage); 9EMA +0.08 (+0.22) vs +0.24R; prior low +0.17 (+0.30) vs +0.23R | Passed: 21EMA, whichever fills, both lists, 5-minute bars, noise. Failed: 9EMA and prior low level on best-case fills and inside noise; the 50-day favours the cross on few trades. Not run: before 2024 (no bars) | The chart's past-undercut read keeps buying the close; Lab | 2026-12-23, chat |
| Buying at 3:30pm if back above | 9EMA +0.26 vs +0.24R at the close; 21EMA +0.28 vs +0.36R; prior low +0.32 vs +0.23R; 50-day +0.55 vs +0.48R | About level with the close on every level, both lists. Not run: before 2024 | Lab; the app already reads the tape at 3:30pm | 2026-12-23, chat |
| 21EMA U&R after a close under the 9EMA | +0.74R better than straight down (app's exits, all years) | Passed: both windows, 9 of 9 years, sizes, noise with the app's exits (3%). Failed: noise with the 50-day exit (11%), the fresh stocks | Lab, wording corrected; no card | 2026-12-23, chat |
| Off-list reclaims after 1–10 closes under | +0.20R vs +0.04R same day (10,279) | Passed: both windows, four list sizes, top 3 off, noise over all years, days-under curve. Failed: noise in R before 2022 | On the radar's own list +0.25R vs +0.08R, next open +0.23R vs −0.02R. App: Today card (RECLAIM-CARD, owner yes) | 2026-12-23, chat |
| Reclaims after 11–20 closes under the 9EMA | −0.15R vs +0.13R same day (1,247, 50-day exit) | Passed: noise over all years (3%), both windows behind the 1–10 day row. Failed: noise since 2022 alone (10–13%) | Lab; the card would leave these out | 2026-12-23, chat |

## Rerun

After `analyze_entries_exits.py fetch` and the four `build --top N --out /tmp/ee/topN` runs (see that study):

```bash
python3 scripts/analyze_ma_cross.py fetch --out /tmp/ee/top30 --bars /tmp/bars60m                  # ~2 min
python3 scripts/analyze_ma_cross.py fetch --out /tmp/ee/top30 --bars /tmp/bars5m --interval 5m      # ~20 s
python3 scripts/analyze_ma_cross.py run --cache /tmp/bars10y --out /tmp/ee/top30 --bars /tmp/bars60m --bars5 /tmp/bars5m --md knowledge/entries_exits/ma_cross.md   # ~30 s
python3 scripts/analyze_reclaim_watch.py --cache /tmp/bars10y --out /tmp/ee/top30 --md knowledge/entries_exits/reclaim_watch.md   # ~1 min
```

On the radar's own list:

```bash
python3 scripts/analyze_entries_exits.py build --app-list --cache /tmp/bars10y --out /tmp/ee_app/top30     # ~4 min
python3 scripts/analyze_reclaim_watch.py --cache /tmp/bars10y --out /tmp/ee_app/top30 --part watch         # watch list + next open
python3 scripts/analyze_reclaim_watch.py --cache /tmp/bars10y --out /tmp/ee_app/top30 --part parity        # the card against the trades, ~1 min
python3 scripts/analyze_market_link.py --cache /tmp/bars10y --out /tmp/ee_app/top30                        # needs a sibling top50/trades.pkl
```

Check figures: 21EMA U&R after a close under the 9EMA, 2022–26 = +0.71R on 1,369; on the 1,582 21EMA U&R days both can see, the hourly close
entry and the daily study agree (+0.44R both). Yahoo drops hourly bars after about 730 days, so a later rerun covers later dates.
Run in the main loop, no subagent for the numbers.
