## 2026-12-31 — Bearish rejection marks on the price charts (MA-REJECT)

**Ask:** CDNA, 12/30: highs reached the 21EMA from under and closed below, nothing drew it.
**Cause:** MA tags are bullish only. The Character read stays "broke below": a hold needs a close 0.5 ATR
below first (CDNA's lowest was 0.40 ATR under since the 12/23 break), then a retest and 0.5 ATR away again.
**Landed:** `maRejectEvents()` ▾ marks + tap read (daily only, not tested by any study); the broken-line
sentence says what a hold takes; missing "·" in the chart read; RSI/MACD pane labels on a backing.
**Not changed (owner's call):** the Character rule itself (also `char_read.py` and Live edge `cc`).
**Open:** MA-REJECT-DAY on SPRINT (▾ on 1D / cards / weekly).

**Owner follow-up, same day:** "lower it to 0.3", then merge. Done for the daily 9 and 21EMA only
(`PC_CC_AWAY_EMA` / `char_read.AWAY_EMA`); 50MA, weekly and Live edge `cc` keep 0.5. CDNA 12/30 now reads
"now resistance"; on 60 picks, 2 years, 21EMA changes go 227 → 411 (supersedes "Not changed" above).
