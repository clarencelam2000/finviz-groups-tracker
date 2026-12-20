## 2026-12-18 — Drendel gaps rebuilt to the owner's spec (supersedes PR #598's gap logic)

**Status:** PR open from `claude/eager-planck-sio8ry` (based on #598's branch + default). Safe to close once the PR is merged; #598 should be closed unmerged.

**Why:** #598 ported the TradingView page text (gaps fill/shrink on intraday wicks). The owner's spec
(Drendel_Gaps_Engineering_Spec, video 7vH0iWBJVIQ) says only daily closes shrink or close a gap and an
intraday undercut that closes back above keeps it. Secondary spec (Deepvue, IpmL6qei1bE) used for
lookback 500, colours, filters, regime and execution ideas.

**Landed**
- `scripts/drendel_gaps.py`: `GAP_MODEL` close (default) / wick (study only); per-gap tests, shrinks,
  days_to_close, state; `gap_context` classes ur / test / inside / lost / near + tests, n_up, n_dn, stack.
- `price_history._gap_facts` → `trend_latest.json` adds gap_tests, gap_n_up, gap_n_dn, gap_stack.
- PWA `gapZones` twin (close model, `lastOpen`), chip copy, Lookup row, Guide; scrub read lists each
  gap's life + that day's gap events (`gapEventsByBar`). releases 2026.12.18.3 rewritten, CACHE v187.
- Study `scripts/analyze_gap_zones.py` (new sections A–E, pattern tags), doc
  `knowledge/gap-zones-study-2026-12.md` (coverage table for both specs), ledger rows 88–95, Lab `gaps`.
- Checks: live gap_context vs study classes 478/478 on 40 symbols; parity tests; full non-browser
  pytest green apart from the known sandbox Playwright mismatch; pwa_smoke local clean.

**Key numbers (Top 30, both, U&R days):** tested a gap +1.13R (751) vs +0.65R all; first test +1.41R,
3rd+ +0.54R; near a zone, no test −0.16R (below noise band); spec U&R of the gap base not better than a
plain U&R; Top 20 reverses (+0.40 vs +0.81).

**Next:** SPRINT DRENDEL-GAPS-INTRADAY / -UNIVERSE / -EARNINGS / -ALERTS / -DECAY / -FILTER / -TOP20.

### 2026-12-20 — review follow-up (merge prep)
- Merged default into the branch (merge drivers). Folded the gap release into the newest same-day entry (2026.12.20.3, 6 bullets; 2 entries per date cap) and dropped the duplicate gap bullet from 2026.12.18 (it had 7).
- Coverage table, README and the `GAP_BASE_TESTS` comment now say the Base Gap flag is reference only (no flag computed; the app shows `gap_tests`). PR description rewritten to the template, noting that Top 30's +1.13R sits inside the shuffled-noise band.
