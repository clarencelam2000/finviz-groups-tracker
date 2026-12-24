## 2026-12-24 — $1B+ breakouts tested off the Top 30

- **Status:** in one pull request; safe to close once merged.
- **Landed:** `scripts/analyze_big_volume.py`, `knowledge/big-volume-breakout-2026-12.md`, ledger 223–227, three dollar volume features, Lab section corrected.
- **Result:** $1B+ fails off the Top 30. Stocks that move with SPY lead on 8 of 8 breakout cuts. Don't sell a breakout just because it closed back under the entry.
- **Trap:** daily bars can't order the entry and the stop on days that touch both; counting them as stopped made "wait for the close" look better than it is.
- **Next:** SPY-LINKED, then charts (CHART-LINKED-FLIP, CHART-COMPARE).
