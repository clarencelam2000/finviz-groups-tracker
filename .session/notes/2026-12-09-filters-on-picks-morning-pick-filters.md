## 2026-12-09 — Filters on Picks + Morning (PICK-FILTERS)

**Status:** PR open for owner merge; safe to close.
**Why:** owner asked for filters at the top of Picks/Morning: own $ volume floor, a volatility measure, and the existing chips. Agreed: AND between groups, OR within the chip group.
**Landed:** `passesPickFilters()` + `pickFiltersBarHtml()` in `docs/index.html`; one filter set (`state.pickFilters`) shared by both tabs, saved in localStorage `fvt_pick_filters_v1`. Fields: $ vol ≥ $M (Price × Avg Volume), ADR % min–max (= Finviz Volatility M; ATR % left out as it tracks it closely), chips (At high / At 20MA / Near 50MA / Coiled / Near high, extended / Overhead). Missing value fails an active numeric filter. Morning's single-select "Setup:" row removed (folded into the chips). Release 2026.12.09.3, sw v122. docs/CLAUDE.md § Pick filters.
**Checks:** new `tests/test_pwa_pick_filters.py` (Node) 6/6. Playwright run locally (pip playwright + symlinked browser revision): Morning 16/17, picks_hod/volatility_gate/focus_scoring/quick_watch pass. Real-data run: Picks 183 → 19 with $100M + ADR 3–8 + 20MA/50MA chips; Morning 10 of 93; persists across reload; no page errors.
**Pre-existing failures (not from this PR):** TEST-MORNING-VOLSETUP, TEST-PRECLOSE-BAND in SPRINT.
**Next:** PICK-FILTERS-MORE if the owner wants more fields.
