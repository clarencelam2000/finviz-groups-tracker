"""REPO-GUARDS-4: fail-loud sanity checks run before collect.py / compute_deltas.py write.

Both scripts append to ground-truth CSVs that the daily workflow commits. A bad run (Finviz
layout change, half-rendered page, a date stamped on a closed day, broken ranks) used to be
caught, if at all, days later by eye. These checks raise before anything is written, so the
workflow step fails red and the previous good rows stay untouched.

Pure functions returning a list of problems (empty = OK); `raise_if` turns them into one error.
"""
from datetime import date, datetime

# EXPECTED_ROWS: allowed rows per trading date, per group type. Real data through 2026-12-09 is
# always 11 sectors and 143-144 industries. The bands leave room for a Finviz taxonomy tweak
# (a sector added/merged, a few industries renamed) without letting a half-rendered page through.
# A real taxonomy change outside the band needs this constant edited, deliberately.
EXPECTED_ROWS = {"sector": (10, 12), "industry": (130, 160)}


def _as_date(d):
    if isinstance(d, date):
        return d
    return datetime.strptime(str(d), "%Y-%m-%d").date()


def check_trading_date(d) -> list:
    """The date must be a weekday that is not an NYSE holiday (collect.NYSE_HOLIDAYS)."""
    from collect import _is_trading_day  # lazy: collect imports Playwright at module load
    d = _as_date(d)
    return [] if _is_trading_day(d) else [f"date {d} is a weekend or NYSE holiday"]


def check_row_count(n: int, group_type: str) -> list:
    lo, hi = EXPECTED_ROWS[group_type]
    return [] if lo <= n <= hi else [f"{n} {group_type} rows, expected {lo}-{hi}"]


def check_snapshot_records(records: list, group_type: str, snapshot_date) -> list:
    """collect.py: parsed rows for one date, before eviction/append."""
    problems = check_trading_date(snapshot_date) + check_row_count(len(records), group_type)
    names = [r.get("name") for r in records]
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        problems.append(f"duplicate names: {dupes[:5]}")
    if any(not n for n in names):
        problems.append("row with empty name")
    if records and all(r.get("perf_day") in (None, "") for r in records):
        problems.append("perf_day empty on every row (parse failure)")
    return problems


# The rank columns compute_deltas.compute_ranks writes (rank_trend_slope/rank_agreement are not ranks).
RANK_COLS = ["rank_day", "rank_week", "rank_month", "rank_quarter", "rank_half", "rank_year", "rank_ytd"]


def check_ranks(df, rank_cols=RANK_COLS) -> list:
    """compute_deltas.py: every non-null rank must be an integer in 1..n (n = rows that day)."""
    n = len(df)
    problems = []
    for col in rank_cols:
        if col not in df.columns:
            continue
        s = df[col].dropna()
        bad = s[(s < 1) | (s > n) | (s != s.round())]
        if len(bad):
            problems.append(f"{col}: {len(bad)} value(s) outside 1..{n}, e.g. {bad.iloc[0]}")
    return problems


def raise_if(problems: list, where: str):
    if problems:
        raise RuntimeError(f"[{where}] sanity check failed, nothing written: " + "; ".join(problems))
