## 2026-12-23 — Entries × exits backtest (ENTRY-EXIT-WIDE, ENGINE-BACKTEST), Streamlit browser test removed

**Status:** in review. Research, docs and tests only; no app code, worker or pipeline change.

**What landed**
- `scripts/analyze_entries_exits.py` + `scripts/entries_exits_report.py` + tests (engine port checked on the shared parity
  fixture; entries checked for look-ahead; gap scan checked against `drendel_gaps.gap_context`).
- `knowledge/entries-exits-study-2026-12.md`, full tables in `knowledge/entries_exits/` (report, list sizes), ledger rows 189–204, a Lab section.
- `TestStreamlitLookbackSelector` removed (owner: "let's just remove the Streamlit test? Seems a recurring dev issue"), with its
  streamlit install step in `tests.yml`. The Streamlit dashboard now has no browser test.

**Findings:** delayed 9EMA reclaims (1–10 closes under) work about as well as same-day U&Rs; 85% fit that rule too but most have left the Top 30; 11+ don't work.
Live exits beat the old ones; the two-close rule costs the most. All of it rests on a few big winners.

**Next:** TWO-CLOSE-RULE (owner decides), U&R-21-BENT, RECLAIM-WATCH, RECLAIM-INTRADAY, PRECLOSE-NO-RUN, REPLAY-OLDER.
