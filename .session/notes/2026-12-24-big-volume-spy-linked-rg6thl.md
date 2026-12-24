## 2026-12-24 — $1B+ breakouts tested off the Top 30

- **Status:** in one pull request; safe to close once merged.
- **Landed:** `scripts/analyze_big_volume.py`, `knowledge/big-volume-breakout-2026-12.md`, ledger 223–227, three dollar volume features, Lab section corrected.
- **Also landed:** `scripts/analyze_spy_linked.py`, `knowledge/spy-linked-study-2026-12.md`, ledger 228–233.
- **Result:** $1B+ fails off the Top 30. Stocks that move with SPY (0.5+) pass on ranks 51–100, narrowly on breakouts. Don't sell a breakout just because it closed back under the entry.
- **Trap:** daily bars can't order the entry and the stop on days that touch both. Give a range, keep days bought at the open or closed under the stop as stopped, and count total R (the review caught our first try).
- **Best result:** under 0.2 lost in 6 of 6 cuts, also against the same day's others: shipped as the Picks chip "Moves on its own" (OWN-MOVES-MARK; radar `reclaims.own`, so it shows after the next nightly radar run). Drug industries left out: reversed on the Top 30.
- **Next:** LEADERS-LINKED (the "when" half of SPY-LINKED, as a market sign), CHART-COMPARE.
- **Then:** CHART-LINKED-FLIP: `pcFlipSync()` / `pcFlipBar()` in `docs/index.html`; the flipper under the full screen stays the one source. Tests `tests/test_pwa_flip_full.py`. Also the four low items from #712's review (`own_moves` on SPY's dates). Next: CHART-COMPARE.
