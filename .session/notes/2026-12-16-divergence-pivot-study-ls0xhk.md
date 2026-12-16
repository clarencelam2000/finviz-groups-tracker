## 2026-12-16 — Divergence pivot (PeopleWish) research study

**Status:** safe to close once the PR merges. Research only; no app, data or schema change.

**What landed (PR on `claude/clever-volta-ls0xhk`):**
- `scripts/divergence_pivot.py`: pure, causal DP detector (swing lows, MACD 12/26 line divergence →
  convergence → diagonal line from the leg's peak → breakout). `tests/test_divergence_pivot.py` (9).
- `scripts/analyze_divergence_pivot.py`: 10-year R study on the RMVP-TUNE harness
  (`analyze_rmvp_params.load`, `manage` exits) + `scan` (live setups) + `examples TICKER...`.
- `knowledge/divergence-pivot-study-2026-12.md` (write-up) and `knowledge/divergence-pivot/dp_report.html`
  (Artifact "Divergence pivot study", https://claude.ai/artifact/Jas4UXEL9pib9yFHUy5aen).

**Findings:** DP line break −0.023R (3,539 trades) ≈ random bounce −0.009R. Buying the first PDH
after convergence (no line) +0.023R; MACD checks add nothing over price-only higher lows. Every
setup improves inside market-wide convergence clusters (≥10% of stocks in 20 sessions); best
cell +0.073R. Breadth spikes followed the 2020/2022/2022/2023/2025 lows; 10% crossings 5 of 7
followed by higher SPY at 60 sessions. Live Dec 16: SPY −11%, 75 names converged, 9 within 1 ATR.

**Rerun:** bars cache is gitignored (`exports/rmvp_study/bars10y/`, fetched with range=10y from
Yahoo chart v8 for `industry_members.json` tickers; ~5 min at 4 threads). Then
`python scripts/analyze_divergence_pivot.py run [--pairing any] [--peak 250]`, `report --exit sma10`.

**Next:** SPRINT DP-LINE (better trendline fit), DP-CONT (needs flag definitions), DP-APP (owner
taste: chart markers / Today count), DP-HIST.
