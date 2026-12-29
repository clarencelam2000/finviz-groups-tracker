## 2026-12-28 — Character change, AVWAP finder and chart ATR ideas

Status: CHART-ATR-READ, CHART-OR-ATR and MEASURE-AVWAP built (release 2026.12.28.5). Owner said yes to the character-change stages and the build order.

- First VARS days run checked: 176 names logged at 17:31 ET, radar schema 11, 70 of 70 sampled counts match a recompute from Yahoo bars (each move over the same day's ATR), card shows on the live app.
- Sprint: CHART-ATR-READ, CHART-OR-ATR, MEASURE-AVWAP, AVWAP-FINDER, CHARACTER-CHANGE and its follow-ups, VARS-SCREEN, VARS-VIEWS.
- Owner on AVWAPs: build it and show him, no entries in R yet; he is wary of our criteria limiting us.
- SURFACE-AUDIT added (owner): every read against every place it could show; VARS-SCREEN is its first gap.
- Candle range uses the ATR before the candle; weekly candles use weekly ATRs, because daily bars don't reach back as far as the weekly chart.
- AVWAP-FINDER built (release 2026.12.28.6): on IONQ cut at 2025-03-20, 05-12 and 08-21 it picks the 2025-01-07 high.
- CHARACTER-CHANGE built (release 2026.12.28.7). First version counted "now support" a day after the cross; now price must get 0.5 ATR
  away and come back. AVGO's 50MA was crossed and re-crossed eight times in 2026, so two failed breaks in a row end the old respect, and
  "failed" only counts within 20 sessions. First look against
  any day (+0.29 ATR over 20 sessions): 21EMA bullish change +0.48, bearish +0.25; the 50MA shows no split. Lead for CC-STUDY.
- #751, #752, #753 merged and checked live. SURFACE-AUDIT done: `knowledge/surface-map.md`. No nightly tested list can be screened, saved or alerted on.
- SCREEN-TESTED-LISTS built (release 2026.12.28.8): twelve switches in Themes → Leaders from `SCREEN_TESTED`, saved in scans, read by `scan_alerts.js`.
  Scans saved earlier keep their key; a list that didn't build that night skips its scans. Growth lists left as SCREEN-GROWTH.
- #754, #755 merged; #755 checked live. LIST-MARKS built (release 2026.12.28.9): one line from `listMarks()` on Morning, Watchlist and Positions, tap opens Lookup.
- #756 merged and checked live. SCREEN-MCAP + VARS-ALL built (release 2026.12.29, radar schema 12). Finviz answered 403 after 50 quick screener pages from the cloud, so the seed is
  the 1,000 largest plus caps already in the Picks history; the scheduled refreshes fill the rest. Don't bulk-download the screener.
- PICKS-MORNING-RETHINK built (release 2026.12.29.1): tested lists, cap and VARS as Picks/Morning filters; Morning → Tested entries reads last night's Live edges at 10:05 and 3:30
  (tested on made-up quotes; the first real read is the next session's). Next: the CC-* follow-ups.
- My CSS line in #752 split the 24 px hit-box rule, so four small buttons shrank to 16-17 px live until #753. `pwa_smoke.js` listed them only as
  warnings (23 vs 3) under "all clear": compare the warning count, not just the last line. Test added.

**Character change on lists (CC-SCREEN, CC-STUDY; release 2026.12.29.2, radar schema 13):** nightly read in `scripts/char_read.py`, Live edge `cc`, switches on
Leaders and Picks, Lookup card, list line. Study `knowledge/character-change-study-2026-12.md`: a 50-day that held a stock down 3+ times, then broken, +0.34R vs
+0.07R (a day touching entry and stop counts as stopped); the bearish change is no warning. `edge_board_replay.py --only-cc DIR` adds this edge without the leader-greens folder (not mounted in this session, so
the other edges' replay was left alone). First names from the Dec 28 close: SNOW, DXCM waiting, OPLN entered. Next: CC-EARLY-TAPE, CC-VIEWS, MORNING-TESTED-LIVE.

**Watchlist tab, Renew, Lab sub-tabs (WATCH-TAB, LAB-TABS; release 2026.12.29.3):** #760 merged and checked live. The Morning tab now reads Watchlist (ids and `#morning` links unchanged)
and always opens on the owner's own list; TTL 20 / 42 lives in `worker-positions/src/watchlist.js` with a mirror in the PWA; names already on the list keep their count until renewed ("Renew all").
Every new lab.json section needs a `topic`. `test_pwa_leaders_tested.py` read the checkout's real waves file and broke once the nightly run wrote `character`: tests with made-up radar lists must
also stub `radar_waves.json`. Next: CC-TWO-STEP, then the weekly study with CC-EARLY-TAPE, EDGE-STRICT-STOP, PICKS-FROM-LISTS numbers.

**Two steps and weekly character change (CC-TWO-STEP, CC-WEEK; release 2026.12.29.4):** `screenTestedPass` is the one place tested lists combine (row `b` = either, all else must hold); the same code runs in
`scan_alerts.js`. Weekly reads leave out the week still trading.

**Back over the 30-week (CC-WEEK, CC-EARLY-TAPE; release 2026.12.29.5):** radar `character.w30` + Live edge `w30`; study `knowledge/weekly-character-study-2026-12.md`. RS 90+ +1.06R vs +0.01R; the 50-day break pays
more the fewer stocks are above their 200-day. `edge_board_replay.py --only cc,w30 DIR` replaces `--only-cc`. The list fills from the first evening run after the merge; signals start on a week's last session.
Next: EDGE-STRICT-STOP, then PICKS-FROM-LISTS (numbers to the owner first).

**Ex-leaders restated, Picks buckets measured (EDGE-STRICT-STOP, PICKS-FROM-LISTS; release 2026.12.29.6):** #763 merged and live; its review found the study counted stocks without a 200-day as below it, so the
market ladder was restated before merge (under 35% +0.72R vs +0.22R). `fl` is now `strict` (+0.25R). Picks: `knowledge/picks-buckets-2026-12.md`. Don't change the selector until the owner says so.
Next: owner's answer on PICKS-FROM-LISTS, MORNING-TESTED-LIVE, BREADTH200-EDGES. A wait loop with `pgrep -f NAME` matches its own command line: use the background task's own notice instead.

**PICKS-FROM-LISTS (selector v10, release 2026.12.29.7).** Owner: "Switch the nightly picks list yes as you recommend … move the legacy stuff to a legacy sub tab", unhooked
from Mornings. Picks = Top 30 by RS + eight tested lists, built by `collect_picks.py --lists` right after the radar. Dry run on Dec 28: 109 of 109 stocks came back, 129 rows. Old buckets still
collected, only Legacy → Old picks reads them. Next: PICKS-LISTS-LIVE (first real night ~18:00 ET, then the next 10:05 read).

**2026-12-29, later:** BREADTH200-EDGES parked at the owner's word. New idea QUICK-TESTS written up in `planning/quick-tests.md` (counts only,
no results). Next: his answer on the trade rule, then build. Still open: PICKS-LISTS-LIVE after ~6 pm ET, and the Dec 30 10:05 read.

**QUICK-TESTS built** (release 2026.12.29.9): ⚡ on daily charts, all-stocks file nightly. Check the first nightly step with PICKS-LISTS-LIVE.
