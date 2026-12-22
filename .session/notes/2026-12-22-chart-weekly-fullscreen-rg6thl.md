## 2026-12-22 — Charts: weekly candles and full screen

Status: PR open, for the owner to merge. #653 (Measure divergence, trade story) merged and live, smoke clean.
- CHART-WEEKLY: no data collection change. Daily bars were never stored; the ticker-lookup worker asks Yahoo live. `/bars?t=X&tf=w` pulls 5y and returns weekly bars; the PWA fetches them only when W is on. `_priceCharts` stays daily; `pcBars()` swaps.
- CHART-FULLSCREEN: `#chart-full`, tools copied in and out.
- Fixed on the way: ⓘ inside the chart flipper opened the Guide behind the flipper (z-index).
Next: after merge, `curl ".../bars?t=NVDA&tf=w"` must say `"tf":"w"` (the worker's weekly path has only run locally on live Yahoo data). Remaining ideas: SPRINT § CHART-QOL.
Review round (PR #654): 9 findings plus one older bug, all fixed. Main ones: weekly history cut on volatile names (STEM 262 weeks → 6; the cut now runs on daily bars in the worker), bars swapping mid-slide, D → W → D changing a measurement, RS strip vanishing when a benchmark fails, handles off their lines in full screen.

#654 merged; live check done: `/bars?tf=w` gives 262 weeks for NVDA, STEM, SPY, BRK.B, and W + full screen work in the live app.
- CHART-TODAY-5M (next PR): 1D pill, worker `/bars?tf=5`. Checked on real NVDA data for pre-market (12/22) and a full session (12/21). After merge: `curl ".../bars?t=NVDA&tf=5"` must say `"tf":"5"`, and open 1D in market hours to see it refresh.
- #657 review: 14 findings plus an older narrow-phone overflow, all fixed. `extWindows` now knows half days, so `/ext` is right overnight after one too (next: 12/24).

#657 merged; live check done 08:46 ET: `/bars?tf=5` right for NVDA, SPY, BRK.B; WBX and STEM had no pre-market trades (`no_bars`); prices moved between two reads; live smoke clear.
- CHART-1D-DAILY (next PR, owner ask): daily levels on 1D (`dayHtf`). CHART-TAP-LEVEL dropped.
- #658 review: 7 findings fixed. After the close, RMVP, gaps and tags use the settled daily bar, so 1D equals the daily chart; during the session RMVP is as of the last close and says so.

#658 merged; live check done 10:10 ET: release 2026.12.22.7, 1D daily levels right on NVDA and AAPL, live smoke clear.
- CHART-LEGEND-FOLD (next PR): the legend had grown to 5–6 rows; switches fold behind ☰ Lines (`open` in the overlay prefs). Also fixed: a daily average cut off at the chart's edge on 1D in pre-market.
- #659 review: 5 findings fixed (lines on but not drawn were listed; ☰ Lines tap size; button with nothing behind it; Guide text; "last close" on far RMVP).

#659 merged; live check done: release 2026.12.22.8, all runs on the merge green, live smoke clear.
- CHART-FEEDBACK-1222 (next PR, owner asks): Measure's line now joins like with like, RS in Measure, ★ watchlist day, RS end dot gone, 1D taller without RSI / MACD, Lookup uses the chart source switch. Checked on APG (11/3 → 12/2 and 12/3, the owner's screenshots) and BOX 1D on live prices.
- MEASURE-FIB waits for the owner to confirm the restated intent. CHART-5D is the next own idea.
- #660 review: 9 findings fixed (TradingView frame kept through Lookup redraws with `lookupPaint`; Retry on failed prices; watchlist redraw waits for the finger; weekend adds on W; note on cut history). Found while testing: a failed load was asked for again when SPY landed later and stuck on "Loading…"; `cardChartBodyHtml` and the group ETF card now only wait for loads that haven't answered.

#660 merged by the owner; live: release 2026.12.22.9, smoke clear. The owner allowed merging own PRs this session, following the process.
- MEASURE-FIB (next PR). Divergences moved from wicks to closes (owner's question; RSI peaks on the closing peak). Trade-off: an undercut that only the wick made, closing higher, is no longer called a lower low.
- #661 review: findings fixed (dated "gave back", capped; full screen repaints after its height is set; a leg the other way when the closes give none; new high always named; What's New picture retaken on closes). Left as is: the read can be a line taller, and at 320 px ‹ › wrap while measuring.

#661 merged (bc779600) and live as 2026.12.22.10; smoke clear.
- CHART-5D (next PR): 5D pill, new worker answer `/bars?tf=15`. The worker deploys on merge, so 5D says "didn't load" for the minute between Pages and the worker.
- #662 review: 4 findings, all fixed (picks kept per view, clock changes, thin closes, split and `prev`); asks Yahoo for 6 days and keeps 5. Not checked: 5D before 09:30 ET on live data.

#662 merged by the owner; worker deployed, live 5D answer and smoke checked.
- CHART-EARNINGS (next PR). Yahoo's chart API has no earnings (`events=earn` comes back empty), so only names in today's Picks have a date.
- #664 review: 7 findings, 6 fixed; the worker's copy of the date parser is tracked as EARN-YEAR-WORKER.
- RS-TALL added to #664 (owner idea). Five layouts screenshotted on live MU / AVGO; reasons for the pick are in `docs/CLAUDE.md` § `RS_TALL_PX`.

#664 merged by the owner (f63be5dd); live checks green. Owner went to bed: work on, autonomously.
- CHART-REPLAY (next PR).
- #667: replay reviewed (12 findings, 10 fixed), CI green; the merge is left to the owner. CHART-SINCE added to the same PR (one branch only).
- CHART-SINCE reviewed (9 findings, 8 fixed; the all-digit symbol one left, no US ticker is). Status: waiting on the owner's merge of #667. Next: CHART-DOUBLE-TAP, CHART-SHARE.
