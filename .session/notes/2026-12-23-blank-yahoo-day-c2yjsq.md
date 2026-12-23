## 2026-12-23 — Charts skipped Dec 22: Yahoo blanked the day (BARS-HOLE)

- Status: PR open. Merging deploys the ticker-lookup worker; after that check NVDA `/bars` has 2026-12-22 and `filled`.
- Cause: at 10:24 ET on 12-23 Yahoo's daily chart returned 2026-12-22 with every field null (NVDA, SPY, AAPL, QQQ, MSFT, XOM, ^GSPC and more). `barsFromChart` drops null closes, so charts went 12/21 → 12/23 and 12/23's % covered two days (NVDA -4.97%; real 12/22 bar 134.44 / 136.45 / 133.89 / 134.93). The gap shown on 12/23 was 12/22's.
- Not affected: Finviz snapshots, and the 12-22 evening radar and picks, which ran before the blank.
- Fix: rebuild from 15-minute bars (worker `repairDaily`, Python `yahoo_splits.repair_daily`). On 12/16–12/21 the rebuilt close was within 0.18% of the daily one; the worker uses the official close. Volume ran 0.4–2x the daily figure.
- The 10:05 ET morning read on 12-23 likely computed its 21EMA without 12/22 if Yahoo was already blank then (not checked).
- Next: BARS-HOLE-REST on SPRINT.
