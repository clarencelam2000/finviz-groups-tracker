## 2026-12-11 — ATRP-RUN20 1mo run rank chip

**Status:** committed locally on `claude/funny-heisenberg-et09ix`, not pushed (owner reviews first). Safe to close after push + PR.

**What landed:** Picks rows get a neutral slate chip "1mo run top N%" (`runRankPct()` / `runRankTopN()` / `runRankChipHtml()` in `docs/index.html`): percentile of `Perf Month` among every row of `picks_latest.csv`, one value per ticker, N = ceil((1 - pct) * 100), min 1. Client-side only: no CSV column, no threshold, no scoring effect. Tap (stopPropagation, row does not toggle) opens Guide entry `run_rank` (preliminary study findings, caveats; verbatim one-liner in `knowledge/moaty-metrics.md`). GUIDE `detail` now accepts an array of paragraphs. Release 2026.12.11, sw `finviz-v129`. Tests: `tests/test_pwa_run_rank.py` (Node, pure maths) and a Playwright case in `tests/test_pwa_burst.py`. Mocks at 430 px: `planning/mocks/run-rank-chip/`.

**Notes:** Perf Month (~21 sessions) is a stand-in for the study's 20-session return, stated in the Guide caveats. Playwright here needed `ln -s chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-1259` after `pip install playwright`.

**Next:** owner review. ATRP-RECHECK re-run later; refresh the GUIDE numbers if they move.
