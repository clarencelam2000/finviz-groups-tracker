## 2026-12-10 — Theme breadth "overheat" replication (THEME-BREADTH research)

**Status:** PR open (docs only); safe to close.
**Why:** owner shared a TSF post (cyber theme tops when most names are above 10 SMA + 21 EMA) and asked to replicate and test for any theme.
**Landed:** `knowledge/theme-breadth-overheat-2026-12.md`; SPRINT row THEME-BREADTH. Rebuilt the measure from CIBR holdings + Yahoo bars (83/80% vs their 83/85% on 12-09). Tested 9 First Trust themes, 55 events: no top over 10–20 sessions (+1.4pp vs SPY at 20d, new high in median 2 sessions); small 5d pause, worse with SPY below its 50 SMA (11 events).
**Next:** owner decides whether to build theme breadth into the app (THEME-BREADTH). Scratch code lived in the session scratchpad only.

**Update (same session):** re-tested on 21 current pure-play themes + 55 Finviz industries (members from the fasiha map, stale). Thrust edge disappears on current themes (11/19), small on industries (29/54); it held only on the broad First Trust baskets (~40 names). Breadth-level ranking ≈ 10-day price ranking overall but held up better with SPY below its 50 SMA. Owner leans go on building breadth as a fact; SPRINT THEME-BREADTH updated with design constraints.

**Update 2 (same session):** owner accepted "market signal is a signal". Broad thrust episodes (≥25% of industries thrusting in 5 sessions, 8 since 2025-04): groups that had thrust by the confirmation day beat the rest over 20 sessions in 7/8 episodes (themes, +1.3pp) and 6/8 (industries, +0.7pp). Finviz groups/screener/stock pages loaded via plain curl from cloud (FINVIZ-CLOUD row, CLAUDE.md note); screener has 41 themes / 269 sub-themes.

**Update 3 (same session, autonomous run):** pulled all Finviz themes (41) and sub-themes (268), 953 tickers; snapshot + research code in `knowledge/theme-breadth/`. Early-thruster edge holds on every distinct basket set (6–9 of 9 episodes) but fails on Finviz themes as-is (shared mega-caps, corr 0.62); de-duplicating fixes it (cutoff sweep, medium confidence). Early thrusters still ≥60% a week later: positive in all 36 setting combos. `collect.py` ran end to end from cloud (Playwright, throwaway copy); FINVIZ-CLOUD still needs a re-test on another day. Live: broad episode confirmed 2026-12-01. Build proposal `planning/theme-breadth-build.md` waits on 3 owner decisions.
- **Update 4 (build):** owner approved the build. Shipped in PR #485: `scripts/theme_breadth.py`
  (weekly Finviz screener members ≥ $1B top 40 → `data/themes/industry_members.json`; Yahoo spark
  closes; upsert `data/themes/breadth.csv`; derived `breadth_recent.json`), `theme_breadth.yml`
  (workflow_run after Daily Picks, `finviz-data-commit` group), Strength tab → **Participation**
  view (thrust / broad thrust / "thrust first" computed client-side, `PART_*`), GUIDE +
  moaty-metrics + release 2026.12.10.4 + sw v126, `breadth.csv` added to pr-guards ground truth,
  root CLAUDE.md § "Data access from cloud sessions". 2y history seeded from this session (95
  industries, 2025-03-14 → 2026-12-09). Broad thrusts on fresh members: 8 dates, latest 2026-12-01
  (18 of 46).
  - **Watch on first Actions run:** whether Finviz plain HTTP (or the Chromium fallback) works from
    Azure for the weekly member refresh. Next refresh is due 2026-12-18; if it fails, the old file is
    kept and the run shows a `::warning::`.
  - Finviz from cloud returned HTTP 429 after ~200 fast requests today; pace ≥ 1.5 s.
  - Follow-ups: THEME-BREADTH-THEMES (de-duplicated Finviz themes), THEME-BREADTH-PIT (point-in-time
    members), FINVIZ-CLOUD (re-test another day).
  - Status: safe to close once PR #485 is merged (owner merges).
