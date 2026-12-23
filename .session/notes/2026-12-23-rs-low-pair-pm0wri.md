## 2026-12-23 — Tall RS: missed and misplaced "SPY lower low, stock higher low" marks (RS-LOW-PAIR)

**Status:** PR open, waiting for the owner to merge.

- Owner report with two screenshots: EW vs IHI drawn from the wrong day, TXG vs SPY not marked at all.
- Cause: `rsLowerLow()` compared only neighbouring benchmark swing lows (2 sessions each side). TXG: SPY 11/20 689.81 → 12/15 688.57
  was hidden by a small 12/7 low. EW: IHI's small 12/3 low was used instead of 11/20; EW had no low on 12/3, so its line began 12/1.
- Fix: compare with the low the benchmark broke (lowest swing low back to its last close at or under the new low). The stock's
  ends must be its own swing lows; the read adds the stock's days when they differ.
- Check on 197 radar stocks (every 12th name plus 6) vs SPY, 3M view, bars to 12/22: 22 marked before, 80 now. 9 lost theirs: 8 had
  undercut their November low; PDD's low came 3 sessions before SPY's, outside the 2-session window.
- Known: a pair whose first low is left of the view is not drawn (1M won't show an 11/20 start). Only the newest pair is drawn.
- Display only; not a tested signal.
