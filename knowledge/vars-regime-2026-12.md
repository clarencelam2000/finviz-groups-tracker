# What turns the big-company VARS edge on, and how to know when it turns off (VARS-REGIME, 2026-12-29)

The owner, on the Dec 28 money test (`vars-bigcap-account-2026-12.md`): "make sure we work to know when it turns off", and on the doc, "Start the regime test". Every measure, cut and switch here is ours. Same panel (dated $1B+ with delisted names, 2003–26), same list: RS 90+ companies worth $5B+ on the day, top third against bottom third by VARS days.

## The lede

**Mega-cap leadership is the switch.** When cap-weighted stocks have been beating the equal-weighted average over the last 126 sessions (a high reading against its own past), the VARS top third beats the bottom third through his entries; when the average stock leads, it loses. That holds before 2024 and since:

| Top third minus bottom third, R per trade | Mega-cap leadership low third | Middle | High third |
|---|---|---|---|
| Prior-day-high break, 2003–23 | −0.24R | −0.01R | +0.03R |
| Undercut and rally, 2003–23 | −0.46R | −0.04R | +0.14R |
| Prior-day-high break, 2024–26 | +0.32R | +0.66R | +1.42R |
| Undercut and rally, 2024–26 | +0.33R | +0.57R | +1.86R |

**The edge's own fast record says it has faded since mid-2026.** Lists formed in May and June 2026 saw the top third trail the bottom third by 10 to 14 points over the next 126 sessions (top −28% against QQQ, bottom −14%). The 63-session record of finished lists fell from about +20 points (May–July) to about 0 (October–December). On Dec 24 the conditions that turn it on are still mostly there (mega-cap leadership at the 65th percentile of its past, rates at the 85th, breadth low), so it reads as fading, not off.

**Missing companies don't explain the 2024–26 jump.** Dropping the companies that later left, as an older-style universe would, moves the 2024–26 gap by under half a point ($5B+: 19.0 → 19.3 points). They are about 5% of the bottom third.

## 1. The gap at every floor

`regime_floors.csv`, `regime_gap_years.csv`: the top third minus the bottom third on the next 126 sessions against QQQ, every 5th session.

| Floor | Gap, all years | 2003–14 | 2015–23 | 2024–26 | Years positive |
|---|---|---|---|---|---|
| $1B+ | +3.3 | +2.3 | +2.5 | +10.8 | 17/24 |
| $2B+ | +3.4 | +1.9 | +3.0 | +12.5 | 19/24 |
| $5B+ | +3.8 | +2.5 | +1.3 | +19.0 | 16/24 |
| $10B+ | +4.1 | +2.8 | +0.0 | +23.7 | 16/24 |
| $100M+ a day | +4.7 | +3.8 | +1.8 | +19.3 | 19/24 |
| $250M+ a day | +5.2 | +4.7 | −0.6 | +24.2 | 18/22 |

As a sort on forward returns the edge was there before 2024 at every floor (2 to 5 points per half year), weakest in 2015–23, and four to eight times bigger in 2024–26. The accounts and entries in `vars-bigcap-account-2026-12.md` showed less before 2024, partly because stops and exits cut the slow, steady gains: held 126 sessions with no stop, the top third led the bottom third by 10.8% to 7.0% a year over 2003–23.

## 2. Which conditions line up with it

`regime_switches.csv`. Each condition is read at the close from data up to that day and cut by its own past: its percentile among all its earlier weekly values (3 years of history first), in thirds. Gap = the forward-return gap above, $5B+, in points.

| Condition | Low third | Middle | High third | Before 2024 (low / mid / high) |
|---|---|---|---|---|
| Mega-cap leadership (cap-weighted minus equal-weighted, 126 sessions) | +0.3 | +3.8 | +4.7 | −0.3 / +1.8 / +1.9 |
| Share of market cap in the 10 largest | +0.6 | +1.8 | +6.8 | +0.6 / +1.8 / +2.0 |
| 3-month T-bill rate | +0.5 | +3.3 | +7.1 | +0.5 / +3.3 / +1.8 |
| Spread of 126-session returns among leaders | −0.0 | +2.1 | +5.8 | −0.0 / +2.1 / +1.6 |
| Breadth (share above the 200-day) | +4.4 | +4.4 | +0.2 | +3.4 / +0.3 / −0.2 |
| QQQ's 126-session return | +3.3 | +3.9 | +3.4 | +1.9 / +2.1 / +0.5 |
| The edge's own record, 126-session lists finished | +3.6 | +1.3 | +6.2 | +3.6 / +0.9 / −0.8 |
| The same, 63-session lists finished (fast read) | +1.4 | +3.4 | +5.7 | +1.2 / +2.2 / +1.0 |

One picture fits: **the edge pays in narrow markets**, when a few big companies lead, the largest ten hold more of the market, leaders' returns spread out, breadth is low and rates are high. It fades when breadth is high and the average stock leads (a broad rotation). Through his entries the clearest steps are mega-cap leadership and the rate (`regime_entries.csv`; rate before 2024: break −0.12R / −0.06R / +0.11R, undercut −0.15R / −0.03R / +0.19R).

**Why it should work (our hypothesis).** In a narrow market, institutions crowd into a few large leaders and buy them steadily, day after day: exactly the footprint VARS days counts. In a broad rotation, money spreads into laggards and gap-driven catch-up moves, where a high VARS count is just a stock that already ran.

**What doesn't work as a switch:** the edge's own long record. Before 2024 a strong past half-year was followed by a weaker next one (rank correlation −0.17): the edge didn't persist then. Since 2024 it has. So its record is a fading alarm, not an on-switch.

## 3. Trading the switch

`regime_trading.csv`: the 12-name sleeve (2.5% slices, 20% stop, QQQ base) buying only while a switch is on, otherwise all QQQ.

| Sleeve | On | A year | 2003–23 | 2024–26 | Break R on / off | Undercut R on / off |
|---|---|---|---|---|---|---|
| Always on | 100% | 17.6% | 15.0% | 37.8% | +0.12 | +0.26 |
| Fast record > 0 | 63% | 18.2% | 15.5% | 39.6% | +0.12 / +0.11 | +0.29 / +0.20 |
| Mega-cap leadership not in its low third | 70% | 17.5% | 14.8% | 38.3% | +0.15 / −0.02 | +0.32 / +0.01 |
| Mega-cap leadership high third | 46% | 17.4% | 14.5% | 39.5% | +0.26 / −0.06 | +0.47 / 0.00 |
| Rate not in its low third | 50% | 17.7% | 15.1% | 37.8% | +0.21 / −0.04 | +0.38 / +0.07 |
| QQQ | | 15.6% | 15.0% | 19.3% | | |

The sleeve is mostly QQQ, so switching its slices on and off moves the account by under a point. The switch matters for entries: in the mega-cap high third the top third's breaks made +0.26R and undercuts +0.47R; when it was low they made −0.06R and 0.00R.

## 4. Survivorship

`regime_survivorship.csv`. The panel keeps companies that left only from about late 2024. On every date, dropping the names that later left:

| $5B+ | Gap, all names | Gap without leavers | Share of the bottom third that later left |
|---|---|---|---|
| 2003–14 | +2.5 | +2.6 | 3.1% |
| 2015–23 | +1.3 | +1.4 | 5.4% |
| 2024–26 | +19.0 | +19.3 | 5.2% |

So the 2024–26 jump is not made by the fuller data, and the missing pre-2024 leavers can't be hiding much of an older gap. Our Dec 28 hypothesis that they might was wrong.

## 5. Sizing: where 12 names and 2.5% come from

`sizing_grid.csv`, `sizing_fill.csv` (`scripts/vars_rs/sizing.py`). Owner's question on the doc: "12 names and 2.5% - talk to me about these magic numbers".

- **2.5% is his risk cap, not a fit:** 2.5% slice × 20% stop = 0.5% of the account at risk. Every pair with 0.5% risk was tried: 1.5% × 33%, 2% × 25%, 2.5% × 20%, 3.33% × 15%, 5% × 10%.
- **The grid is a flat plateau:** 4 to 20 names at 1.5% to 3.33% made 15.9% to 17.6% a year (QQQ 15.6%). 12 × 2.5% is its top. 5% slices with 10% stops did worse (15.0% to 17.4%): tight stops get hit on ordinary pullbacks.
- **Before 2024 smaller was better:** 4 to 8 names at 1.5% to 3.33% made 14.7% to 15.7%; 16 to 20 names at 3.33% to 5% made 11% to 13%. More money in stocks only paid in 2024–26.
- **How an open slot is filled:** most VARS days first (the default) 17.6%; highest RS 17.1%; at random inside the top third 16.7% (60 runs, best 18.6%); calmest first 14.8%; newest to RS 90+ 14.7%. The top-third cut does the work; picking inside it by VARS days or RS adds little.
- **Not yet tried:** a stop set in ATRs instead of percent, his 0.2% to 0.5% risk scaled by the switch, and trims of winners.

## 6. Calm growers against QQQ

Owner's question: is QQQ ahead of the calm-grower lists because of volatile non-growers? No. Every equal-weighted list trailed QQQ in 2011–26: the whole liquid $1B+ universe made 10.5% a year against QQQ's 18.3% (`calm_universe.csv`), calm non-growers 11.1%, wild clean growers 11.2%, all clean growers 13.0%, calm clean growers 14.3% (the best of them). QQQ's lead is a few mega-cap companies carrying a cap-weighted index, which is the same narrow-market condition that switches the VARS edge on.

## How to capture it (ours)

1. **Read the switch nightly:** mega-cap leadership as a percentile of its past, and the edge's fast record (63-session lists finished). Both are cheap from the radar's own data.
2. **On:** mega-cap leadership above its low third and the fast record above 0. Take the top third's breaks and undercuts first; run the sleeve.
3. **Fading:** the fast record near 0 or the mega-cap reading falling into its low third. That's today. Smaller size, and the bottom third's entries are no worse than the top's.
4. **Off:** both against it. Leave VARS days out of the entry choice.

The app build is sprint **VARS-SLEEVE** (now with the switch line).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Mega-cap leadership switches the VARS edge on | Break gap −0.24R / −0.01R / +0.03R before 2024, +0.32R / +0.66R / +1.42R since (low / mid / high third) | Steps in both eras ✓, both entries ✓, forward-return gap too ✓; cut by its own past (no look-ahead) ✓ | VARS switch line on Leaders: sprint VARS-SLEEVE | Report 2026-12-29 |
| Higher rates, a narrow market and spread-out leaders line up with it | Rate break gap −0.12R / −0.06R / +0.11R before 2024; forward gap +0.5 / +3.3 / +7.1 points | Before 2024 ✓; 2024–26 is all high-rate ✗ | Context in the switch card: sprint VARS-SLEEVE | Report 2026-12-29 |
| The edge has faded since mid-2026 | Lists of May–June 2026: top third −28% vs QQQ, bottom −14%; fast record +20 → 0 | Live read, one stretch | VARS switch line: sprint VARS-SLEEVE | Report 2026-12-29 |
| The edge's long record as an on-switch | Rank correlation −0.17 before 2024 | Fails ✗ | Nowhere as a switch; shown as a fading alarm | Report 2026-12-29 |
| Missing companies and the 2024–26 jump | 19.0 → 19.3 points without leavers | All floors ✓ | Facts in the study | Report 2026-12-29 |
| Sleeve sizing plateau | 15.9% to 17.6% over 28 settings at 1.5% to 3.33% slices, 0.5% risk; 12 × 2.5% the top | Before 2024 smaller sleeves better | Lab card with the sleeve: sprint VARS-SLEEVE | Report 2026-12-29 |
| Every equal-weighted list trailed QQQ 2011–26 | Universe 10.5% vs QQQ 18.3%; calm clean growers 14.3% the best | One period | Facts in the study | Report 2026-12-29 |

## Rerun

After `vars-bigcap-account-2026-12.md` § Rerun up to `finalists.py`:

```bash
export EL=/tmp/el VOUT=/tmp/vars FUND=/mnt/project-files/fundamentals
cd scripts/vars_rs
python3 -I regime.py        # ~2 min -> regime_floors.csv, regime_gap_years.csv, regime_switches.csv, regime_weekly.csv, regime_survivorship.csv, regime_trading.csv, regime_entries.csv
python3 -I sizing.py        # ~1 min -> sizing_grid.csv, sizing_fill.csv
cd ../.. && python3 -I scripts/leader_greens/fundamentals/calm_growers.py   # adds calm_universe.csv
```

**Check figures:** `regime_floors.csv` $5B+ gap +3.77, 2024–26 +18.98; `regime_entries.csv` mega pl 2003–23 low third −0.24; `sizing_grid.csv` 12 names × 2.5% 17.6%.

**Definitions** are in `regime.py`'s docstring. Mega-cap leadership: market cap 126 sessions ago × each name's 126-session return (dividends in), summed and divided by total cap, minus the plain average of the same names. The fast record: the mean gap on 63-session returns of lists formed 126 to 64 sessions before the day, whose windows are over by then. **Tables:** `knowledge/vars_rs/regime_*.csv`, `sizing_*.csv`. **Who ran what:** one Claude session (Opus 5.5). **Gaps:** the switch thresholds are thirds of each reading's own past, not tuned; combining two switches wasn't tried; an ATR stop and his 0.2–0.5% risk scaled by the switch are untested (VARS-SLEEVE).
