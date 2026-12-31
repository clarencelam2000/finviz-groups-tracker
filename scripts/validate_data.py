"""
validate_data.py — data-contract checks on the committed ground-truth data (CI-GATES).

Why this exists: the daily data jobs push straight to the default branch and the PWA reads
data/ from raw.githubusercontent.com, so a bad data push is live with no deploy step and no PR
to review. This script asserts the invariants every consumer (compute_deltas, evaluate_picks,
replay_picks, the PWA) silently relies on, so a broken scrape or a careless code change is caught
loudly instead of discovered on the owner's phone.

Where it runs (see OPS.md § Checks):
  - PR CI (tests.yml `test` job) with --base origin/<default>, which adds the append-only check.
  - .github/workflows/validate_data.yml after each data workflow completes. A failure there turns
    that workflow red (GitHub emails the owner) but never blocks the data push itself, because
    blocking would lose the day's data, and never touches collect.yml's own conclusion, which the
    picks dependency gate reads.

Usage:
  python scripts/validate_data.py                 # contract checks on the working tree
  python scripts/validate_data.py --base REF      # + append-only check against git REF

Exit code 0 = all checks pass (warnings allowed), 1 = at least one error.

Every check is a pure function over DataFrames/lists so tests can feed it fixtures
(tests/test_validate_data.py) without touching real files.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import subprocess
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import picks_config as pc  # noqa: E402
from delta_config import BENCH_CSV_COLUMNS, SNAPSHOT_COLS, delta_columns  # noqa: E402

# Frozen picks header. picks columns are not declared as a constant anywhere (collect_picks
# writes whatever the scraped rows carry), so the contract lives in this fixture. Changing it is
# a ground-truth schema change, which needs the owner's approval first
# (.claude/rules/data-pipeline.md) — the merge-tier classifier routes this file to the owner.
PICKS_HEADER_FILE = ROOT / "tests" / "fixtures" / "data_contract" / "picks_columns.json"

# Snapshot dates that are known to have no delta rows. Each entry must name the tracked item
# that explains it; anything else missing is an error. 2026-11-04..11-19: deltas were never
# computed while the SPY quote scrape was broken (SPRINT BENCH-QUOTE-FIX-4).
KNOWN_DELTA_GAPS = frozenset({
    "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10", "2026-11-11",
    "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19",
})

# Expected row counts per date. Sectors are fixed by Finviz's taxonomy (11). Industries vary
# by one or two as Finviz adds/drops a group (143–145 seen), so only a floor is enforced: a
# date far below it means a partial scrape.
SECTORS_PER_DATE = 11
INDUSTRIES_MIN_PER_DATE = 140

# Ground-truth CSVs whose older dates must never disappear (append-only). Keyed by path ->
# uniqueness key. Used both for duplicate checks and for the --base append-only check.
APPEND_ONLY = {
    "data/sectors/snapshots.csv": ["date", "name"],
    "data/industries/snapshots.csv": ["date", "name"],
    "data/sectors/deltas.csv": ["date", "name"],
    "data/industries/deltas.csv": ["date", "name"],
    "data/benchmark/snapshots.csv": ["date", "ticker"],
    "data/picks/sessions/morning.csv": ["date", "session", "list_category", "ticker"],
    "data/picks/sessions/pre_close.csv": ["date", "session", "list_category", "ticker"],
    # LEADER-HEALTH live record (scripts/leader_health.py): one row per break and per tested entry, never rewritten.
    "data/themes/leader_health_signals.csv": ["kind", "break_date", "ticker"],
    # EDGE-BOARD live record (scripts/edge_board.py): one row per signal, and one per settled signal, never rewritten.
    "data/themes/edge_signals.csv": ["date", "edge", "ticker"],
    "data/themes/edge_trades.csv": ["date", "edge", "ticker"],
    # GROWTH-LIST live record (scripts/growth_list.py): each name and trade signal once, each result once, never rewritten.
    "data/themes/growth_names.csv": ["date", "ticker"],
    "data/themes/growth_year.csv": ["date", "ticker"],
    "data/themes/growth_signals.csv": ["date", "edge", "ticker"],
    "data/themes/growth_trades.csv": ["date", "edge", "ticker"],
    # VARS-DAYS live record (scripts/vars_days.py): every RS 90+ name's count each night, never rewritten.
    "data/themes/vars_days.csv": ["date", "ticker"],
    # GAP-CHECKS live record (scripts/gap_checks.py): each Top 30 stock's three checks each night, never rewritten.
    "data/themes/gap_checks.csv": ["date", "ticker"],
}
PICKS_KEY = ["date", "list_category", "ticker"]


def _holidays() -> frozenset:
    # market_calendar has no third-party imports, so this never silently degrades to
    # weekends-only (it used to, via collect.py's playwright import).
    from market_calendar import NYSE_HOLIDAYS  # noqa: WPS433
    return NYSE_HOLIDAYS


# ---------------------------------------------------------------------------
# Pure checks. Each returns a list of error strings (empty = pass).
# ---------------------------------------------------------------------------

def check_header(label: str, actual: list[str], expected: list[str]) -> list[str]:
    if list(actual) == list(expected):
        return []
    missing = [c for c in expected if c not in actual]
    extra = [c for c in actual if c not in expected]
    detail = []
    if missing:
        detail.append(f"missing {missing[:5]}")
    if extra:
        detail.append(f"unexpected {extra[:5]}")
    if not missing and not extra:
        detail.append("same columns, different order")
    return [f"{label}: header differs from contract ({'; '.join(detail)})"]


def check_unique(label: str, df: pd.DataFrame, key: list[str]) -> list[str]:
    if len(df) == 0:
        return []
    dups = df[df.duplicated(key, keep=False)]
    if len(dups) == 0:
        return []
    sample = dups[key].head(3).to_dict("records")
    return [f"{label}: {len(dups)} rows share a {tuple(key)} key, e.g. {sample}"]


def check_dates(label: str, dates, holidays: frozenset) -> list[str]:
    errors = []
    for d in sorted(set(dates)):
        try:
            parsed = date.fromisoformat(str(d))
        except ValueError:
            errors.append(f"{label}: unparseable date {d!r}")
            continue
        if parsed.weekday() >= 5:
            errors.append(f"{label}: weekend date {d}")
        elif str(d) in holidays:
            errors.append(f"{label}: NYSE holiday date {d}")
    return errors


def check_rows_per_date(label: str, df: pd.DataFrame, exact: int | None = None,
                        minimum: int | None = None) -> list[str]:
    if len(df) == 0:
        return []
    counts = df.groupby("date").size()
    errors = []
    if exact is not None:
        bad = counts[counts != exact]
        if len(bad):
            errors.append(f"{label}: expected {exact} rows per date, got {bad.to_dict()}")
    if minimum is not None:
        bad = counts[counts < minimum]
        if len(bad):
            errors.append(f"{label}: fewer than {minimum} rows on {bad.to_dict()} (partial scrape?)")
    return errors


def check_delta_coverage(label: str, snap_dates, delta_dates, known_gaps=KNOWN_DELTA_GAPS) -> list[str]:
    snap, delt = set(snap_dates), set(delta_dates)
    errors = []
    orphan = sorted(delt - snap)
    if orphan:
        errors.append(f"{label}: delta dates with no snapshot {orphan[:5]}")
    missing = sorted(snap - delt - set(known_gaps))
    if missing:
        errors.append(f"{label}: snapshot dates with no delta rows {missing[:5]}")
    return errors


def check_taxonomy(label: str, df: pd.DataFrame, known: set) -> list[str]:
    """Every group name on the newest date must be in the sector->industry map (TAXONOMY-DRIFT,
    #265). A name Finviz renamed or added is otherwise silently dropped from the PWA's sector
    breadth and drill-down, and any etf_overrides.csv row naming it fails the worker build.
    Only the newest date is checked: older dates keep the names Finviz used at the time."""
    if len(df) == 0 or not known:
        return []
    newest = df["date"].max()
    unknown = sorted(set(df.loc[df["date"] == newest, "name"]) - known)
    if not unknown:
        return []
    return [f"{label}: {newest} has names not in data/finviz_sector_industry_map.json {unknown[:5]}"
            " (Finviz renamed or added a group: re-run scripts/seed_taxonomy.py, or add the name"
            " to the map by hand if the seed source does not have it yet)"]


def check_unit_range(label: str, series: pd.Series, lo=0.0, hi=1.0) -> list[str]:
    s = pd.to_numeric(series, errors="coerce").dropna()
    bad = s[(s < lo - 1e-9) | (s > hi + 1e-9)]
    if len(bad):
        return [f"{label}: {len(bad)} values outside [{lo}, {hi}], e.g. {bad.head(3).tolist()}"]
    return []


def check_numeric(label: str, df: pd.DataFrame, cols: list[str]) -> list[str]:
    errors = []
    for c in cols:
        if c not in df.columns:
            continue
        raw = df[c].astype(str).str.strip()
        nonblank = raw[(raw != "") & (raw.str.lower() != "nan")]
        bad = nonblank[pd.to_numeric(nonblank, errors="coerce").isna()]
        if len(bad):
            errors.append(f"{label}: {c} has {len(bad)} non-numeric values, e.g. {bad.head(3).tolist()}")
    return errors


def check_latest_slice(latest: pd.DataFrame, history: pd.DataFrame, label: str = "picks_latest") -> list[str]:
    """A latest file must be exactly the max-date slice of its rows in the history."""
    if len(history) == 0:
        return []
    errors = []
    latest_dates = sorted(set(latest["date"])) if len(latest) else []
    hist_max = history["date"].max()
    if latest_dates != [hist_max]:
        errors.append(f"{label}: dates {latest_dates} != newest history date {hist_max}")
        return errors
    want = set(map(tuple, history[history["date"] == hist_max][PICKS_KEY].values))
    got = set(map(tuple, latest[PICKS_KEY].values))
    if want != got:
        errors.append(
            f"{label}: {len(got - want)} rows not in history, {len(want - got)} history rows missing"
        )
    return errors


# Per-session arrays in radar_recent.json / radar_waves.json (scripts/theme_radar.py COUNT_KEYS
# + n, lead_n, idx). Add a key here when theme_radar.py adds a dated series.
RADAR_SERIES_KEYS = ("n", "lead_n", "tt_n", "burst", "lead", "lag", "bonde", "surge", "tt", "nh", "idx",
                     "rsl", "rslp")


# LAB-LIVE: the comparisons a finding's `trades.where` may use (scripts/lab_trades.py match(), PWA LAB_OPS).
LAB_TRADE_OPS = (">=", "<=", ">", "<", "==", "!>=", "&")


def check_lab_trades_shape(label, obj):
    """LAB-LIVE: lab_trades.json / lab_live.json are columnar: every column as long as `n`, `sym` / `j`
    indices inside syms[] / dates[], and lab_live.json's `now` (the list) has a date and rows."""
    if not isinstance(obj, dict) or not isinstance(obj.get("cols"), dict) or not isinstance(obj.get("dates"), list):
        return [f"{label}: needs cols{{}} and dates[]"]
    errs, n, cols = [], obj.get("n"), obj["cols"]
    bad = [k for k, v in cols.items() if not isinstance(v, list) or len(v) != n]
    if bad:
        errs.append(f"{label}: columns not {n} long: {bad[:5]}")
    for k, pool in (("sym", obj.get("syms") or []), ("j", obj["dates"])):
        if k not in cols:
            errs.append(f"{label}: no {k} column")
        elif not bad and any(not isinstance(x, int) or not 0 <= x < len(pool) for x in cols[k]):
            errs.append(f"{label}: {k} points outside its list")
    if len(obj.get("inds") or []) != len(obj.get("syms") or []):
        errs.append(f"{label}: inds[] and syms[] differ in length")
    if obj["dates"] != sorted(set(obj["dates"])):
        errs.append(f"{label}: dates[] not sorted and unique")
    if "now" in obj and (not isinstance(obj["now"], dict) or not obj["now"].get("date")
                         or not isinstance(obj["now"].get("rows"), list) or not isinstance(obj["now"].get("mkt"), dict)):
        errs.append(f"{label}: now needs date, rows[] and mkt{{}}")
    return errs


LAB_TOPICS = ("entries", "leaders", "market", "book")   # = LAB_TABS in docs/index.html, less Tonight


def check_lab_shape(label, obj):
    """LAB-TAB: data/research/lab.json (the Lab tab's file) must have sections[] with a title each,
    and any table must have cols[] and rows[][] no wider than cols. LAB-V2 (schema 2) keys are
    type-checked when present: callout (str), kpis [{label, value}] (1-4), chart {type "bar", labels[],
    values[] of numbers, same length; optional series2[] same length + labels2[2]}, table.tone_cols /
    bold_rows (int lists), table.caption (str), examples [{ticker, r, note}], paras / notes (lists of strings). Returns a list of error strings."""
    errs = []
    secs = obj.get("sections") if isinstance(obj, dict) else None
    if not isinstance(secs, list):
        return [f"{label}: needs a sections[] list"]
    isnum = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for i, sec in enumerate(secs):
        if not isinstance(sec, dict) or not str(sec.get("title") or "").strip():
            errs.append(f"{label}: sections[{i}] needs a title")
            continue
        w = f"{label}: sections[{i}]"
        if "callout" in sec and not isinstance(sec["callout"], str):
            errs.append(f"{w}.callout must be a string")
        if "id" in sec and not isinstance(sec["id"], str):
            errs.append(f"{w}.id must be a string")
        # LAB-BATCH: `added` = the date the section was written (YYYY-MM-DD), `batch` = the round it belongs to.
        if "study" in sec and not (isinstance(sec["study"], str) and re.fullmatch(r"[a-z0-9-]+", sec["study"])):
            errs.append(f"{w}.study must be the id of a write-up in reading.json (LAB-READING)")
        if "added" in sec and not (isinstance(sec["added"], str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", sec["added"])):
            errs.append(f"{w}.added must be YYYY-MM-DD")
        if "batch" in sec and not isinstance(sec["batch"], str):
            errs.append(f"{w}.batch must be a string")
        # LAB-TABS: which Lab sub-tab it sits on. Once any section has one, all need it (the app shows a stray one under entries).
        if any("topic" in s for s in secs if isinstance(s, dict)) and sec.get("topic") not in LAB_TOPICS:
            errs.append(f"{w}.topic must be one of {', '.join(LAB_TOPICS)}")
        # MODEL-BOOK-LAB: `book: true` = the section lists data/research/model_book.json (needs an id).
        if "book" in sec and (sec["book"] is not True or not sec.get("id")):
            errs.append(f"{w}.book must be true, on a section with an id")
        # LAB-NOTES-STR (issue #643): a string here (not a list) threw in the PWA and blanked the Lab tab.
        for key in ("paras", "notes"):
            if key in sec and (not isinstance(sec[key], list) or any(not isinstance(x, str) for x in sec[key])):
                errs.append(f"{w}.{key} must be a list of strings")
        # LAB-LIVE: the trades behind a finding: where = [[column, op, number]...].
        if "trades" in sec:
            t = sec["trades"]
            where = t.get("where") if isinstance(t, dict) else None
            if (not sec.get("id") or not isinstance(where, list) or not where or any(
                    not isinstance(x, list) or len(x) != 3 or x[1] not in LAB_TRADE_OPS or not isnum(x[2]) for x in where)):
                errs.append(f"{w}.trades needs a section id and where[] of [column, op, number]")
        if "kpis" in sec:
            k = sec["kpis"]
            if not isinstance(k, list) or not 1 <= len(k) <= 4 or any(
                    not isinstance(x, dict) or "label" not in x or "value" not in x for x in k):
                errs.append(f"{w}.kpis must be 1-4 objects with label and value")
        if "chart" in sec:
            c = sec["chart"]
            n = len(c.get("labels") or []) if isinstance(c, dict) and isinstance(c.get("labels"), list) else -1
            if (not isinstance(c, dict) or c.get("type") != "bar" or n < 1
                    or not isinstance(c.get("values"), list) or len(c["values"]) != n
                    or any(not isnum(v) for v in c["values"])):
                errs.append(f"{w}.chart needs type 'bar', labels[] and numeric values[] of the same length")
            elif "series2" in c and (not isinstance(c["series2"], list) or len(c["series2"]) != n
                                     or any(not isnum(v) for v in c["series2"])):
                errs.append(f"{w}.chart.series2 must be numbers, one per label")
            elif "labels2" in c and (not isinstance(c["labels2"], list) or len(c["labels2"]) != 2):
                errs.append(f"{w}.chart.labels2 must be two legend names")
        if "examples" in sec:
            ex = sec["examples"]
            if not isinstance(ex, list) or any(not isinstance(x, dict) or "ticker" not in x for x in ex):
                errs.append(f"{w}.examples must be a list of objects with a ticker")
        t = sec.get("table")
        if t is None:
            continue
        cols, rows = (t.get("cols"), t.get("rows")) if isinstance(t, dict) else (None, None)
        if not isinstance(cols, list) or not isinstance(rows, list):
            errs.append(f"{w}.table needs cols[] and rows[]")
            continue
        if any(not isinstance(r, list) or len(r) > len(cols) for r in rows):
            errs.append(f"{w}.table has a row wider than cols")
        for key, limit in (("tone_cols", len(cols)), ("bold_rows", len(rows))):
            v = t.get(key)
            if v is not None and (not isinstance(v, list) or any(
                    not isinstance(x, int) or isinstance(x, bool) or not 0 <= x < limit for x in v)):
                errs.append(f"{w}.table.{key} must be indices in range")
        if "caption" in t and not isinstance(t["caption"], str):
            errs.append(f"{w}.table.caption must be a string")
    return errs


def check_radar_shape(label: str, obj: dict) -> list[str]:
    """THEME-RADAR-FEED: every per-basket array lines up with `dates` (the PWA indexes them
    by position, so a short array silently shifts every reading). `members` is a ticker list,
    not a series, so only RADAR_SERIES_KEYS are checked."""
    dates = obj.get("dates") if isinstance(obj, dict) else None
    if not isinstance(dates, list) or not dates:
        return [f"{label}: no dates"]
    if dates != sorted(dates):
        return [f"{label}: dates not ascending"]
    errs = []
    all_baskets = obj.get("baskets", {})
    all_baskets = {} if all_baskets is None else all_baskets
    if not isinstance(all_baskets, dict) or not all(isinstance(v, dict) for v in all_baskets.values()):
        return [f"{label}: baskets is not {{kind: {{name: series}}}}"]
    for kind, baskets in all_baskets.items():
        for name, b in baskets.items():
            if not isinstance(b, dict):
                errs.append(f"{label}: {kind}/{name} is not an object")
                continue
            for key, arr in b.items():
                if key in RADAR_SERIES_KEYS and isinstance(arr, list) and len(arr) != len(dates):
                    errs.append(f"{label}: {kind}/{name}.{key} has {len(arr)} values for {len(dates)} dates")
    # radar_waves.json `market` (LEADERS-TAPE): industry-summed series, also indexed by position.
    market = obj.get("market")
    if market is not None:
        if not isinstance(market, dict):
            errs.append(f"{label}: market is not an object")
        else:
            for key, arr in market.items():
                if not isinstance(arr, list) or len(arr) != len(dates):
                    errs.append(f"{label}: market.{key} has {len(arr) if isinstance(arr, list) else '?'} values for {len(dates)} dates")
    # radar_recent.json `names` (SCREEN-LEVELS): each row is read by position against
    # `name_fields`, so a short or long row shifts every field after the gap.
    fields, names = obj.get("name_fields"), obj.get("names")
    if isinstance(fields, list) and isinstance(names, dict):
        bad = [t for t, row in names.items() if not isinstance(row, list) or len(row) != len(fields)]
        if bad:
            errs.append(f"{label}: {len(bad)} names rows don't have {len(fields)} values (e.g. {bad[0]})")
    # `emergence` items (LEADER-EDGES, schema 10): `x` and `ok` are read by position, six inputs in leader_edges.EM_INPUTS order.
    em = obj.get("emergence")
    if isinstance(em, dict) and isinstance(em.get("items"), dict):
        bad = [t for t, it in em["items"].items()
               if not isinstance(it, dict) or len(it.get("x") or []) != 6 or len(it.get("ok") or []) != 6]
        if bad:
            errs.append(f"{label}: {len(bad)} emergence items don't have six inputs (e.g. {bad[0]})")
    # `vars` items (VARS-DAYS, schema 11): [days, rank, fifth], read by position.
    vd = obj.get("vars")
    if isinstance(vd, dict):
        items = vd.get("items")
        bad = [t for t, it in items.items() if not isinstance(it, list) or len(it) != 3 or not 1 <= it[2] <= 5] if isinstance(items, dict) else ["no items"]
        if bad:
            errs.append(f"{label}: {len(bad)} vars items aren't [days, rank, fifth] (e.g. {bad[0]})")
    return errs[:10]


def check_append_only(label: str, base: pd.DataFrame, head: pd.DataFrame, key: list[str]) -> list[str]:
    """No date present at the base may disappear, and no older date may lose rows.

    The newest base date is exempt from the row-loss check because collect/compute_deltas are
    last-write-wins on the latest trading date (a re-run may legitimately rewrite it). Edits to
    values in older rows are allowed: deliberate backfills do that (e.g. the opening-range backfill).
    """
    if len(base) == 0:
        return []
    errors = []
    lost_dates = sorted(set(base["date"]) - set(head["date"]))
    if lost_dates:
        errors.append(f"{label}: dates removed vs base {lost_dates[:5]}")
    newest = base["date"].max()
    older_base = base[base["date"] < newest]
    base_keys = set(map(tuple, older_base[key].values))
    head_keys = set(map(tuple, head[key].values))
    lost = base_keys - head_keys
    if lost and not lost_dates:
        sample = sorted(lost)[:3]
        errors.append(f"{label}: {len(lost)} rows removed from older dates vs base, e.g. {sample}")
    return errors


# ---------------------------------------------------------------------------
# I/O wrappers
# ---------------------------------------------------------------------------

def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _header(path: Path) -> list[str]:
    with open(path, newline="") as f:
        return next(csv.reader(f), [])


def _git_show(ref: str, rel: str) -> pd.DataFrame | None:
    try:
        out = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True,
                             check=True).stdout
    except subprocess.CalledProcessError:
        return None  # file didn't exist at base: nothing to compare
    return pd.read_csv(io.BytesIO(out), dtype=str, keep_default_na=False)


def _git_picks_history(ref: str) -> pd.DataFrame | None:
    try:
        names = subprocess.run(["git", "ls-tree", "--name-only", f"{ref}:data/picks/history"],
                               cwd=ROOT, capture_output=True, check=True, text=True).stdout.split()
    except subprocess.CalledProcessError:
        return None
    frames = [_git_show(ref, f"data/picks/history/{n}") for n in names if n.endswith(".csv")]
    frames = [f for f in frames if f is not None]
    return pd.concat(frames, ignore_index=True) if frames else None


def check_leader_health_signals(path: Path) -> list[str]:
    """Header = leader_health.LH_SIGNAL_COLS and one row per (kind, break_date, ticker)."""
    from leader_health import LH_SIGNAL_COLS  # numpy/pandas only; imported here like STORE_COLUMNS
    label = "themes/leader_health_signals"
    errors = check_header(label, _header(path), LH_SIGNAL_COLS)
    if errors:
        return errors
    return check_unique(label, _read(path), APPEND_ONLY["data/themes/leader_health_signals.csv"])


def check_live_log(themes: Path, log: tuple[str, list], results: tuple[str, list]) -> list[str]:
    """Headers as written by the script, one row per key in each file, and every result belongs to a logged row."""
    errors, keys = [], {}
    for name, cols in (log, results):
        p = themes / f"{name}.csv"
        if not p.exists():
            continue
        bad = check_header(f"themes/{name}", _header(p), cols)
        if not bad:
            df = _read(p)
            key = APPEND_ONLY[f"data/themes/{name}.csv"]
            bad = check_unique(f"themes/{name}", df, key)
            keys[name] = set(map(tuple, df[key].astype(str).values))
        errors += bad
    lost = keys.get(results[0], set()) - keys.get(log[0], set())
    if lost:
        errors.append(f"themes/{results[0]}: {len(lost)} result(s) with no logged signal, e.g. {sorted(lost)[0]}")
    return errors


def check_signals_night(themes: Path) -> list[str]:
    """SIGNAL-NEAR-ALERT: every new name is on its edge tonight, and none of them was on it in the evenings the file remembers."""
    p = themes / "signals_night.json"
    if not p.exists():
        return []
    f = json.loads(p.read_text())
    out = [f"themes/signals_night.json: {e} {t} is new but not on tonight" for e, v in f["new"].items() for t in v if t not in f["on"].get(e, {})]
    return out + [f"themes/signals_night.json: {e} {t} is new but was on {f['last'][e][t]}" for e, v in f["new"].items() for t in v if t in f["last"].get(e, {})]


def check_edge_board(themes: Path) -> list[str]:
    """EDGE-BOARD's signal log and its results."""
    import edge_board as eb
    return check_live_log(themes, ("edge_signals", eb.SIGNAL_COLS), ("edge_trades", eb.TRADE_COLS))


def check_growth_list(themes: Path) -> list[str]:
    """GROWTH-LIST's two logs (names, trades) and their results."""
    import edge_board as eb
    import growth_list as gl
    return (check_live_log(themes, ("growth_names", gl.NAME_COLS), ("growth_year", gl.YEAR_COLS))
            + check_live_log(themes, ("growth_signals", eb.SIGNAL_COLS), ("growth_trades", eb.TRADE_COLS)))


def run(root: Path = ROOT, base: str | None = None) -> tuple[list[str], list[str]]:
    """Run every check. Returns (errors, notes)."""
    from collect_morning import STORE_COLUMNS  # heavy import; only needed here

    holidays = _holidays()
    errors: list[str] = []
    notes: list[str] = []
    d = root / "data"

    tax_p = d / "finviz_sector_industry_map.json"
    tax = json.loads(tax_p.read_text())["sectors"] if tax_p.exists() else {}
    known_names = {"sectors": set(tax), "industries": {i for v in tax.values() for i in v}}

    # --- group snapshots + deltas ---
    for group, per_date in (("sectors", dict(exact=SECTORS_PER_DATE)),
                            ("industries", dict(minimum=INDUSTRIES_MIN_PER_DATE))):
        snap_p, delt_p = d / group / "snapshots.csv", d / group / "deltas.csv"
        errors += check_header(f"{group}/snapshots", _header(snap_p), SNAPSHOT_COLS)
        errors += check_header(f"{group}/deltas", _header(delt_p), delta_columns())
        snap, delt = _read(snap_p), _read(delt_p)
        errors += check_unique(f"{group}/snapshots", snap, ["date", "name"])
        errors += check_unique(f"{group}/deltas", delt, ["date", "name"])
        errors += check_dates(f"{group}/snapshots", snap["date"], holidays)
        errors += check_rows_per_date(f"{group}/snapshots", snap, **per_date)
        errors += check_delta_coverage(group, snap["date"], delt["date"])
        errors += check_taxonomy(f"{group}/snapshots", snap, known_names[group])
        errors += check_numeric(f"{group}/snapshots", snap, [c for c in SNAPSHOT_COLS if c.startswith("perf_")])
        errors += check_unit_range(f"{group}/deltas momentum_score", delt["momentum_score"])
        errors += check_unit_range(f"{group}/deltas rs_score", delt["rs_score"])

    # --- benchmark ---
    bench_p = d / "benchmark" / "snapshots.csv"
    errors += check_header("benchmark/snapshots", _header(bench_p), BENCH_CSV_COLUMNS)
    bench = _read(bench_p)
    errors += check_unique("benchmark/snapshots", bench, ["date", "ticker"])
    errors += check_dates("benchmark/snapshots", bench["date"], holidays)
    errors += check_numeric("benchmark/snapshots", bench, [c for c in BENCH_CSV_COLUMNS if c.startswith("perf_")])

    # --- picks history + latest ---
    picks_header = json.loads(PICKS_HEADER_FILE.read_text())
    hist_files = sorted((d / "picks" / "history").glob("picks_????-??.csv"))
    frames = []
    for f in hist_files:
        errors += check_header(f"picks/history/{f.name}", _header(f), picks_header)
        df = _read(f)
        month = f.stem.replace("picks_", "")
        off = sorted({x for x in df["date"] if not str(x).startswith(month)})
        if off:
            errors.append(f"picks/history/{f.name}: rows from another month {off[:3]}")
        frames.append(df)
    history = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=PICKS_KEY + ["date"])
    latest_p = d / "picks" / "picks_latest.csv"
    errors += check_header("picks/picks_latest", _header(latest_p), picks_header)
    latest = _read(latest_p)
    errors += check_unique("picks/history", history, PICKS_KEY)
    errors += check_dates("picks/history", history["date"], holidays)
    # PICKS-FROM-LISTS: the Picks list and the old industry buckets are written by two runs, each with its own latest file
    old = history["list_category"].isin(pc.LEGACY_BUCKETS)
    # (old-bucket rows from before v10 were part of picks_latest, so it stays valid until the first list run replaces it)
    unhooked = [pc.is_unhooked_row(c, v) for c, v in zip(history["list_category"], history["selector_version"])]
    errors += check_latest_slice(latest, history[~pd.Series(unhooked, index=history.index, dtype=bool)])
    legacy_p = d / "picks" / "picks_legacy_latest.csv"
    if legacy_p.exists():
        errors += check_header("picks/picks_legacy_latest", _header(legacy_p), picks_header)
        errors += check_latest_slice(_read(legacy_p), history[old], "picks_legacy_latest")

    # --- session stores ---
    for name in ("morning", "pre_close", "morning_latest", "pre_close_latest"):
        p = d / "picks" / "sessions" / f"{name}.csv"
        if not p.exists():
            continue
        errors += check_header(f"sessions/{name}", _header(p), STORE_COLUMNS)
        df = _read(p)
        errors += check_unique(f"sessions/{name}", df, ["date", "session", "list_category", "ticker"])
        errors += check_dates(f"sessions/{name}", df["date"], holidays)
        if name.endswith("_latest") and df["date"].nunique() > 1:
            errors.append(f"sessions/{name}: more than one date {sorted(set(df['date']))}")

    # --- leader-health live record (LEADER-HEALTH; written by theme_radar via scripts/leader_health.py) ---
    lh_p = d / "themes" / "leader_health_signals.csv"
    if lh_p.exists():
        errors += check_leader_health_signals(lh_p)
    vd_p = d / "themes" / "vars_days.csv"
    if vd_p.exists():
        errors += check_unique("themes/vars_days", _read(vd_p), APPEND_ONLY["data/themes/vars_days.csv"])
    gc_p = d / "themes" / "gap_checks.csv"
    if gc_p.exists():
        errors += check_unique("themes/gap_checks", _read(gc_p), APPEND_ONLY["data/themes/gap_checks.csv"])
    errors += check_edge_board(d / "themes")
    errors += check_signals_night(d / "themes")
    errors += check_growth_list(d / "themes")

    # --- JSON files the PWA and agents parse ---
    for p in (sorted((d / "api").glob("*.json")) + sorted((d / "picks").glob("*.json"))
              + sorted((d / "themes").glob("*.json")) + sorted((d / "research").glob("*.json"))
              + sorted((d / "market").glob("*.json"))):
        try:
            obj = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            errors.append(f"{p.relative_to(root)}: invalid JSON ({e})")
            continue
        if p.name == "lab.json":
            errors += check_lab_shape(str(p.relative_to(root)), obj)
        if p.name in ("lab_trades.json", "lab_live.json"):
            errors += check_lab_trades_shape(str(p.relative_to(root)), obj)
        if p.name in ("radar_recent.json", "radar_waves.json"):
            errors += check_radar_shape(str(p.relative_to(root)), obj)

    # LAB-LIVE: the two trade files must meet at the same date, else the app shows the history alone.
    lab_files = [d / "research" / f for f in ("lab_trades.json", "lab_live.json")]
    if all(p.exists() for p in lab_files):
        try:
            cuts = [json.loads(p.read_text()).get("cut") for p in lab_files]
            if cuts[0] != cuts[1]:
                errors.append(f"research/lab_trades.json ends at {cuts[0]} but lab_live.json starts at {cuts[1]}")
        except (json.JSONDecodeError, AttributeError):
            pass   # already reported above

    # --- append-only vs base ---
    if base:
        for rel, key in APPEND_ONLY.items():
            base_df = _git_show(base, rel)
            if base_df is not None and (root / rel).exists():
                errors += check_append_only(rel, base_df, _read(root / rel), key)
        base_hist = _git_picks_history(base)
        if base_hist is not None:
            errors += check_append_only("picks/history", base_hist, history, PICKS_KEY)
        notes.append(f"append-only checked against {base}")

    notes.append(
        f"checked {len(hist_files)} picks history files, {history['date'].nunique()} picks dates, "
        f"newest {history['date'].max() if len(history) else 'n/a'}"
    )
    return errors, notes


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--base", help="git ref to compare against for the append-only check")
    args = ap.parse_args(argv)
    errors, notes = run(base=args.base)
    for n in notes:
        print(f"[note] {n}")
    for e in errors:
        print(f"::error::{e}")
    print(f"validate_data: {'FAIL' if errors else 'OK'} ({len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
