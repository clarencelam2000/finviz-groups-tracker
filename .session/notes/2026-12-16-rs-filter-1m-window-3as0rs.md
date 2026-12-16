## 2026-12-16 — RS vs SPY filter window (1D/1W/1M, default 1M)

**Status:** PR open; safe to close after merge.

- Merged PR #571 (vs SPY today, RS filters, Positions RS chip) after review; CI all green.
- Owner: rarely acts on 1-day RS → pick filter "vs SPY ≥ N pts" now has a window select 1D/1W/1M,
  default 1M (`PICK_FILTER_VS_SPY_TF`, `PICK_FILTER_VS_SPY_TF_DEFAULT`, `vsSpyTf` in state.pickFilters).
- 1W/1M = Finviz Perf Week/Month − SPY perf_week/perf_month from `benchmark/snapshots.csv`, only when
  the row's date equals the benchmark's (`vsSpyMulti()`, row fields `_vsSpyW`/`_vsSpyM`). Morning rows use
  their live-merged EOD row, so 1W/1M there is as of the last close. 1D unchanged.
- The Morning card row "vs SPY today" and the `vs_spy` sort stay daily (intraday is all the 10:05 read has).
- Saved filters from before carry minVsSpy with no window → they now read 1M (intended default).
- Release folded into 2026.12.16.5, sw v170. Tests: tests/test_pwa_rs_today.py.

**Next:** RS-TODAY-LIVE / RS-LINE-LIVE checks from #571 still open in SPRINT.
