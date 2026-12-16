## 2026-12-09 — Chart toggle moved under card header (Picks + Morning)

**Status:** safe to close. PR #480 merged.
**Landed:** expanded Picks cards render the TradingView chart toggle first in the risk panel; Morning cards render `morningChartAffordance` (chart only) before the status body, with Watch split into new `morningWatchAffordance` at the bottom. Still tap-to-open (owner confirmed). Release 2026.12.09.2, sw cache v121. Mock: `planning/mocks/chart-under-header.html`. Positions/Watch tab charts untouched.
**Next:** none. 11 pre-existing test failures in cloud env (generate_ai etc.) unrelated.
