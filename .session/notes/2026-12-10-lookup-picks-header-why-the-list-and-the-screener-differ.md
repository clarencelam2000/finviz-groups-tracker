## 2026-12-10 — Lookup picks header: why the list and the screener differ

**Status:** PR #491 open (mock + build), safe to close once it merges.

- Owner asked why the Lookup "Stage-2 screener" link shows fewer names than the list and Charts link. Cause: different filters. The list keeps a pick if market cap > `MIN_MARKET_CAP_B` and (price > 50d OR price > 200d OR 20d > 50d); the screener link (`BUTTON_BASE_FILTERS`: `cap_midover`, `ta_sma20_sa50`, `ta_sma50_pa`) needs price > 50d AND 20d > 50d, and covers every mid-cap+ name, not just picks.
- Shipped (owner approved the Artifact mock): header "Today's picks in this group", button "Strict screener", gray line ">$5B · price above 50d or 200d MA, or 20d above 50d", and an ⓘ "How these differ" drawer (closed by default, `window.__toggleStage2Info`). Mock source: `planning/mocks/lookup-picks-header.dc.html`. Release 2026.12.10.4, sw cache v126.
- Owner questioned the first gray-line wording "some trend support" (vague); replaced with the exact three conditions.
- `tests/test_pwa_lookup_stage2_copy.py` pins the copy to the real filters (fails if `screener_config.json` button filters or the list filter change).
- Follow-up tracked: LOOKUP-STAGE2-MARKER (per-row "fails strict screen" tag).
