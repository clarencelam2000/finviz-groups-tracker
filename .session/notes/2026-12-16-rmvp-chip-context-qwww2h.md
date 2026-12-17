## 2026-12-16 — Review of #579 (RMVP filter) + chip context fix

Status: safe to close once the PR merges.

- Reviewed merged PR #579. Three nits; fixed two:
  1. `rmvpChipHtml` read the saved Picks filter from global state, so Lookup rows (shared
     `renderPickRow`) changed with it. Now the filter is an argument; only the Picks Focus and
     All lists pass it (`opts.rmvpFilter`).
  2. With a filter on, the chip measures from the row's Price/ATR (same basis as
     `passesPickFilters`), not the stored Yahoo close/ATR. Tooltip says "the row price" then.
- Not fixed (rare): `rmvpNearest` 'abs' ranks by ATR when present else %, so a level with null
  `atr` mixes units. Noted in SPRINT RMVP-CHIP-CTX.
- Tests: `tests/test_rmvp_picks.py` (new Lookup/Picks case, existing filter test moved to the
  argument form). Release folded into 2026.12.16.9; CACHE v174.
