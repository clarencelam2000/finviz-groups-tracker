## 2026-12-17 — Top-RS U&R chip + market state (follow-through day) on Today

Status: code and tests done on the worktree branch; not pushed, no PR yet (the coordinator opens it).

What landed:
- `price_history.trend_read` / `write_trend_json` / `fetch_price_reads(..., trend=dict)` → DERIVED `data/picks/trend_latest.json` (`TREND_*` constants; EMA9/21 rising, prior-low U&R `uar_pdl`, `stop_atr`). Written by `collect_picks.main()`. Freshness store `trend`.
- `scripts/market_state.py` → DERIVED `data/picks/market_state.json` (SPY/QQQ uptrend parts + follow-through-day state machine; `MS_*`/`FTD_*`). Step in `collect_picks.yml` (`continue-on-error`, only after the picks step succeeded). Freshness store `market_state`.
- PWA: Today facts line (`renderMarketStateLine`), Top-RS chip on Picks rows (`trendChipHtml`) and on Morning `reclaim`/`prior_low` cards (`morningUarChipHtml`), two Guide entries (`market_state`, `top_rs_uar`), release bullets folded into 2026.12.17, CACHE v176.
- Tests: `tests/test_trend_read.py`, `tests/test_market_state.py`, `tests/test_pwa_trend_chip.py`.
- Generated both JSON files from Yahoo (picks date 2026-12-16) so the app shows them before tonight's run.

Next steps:
- After merge: tonight's picks run log should print `trend_latest.json: N tickers` and the market-state step should be green; Today shows two lines, Picks shows chips on Top RS rows with a prior-low U&R.
- TREND-MARKET-STATE-LIVE: confirm both files' `date` = the picks date in `check_freshness`.
