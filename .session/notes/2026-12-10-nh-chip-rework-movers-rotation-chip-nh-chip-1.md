## 2026-12-10 — NH chip rework + Movers Rotation chip (NH-CHIP-1)

**Status:** safe to close once the PR merges.

**What landed:** PR #473 (selector v6) had already merged, so this is a new PR from latest default. The NH chip is now a grey "RS 20d high" with fact-only GUIDE and moaty copy. Movers cards show teal "Rotation #N" when the group is top 14 by `regime_short_long` among peers (`ROTATION_CHIP_TOP`, mirrors `ROTATION_SLOTS`; hidden for sectors). The owner rejected "Rot" as sounding bad. NH is off Movers; ↑ cross is kept on gainers. Verified in Playwright against real data, Industries/Week/5d: Gambling Rotation #2, Resorts & Casinos Rotation #4, which matches the CSV. Release 2026.12.10.4, sw v126.

**Open (owner taste, not blocking):** whether vs-Market keeps the neutral chip or drops it. The chip is mostly redundant with the RS value + slope arrow already on those cards.
