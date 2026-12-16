## 2026-12-15 — RMVP / MA tag review: 10-year tuning study + undercut tags on charts

**Status:** PR open (see below); safe to close once merged.

Follow-up to PR #562 (RMVP-CHART, merged). Owner gave free runway to review, tune and change the
ported RMVP pivots and MA tags.

### What landed
- **MA-TAG-UNDERCUT** (`scripts/ma_tags.py`, `docs/index.html` `maTagEvents`): chart tags now
  include days whose Low traded under the 21EMA/50MA and closed above (the owner's intraday U&R
  day). The locked rule (Low ≥ MA) marked 2 of 1,370 `uar5_ema21` entry days; 777 were
  undercut-and-close-above days. `ma_tag_events(rule="locked")` keeps the original. `MA_TAG_PIERCE`
  (0.25–1.0 band weighting) removed: depth bands don't sort outcomes. Touch tags faint (0.6),
  undercut tags and U&R solid. Guide/moaty one-liner, release 2026.12.15.12 bullet, sw v165.
- **RMVP-CHART-RANGE**: pure `chartPivotsInView()`; frozen levels from coils before the window
  no longer stretch the y-range (reviewer nit 3 on #562). Test in `test_pwa_group_etf.py`.
- **RMVP-TUNE** research: `scripts/rmvp_causal.py` (bar-by-bar RMVP, parity at every bar),
  `scripts/analyze_rmvp_params.py` (2,074 tickers × 10y Yahoo daily, cached gitignored in
  `exports/rmvp_study/bars10y/`), `tests/test_rmvp_causal.py`, write-up
  `knowledge/rmvp-tune-study-2026-12.md`. RMVP constants unchanged: RMVP breaks = random PDH
  breaks; 15 variants all within noise of locked.

### Gotchas
- `pdh_pair` must be scored on every resting day, not only when the level fills (that selection
  produced a fake +0.05–0.11R edge).
- Bad Yahoo history (IVT, CLSK 2018, BWLP) gave R of ±10^4+: `trim=True` cleaning + $3 floor.
- A sweep config is ~10–13 min on 4 cores; a session restart kills background runs — rerun the
  missing configs only (outputs are per-config files).

### Next
- SPRINT: MA-TAG-CLUTTER (owner taste on marker density), UR5-HISTORY (re-measure intraday U&R
  as the 5m archive grows). Existing RMVP-PICKS / RMVP-TICKET / RMVP-SCAN unchanged.
