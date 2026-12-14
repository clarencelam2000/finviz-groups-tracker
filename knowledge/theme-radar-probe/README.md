# Scratch probe scripts (2026-12-14)

Reference copies of the R probe used in `knowledge/theme-radar-study-2026-12.md` § Follow-up.
Not production code and not tested; SPRINT THEME-RADAR-TAILS ports them into `scripts/` with tests.

- `probe.py CACHE_DIR [TRAIL]`: CACHE_DIR = Yahoo chart JSON per symbol (e.g. from `theme_radar.fetch_one(sym, rng="10y", cache_dir=...)`).
- `picksR.py CACHE_DIR`: the same trade rule on every pick, split by group radar state.
