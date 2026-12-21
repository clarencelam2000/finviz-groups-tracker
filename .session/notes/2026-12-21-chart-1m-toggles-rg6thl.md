## 2026-12-21 — Price chart: 1M range + consistent legend toggles

Status: PR open, safe to close once merged.
- `PRICE_CHART_RANGES` gains 1M (21 sessions); the default stays 6M.
- New `ovToggle()` helper: 9EMA, RMVP, MA tags, Gaps, 7+ ATR, RSI and MACD are all outlined chips; when off they're dimmed and struck through (RSI/MACD used to show ▸/▾ with no strike). Items that are always drawn (21EMA/50MA/200MA/RS line) stay plain text.
- Release: folded into 2026.12.21.4; sw CACHE v219.
- 4 failures in tests/test_pwa_group_etf_lookup.py happen without this change too (sandbox), so they aren't caused by it.
Follow-up ideas offered to the owner (not built): CHART-QOL in SPRINT.
