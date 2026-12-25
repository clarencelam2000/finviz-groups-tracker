# The washout switch on the app (WASHOUT-SWITCH, 2026-12-25)

The early-leaders list pays as a one-year basket when it is bought after a market washout, with QQQ over its 200-day (`early-leaders-hold-2026-12.md`). This puts that switch where the owner sees it before it turns, and says how far each half is from being met. **The rule and every number in it are OURS, not his.**

## The rule the app reads each night

**On** when both halves are true at the close (`scripts/washout.py`, block `washout` in `radar_waves.json`):

1. **Washed out**: at some close in the last 126 sessions, 35% or fewer of the radar's stocks were above their own 200-day.
2. **Turned**: QQQ closes over its 200-day.

**Near miss (≈):** the share got to 40% or less and QQQ closed 15% or more under its 52-week closing high in the same window. It is shown, with its record, and never turns the switch on. Live, the share is read on today's radar names, which sat a point above the study's own count on 2026-12-15 (37.2% against 36.3%), so a miss by a hair should be seen.

## The concept, and why it can pay

In a washout, funds that must sell drop good and bad companies together. When QQQ is over its 200-day again, money tends to return first to the companies whose story got better during the fall. Those are the names already up the most from their lows with strong company in their industry, which is what the six points measure. In a calm market the same six points mostly find junk that is bouncing.

It can be early. After the May 2008, Feb 2020 and Feb 2022 signals QQQ fell further first (41%, 18% and 26% at the worst inside 126 sessions), and in some washouts QQQ had not closed under its 200-day at all since the first washed-out close.

## Evals

**The list with the switch on and off.** Early leaders (5 or 6 points) in an industry in the top 40% by 200-day trend, bought at the next open, held 252 sessions, one buy a name a year whichever side it falls on; companies worth $1B+ on the day.

| | buys | one year later | QQQ, same days | median name | beat QQQ | doubled | without 2020 and 2025 |
|---|---|---|---|---|---|---|---|
| **On** | 487 | **+47.9%** | +31.6% | +29.6% | 50.5% | 15.8% | +29.9% vs +23.3% |
| Off | 659 | **+14.2%** | +18.0% | +4.6% | 35.8% | 7.7% | +12.4% vs +16.4% |

**Every washout**, average name against QQQ:

| First buys | names | list | QQQ |
|---|---|---|---|
| Jan 2003 | 23 | +22.3% | +15.4% |
| May 2008 | 3 | −23.7% | −27.1% |
| Apr 2009 | 68 | +28.0% | +25.0% |
| Jul 2010 | 4 | +26.5% | +12.5% |
| Sep 2011 | 11 | +16.5% | +10.9% |
| Oct 2014 | 19 | +29.4% | +19.9% |
| Oct 2018 | 19 | +27.5% | +21.3% |
| Feb 2020 | 200 | +56.6% | +43.5% |
| Feb 2022 | 7 | +5.5% | −12.1% |
| Jan 2023 | 107 | +40.6% | +31.5% |
| May 2025 | 126 | +84.8% | +30.2% |

**Other ways to read the washout**, average per washout:

| Washed out by | list | QQQ | ahead | 60 slots, 20% stop, a year | on |
|---|---|---|---|---|---|
| **35% or fewer stocks over their 200-day (the app, the study's rule)** | +28.5% | +15.5% | 11 of 11 | 18.3% | 24.0% |
| QQQ 15%+ off its high | +23.8% | +15.0% | 9 of 12 | 18.6% | 22.3% |
| Either one | +21.8% | +14.0% | 9 of 12 | 18.2% | 30.5% |
| Both | +32.0% | +17.4% | 11 of 11 | 18.6% | 15.8% |
| QQQ's fall alone, the share never at 35% | +2.4% | +13.6% | 0 of 5 | 15.2% | 6.5% |
| Near miss: 35 to 40%, with QQQ 15%+ off | +24.3% | +20.2% | 2 of 3 | 15.8% | 0.8% |

- **QQQ's fall alone is no signal**: 0 of 5. A first version of the app's rule counted either gauge, because the accounts look the same. By washout it was worse (9 of 12), all of it from these five. So the study's share line stays.
- **Near misses:** 3 since 2003 (Sep 2003 −5.2% vs +4.0%, Nov 2009 +28.2% vs +22.4%, May 2023 +50.0% vs +34.1%). Too few to lean on.
- **As an account:** 18.3% a year vs 15.6% for QQQ; 14.0% vs 13.8% in 2003–17, 25.8% vs 18.7% since. **Expect 2 to 4 points a year**, because the rule was picked on this history.

**What holds the figures down:** eleven washouts; 2009, 2020, 2023 and 2025 hold most of the names. Half the names trail QQQ: the payoff is in the doubles. Most companies delisted before mid-2024 are missing; our estimate with them back is +23.9% vs +15.6% a washout (`early-leaders-hold-2026-12.md`).

## Where the market stood on 2026-12-24

Off. The washout half was a near miss: 37.2% of radar stocks over their 200-day on Dec 15 against the 35% line, with QQQ 19.9% off its high on Nov 20. QQQ closed at 680.84 against a 200-day of 688.55, 1.1% under.

## Where each finding goes

| Finding | Number | Floors (halves / best names out / other) | In the app | Told the owner |
|---|---|---|---|---|
| Washout switch, and how far each half is from being met | On +47.9% vs QQQ +31.6%; off +14.2% vs +18.0%; 11 of 11 washouts ahead | account 14.0 vs 13.8 and 25.8 vs 18.7% a year; without the 10 best names +38.6% | Billboard sign `washout_switch` (tag washout), state line on Today's early-leaders card, pop-up, Lab section `washout-switch` | Report 2026-12-25 |
| Industry in the top 40% by 200-day trend | 21.4% a year vs 16.3% for the whole list (20 slots, no stop) | both eras | ▲ and first place on the early-leaders names | Report 2026-12-25 |
| QQQ's fall alone is no signal | +2.4% vs +13.6%, 0 of 5 | five cases | Pop-up table and Lab | Report 2026-12-25 |
| Near misses | 2 of 3 ahead | three cases | ≈ on the card, pop-up | Report 2026-12-25 |

## Review

A fresh reviewer recomputed the figures from the prices with its own code: all of them came out the same. It found ten things, all fixed before the merge: figures credited to the whole list that belong to the ▲ names, "dead companies in" (most are missing), a stale QQQ price shown under tonight's date, "back over" when QQQ had not always been under, on and off counted on separate one-year clocks (now one), and a thin median that the app left out. Its check of the either-gauge rule by washout led to the change above.

**A later check (2026-12-25): companies the price file holds twice.** About 130 renamed companies sit in the file under both their old and new ticker (MMC and MRSH, PSTG and P), so the list could buy one twice. With each kept once: switch on +48.0% a year later against QQQ's +31.6%, off +15.1% against +18.1%, 11 of 11 washouts ahead (+28.6% against +15.6% on average), the account 18.3% a year. The app keeps the figures above; the gap is under a point everywhere. The list of doubles comes with the dated-universe rerun (`scripts/dated_universe/aliases.py`).

## Rerun

`early-leaders-hold-2026-12.md` § Rerun builds the panel; then `python3 -I scripts/early_leaders_hold/switch_card.py` writes `knowledge/washout_switch/tested.json` (about a minute). The app's `WASHOUT_TESTED` equals that file (`tests/test_pwa_billboard.py`). Live rule: `scripts/washout.py`, `tests/test_washout.py`.
