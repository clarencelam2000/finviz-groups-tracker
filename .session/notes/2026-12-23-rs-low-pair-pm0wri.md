## 2026-12-23 — Tall RS: missed and misplaced "SPY lower low, stock higher low" marks (RS-LOW-PAIR)

**Status:** #694 and #697 merged; third PR (RS-PAIR-GROUPS / EARLY / LEVEL / HISTORY) merges once checks pass (owner's go given in chat).

- Owner report with two screenshots: EW vs IHI drawn from the wrong day, TXG vs SPY not marked at all.
- Cause: `rsLowerLow()` compared only neighbouring benchmark swing lows (2 sessions each side). TXG: SPY 11/20 689.81 → 12/15 688.57
  was hidden by a small 12/7 low. EW: IHI's small 12/3 low was used instead of 11/20; EW had no low on 12/3, so its line began 12/1.
- Fix: compare with the low the benchmark broke (lowest swing low back to its last close at or under the new low). The stock's
  ends must be its own swing lows; the read adds the stock's days when they differ.
- Check on 197 radar stocks (every 12th name plus 6) vs SPY, 3M view, bars to 12/22: 22 marked before, 80 now. 9 lost theirs: 8 had
  undercut their November low; PDD's low came 3 sessions before SPY's, outside the 2-session window.
- Known: a pair whose first low is left of the view is not drawn (1M won't show an 11/20 start). Only the newest pair is drawn.
- Display only; not a tested signal.

**RS-HIGH-PAIR (owner ask, second PR):** `rsLowerLow` became `rsDivergence(c, rs, done, from, side)`; 'high' negates the closes, so highs
follow the same rules: benchmark higher high, stock lower high, first high not reached since. Up to one pair of each side, highs in orange.
Same 197 stocks vs SPY, 3M: 12 have the high pair (all SPY 11/23 → 12/3), 80 the low pair, none both.

**RS-PAIR-GROUPS, EARLY, LEVEL, HISTORY (owner: "2, 4, 5, 6", third PR):**
- One pure core, `rsPairs()`; `rsDivergence` is its `live`. 15,760 comparisons on 197 stocks (40 end days, both sides): same result as before.
- How often: 3M view 0.7 older low pairs a stock, 1Y 4.4 low and 1.9 high (90th percentile 9), so no cap on faint lines.
- 12/23 data: SPY's 11/20 → 12/15 lower low: 24 of 40 themes, 59 of 136 industries, 110 of 198 ETFs held a higher one. SPY closed over its 12/9 high
  on 12/23 (not confirmed): 12 themes, 56 industries, 68 ETFs have not.
- Choices: tapping hairlines clashes with sliding to read a day, so older pairs are picked with buttons under the chart; what followed is counted from
  the day the pair was confirmed; the first low is offered in Entry & stop but never becomes the default stop; the group filter isn't saved.
- Still display only, untested as a signal. Next on the board: RS-PAIR-STUDY (does it change a trade?), RS-PAIR-SCREEN (Leaders filter; needs a radar field).
