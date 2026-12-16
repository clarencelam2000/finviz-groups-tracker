# Picks Methodology Tracking — Plan

**Goal:** Make any day's Picks (All) and Focus tab output replayable from historical data, and enable A/B testing of selectors and scoring logic by versioning the methodology that was active on each date.

**Status:** ✅ Implemented 2026-07-01, including `v2` (same day). `data/picks/display_methodology.json`
(v1 + v2), `data/picks/ariel_match_config.json` (un-guarded, separate),
`tests/test_picks_methodology.py`, `scripts/replay_picks.py`, and
`tests/test_replay_picks.py` are all in place. See "Implementation notes" at the end
of this doc for what shipped and the one permanent (not closeable) limitation.

---

## Background

The picks pipeline produces two artifacts every day:

- `data/picks/picks.csv` — append-only log of every stock scraped, one row per
  `(date, list_category, ticker)`. Contains all raw data needed to reconstruct the display.
- `data/picks/picks_latest.csv` — the max-date slice of `picks.csv`; this is what
  the PWA fetches.

The PWA (`docs/index.html`) reads `picks_latest.csv` and applies two layers of logic
client-side to produce what the user sees:

| Layer | What it does | Currently versioned? |
|-------|-------------|---------------------|
| **Group selector** (Python, server-side) | Which industry groups get scraped each day | ✓ `data/picks/selector_versions.json` |
| **Display methodology** (JS, client-side) | Which stocks are shown, how Focus scores are computed | ✗ Not versioned |

`picks.csv` already has all the columns needed for replay. The only missing piece is a
record of which display methodology constants were active on any given date.

---

## Design

### New file: `data/picks/display_methodology.json`

Same versioning pattern as `selector_versions.json`: a `current` pointer and a
`versions[]` array sorted newest-first. Each entry captures every constant that
affects what the PWA shows and in what order.

**Why separate from `selector_versions.json`?** The two layers change independently.
The selector is a Python pipeline concern (which groups to scrape). The display
methodology is a PWA concern (how to filter and rank the scraped stocks). Keeping them
separate means a Focus weight tweak doesn't pollute selector history and vice versa.
For A/B testing that touches both simultaneously, join by `effective_date`.

**Version lookup:** to find the methodology in effect on date D, take the entry with
the largest `effective_date ≤ D`. This mirrors how `selector_versions.json` works.

> **Invariant:** `versions[]` must stay sorted newest-first. The lookup compares
> `YYYY-MM-DD` strings lexicographically — this only works correctly in ISO 8601 format;
> never use `MM/DD/YYYY`. There is no programmatic enforcement of the sort order; it is a
> mandatory authoring convention (same implicit rule as `selector_versions.json`).

**No column added to `picks.csv`.** The dated version entries are sufficient; there is
no need to stamp each row.

---

### v1 initial entry (current state as of 2026-06-25)

The v1 entry captures the methodology that was in effect from the first day of the picks
pipeline (2026-06-25) through the present. All values below are read from the current
`docs/index.html` constants and rendering logic. There is no v0 entry because there were
no picks before 2026-06-25.

```json
{
  "current": "v1",
  "versions": [
    {
      "version": "v1",
      "effective_date": "2026-06-25",
      "description": "Initial display methodology (Phase 3b). Base display filter gates both All and Focus views. All view groups by selector category then industry, sorts least-extended first. Focus view adds hard ATR-extension DQ, cross-sectional 3-component scoring (group strength + stop tightness + quiet bar), and extension penalty ramp. VP-locked alongside selector v1.",
      "params": {
        "base_filter": {
          "min_market_cap_b": 5,
          "note": "'Market Cap' column in picks.csv stores raw Finviz strings (e.g. '345.79B', '456M', '1.2T') — parse with a _parse_cap_b equivalent (strip B/M/T/K suffix, multiply by 1000/1/0.001/0.000001) before comparing to this float threshold. Row is excluded if parsed billions <= 5.",
          "ma_positioning": {
            "logic": "any",
            "conditions": [
              "SMA50 > 0",
              "SMA200 > 0",
              "SMA50 > SMA20"
            ],
            "columns": ["SMA50", "SMA200", "SMA20"],
            "note": "SMA* columns are % distance from MA (e.g. 5.2 = price is 5.2% above that MA), stored as strings that may or may not include a '%' suffix (e.g. '8.33%' or '8.33') — strip '%' before parsing. SMA50 > SMA20 in % terms is equivalent to 20MA price > 50MA price (classic uptrend). A row passes if ANY condition holds. All three NaN = fails."
          }
        },
        "all_view_sort": {
          "primary": "list_category",
          "category_order": ["leaders", "emerging", "accel", "rs_new_high"],
          "secondary": "group",
          "secondary_note": "Column name in picks.csv is 'group' (part of PICKS_LEAD_COLS). Within each category, groups appear alphabetically.",
          "tertiary": {
            "col": "atr_ext_50",
            "direction": "asc",
            "note": "Least-extended first within each group."
          }
        },
        "focus_dq": {
          "col": "atr_ext_50",
          "min_exclusive": 0,
          "max_inclusive": 4.0,
          "note": "atr_ext_50 <= 0 means price is at or below the 50MA (not actionable). > ATR_EXT_ACTIONABLE means over-extended. Both are hard disqualifications."
        },
        "focus_score": {
          "formula": "focus_score = base * (1 - penaltyFrac)",
          "base_formula": "FOCUS_W_GROUP * normGroup + FOCUS_W_TIGHT * normTight + FOCUS_W_QUIET * normQuiet",
          "weights": {
            "group": 0.4,
            "tight": 0.4,
            "quiet": 0.2
          },
          "components": {
            "group": {
              "col": "grp_sum_mid_rank",
              "direction": "lower_is_better",
              "note": "Sum of rank_month + rank_quarter + rank_half for the selecting group. Lower = stronger group."
            },
            "tight": {
              "cols": ["risk_20ma_pct", "risk_50ma_pct"],
              "selection": "min of positive values only",
              "direction": "lower_is_better",
              "note": "Nearest MA stop below the price. risk_50ma_pct is always positive for Focus members (price > 50MA is the DQ gate). risk_20ma_pct only qualifies if > 0 (20MA is below price). Takes the smaller of the two qualifying values. If both are NaN or non-positive → NaN (treated as 0.5 by normalization)."
            },
            "quiet": {
              "col": "range_atr",
              "direction": "lower_is_better",
              "note": "Today's high-low range divided by ATR. Narrower = more orderly day."
            }
          },
          "normalization": {
            "method": "inverted_minmax",
            "fallback_method": "rank_percentile",
            "fallback_threshold_col": "FOCUS_MIN_POOL",
            "fallback_threshold": 5,
            "all_equal_default": 0.5,
            "nan_default": 0.5,
            "n1_default": 1.0,
            "note": "Inverted: lower raw value → higher normalized score (1.0 = best). When pool < 5, rank-based percentile replaces min–max to avoid jumpy scores. All-equal in a component → everyone gets 0.5. NaN → 0.5 (neutral contribution). n=1 candidate → JS short-circuits and assigns score 1.0 before normalization runs (no extension penalty applied)."
          },
          "extension_penalty": {
            "col": "atr_ext_50",
            "ramp_start": 2.5,
            "ramp_end": 4.0,
            "max_fraction": 0.5,
            "formula": "penaltyT = clamp((atr_ext - 2.5) / (4.0 - 2.5), 0, 1); penaltyFrac = 0.5 * penaltyT",
            "note": "0 penalty below 2.5×. Ramps linearly to 50% haircut at 4.0× (ATR_EXT_ACTIONABLE). focus_score is always in [0, 1]."
          }
        },
        "focus_sort": {
          "col": "focus_score",
          "direction": "desc"
        },
        "atr_bands": {
          "emerald_max": 4.0,
          "amber_max": 8.0,
          "note": "Display-only color bands on atr_ext_50. Emerald = actionable zone (< 4.0×); amber = caution (4.0–8.0×); red = trim candidate (≥ 8.0×). NOTE: the Guide tooltip in docs/index.html (near line 526) incorrectly says 'emerald ≤5×' — the actual code cutoff is 4.0× (ATR_EXT_ACTIONABLE). Do not 'fix' this JSON to say 5.0; the code is the source of truth. Fix the guide text separately."
        }
      }
    }
  ]
}
```

> **Enforcement note:** Unlike `selector_versions.json` (which has a corresponding
> `SELECTOR_VERSION` constant in `picks_config.py` that a test can enforce), there is no
> `DISPLAY_METHODOLOGY_VERSION` Python constant. Enforcement is solely via the anti-drift
> test (`test_picks_methodology.py`) which checks that every param in `versions[0]` matches
> the live constants in `docs/index.html`. A version bump that forgets to update `index.html`
> will be caught by CI; a bump that forgets to update the JSON won't. Update both in the same PR.

---

## When to add a new version entry

Whenever any value in `params` changes in `docs/index.html`, the implementer must:

1. Prepend a new entry to `display_methodology.json` `versions[]` (keeping
   newest-first).
2. Update `current` to the new version label.
3. Set `effective_date` to the first date the new constants are live.
4. Increment the version label (`v1` → `v2`, etc.).

The same discipline already applies to `selector_versions.json`. Both files should be
updated in the same PR as the `index.html` or `picks_config.py` change that triggers it.

> If a change touches both the display methodology and selector logic simultaneously
> (rare), update both `display_methodology.json` and `selector_versions.json` in the
> same PR.

---

## Replay plan (for future implementation)

This section is a complete specification for whoever writes `scripts/replay_picks.py`.

### Inputs

| Input | Source |
|-------|--------|
| `date` | CLI arg `--date YYYY-MM-DD` (default: max date in picks.csv) |
| Raw stock data | `data/picks/picks.csv` filtered to `date = <target>` |
| Display methodology | `data/picks/display_methodology.json`, latest version with `effective_date ≤ date` |
| Group selector | `data/picks/selector_versions.json`, latest version with `effective_date ≤ date` (informational only for replay; data already reflects which groups were selected) |

### Function signature

```python
def replay(
    date: str,                        # 'YYYY-MM-DD'; default: max date in picks.csv
    view: str = 'all',                # 'all' or 'focus'
    methodology_version: str = None,  # 'vN'; default: version effective on date
) -> pd.DataFrame:
    """Return picks in display order for the given date and view."""
```

Returns a DataFrame in display order. Minimum columns: `ticker`, `group`,
`list_category`, `atr_ext_50`; Focus view adds `focus_score`.

### Parsing helpers

Define these once at module level and use them throughout Steps 2 and 3B. They mirror
the JS parsers (`_pCapB`, `_pPct`) in `docs/index.html` so numeric comparisons match
PWA behaviour exactly.

```python
def _parse_cap_b(series: pd.Series) -> pd.Series:
    """Parse 'Market Cap' strings like '345.79B', '456M', '1.2T' → float billions.
    Mirrors JS _pCapB(). Returns NaN for '-' or unparseable values."""
    def _one(v):
        if not v or str(v).strip() in ('', '-'):
            return float('nan')
        s = str(v).strip()
        suffix_map = {'T': 1000, 'B': 1, 'M': 0.001, 'K': 0.000001}
        last = s[-1].upper()
        if last in suffix_map:
            return float(s[:-1]) * suffix_map[last]
        return float(s)
    return series.apply(_one)


def _parse_pct(series: pd.Series) -> pd.Series:
    """Parse SMA* distance strings like '8.33%' or '8.33' → float.
    Mirrors JS _pPct(): strips '%' suffix then parses. Returns NaN for '-'."""
    return pd.to_numeric(
        series.astype(str).str.replace('%', '', regex=False),
        errors='coerce'
    )
```

### Step-by-step replay algorithm

**Step 1 — Load and filter to date**

```python
df = pd.read_csv('data/picks/picks.csv')
df = df[df['date'] == target_date]
if len(df) == 0:
    if target_date < '2026-06-25':
        raise ValueError(
            f"No picks for {target_date}: picks pipeline started 2026-06-25."
        )
    raise ValueError(
        f"No picks found for {target_date}. The date is valid but no data was captured "
        "(possible causes: weekend/holiday, Cloudflare block that aborted the run before writing)."
    )
```

> **Column note:** use the lowercase `ticker` column (position 5 in `PICKS_LEAD_COLS`)
> as the identity key. `picks.csv` also contains a capitalized `'Ticker'` column (part
> of the 84-col Finviz block) — do not use it for joining or keying; the lowercase one
> is the stable dedup key.
>
> **Multi-category rows:** the same ticker can appear in multiple rows for the same date
> when its industry group qualifies in more than one selector bucket (e.g. a group that
> is both a leader and an rs_new_high). Each `(ticker, list_category)` pair is a
> separate row (the dedup key in `picks.csv` is `(date, list_category, ticker)`). Do NOT
> deduplicate before applying the base filter — both the All and Focus views preserve
> multi-category entries, showing a stock in every section where its group qualified.
> The Focus `focus_score` is computed independently for each `(ticker, list_category)`
> row (same as JS, which keys the score map on `ticker + '_' + list_category`).
> **Display note (FOCUS-DEDUP, 2026-12-16):** scoring is still per row, but the PWA's Focus *list*
> now shows each ticker once (`focusDedupe()`, highest score kept, every bucket on the group line);
> the All view still shows a stock under every bucket. Replay parity is on scores, unchanged.

**Step 2 — Apply base display filter**

```python
# Market cap gate. 'Market Cap' stores Finviz raw strings ('345.79B', '456M', etc.).
# Use _parse_cap_b() to convert to float billions before numeric comparison.
cap_b = _parse_cap_b(df['Market Cap'])
df = df[cap_b > methodology['params']['base_filter']['min_market_cap_b']].copy()

# MA positioning gate: any of (SMA50>0) OR (SMA200>0) OR (SMA50>SMA20).
# SMA* columns may include a '%' suffix (e.g. '8.33%') — use _parse_pct() to strip it.
# NaN > 0 and NaN > NaN are both False in pandas, matching JS !isNaN() guard semantics.
sma50  = _parse_pct(df['SMA50'])
sma200 = _parse_pct(df['SMA200'])
sma20  = _parse_pct(df['SMA20'])

ma_pass = (sma50 > 0) | (sma200 > 0) | (sma50 > sma20)
df = df[ma_pass]
```

**Step 3A — All view output**

Group by `list_category`, then within each category group by `group` (the column name
in `picks.csv` — part of `PICKS_LEAD_COLS`; not `grp_name`), then sort by `atr_ext_50`
ascending (least-extended first within each group). Category display order:
`['leaders', 'emerging', 'accel', 'rs_new_high']`.

Within each category, `group` names appear in alphabetical order (matching the JS
`Object.keys(groups).sort()` behaviour).

```python
CAT_ORDER = p['all_view_sort']['category_order']

atr_n = pd.to_numeric(df['atr_ext_50'], errors='coerce')
cat_rank = df['list_category'].map({c: i for i, c in enumerate(CAT_ORDER)}).fillna(len(CAT_ORDER))

all_view = (
    df.assign(_cat_rank=cat_rank, _atr_n=atr_n)
    .sort_values(
        ['_cat_rank', 'group', '_atr_n'],
        ascending=[True, True, True],
        na_position='last',   # NaN atr_ext_50 sorts after valid values within a group
    )
    .drop(columns=['_cat_rank', '_atr_n'])
    .reset_index(drop=True)
)
```

**Step 3B — Focus view output**

```python
p = methodology['params']

# Hard DQ gate
atr = pd.to_numeric(df['atr_ext_50'], errors='coerce')
focus_candidates = df[(atr > p['focus_dq']['min_exclusive']) &
                      (atr <= p['focus_dq']['max_inclusive'])].copy()

# JS short-circuits when n=1: single candidate gets score 1.0 with no normalization
# and no extension penalty applied. Mirror that here.
if len(focus_candidates) == 1:
    focus_candidates['focus_score'] = 1.0
    return focus_candidates

# Component raw values
raw_group = pd.to_numeric(focus_candidates['grp_sum_mid_rank'], errors='coerce')

r20 = pd.to_numeric(focus_candidates['risk_20ma_pct'], errors='coerce')
r50 = pd.to_numeric(focus_candidates['risk_50ma_pct'], errors='coerce')
# Nearest positive MA stop: smallest of the qualifying (positive) values.
# default=nan handles the edge case where both MAs are NaN or non-positive
# (e.g. stock whose 20MA data is unavailable and price is exactly at 50MA).
raw_tight = pd.DataFrame({'r20': r20, 'r50': r50}).apply(
    lambda row: min(
        (v for v in [row.r20, row.r50] if pd.notna(v) and v > 0),
        default=float('nan')
    ),
    axis=1
)

raw_quiet = pd.to_numeric(focus_candidates['range_atr'], errors='coerce')


def normalize_inv(series: pd.Series, min_pool: int) -> pd.Series:
    """Inverted normalization: lower raw → higher score (1.0 = best).
    Mirrors JS computeFocusScores normalizeInv() exactly.
    NaN always → 0.5 (neutral). n=1 valid value → 1.0.
    """
    valid = series.dropna()
    if len(valid) == 0:
        return pd.Series(0.5, index=series.index)
    n = len(series)
    if n < min_pool:
        # Rank-based percentile for small pools (avoids jumpy min–max).
        # lower raw → rank index 0 → score 1.0 after inversion.
        sorted_valid = sorted(valid.tolist())
        m = len(sorted_valid)

        def _rank_score(v):
            if pd.isna(v):
                return 0.5  # NaN → neutral (not 1.0 even when m=1)
            rank = sorted_valid.index(v)  # 0 = lowest raw = best
            return 1.0 if m == 1 else 1.0 - rank / (m - 1)

        return series.map(_rank_score)
    mn, mx = valid.min(), valid.max()
    if mx == mn:
        return pd.Series(0.5, index=series.index)
    return ((mx - series) / (mx - mn)).fillna(0.5)


min_pool = p['focus_score']['normalization']['fallback_threshold']
w = p['focus_score']['weights']

norm_group = normalize_inv(raw_group, min_pool)
norm_tight = normalize_inv(raw_tight, min_pool)
norm_quiet = normalize_inv(raw_quiet, min_pool)

base = w['group'] * norm_group + w['tight'] * norm_tight + w['quiet'] * norm_quiet

# Extension penalty
ep = p['focus_score']['extension_penalty']
atr_focus = pd.to_numeric(focus_candidates['atr_ext_50'], errors='coerce')
penalty_t = ((atr_focus - ep['ramp_start']) / (ep['ramp_end'] - ep['ramp_start'])).clip(0, 1).fillna(0)
penalty_frac = ep['max_fraction'] * penalty_t

focus_candidates = focus_candidates.copy()
focus_candidates['focus_score'] = base * (1 - penalty_frac)
focus_candidates = focus_candidates.sort_values('focus_score', ascending=False)
```

### View dispatch (outer structure)

The three steps above slot into the `replay()` function like this:

```python
def replay(date=None, view='all', methodology_version=None):
    # Step 1: load and filter to date
    df = ...
    # Step 2: apply base filter
    df = ...
    # Load the methodology version in effect on this date
    methodology = _load_methodology(date, override=methodology_version)
    p = methodology['params']

    if view == 'all':
        return _replay_all(df, p)     # Step 3A
    elif view == 'focus':
        return _replay_focus(df, p)   # Step 3B
    else:
        raise ValueError(f"view must be 'all' or 'focus', got {view!r}")
```

### A/B testing pattern

To compare two methodology versions on the same date, call `replay()` with different
`methodology_version` values. The same raw `picks.csv` data drives both runs; only the
filter/ranking constants differ.

```python
output_a = replay(date='2026-06-25', view='focus', methodology_version='v1')
output_b = replay(date='2026-06-25', view='focus', methodology_version='v2')
# Compare top-N overlap, rank correlation, score distribution
```

### CLI design (sketch)

```
python scripts/replay_picks.py [--date YYYY-MM-DD] [--view all|focus] [--methodology-version vN] [--pretty]
```

- `--date`: defaults to max date in `picks.csv`; raises a clear error for pre-2026-06-25
  dates or any date where no picks were captured (weekend, holiday, blocked run)
- `--view`: `all` (default) or `focus`
- `--methodology-version`: defaults to the version effective on `--date`; override for
  A/B testing
- `--pretty`: styled terminal table; **default output is TSV** (tab-separated, pipeable)

Output columns: `ticker`, `group`, `list_category`, `atr_ext_50`; Focus view adds
`focus_score`.

---

## Implementation checklist

> **Atomicity rule:** create `data/picks/display_methodology.json` AND write
> `tests/test_picks_methodology.py` in the same commit. The JSON is untested until the
> drift guard exists — don't let them land separately.

- [x] Create `data/picks/display_methodology.json` with v1 entry (values above)
- [x] Add anti-drift guard: `tests/test_picks_methodology.py` — reads every numeric
  and string param from `display_methodology.json` `versions[0]` and asserts each
  matches the corresponding JS constant in `docs/index.html` (same pattern as
  `tests/test_picks_button_config.py`). **Important:** numeric constants like
  `FOCUS_W_GROUP = 0.4` require `float()` conversion after regex extraction — add a
  `_parse_js_float(raw)` helper alongside the existing `_parse_js_string` /
  `_parse_js_array` pattern. String constants use `_parse_js_string`; array constants
  use `_parse_js_array`.

  > **Enforcement note:** there is no `DISPLAY_METHODOLOGY_VERSION` Python constant in
  > `picks_config.py`, so there is no code ↔ JSON version-label test (unlike
  > `SELECTOR_VERSION`). If you add such a constant later, enforce
  > `current == versions[0].version` here. For now, CI catches drift only via the
  > param-value assertions in this test.

- [x] Update `CLAUDE.md` — add `display_methodology.json` to the data directory structure
  table and add a note in the "Picks pipeline" section about when to bump the version
- [x] Update `README.md` § Configurable parameters — add a row for `display_methodology.json`
- [x] Write `scripts/replay_picks.py` per the algorithm above
- [x] Write `tests/test_replay_picks.py` — unit tests for `normalize_inv` (cover: the
  n=1 guard, NaN → 0.5 in both the min–max and rank-based paths, the small-pool
  rank-based path, all-equal → 0.5) and the full replay pipeline against a small fixture
  CSV with at least one multi-category ticker row

---

## Implementation notes (2026-07-01)

- **v1 matches this plan's scope exactly** (base filter, All-view sort, Focus DQ, the
  3-component Focus score, ATR display bands) — verified against the live
  `docs/index.html` constants at implementation time (`ATR_EXT_ACTIONABLE=4.0`,
  `ATR_EXT_PENALTY_START=2.5`, weights `0.4/0.4/0.2`, `FOCUS_MIN_POOL=5`, etc.).
- **Gap immediately closed via v2 (2026-07-01, same session):** by the time v1 was
  implemented, `docs/index.html` had already grown two more Focus-score haircuts beyond
  this plan's original scope — both merged the same day (2026-07-01): Phase 3d's
  liquidity gate/penalty (PR #224, commit `dc64b90`, merged 2026-07-01 11:49 -07:00 —
  confirmed same calendar day in US/Eastern too) and earnings-proximity penalty, plus
  the whole opt-in Phase 4 Ariel-match filter (PR #226, commit `4c03174`, merged
  2026-07-01 15:58 -07:00). Rather than defer this, `v2` was authored immediately
  (effective `2026-07-01`) to close the liquidity/earnings gap:
  - `focus_dq` split into `atr` + `liquidity` sub-gates (`FOCUS_MIN_DOLLAR_VOL` floor).
  - `focus_score` gained `liquidity_penalty` (ramps `LIQUIDITY_PENALTY_START` →
    `FOCUS_MIN_DOLLAR_VOL`, max `LIQUIDITY_PENALTY_MAX`) and `earnings_penalty` (ramps
    `EARNINGS_CAUTION_DAYS` → `EARNINGS_IMMINENT_DAYS`, max `EARNINGS_PENALTY_MAX`, plus
    a `POST_EARNINGS_PENALTY_FRAC` one-day carryover).
  - `scripts/replay_picks.py` extended to apply both haircuts (`_replay_focus` now
    version-shape-aware: v1's flat `focus_dq` vs v2's nested `{atr, liquidity}`; the
    n=1 short-circuit now applies liquidity/earnings penalties too, matching the JS
    `computeFocusScores` n===1 branch exactly).
  - **Permanent, structural limitation (not closeable by a future version):** the
    earnings penalty depends on "days until next earnings," which `docs/index.html`
    always computes relative to the *viewer's wall-clock `now` at render time*, not the
    picks date. `replay_picks.py` uses the replay `--date` as that reference instead —
    this reproduces "what a viewer would have seen live on that date," not a value the
    live PWA ever recomputes retroactively. Documented in `earnings_penalty.note` in the
    JSON and in the module docstring.
  - Anti-drift test (`tests/test_picks_methodology.py`) now only checks `current`
    (`v2`) against live `docs/index.html` — `v1` is a frozen historical snapshot and is
    expected to diverge from current code, same philosophy as `selector_versions.json`.
- **Ariel-match given its own file, deliberately un-guarded:** `data/picks/ariel_match_config.json`
  documents the `ARIEL_*` constants (group/liquidity/daily-move/growth gates) in the
  same `current`/`versions[]` shape, but **has no anti-drift test** — CEO/CTO call: it's
  an optional additive display layer independent of the core All/Focus ranking, so it
  doesn't need the same replay-determinism guarantee. Enforcement is manual review only.
- **`DOC-DRIFT-1` fixed in this same PR:** `README.md`'s PWA display-thresholds table had
  stale values for `ATR_EXT_ACTIONABLE` (`5.0` → corrected to `4.0`) and
  `ATR_EXT_PENALTY_START` (`3.5` → corrected to `2.5`), which disagreed with both
  `CLAUDE.md` (already correct) and the live code. Full table re-diffed against
  `docs/index.html` line by line to confirm no other constant had drifted — none had.

---

## What is NOT needed

- **Snapshotting the actual list of displayed stocks** — `picks.csv` (raw data) +
  `display_methodology.json` (filter/ranking logic) are necessary and sufficient. The
  output is deterministic from these two inputs.
- **`display_methodology_version` column in `picks.csv`** — `effective_date` lookups on
  the version file handle this; no per-row stamp needed.
- **Merging with `selector_versions.json`** — they change independently. Join by
  `effective_date` when you need to reason about both simultaneously.

---

## File locations

| File | Purpose |
|------|---------|
| `data/picks/display_methodology.json` | ✅ DONE — versioned display constants (v1 + v2), anti-drift guarded |
| `data/picks/ariel_match_config.json` | ✅ DONE — versioned Ariel-match constants, deliberately NOT anti-drift guarded |
| `data/picks/selector_versions.json` | EXISTS — versioned group selector constants |
| `data/picks/picks.csv` | EXISTS — raw data; all columns needed for replay already present |
| `scripts/replay_picks.py` | ✅ DONE — replay + A/B test CLI |
| `tests/test_replay_picks.py` | ✅ DONE — unit tests for replay logic |
| `tests/test_picks_methodology.py` | ✅ DONE — anti-drift guard (JSON ↔ index.html) |
