## 2026-12-15 — Yahoo unadjusted splits fixed at the source (SPLIT-ADJ)

**Status:** PR open (docs/ + worker/ change → owner tier). Safe to close once it merges; then SPLIT-ADJ-LIVE.

**Owner ask:** stop patching Yahoo split problems one at a time (EMBJ, SPWR, the 2.5× PRICE-BREAK cut).

**Finding:** Yahoo lists every split when asked (`&events=split`), including the ones it left unadjusted.
Over 2,584 tickers × 2y: 126 listed splits, 2 real ones unadjusted (EMBJ 4:1, SPWR 1:35) + 2 ≤3% stock
dividends. 24 one-day moves > 2.5× with no listed split: 17 real news (volume 12.8×–7,654×), 7 bad
data/artifacts. The old cut-at-any-2.5× rule cut all 17 news names; live app showed MRNA (+177% on 8/19)
as "likely an unadjusted split" with no 200MA.

**Landed (this PR):**
- `scripts/yahoo_splits.py`: `clean_chart()` = apply listed unadjusted splits (history kept) + cut only
  jumps with no listed split and no share/dollar volume surge (stale quote, unlisted split).
- Wired into `price_history` (ATRP, close_spark, 21EMA), `theme_radar` (→ basket_etfs, leaders, idx),
  splits-only in `archive_bars`, `bars_scoreboard`, `analyze_r_expectancy`. `after_price_break` removed.
- Worker `/bars`: `splitAdjustChart` + `splits` in the response. PWA `barsAfterBreak` gets the volume
  rule (`breakIsReal`), grey "Yahoo left the 4:1 split … unadjusted" note. Release folded into
  2026.12.15.7, sw v160.
- Tests: `tests/test_yahoo_splits.py` on 8 real trimmed payloads (`tests/fixtures/yahoo_splits/`),
  worker vitest on the same fixtures, PWA↔Python parity + constant-equality in `test_pwa_card_chart.py`.
- Verified: theme_radar dry run over the 2,584 cached payloads (2 splits applied, 4 cuts, 0 on news);
  local PWA with the new worker logic: EMBJ full year, ATR 3.5%, MRNA full year + 200MA, no page errors.
- Doc: `knowledge/investigations/yahoo-unadjusted-splits-2026-12-15.md`.

**Decided myself (told owner):** 3× volume line (gap 2.3×/1.9× vs 12.8×/4.6×); 0.5 match margin; skip
splits < 1.2× (stock dividends); research scripts get splits only, no cut; theme_breadth left (spark has
no events) → SPLIT-ADJ-BREADTH.

**Next:** SPLIT-ADJ-LIVE, SPLIT-ADJ-BREADTH.
Sandbox: Python Playwright needs `/opt/pw-browsers/chromium*-1259` → `-1243` symlinks (not committed).
