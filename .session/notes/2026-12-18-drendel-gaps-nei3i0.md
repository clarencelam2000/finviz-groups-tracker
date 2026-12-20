## 2026-12-18 — Drendel Gaps: gap zones on charts, Picks gap chip, 10-year gap study

**Status:** safe to close once the PR merges (no open threads).

**What landed (branch `claude/practical-lovelace-nei3i0`):**
- `scripts/drendel_gaps.py` (new): `gap_zones()` (port of the published description of Nick Drendel's
  "Drendel Gaps" TradingView indicator; protected Pine, only the text was read), `active_gaps()`,
  `gap_context()` (how the last bar met the zones alive at the prior close: reclaim / fill_ur / near +
  nearest down gap above in ATR). Constants `GAP_RULE`, `GAP_LOOKBACK_SESSIONS` 126, `GAP_MAX_SHOWN` 8,
  `GAP_MIN_ATR` 0, `GAP_NEAR_ATR` 0.25 — the source publishes no defaults.
- `docs/index.html`: JS twin `gapZones()`/`activeGaps()`; chart boxes (`.pc-gap`, legend "▭ Gaps",
  dashed while the live bar forms), scrub read, Lookup "Gap zones" row, Picks ▭ chip
  (`gapPickChipHtml`, `GAP_CHIP_RES_ATR` 3), Guide `gap_zones`. Release 2026.12.18.3, sw CACHE v187.
- `scripts/price_history.py` `trend_read` adds `gap_ctx`/`gap_zone`/`gap_res_atr` → `trend_latest.json`
  on the next EOD picks run (chip shows nothing until then).
- Study `scripts/analyze_gap_zones.py` (build/report, sections A–G) →
  `knowledge/gap-zones-study-2026-12.md`; ledger rows 88–95; Lab section `gaps`; moaty-metrics entry.
- Tests: `tests/test_drendel_gaps.py` (JS/Python parity, gap_context, chip text), `tests/test_trend_read.py`.

**Findings (Top 30 RS, both market, U&R days, close < 50SMA exit):** reclaimed a gap zone +1.31R
(n 502, inside the shuffled-noise band, ex-2020 +0.58R); + no down gap ≤ 3 ATR above +1.83R (n 331,
above the band); low at a zone without a reclaim −0.08R (n 633, below the band, 1/9 years +); all U&R
+0.65R. Gaps as standalone entries lose to U&R. Top 20 reverses (reclaim +0.38 vs +0.99). Magnet: small
gaps fill (83% of < 0.1 ATR within 20 sessions), big ones mostly don't (22% of > 2 ATR).

**Checks run:** non-browser pytest suite (186 failures, all in 20 Playwright files, which also fail on
default in this sandbox: chromium revision), check_static OK, PWA smoke local all clear, Lookup MOD
screenshot shows the boxes and rows. Live gap_context vs study classes: 518/526 agree (misses = ATR
formula at the 0.25-ATR edge).

**Next:** after the first EOD picks run, check `trend_latest.json` has `gap_ctx` and the ▭ chip shows.
Backlog: DRENDEL-GAPS-ETF / -HISTORY / -MORNING / -FILTER / -TOP20 (SPRINT).
