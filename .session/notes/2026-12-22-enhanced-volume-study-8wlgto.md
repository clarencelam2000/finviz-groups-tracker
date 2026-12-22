## 2026-12-22 — TraderLion Enhanced Volume: study, demo page, app recommendation

**Status:** safe to close once the PR merges. Building anything into the app waits on the owner (SPRINT ENHANCED-VOLUME-APP).

**What landed**
- `scripts/analyze_enhanced_volume.py` + `tests/test_analyze_enhanced_volume.py`: the script's reads (our inferred
  thresholds; source is protected) as prior-close features on Top 10/20/30 RS U&R and breakout trades, 2017–26.
- `scripts/dev/enhanced_volume_page_data.py`: bars for the demo artifact "Enhanced volume, rebuilt" (owner-private).
- `knowledge/enhanced-volume-study-2026-12.md`; setup ledger rows 180–187, source [q].

**Finding:** green (heavy, strong close) bars, U/D volume and lime counts add nothing. Heavy volume (≥ 2×) with a
close in the lower half the day before cuts both entries (Top 20 RS breakouts −0.79R vs +0.12R, n 174; U&R −0.34R
vs +0.23R, n 271), dose to 2×, both halves, every list. Lime breakout "confirmation" was the strong close (look-ahead).

**Next:** owner decides on ENHANCED-VOLUME-APP. Trades pickle and bar cache: `/mnt/project-files/breadth-study/`.
