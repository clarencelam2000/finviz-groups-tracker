## 2026-12-30 — Gap trade on companies as they were, near the 50-day, and the Picks live labels

**Status:** first PR (#776) merged and checked live. Second PR (three checks) open for the owner to merge. Nothing blocking.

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
