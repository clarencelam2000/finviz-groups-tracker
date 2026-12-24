# When many leaders follow SPY (LEADERS-LINKED, 2026-12-24)

**When at least 40% of the Top 30 moved with SPY, buying paid more on nearly every entry, not only breakouts.** It reads the market, not the setup:
buying at any close with no setup at all gained as much. So it belongs on the Billboard, as one sign for the day.

The owner asked: "it's for breakouts only? Not for UnR or other entries? I just wanna double check". The day before, Claude had said breakouts only, from the Top 30
undercut luck test (about 30%). On ranks 31-100, with more than twice the trades, undercuts pass, so that was too strict.

- **Reading:** the share of the app's Top 30 whose 60-session correlation with SPY is 0.5 or more, the evening before. On = 40% or more.
- **Trades:** 2018-26, 25 entries, the app's exits, stocks within 4 ATR of the 50-day. Full tables: `knowledge/entries_exits/leaders_linked.md`.

## Every entry

| | Top 30: on / off | Ranks 31-100: on / off |
|---|---|---|
| Prior-day-high break | +0.47 / +0.01R | +0.39 / −0.11R |
| 20-day-high break | +0.55 / −0.02R | +0.50 / −0.14R |
| Prior low U&R | +0.50 / +0.11R | +0.52 / −0.04R |
| 9EMA U&R | +0.88 / +0.18R | +0.72 / +0.07R |
| 21EMA U&R | **+0.15 / +0.37R** | +0.29 / +0.08R |
| 50-day U&R | **−0.11 / +0.26R** (210 trades on) | +0.87 / +0.01R |
| 21EMA reclaim after days under | +0.49 / +0.28R | +0.46 / +0.28R |
| 21EMA tag | +0.82 / −0.02R | +0.52 / −0.09R |
| Every close, no setup | +0.65 / +0.03R | +0.69 / −0.09R |

On beat off for 23 of 25 entries on the Top 30 and 24 of 25 on ranks 31-100. The two misses on the Top 30 are the 21EMA and 50-day undercuts. The entries share days
and stocks, so that isn't 47 separate confirmations.

## Why it works: the market does the lifting

| 20 sessions after a Top 30 break | On | Off |
|---|---|---|
| SPY | +2.5% | +0.6% |
| The stock | +3.6% | +2.5% |
| The stock beyond its beta times SPY | +1.3% | +1.4% |
| Winning trades / 5R+ | 20% / 7.5% | 15% / 4.6% |

The stocks aren't picking up anything of their own. SPY rises more, and stocks tied to it go along. SPY rose over the next 20 sessions after about 74% of those trades, against 64%.
Why SPY does better then is our reading, not tested: leaders move together when large funds are buying the market broadly, often in a recovery.

## Why stocks that move on their own do badly

| Top 30 breaks, drug stocks aside | Correlation under 0.2 | 0.2-0.5 | 0.5+ |
|---|---|---|---|
| R a trade | −0.27 | +0.03 | +0.67 |
| Winning trades | 12% | 16% | 19% |
| 5R+ | 3.3% | 4.6% | 8.1% |
| Average win | +4.4R | +5.2R | +7.4R |
| Average loss | −0.91R | −0.93R | −0.94R |
| Stock after 20 sessions, middle one | −1.6% | +0.4% | +2.8% |
| Largest day's share of 60 days' movement | 11% | 9% | 7% |

They lose no more when they lose. They win less often, and smaller. Their move is made in fewer, bigger days, so the typical one drifts back after the entry. Their *average* 20-session move
beyond the market is no worse (+1.6% against +1.3%): a few very large ones make up for it, but a trade with a stop doesn't collect that. The chip works with the sign on or off
(on ranks 31-100, −0.37R and −0.33R on breaks).

## The checks

- **Luck by quarter** (the reading moves slowly, so whole quarters are flipped): breaks 5% on the Top 30, 1% on 31-100; undercuts 30% and 1%; every close 6% and 0.6%.
- **Before 2022 and since:** on ahead in both, on breaks and undercuts, both lists.
- **Neighbours:** 30%, 40% and 50%, and 40 or 120 sessions, all keep the sign on breaks. 120 sessions was the strongest (+0.79 against 0.00R on Top 30 breaks); the 60 used by the chip is kept
  because picking the best after looking is how a lucky setting gets in.
- **Without the best three stocks:** Top 30 breaks +0.32 / −0.08R, 31-100 undercuts +0.43 / −0.07R; Top 30 undercuts shrink to +0.17 / +0.03R.
- **Without 2020:** Top 30 breaks +0.21 / −0.07R.
- **Is it the QQQ pullback sign again?** Partly. With both on, Top 30 breaks made +1.16R (pullback alone +0.26R). With the pullback off it still adds: +0.15 / −0.05R on the Top 30, +0.19 / −0.22R on 31-100.
- **With QQQ under its 200-day,** where the pullback sign is always off: Top 30 breaks +0.33 / −0.39R, 31-100 +0.42 / −0.54R.
- **Where it failed:** 2021 and 2026 were worse with it on for Top 30 breaks (−0.52 / −0.23R, −0.65 / −0.19R), and 2022 lost money either way. Top 30 undercuts were ahead in only 4 of 9 years.

On about one evening in five since 2018 (431 evenings in 51 stretches). Latest here, 2026-12-21: 17%, off.

## Limits

- The idea and the 40% level came from these same years and lists, after looking at fifths. There is no unseen set of days, only more entries and stocks.
- 51 stretches is the real sample, not the trade count. Today's stock lists; delisted names are missing.
- SPY's 74% against 64% is counted over trades, so days with many trades weigh more.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| 40%+ of the Top 30 follow SPY | Breaks +0.47 vs +0.01R (Top 30), +0.39 vs −0.11R (31-100) | Passed: both halves, luck 5% and 1%, neighbours, without top three. Weak: 2021 and 2026 | Billboard sign, next pull request (tag: the day's tape) | 2026-12-24, chat |
| It isn't breakouts only | 23 of 25 entries on the Top 30, 24 of 25 on 31-100; any close +0.65 vs +0.03R | Undercuts pass on 31-100 (1%), not on the Top 30 (30%) | The sign's results, by entry | 2026-12-24, chat |
| 21EMA and 50-day U&R, Top 30 | +0.15 vs +0.37R, −0.11 vs +0.26R | No gain there; the opposite on 31-100 | Named on the sign | 2026-12-24, chat |
| The lift is SPY's, not the stock's | Beyond beta +1.3% on, +1.4% off | One path measure | Lab | 2026-12-24, chat |
| Why own-movers lose | Win 12% vs 19%, average win +4.4 vs +7.4R, same loss | Same direction on both lists and entries | Lab | 2026-12-24, chat |
| Both signs on at once | Top 30 breaks +1.16R (1,556 trades) | Few stretches; not split further | Lab | 2026-12-24, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --app-list --top 100 --cache /tmp/bars10y --out /tmp/ee_app/top100     # ~8 min
python3 scripts/analyze_leaders_linked.py --cache /tmp/bars10y --app /tmp/ee_app/top100 --md knowledge/entries_exits/leaders_linked.md      # ~1.5 min
```

Check figure: Top 30 prior-day-high breaks with the sign on, **+0.47R on 4,895 trades**. Subagent work: the pull request review only.
