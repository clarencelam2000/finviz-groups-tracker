# Stocks that move with SPY (SPY-LINKED, 2026-12-24)

Follow-up to `winners-losers-2026-12.md` and `big-volume-breakout-2026-12.md`, where correlation with SPY kept sorting trades. Here it is one fixed level, tried on
stocks no study here had used: ranked 51-100 by RS.

**Linked** = the stock's daily moves had a correlation of 0.5 or more with SPY's over the last 60 sessions, read the evening before.

> **Checked later on 2008 to Feb 2018 (`spy-pairs-study-2026-12.md`):** compared within the same month or day, stocks under 0.2 trail in all six cuts again (Top 30 undercuts −0.51R and −0.07R),
> but too noisily to confirm it alone; the plain average is higher (+0.44 vs +0.21R) because half of them came in 2016–17. The linked end (0.5+) added nothing there: +0.15 vs +0.23R on undercuts.

## Headline

1. **It passed the bar written beforehand on ranks 51-100: clearly on undercuts, narrowly on breakouts.** Undercuts +0.32R linked against −0.02R; prior-day-high breaks
   +0.10 against −0.09R. Both eras agree on both. Against the same day's other trades the breakouts were level (+0.04R).
2. **On the Top 30 it is much bigger:** breaks +0.58 against −0.05R, 21EMA undercuts +0.80 against +0.20R, other undercuts +0.80 against +0.14R.
3. **With #1 in industry it stacks, on the Top 30 only.** Undercuts: both +1.50R, #1 alone +0.50R, linked alone +0.24R, neither **−0.17R**.
4. **The weak end is the most reliable part, and it earns a mark.** Stocks that move on their own (correlation under 0.2) lost on breakouts and undercuts in all three rank bands:
   breaks **−0.29R against +0.08R**, undercuts **−0.19R against +0.26R** (ranks 1-100). They also trailed the same day's other trades in all six cuts. **Drug and biotech stocks on the Top 30 do the opposite**, so
   the mark leaves them out.

Tables: `entries_exits/spy_linked.md`. The app's current exits, 2018-26.

## The bar, line by line (ranks 51-100)

| Written before the run | Prior-day-high breaks (15,126 linked) | Undercuts (7,742 linked) |
|---|---|---|
| Linked beats the rest | +0.10 vs −0.09R | +0.32 vs −0.02R |
| Same sign before 2022 and since | +0.23 / +0.12R | +0.48 / +0.16R |
| Ahead of the same day's others | +0.04R, 4 of 9 years: level | +0.19R, 5 of 9 years |
| Ahead without its top three stocks | +0.03 vs −0.15R | +0.16 vs −0.10R |

## The weak end: under 0.2

| | Top 30 | 31-50 | 51-100 |
|---|---|---|---|
| Breaks: low / the rest | −0.21 / +0.19R (4,842) | −0.37 / +0.07R (2,597) | −0.32 / +0.03R (6,318) |
| Against the same day's others | −0.14R, behind in 7 of 9 years | −0.25R, 7 of 9 | −0.22R, 6 of 9 |
| Undercuts: low / the rest | −0.12 / +0.41R (2,999) | −0.20 / +0.26R (1,492) | −0.25 / +0.16R (3,778) |
| Against the same day's others | −0.47R, 9 of 9 | −0.15R, 4 of 9 | −0.22R, 6 of 9 |

- Under 0.1, 0.2 and 0.3, 40 sessions, and QQQ in place of SPY all agree. The lower the cutoff the worse the breakouts: −0.18, −0.29, −0.33R.
- **Biotech, drug makers and diagnostics are the exception.** On the Top 30 their low-correlation stocks did better than the rest: breaks +0.09 vs −0.24R (772), undercuts +0.35 vs
  −0.50R (500). Without its top three stocks the low side is still ahead but loses money. Not so on ranks 31-50.
- **What the mark is, Top 30 without those industries:** breaks **−0.27 against +0.23R** (4,070), undercuts **−0.21 against +0.52R** (2,499), behind the same day's others in
  7 and 8 of 9 years. The exception was found in the pull request review, after the first read; the mark's sign doesn't depend on it.
- **Luck:** 0.1% or less for breaks and undercuts, on the Top 30 and on 31-100, with results flipped in blocks by stock, month and quarter. That doesn't pay for trying a few
  cutoffs, but every cutoff from 0.1 to 0.4 points the same way.
- They still win: 12% of the low breaks did, 3.2% made 5R+ (4.9% of all breaks in the table do).
- The hint came from the least-linked fifth in the two earlier studies; ranks 51-100 are new stocks and days for the idea, but not for the 0.2 line, which was drawn after the
  dose table was read. Hence the neighbours.
- Weakest cut: undercuts on ranks 31-50, behind the same day's others in only 4 of 9 years.
- Only stocks within 4 ATR of their 50-day average were tested, so the mark is limited to those.
- Why a trader might expect it: these moves come from the stock's own story (gold, oil, a deal, a one-off report), so there is no broad buying behind the breakout.
- On an average evening of the last year 8 of the Top 30 were under 0.2.

## Reading it

- **Dose:** not a smooth climb. Under 0.2 is the worst end nearly everywhere, 0.2 to 0.6 is mixed, 0.7 and up is best in all six sets (+0.55 to +2.66R).
- **Neighbours:** 0.4 and 0.6, 40 and 120 sessions, and QQQ in place of SPY all keep the sign. QQQ reads a bit stronger (breaks +0.35 vs −0.11R). Beta does not do the same job:
  2.5 or more made −0.02R on breaks.
- **It isn't ADR, size or beta in disguise:** linked leads inside every slice of each.
- **It makes money only when the market goes up.** On the Top 30, linked breaks led in every year but 2021. In 2021, 2022 and 2026 both groups lost money
  (393 to 851 linked breaks a year). Undercuts with the market not up: +0.13 vs +0.02R.
- **Exception:** 21EMA undercuts on ranks 31-50 went the other way (+0.21 vs +0.34R, 717 linked trades).
- Beyond R: linked trades won slightly more often (18 vs 14% on breaks) and made more 5R+ (6.3 vs 4.2%). On a flat 20-session hold against QQQ they were behind on average
  (−0.2 vs +0.4% on breaks), so this shows in managed trades, not in buy and hold.

## A mark for the weak end, none for the linked end

A mark on a row is for choosing between tonight's names, so the test that counts is against the same day's other trades. Away from the Top 30, where the idea came from, that
is +0.04R on breakouts and mixed on ranks 31-50. Part of the edge is therefore *when* many stocks move with the market, not *which* one to buy. On the Top 30 the same-day gap is
large (+0.53R on breaks), but that is where it was found. The weak end passes the same test in every band, so it gets the mark.

## Which stock, or when? (added the same day, table K)

Both. Fifths by trades, lowest to highest:

| | Top 30 breaks | Top 30 undercuts | 31-100 breaks | 31-100 undercuts |
|---|---|---|---|---|
| **When:** share of the Top 30 that follows SPY | −0.07 → +0.46R | +0.27 → +0.55R | −0.18 → +0.39R | −0.11 → +0.60R |
| **Which:** the stock against that day's average | −0.20 → +0.38R | −0.13 → +0.81R | −0.18 → +0.08R | −0.10 → +0.26R |

- On Top 30 breaks *when* climbs at every step (−0.07, −0.02, +0.05, +0.20, +0.46R), more before 2022 (+0.69R) than since (+0.34R).
- On Top 30 undercuts it had nothing before 2022 (−0.04R).
- *When* is a lead, not a result: days next to each other share the reading, so it needs the luck test by quarter and a comparison with the signs Today already has
  (sprint LEADERS-LINKED).


## Limits

- The idea came from Top 30 and off-list trades; only ranks 51-100 are a new set of stocks and days. The same stocks appear there on other dates.
- Today's stock lists; names that delisted are missing. The 0.5 level was picked on the earlier trades.
- About 6 of the Top 30 were linked on an average evening of the last year.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Linked stocks, undercuts | Ranks 51-100 +0.32 vs −0.02R; Top 30 +0.80 vs +0.14 to +0.20R | Passed: bar on new stocks, eras, neighbours. Weak: 5 of 9 years | Lab; no mark: smaller and level with the same day's others off the Top 30 | 2026-12-24, chat |
| Linked stocks, breakouts | Ranks 51-100 +0.10 vs −0.09R; Top 30 +0.58 vs −0.05R | Passed narrowly: level with the same day's others on 51-100 | Same | 2026-12-24, chat |
| Linked and #1 in industry | Top 30 undercuts +1.50R; neither −0.17R | Failed on ranks 31-50 and 51-100 (#1 linked no better) | Lab | 2026-12-24, chat |
| Moves on its own (under 0.2) | Breaks −0.29 vs +0.08R, undercuts −0.19 vs +0.26R | Passed: six of six cuts, both halves, same day's others, neighbours, luck ≤ 0.1%. Level drawn after the dose table | Mark on Picks rows (Top 30, drug industries left out), Lab | 2026-12-24, chat |
| Drug and biotech stocks, under 0.2 | Top 30 breaks +0.09 vs −0.24R, undercuts +0.35 vs −0.50R | Failed as its own rule: loses money without its top three stocks, not on 31-50 | Left out of the mark | 2026-12-24, chat |
| How many leaders follow SPY | Top 30 breaks −0.07R (fewest) to +0.46R (most) | Not run: luck by quarter, against Today's other signs. Weak: undercuts before 2022 | Sprint LEADERS-LINKED | 2026-12-24, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py build --app-list --top 100 --cache /tmp/bars10y --out /tmp/ee_app/top100     # ~8 min
python3 scripts/analyze_spy_linked.py --cache /tmp/bars10y --app /tmp/ee_app/top100 --md knowledge/entries_exits/spy_linked.md      # ~1 min
```

Check figure: Top 30 prior-day-high breaks, linked, **+0.58R on 5,818 trades**. Subagent work: the pull request review only (it found the drug-industry exception).
