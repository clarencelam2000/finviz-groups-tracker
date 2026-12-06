"""Monthly-split storage for the picks history (PICKS-CSV-SIZE, issue #455).

WHY
---
The picks history used to be one append-only file, ``data/picks/picks.csv``. It reached
37.7 MB by 2026-12-04 and grows ~0.3-0.6 MB per session, so it was on course for GitHub's
50 MB warning (~Jan 2027) and 100 MB hard push limit (mid-2027), at which point
``collect_picks.yml``'s push would be rejected and that day's picks lost.

Since 2026-12-06 the history lives in one CSV per calendar month:

    data/picks/history/picks_YYYY-MM.csv

Each file is plain CSV with the full picks header (``picks_config.picks_columns``). The
uniqueness key is unchanged — ``(date, list_category, ticker)``, last-write-wins per date —
and a date's rows always sit in the file for that date's month. A busy month is ~8-13 MB,
far below both limits. ``picks_latest.csv`` (what the PWA reads) is unchanged.

HOW TO READ IT
--------------
Never glob the folder yourself — use this module, so the layout can change again in one
place:

- ``load_history_df(path, usecols=None)``  -> one pandas DataFrame (dtype=str)
- ``read_history_rows(path)``               -> list of dict rows (csv module, all str)
- ``iter_history_rows(path)``               -> generator of dict rows (streaming)

``path`` may be the history directory (normal case) **or** a single CSV file (legacy
``picks.csv``, test fixtures, ad-hoc copies). Files are read in month order, so rows come
back in date order across files.

HOW TO WRITE IT
---------------
``write_history(history_dir, rows, columns, months=...)`` groups rows by month and rewrites
only the months named — the daily picks job passes just the month(s) it changed, so a run
rewrites ~one month's file instead of the whole history.

Config: ``picks_config.PICKS_HISTORY_DIR`` (the folder) and ``HISTORY_FILE_PREFIX`` /
``HISTORY_FILE_GLOB`` below (the filename pattern). Documented in README § Configurable
parameters and CLAUDE.md § Data directory structure.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

# Filename pattern for a month's file: picks_YYYY-MM.csv. Changing it orphans every
# existing file — rename them in the same commit if you ever do.
HISTORY_FILE_PREFIX = "picks_"
HISTORY_FILE_GLOB = f"{HISTORY_FILE_PREFIX}????-??.csv"
_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def month_of(date_str: str) -> str:
    """'2026-12-04' -> '2026-12'. Raises ValueError on a malformed date."""
    m = (date_str or "")[:7]
    if not _MONTH_RE.match(m):
        raise ValueError(f"picks_store: cannot derive month from date {date_str!r}")
    return m


def month_path(history_dir, month: str) -> Path:
    """Path of one month's file, e.g. history/picks_2026-12.csv."""
    return Path(history_dir) / f"{HISTORY_FILE_PREFIX}{month}.csv"


def history_files(path) -> list[Path]:
    """The CSV files that make up the history at `path`, oldest month first.

    `path` is a directory (monthly files) or a single CSV file. Missing -> [].
    """
    p = Path(path)
    if p.is_dir():
        return sorted(p.glob(HISTORY_FILE_GLOB))
    if p.is_file():
        return [p]
    return []


def iter_history_rows(path):
    """Stream every history row as a dict (all values str), in month order."""
    for f in history_files(path):
        with open(f, newline="", encoding="utf-8") as fh:
            yield from csv.DictReader(fh)


def read_history_rows(path) -> list[dict]:
    """Every history row as a list of dicts (all values str), in month order."""
    return list(iter_history_rows(path))


def load_history_df(path, usecols=None):
    """Whole history as one DataFrame (dtype=str).

    `usecols` is applied per file; a column missing from an older month's header (added
    after that month was last written) comes back as NaN for those rows instead of
    raising. No files, or only header-only files -> empty frame (with `usecols` as its
    columns when given).
    """
    import pandas as pd

    frames = []
    for f in history_files(path):
        if usecols is None:
            frames.append(pd.read_csv(f, dtype=str))
            continue
        header = pd.read_csv(f, nrows=0).columns
        present = [c for c in usecols if c in header]
        df = pd.read_csv(f, usecols=present, dtype=str)
        for c in usecols:
            if c not in df.columns:
                df[c] = pd.NA
        frames.append(df[list(usecols)])
    frames = [df for df in frames if len(df.columns)]
    if not frames:
        return pd.DataFrame(columns=list(usecols) if usecols else [])
    nonempty = [df for df in frames if len(df)]
    if not nonempty:
        return frames[-1].iloc[0:0]
    return pd.concat(nonempty, ignore_index=True, sort=False)


def load_date_df(path, date_str: str):
    """Rows for one date as a DataFrame (dtype=str). In directory mode only that date's
    month file is read, so a one-day lookup never parses the whole history."""
    p = Path(path)
    if p.is_dir():
        f = month_path(p, month_of(date_str))
        df = load_history_df(f)
    else:
        df = load_history_df(p)
    if len(df) == 0 or "date" not in df.columns:
        return df
    return df[df["date"] == date_str]


def file_header(path) -> list[str]:
    """First line of a CSV as a column list ([] for an empty/missing file)."""
    p = Path(path)
    if not p.is_file():
        return []
    with open(p, newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh), [])


def _write_csv(path: Path, rows, columns) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({c: r.get(c, "") for c in columns})
    tmp.replace(path)  # atomic: a crash mid-write never leaves a half-written month


def write_history(history_dir, rows, columns, months=None) -> list[Path]:
    """Write `rows` into monthly files under `history_dir`; returns the paths written.

    `months` limits which months are rewritten (an iterable of 'YYYY-MM'); None rewrites
    every month present in `rows`. A named month with no rows is written header-only
    rather than deleted, so a month is never silently dropped. Rows are written in the
    order given.

    A row whose `date` has no valid month can't be placed. With `months` given (the
    daily path) it is skipped with a stderr warning, so one corrupt row in an old month
    can't fail every daily run; that row stays on disk unless its month is rewritten.
    With `months=None` (a full rewrite / migration) it raises, so nothing is lost.
    """
    hd = Path(history_dir)
    if hd.is_file() or hd.suffix == ".csv":
        # Guard: passing the legacy picks.csv path here would silently create a
        # *directory* named picks.csv. Writers take the history directory only.
        raise ValueError(f"picks_store.write_history expects a directory, got {hd}")
    by_month: dict[str, list] = {}
    bad = 0
    for r in rows:
        try:
            m = month_of(r.get("date", ""))
        except ValueError:
            if months is None:
                raise
            bad += 1
            continue
        by_month.setdefault(m, []).append(r)
    if bad:
        print(f"[warn] picks_store: skipped {bad} row(s) with no valid date",
              file=sys.stderr)
    targets = sorted(by_month) if months is None else sorted(set(months))
    written = []
    for m in targets:
        p = month_path(history_dir, m)
        _write_csv(p, by_month.get(m, []), columns)
        written.append(p)
    return written


def migrate_legacy(legacy_csv, history_dir, columns=None) -> int:
    """One-time split of the legacy single-file picks.csv into monthly files.

    No-op (returns 0) when `legacy_csv` doesn't exist. Refuses (ValueError) when monthly
    files already exist, so it can never mix two histories. On success the legacy file is
    deleted and the number of rows moved is returned. Verifies the row count before
    deleting anything.
    """
    legacy = Path(legacy_csv)
    if not legacy.is_file():
        return 0
    if history_files(history_dir) and Path(history_dir).is_dir():
        raise ValueError(
            f"picks_store: both {legacy} and monthly files in {history_dir} exist; "
            "refusing to merge two histories. Resolve by hand.")
    rows = read_history_rows(legacy)
    cols = list(columns) if columns else file_header(legacy)
    write_history(history_dir, rows, cols)
    moved = sum(1 for _ in iter_history_rows(history_dir))
    if moved != len(rows):
        raise ValueError(f"picks_store: split wrote {moved} rows, expected {len(rows)}")
    legacy.unlink()
    return len(rows)
