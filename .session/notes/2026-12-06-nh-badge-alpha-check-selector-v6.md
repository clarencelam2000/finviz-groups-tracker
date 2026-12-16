## 2026-12-06 — NH badge alpha check + selector v6

**Status:** safe to close once the PR merges. NH-CHIP-1 waits on the owner's choice.

**What landed (one PR):**
- Selector v6: `RS_NH_SLOTS` 1 → 0, `ROTATION_SLOTS` 13 → 14 (owner sign-off: "don't keep a strat that loses money"). v5 frozen + hash pinned in `tests/test_collect_picks.py`. Floor test now monkeypatches one slot back on; new test asserts the bucket is off.
- Study: week-rank and month-rank "at best of last N sessions" (N = 5/10/20/50) scored on the same 54 dates, non-overlapping t-stats, random-pick control ≈ 0. Month-rank NH among top 20 loses −0.86 to −1.93. Weekly +0.61, adds nothing over rotation. Nothing clears t≈2, rotation included (rotation was −0.64 in the first half of the sample). Written up in `knowledge/alpha-study-working-agreement.md`.
- Methodology catch: my first pass scored rules on different date sets (84 vs 99) and overstated the weekly rule. Always restrict to common dates.
- Release 2026.12.06.2, sw v119.

**Next:** NH-CHIP-1. Recommended: neutral chip copy that drops the "leadership signal" claim, and a Movers-tab rework. Owner to pick.
