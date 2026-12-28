## 2026-12-28 — Manual-entry test: pick the Shares button exactly

**Status:** PR open, test only.

- After PR #731 merged, `playwright-shard (1)` failed on the default branch: `test_shares_sizing_derives_risk` clicked `text=Shares`, which now also matches the Sales growers list on Today ("RS 90+ with 10%+ new shares", "NAVN shares +432%" and so on), 10 elements in strict mode.
- Fix: the test clicks the size-mode button by its `manualSetSizeMode('shares')` handler. No app change.
