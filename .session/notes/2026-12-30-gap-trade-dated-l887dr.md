## 2026-12-30 — Gap trade on companies as they were, near the 50-day, and the Picks live labels

**Status:** PR open for the owner to merge. Nothing blocking.

- **GAP-DATED:** opens over the prior high, Top 30 by RS, on dated names: +0.12R (today's companies +0.21R with the same code). Split by distance from the 50-day the evening before: within 2 ATR +0.22R (2018–26) and +0.26R
  (2008–17), further above +0.05R and −0.01R; holds at $5B and $10B. Study `knowledge/live-labels-2026-12.md`, script `scripts/analyze_live_labels.py`.
- **LIVE-LABELS:** none of the Picks live labels beats the others in both periods, so they stay plain descriptions.
- **App:** Picks live opens with the gap trade's names (evening, premarket, after the open with R so far); `GAP_TESTED` is dated; Live edges `gp` tags near / far and its yardstick is the dated replay.
- `scripts/dated_universe/{aliases,patch}.py` and `aliases.json` are byte-for-byte from open PR 737, so either can merge first. PR 737 also edits the "Read every tested R here as too high" line: keep both sentences.
- The panel lives only in the container (`/tmp/el`); the study doc has the build steps.

**Next:** LEVEL-PUSH-LIVE (read the worker's log and one real push on the first market day), GAP-NEAR-PUSH (idea), LINKED-SIGN-EARLY.
