## 2026-12-30 — Gap trade on companies as they were, near the 50-day, and the Picks live labels

**Status:** #776 and #777 merged, live app checked clean. #778 (Lab → Reading, study-rounds write-up, rule 22) merged on his say-so. Fourth PR, GAP-TODAY, is open and his to merge.

- **GAP-DATED:** opens over the prior high, Top 30 by RS, on dated names: +0.12R (today's companies +0.21R with the same code). Split by distance from the 50-day the evening before: within 2 ATR +0.22R (2018–26) and +0.26R
  (2008–17), further above +0.05R and −0.01R; holds at $5B and $10B. Study `knowledge/live-labels-2026-12.md`, script `scripts/analyze_live_labels.py`.
- **LIVE-LABELS:** none of the Picks live labels beats the others in both periods, so they stay plain descriptions.
- **App:** Picks live opens with the gap trade's names (evening, premarket, after the open with R so far); `GAP_TESTED` is dated; Live edges `gp` tags near / far and its yardstick is the dated replay.
- `scripts/dated_universe/{aliases,patch}.py` and `aliases.json` are byte-for-byte from open PR 737, so either can merge first. PR 737 also edits the "Read every tested R here as too high" line: keep both sentences.
- The panel lives only in the container (`/tmp/el`); the study doc has the build steps.

**Next:** LEVEL-PUSH-LIVE (read the worker's log and one real push on the first market day), GAP-NEAR-PUSH (idea), LINKED-SIGN-EARLY.

### Second PR: what separates winners from losers (GAP-FILTERS / GAP-CHECKS)

- Owner ask: more filters on the gap trade (market state, ETF, industry, peers, averages). 240 reads, then three rules, then 2002–07 read once: 3 of 3 +0.67 / +0.44 / +0.50R, none −0.16 / −0.43 / −0.27R. Review caught two things, both fixed: the study's near check used Wilder's ATR while the nightly job uses the radar's plain average (`ext_app` now), and "2 of 3" mixed evenings in and out of the zone (+0.56R vs +0.01R), so the app keeps them apart (`gapCell`). Study `knowledge/gap-filters-2026-12.md`, script `scripts/analyze_gap_filters.py`.
- Nightly `scripts/gap_checks.py` (after Closest ETFs) writes `data/themes/gap_checks.json` + append-only log; Picks live groups names by checks met; Billboard sign "Nasdaq 4–15% below its high" (on tonight, 11.2%, climbing out).
- The feature library's `context()` takes `member=` (a dated member table), and has 26 new features.
- **Next:** check the first nightly run wrote gap_checks (red step otherwise), GAP-CHECKS-LIVE after ~50 closed trades, ZONE-OTHER-ENTRIES.

### Third PR: Lab → Reading and the surface check (LAB-READING / SURFACE-CHECK)

- Owner asks (his words in rule 22 and SPRINT): a place in the Lab for dossiers and write-ups; a write-up of this conversation's rounds, merged; an honest look at what #777 left hidden; and all of it in rules, code and guidance.
- `scripts/build_reading.py` → `data/research/reading.json`; the app fetches the markdown from `knowledge/` on the default branch when opened, so an unmerged write-up shows "didn't load" in the live app.
- Surface check on #777: Today named none of the 3-of-3 stocks, Lookup and Picks said nothing. GAP-TODAY fixes that next.

### Fourth PR: the gap trade on Today (GAP-TODAY)

The first surface check's two misses: names, price to open over and tested stop now open Today; Lookup and the open Picks row show a stock's own checks. Next ideas: GAP-NEAR-PUSH (a push when one of these opens over its high), GAP-CHECKS-LIVE.

### Same PR, fifth piece: the Nasdaq's averages and how much a stock moves (GAP-TREND / GAP-WIDTH)

- Owner ask after seeing MRNA's wide bar on the list: every major MA, order and direction for the indexes, and ATR / ATRP / stop width inside each earlier finding. Frank answer: only partly tested before.
- 386 reads. Two held in 2002–07, 2008–17 and 2018–26: QQQ back over a still-falling 50-day (the turn), and ATR ≤ 4% of price (calm). In the zone a calm stock with 2 checks beat a bigger mover with 3 every time, so Today's card, Picks live and the chart flip now lead with calm names.
- `gap_checks.json` gained `trend` and per-name `a` (additive, schema 1); the CSV header is unchanged. On Dec 29 the turn was on (4th close) and MRNA moved to the bigger movers.
- First `--log` run wrote the feature library page from the wrong feature list and dropped rows; restored, `page_meta` now reads the page itself, with a test.
- **Next:** TURN-OTHER-ENTRIES, CALM-BIG-CAPS; still to check: the first nightly gap_checks run.

### Fifth PR: the gap trade's other surfaces, and its market reads on every Live edge (GAP-SURFACES / TURN-EDGES)

- Owner asked for surfaces beyond Today ("Leaders tab or scanner, etc"). Missing were Leaders, saved scans and their evening alert, Picks filters, closed Picks rows and watch cards. All added; the bell on Today's gap card saves the scan and switches its alert on. The first night after switching it on is a silent baseline in the worker.
- TURN-EDGES: the Nasdaq 4–15% below its high sorts all nine other Live edges (+0.64 / +0.21 / +0.60R vs +0.25 / +0.04 / +0.04R; 26 of 27), and under the 200-day it decides (+0.38 / +0.32 / +0.51R vs −0.17 / −0.40 / −0.28R). The turn doesn't carry over.
- Live edges now shows each list's dated result for tonight's market; the old "QQQ under its 200-day" lines and the blanket "perhaps double" note are gone from the nine lists.
- **Next:** check the first nightly gap_checks run and a first evening alert (needs the owner's tap), CALM-RECLAIMS, EDGES-DATED-REST.

### Eighth PR: the gap trade's names before the open (GAP-NEAR-PUSH, CALM-RECLAIMS)

- #780 merged on his say-so; live app clean, `smoke_live` and `pwa_smoke` green. **LEVEL-PUSH-LIVE:** the level cron ran every 5 minutes with status success, 17 of 24 watched stocks had an alert sent by 11:13 ET (read-only D1 count).
- GAP-PREOPEN (`knowledge/gap-preopen-2026-12.md`): a 9:20 price over the prior high opened over it 70% (81% when 0.5%+ over; calm 64% and 75%); 9:35 costs +0.02R on average. Same stock minutes apart, 45 sessions: price facts, not returns.
- `worker-positions/src/gapPush.js` on the existing cron: 9:20 and 9:35 ET, names from the bell's saved scan, levels from the nightly radar file, no migration, no new secret, no writes. A failed check pushes that it failed. `wrangler.toml` turns worker logs on. Deploys on merge. No scan with its bell on exists yet, so nothing is sent until he taps it and an evening run follows.
- Radar `reclaims` items carry `a` (ATR % the evening before); Live edges puts calm reclaims first. Shows after the first nightly run with this code.
- **Next:** GAP-PUSH-LIVE (read the `gap_push` log line the first morning with the bell on), first nightly `gap_checks` run.
