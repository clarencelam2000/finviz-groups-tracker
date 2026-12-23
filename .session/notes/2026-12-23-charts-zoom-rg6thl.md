## 2026-12-23 — 21EMA pullback study; chart zoom, older replay and more

**Status:** see the PRs; owner approved the list and merging on green (2026-12-23).

**Landed**
- U&R-21-BENT: "closed under the 9EMA before the undercut" replaces the 5-session slope (+0.71R vs −0.21R since 2022, 9 of 9 years). Shuffled data matches it in 10–32% of runs, so Lab only.
- CHART-ZOOM: ⤢ Zoom from Measure (`docs/CLAUDE.md` `PC_ZOOM_MIN`). Browser tests reach the app's private functions through `_expose` / `__ev` in `tests/test_pwa_chart_zoom.py`.
- REPLAY-OLDER: older days from the worker's past windows, joined for Replay only; the date is a picker (`docs/CLAUDE.md` `PC_DEEP_DAYS`).
- CHART-AVWAP: ⚓ VWAP shares Zoom's place in Measure's row (`PC_AVWAP_KEY`).
- PAST-SIGNALS: `undercutNext`, checked against `exit_trade` in its test. CHART-SHARE: ⇩ Image (`PC_IMG_SCALE`); not tried on a real iPhone.

**Next:** CHART-KEEP (one picture per trade; new storage = ask). Study leftovers: RECLAIM-WATCH, RECLAIM-INTRADAY.
