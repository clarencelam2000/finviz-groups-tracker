## 2026-12-23 — Billboard watch list mock, sign checks, buried findings, "tell the owner" rule

**Status:** #682 (studies, rule, mock) merged. Follow-up PR builds the list; the owner said to merge it after review.

**Landed (this PR)**
- Study § 4d: breadth thrust fails on the app's list; QQQ pullback above its 200-day passes; the overbought sign's clock stays "since the last 8% close" (first close: -0.31R vs -0.57R).
- `knowledge/buried-findings-2026-12.md`: sweep of past studies + floors run on them.
- Rule 15: `## Where each finding goes` table, guard test, "Found along the way" in the last chat message.
- Lab: thrust KPI now shows its baseline; one paragraph on pullbacks.

**Landed (follow-up PR)**: `market_state.pullback_read` → `qqq_pullback` (parity-tested against the study masks), `last_on` on both reads, the watch list, `BILLBOARD_FAILED`. `market_state.json` was regenerated in the PR because the committed one predates `qqq_overbought`, so the live board was blank.

**GAP-NEAR-CARD (third PR):** #683 merged and live. Second pass on "low near a gap" (`scripts/analyze_gap_near.py`) and a mock; nothing in the app. The state read the evening before a U&R also holds (−0.13R vs +0.45R). **Blocking on:** the owner's yes on the mock before building.

**Next:** build GAP-NEAR-CARD after his yes, then CHECKS-RESULT. SPRINT has BILLBOARD-FTD-ONLY, GROUP-EV-FLOORS, THRUST-SIBLINGS, MARKET-READS-ONE-HOME.

**Gotchas:** Yahoo answered 429 at breadth_bars' default pace; `--gap 0.9` took ~40 min for 2,400 names. Corrected in chat: plain "QQQ 8% off" does not hold up on the app's list.
