## 2026-12-23 — Exit rules (ENGINE-RULES, #670) and pre-close alerts for close-type exits

**Status:** in review; merging deploys the positions and cron workers automatically.

**Why:** the owner disagreed with the engine: it trailed a resting stop on the 20-day, so a brief touch sold a
trade that closed above it, and the two-close rule almost never got to decide.

**What landed**
- `advance.js`: `BREAKEVEN_R` 3, `PRE_WIDEN_TRAIL` "none", `WIDEN_TRAIL_BASIS` false, `ADVISE_TRIM_PCT` 0.15 (`trim_suggested`,
  advice only). `ruleStop()` runs before the stop check, so held trades' raised stops go back on their own; "Still
  holding" and reopen write it at once.
- Pre-close: only stop touches used to push; close-decided exits were `heads_up`. Now `close`, pushed. Early closes 12:35 ET.
- PWA: "How this trade exits" in the details, +3R trim chip, a note on an exit fired by an old raised stop, no 20-day
  warning chip on Top RS trades (their rules ignore it).
- Python port follows; `ENGINE_RULES=v1` reruns older studies with the older rules. No backtest run (owner: align first).
- Review fixes: +3R on a bar that also signals an exit keeps the move to entry; a broker stop marked "Updated" at an old raised
  price is back on the to-do list; an earlier sale doesn't hide the +3R chip; +3R after 15:40 is pushed by the evening sweep
  (`trim_push_sent`); "unchecked" asks only for what the trade's rules read; a bar without a low is judged on its close.

**Next:** ENGINE-BACKTEST (talk first), PRECLOSE-NO-RUN, REPLAY-OLDER.
