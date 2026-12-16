## 2026-12-15 — PR #552 review fixes (freshness alerts, notes naming, holiday table)

**Status:** safe to close once #552 merges.

Reviewed PR #552 (SDLC audit 1/4/5) and fixed the five findings on its branch:
1. `validate_data.yml`: a later run the same ET day now comments on the open "Stale data" issue
   when the set of stale stores changed (hash marker `<!-- freshness-set:… -->`, dates stripped);
   same set → no comment.
2. `check_freshness.py` exit codes: 1 = stale, 2 = the check broke (`run()` maps crashes; a git or
   gzip error reading `bars` becomes a `Result(error=True)`). Code 2 opens "Freshness check failed
   <date>" instead of a misleading stale-data issue. The step no longer uses continue-on-error;
   it writes `code` to `$GITHUB_OUTPUT`.
3. Bars check walks back past empty/headers-only week files and takes the max over a week's
   `-2` re-run files too (the old regex skipped those).
4. Notes naming: rule text now says lowercase the branch tail and turn other characters into `-`.
5. `NYSE_HOLIDAYS` moved to `scripts/market_calendar.py` (stdlib only); `collect.py` re-exports it;
   `validate_data.py`/`check_freshness.py` import it directly, no silent weekends-only fallback.
   `tests/test_pwa_freshness.py` now parses `market_calendar.py`.

Tests: 6 new in `tests/test_check_freshness.py` (temp git repo for bars).

**Next:** SCOREBOARD-ROUTINE-TIME (move the Sunday routine later), rebase open PRs #539/#545/#549/#551
onto the per-file notes layout, watch the first scheduled freshness runs after merge.
