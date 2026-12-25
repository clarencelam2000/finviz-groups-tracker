## 2026-12-25 — Leader health on held stocks (POSITIONS-HEALTH)

**Status:** PR open, owner tier; stacked on the Live edges PR (#725), merge that one first.

- Study first: after a leader's 15% drop the score sorts which ones make a new high, at the same distance from the peak (10–15% under: 75% at +3, 43% at −2), but hardly returns vs SPY (2020 and 2025 made that gap; the PR review caught it); a one-day change means nothing; in an ordinary open trade the score has little to sort.
- So the Positions card shows the score, the close before and those numbers only while the held stock is in such a pullback.
- Radar item gains `sp` (score at the close before); older files just leave it out.
