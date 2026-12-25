# The washout switch on the app (WASHOUT-SWITCH, 2026-12-25)

The early-leaders list pays as a one-year basket when it is bought after a market washout, once QQQ is back over its 200-day (`early-leaders-hold-2026-12.md`). This puts that switch where the owner sees it before it turns, and says how far each half is from being met. **The rule and every number in it are OURS, not his.**

## The rule the app reads each night

**On** when both halves are true at the close (`scripts/washout.py`, block `washout` in `radar_waves.json`):

1. **Washed out**: within the last 126 sessions, 35% or fewer of the radar's stocks closed above their own 200-day, **or** QQQ closed 15% or more under its 52-week closing high.
2. **Turned**: QQQ closes over its 200-day.

**Why either gauge.** The study used the first one. Read live it runs on today's radar names, which sit a point or two above the study's own count (37.2% against 36.3% on 2026-12-15), so one line could miss a washout by a hair. The two gauges made the same account, so counting either one costs nothing and can't miss for that reason.

| Washed out by | 60 slots, 20% stop: a year | 2003–17 | 2018–26 | washouts ahead of QQQ | on |
|---|---|---|---|---|---|
| **Either (the app)** | **18.2%** | 14.0% | 25.6% | 9 of 12 | 31% of sessions |
| Stocks over their 200-day (the study) | 18.3% | 14.0% | 25.8% | 11 of 11 | 24% |
| QQQ off its high | 18.6% | 14.2% | 26.5% | 9 of 12 | 22% |
| Both | 18.6% | 14.2% | 26.3% | 11 of 11 | 16% |
| QQQ on its own | 15.6% | 13.8% | 18.7% | | |

## The concept, and why it pays

In a washout, funds that must sell drop good and bad companies together. A QQQ close back over its 200-day says that selling is done. Money then returns first to the companies whose story got better during the fall. Those are the names already up the most from their lows with strong company in their industry, which is what the six points measure. In a calm market the same six points mostly find junk that is bouncing.

## Evals

**The list with the switch on and off** (a name counts once a year, bought at the next open, held 252 sessions; $1B+ on the date, dead companies in; industry in the top 40% by 200-day trend):

| | buys | one year later | QQQ, same days | median name | doubled |
|---|---|---|---|---|---|
| **On** | 651 | **+46.2%** | +31.2% | +27.4% | 14.3% |
| Off | 691 | +16.3% | +17.5% | +4.9% | 8.4% |

**Every washout**, average name against QQQ:

| First buys | names | list | QQQ |
|---|---|---|---|
| Jan 2003 | 26 | +22.1% | +13.9% |
| Oct 2004 | 3 | +1.9% | +3.8% |
| Sep 2006 | 2 | −12.1% | +9.0% |
| May 2008 | 3 | −23.7% | −27.1% |
| Apr 2009 | 80 | +25.8% | +24.1% |
| Sep 2011 | 11 | +16.5% | +10.9% |
| Oct 2014 | 19 | +29.4% | +19.9% |
| Oct 2018 | 19 | +27.5% | +21.3% |
| Feb 2020 | 200 | +56.6% | +43.5% |
| Feb 2022 | 7 | +5.5% | −12.1% |
| Jan 2023 | 155 | +27.7% | +31.0% |
| May 2025 | 126 | +84.8% | +30.2% |

Two of the three misses had 2 and 3 names. The third, 2023, trailed QQQ by 3 points.

**What to expect:** the study's 2 to 4 points a year over QQQ (`early-leaders-hold-2026-12.md` § Headline), because the rule was shaped on this history. 86% of the buys come from 2009, 2020, 2023 and 2025. The biggest drop is QQQ's own (−53%).

## Where the market stood on 2026-12-24

Off, by one half. Washed out: yes (QQQ 19.9% off its high on Nov 20; 37.2% of radar stocks over their 200-day on Dec 15). That half stays met for 120 more sessions. QQQ closed at 680.84 against a 200-day of 688.55, 1.1% under.

## Where each finding goes

| Finding | Number | Floors (halves / best names out / other) | In the app | Told the owner |
|---|---|---|---|---|
| Washout switch, and how far each half is from being met | List +46.2% a year later on, +16.3% off; QQQ +31.2% and +17.5% | both eras ahead of QQQ (14.0 vs 13.8, 25.6 vs 18.7); 9 of 12 washouts; four gauges agree | Billboard sign `washout_switch` (tag washout), state line on Today's early-leaders card, pop-up with every washout | Report 2026-12-25 |
| Industry in the top 40% by 200-day trend | 21.4% a year vs 16.3% for the whole list (20 slots, no stop) | both eras | ▲ on the early-leaders names, with the result under them | Report 2026-12-25 |
| Which gauge reads the washout | 18.2 to 18.6% a year for all four | both eras | Pop-up table | Report 2026-12-25 |

## Rerun

`early-leaders-hold-2026-12.md` § Rerun builds the panel; then `python3 -I scripts/early_leaders_hold/switch_card.py` writes `knowledge/washout_switch/tested.json` (about 40 seconds). The app's `WASHOUT_TESTED` equals that file (`tests/test_pwa_billboard.py`). Live rule: `scripts/washout.py`, `tests/test_washout.py`.
