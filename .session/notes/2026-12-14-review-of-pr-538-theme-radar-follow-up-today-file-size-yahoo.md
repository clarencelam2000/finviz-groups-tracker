## 2026-12-14 — Review of PR #538 (theme radar) + follow-up: Today file size, Yahoo politeness, stale radar

**Status:** follow-up PR open, safe to close once it merges.

**Review of #538 (merged):** sound overall; no ground-truth CSV, facts-only UI. Issues found: (1) Today
pulled the full 630 KB radar file; (2) the file is rewritten and committed daily (~150 MB/yr of history);
(3) the "+2.1pp" headline in the PR rests on few dates with overlapping windows and flips sign in
2018/2020/2022 of the 10-year rerun (evidence for THEME-RADAR-PICKS, not enough to change scoring);
(4) the radar step had never run on Actions; ~2,300 unpaced Yahoo calls, and a failed fetch kept the old
file silently (exit 0, no stale marker in the app). Minor: `basket_index` drops the return across a
member's missing bar.

**Follow-up PR (this branch):**
- RADAR-TODAY-SIZE: `radar_waves.json` (burst counts only, ~54 KB) written by the same run; Today reads it.
- RADAR-YAHOO: shared `Throttle` (gap 0.12 s + jitter across workers), 429/403 → all workers pause
  (Retry-After, ≤120 s), stop after 5; 404 not retried; `MIN_SYMBOL_SHARE` 0.9; exit 1 when the old
  files are kept so the step shows red.
- RADAR-STALE: `coverage {symbols, priced}` in the file (schema 2); Themes shows stocks priced and an
  amber line when the radar's last date is before the newest snapshot date; Today line adds "as of M/D".
- The existing `radar_recent.json` was left as-is (no invented coverage); `radar_waves.json` derived from it.

**Next:** THEME-RADAR-LIVE (check tonight's run: step green, `generated_at`, `coverage`); RADAR-FILE-SIZE;
RADAR-INCREMENTAL only if Yahoo starts limiting.
