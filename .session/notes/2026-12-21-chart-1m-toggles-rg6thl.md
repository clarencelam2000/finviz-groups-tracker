## 2026-12-21 — Price chart: 1M range + consistent legend toggles (PR #649)

Status: owner asked to merge (2026-12-22); safe to close once merged and the live check passes.
- `PRICE_CHART_RANGES` gains 1M (21 sessions); the default stays 6M.
- PC-CLOSE: on 1M the price scale follows the candles (`PC_CLOSE_SESSIONS`, `PC_CLOSE_MA_SLACK`); a far 50/200MA is noted in the legend (`pcOffScale`, "200MA ↓ 57.13"). Found in review: KOD's candles used 48% of the height at 1M.
- `ovToggle()`: 9EMA, RMVP, MA tags, Gaps, 7+ ATR, RSI, MACD are 24px outlined chips, struck through when off, with their ⓘ kept on the same line. Always-drawn lines stay plain text.
- Release 2026.12.22 (folded entry, new version so the What's New dot fires), sw CACHE v219.
- Tests `tests/test_pwa_chart_toggles.py`. Local browser tests need the chromium_headless_shell-1260 symlink (sandbox only).
Next: owner picks from the chart ideas list (SPRINT CHART-QOL).
