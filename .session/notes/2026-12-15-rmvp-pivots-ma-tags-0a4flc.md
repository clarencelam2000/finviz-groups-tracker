## 2026-12-15 — RMVP pivots + MA tags from the owner's Muse scripts

**Status:** PR open (docs/ change → owner tier). Safe to close once it merges.

**Owner ask:** review the zip of scripts built with the Meta Muse agent (`rmvp.py`, three Pine
indicators, a parity Pine, an EMA-cross demo, the RMVP design brief, the Deepvue RMVP tutorial
transcript); add what fits, defer the rest clearly, run autonomously.

**Landed:**
- `scripts/rmvp.py` (RMVP pivots, locked 2026-10-10 spec) and `scripts/ma_tags.py` (21EMA/50SMA tag +
  daily U&R, locked 2026-10-05). Array ports. `rmvp.py` verified vs the owner's original on 438 cases,
  874 levels: 0 mismatches.
- PWA: every price chart (Lookup, card charts, chart flip) draws RMVP levels (blue, coil low dotted,
  "RMVP x" tag on live ones) and MA tag / U&R triangles; legend toggles saved (`fvt_chart_overlays_v1`);
  scrub read lists the day's tags; Lookup "This stock" gets RMVP pivot + last MA tag rows. Tags on a
  still-trading last bar are dropped (spec = closed bars). Guide `rmvp`, `ma_tag`. Release folded into
  2026.12.15.9, sw v162.
- JS↔Python parity test `tests/test_rmvp.py` on 260 real bars × 4 tickers.
- R study: setups `rmvp`, `rmvp_pdl`, `rmvp5`, `rmvp5_pdl` in `analyze_r_expectancy.py`; results in
  `knowledge/rmvp-study-2026-12.md`. Short version: RMVP-level break ≈ prior-day-high break on our picks
  (negative), "on 21EMA" slice least bad, none positive; U&R 21EMA stays best.

**Decided myself:** no 50EMA tag line (owner's app uses 21EMA/50SMA); "developing" tag state not shown;
display-extra ATR/EMA use the app's existing Wilder ATR / first-close-seeded EMA; pierce band shown as
faint/solid weight, not a verdict; merged two duplicate rotation bullets in the 12.15 release entry.
Locked spec constants untouched.

**Deferred (SPRINT):** RMVP-PICKS (chip on Picks rows), RMVP-TICKET (level as ticket trigger),
RMVP-SCAN (screen for live coils on 21EMA), RMVP-SUPPORT (support-side levels), MA-TAG-50EMA.

**Next:** owner decides whether RMVP should go past charts (recommendation: chart-only for now).
