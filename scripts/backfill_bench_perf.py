"""Backfill missing benchmark perf_* rows from Yahoo daily closes (TAPE-1, owner yes 2026-12-11).

Finviz has no historical quote endpoint, so a day the ETF quote scrape failed (e.g. the
2026-11-04 → 11-19 parser outage, knowledge/investigations/etf-quote-multi-table-2026-11.md)
is lost. Its perf_* columns are recoverable: Finviz's numbers are plain returns on
UNADJUSTED closes, which this script reproduces from Yahoo's chart endpoint.

Definitions (checked 2026-12-11 against all 109 SPY rows we have; 99% within 0.02pp, the one
outlier being the mis-stamped 2026-11-30 row):
  perf_day / week / month / quarter / half = close vs the close PERF_SESSIONS[x] sessions back
  perf_year = close vs the last close on or before the same date 365 calendar days earlier
  perf_ytd  = close vs the last close of the prior calendar year

Only rows that are MISSING for (date, ticker) are written, and only the perf_* columns
(every other quote-page field stays blank: it isn't recoverable). collected_at is the
backfill time, so these rows are easy to tell apart. Dates come from the industry
snapshot calendar, so only real sessions are filled.

    python scripts/backfill_bench_perf.py --ticker SPY --start 2026-11-04 --end 2026-11-19 [--dry-run]
"""
import argparse
import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from delta_config import BENCH_CSV_COLUMNS  # noqa: E402

BENCH_CSV = ROOT / "data" / "benchmark" / "snapshots.csv"
SESSIONS_CSV = ROOT / "data" / "industries" / "snapshots.csv"
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"

# Sessions back per Finviz perf column (measured, see module docstring).
PERF_SESSIONS = {"perf_day": 1, "perf_week": 5, "perf_month": 21, "perf_quarter": 63,
                 "perf_half": 126}
YEAR_DAYS = 365  # perf_year: calendar days back, then the last close on/before that date


def perf_from_closes(closes: dict, date: str) -> dict:
    """{perf_col: % return rounded to 2dp, or None} for `date` from {YYYY-MM-DD: close}.

    None where the history is too short. Raises KeyError if `date` itself has no close.
    """
    dates = sorted(closes)
    i = dates.index(date)
    c = closes[date]

    def pct(prev):
        return round((c / prev - 1) * 100, 2)

    out = {col: (pct(closes[dates[i - n]]) if i - n >= 0 else None)
           for col, n in PERF_SESSIONS.items()}
    year_ref = (dt.date.fromisoformat(date) - dt.timedelta(days=YEAR_DAYS)).isoformat()
    before = [d for d in dates if d <= year_ref]
    out["perf_year"] = pct(closes[before[-1]]) if before else None
    prior_year = [d for d in dates if d < date[:4] + "-01-01"]
    out["perf_ytd"] = pct(closes[prior_year[-1]]) if prior_year else None
    return out


def closes_from_chart(payload: dict) -> dict:
    """{YYYY-MM-DD (exchange time): unadjusted close} from a Yahoo chart v8 payload."""
    res = payload["chart"]["result"][0]
    offset = res["meta"].get("gmtoffset", 0)
    out = {}
    for ts, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        if c is not None:
            out[dt.datetime.fromtimestamp(ts + offset, dt.timezone.utc).strftime("%Y-%m-%d")] = c
    return out


def missing_rows(existing: list, sessions: list, ticker: str, start: str, end: str,
                 closes: dict, collected_at: str) -> list:
    """Rows to add: sessions in [start, end] with no (date, ticker) row and a Yahoo close."""
    have = {(r["date"], r["ticker"]) for r in existing}
    rows = []
    for d in sessions:
        if not (start <= d <= end) or (d, ticker) in have or d not in closes:
            continue
        row = {col: "" for col in BENCH_CSV_COLUMNS}
        row.update({"date": d, "collected_at": collected_at, "ticker": ticker})
        for col, v in perf_from_closes(closes, d).items():
            row[col] = "" if v is None else v
        rows.append(row)
    return rows


def replaced_rows(existing: list, ticker: str, start: str, end: str, closes: dict,
                  collected_at: str) -> tuple:
    """(new row list, replaced count): existing (date, ticker) rows in [start, end] rebuilt
    like missing_rows: perf_* from Yahoo, every quote-page field blank, collected_at = now.

    For rows whose capture is known bad (BENCH-1130: the 2026-11-30 SPY row was scraped at
    04:07 ET on Dec 1, so its quote fields are a Dec 1 pre-market read, not Nov 30's).
    """
    out, n = [], 0
    for r in existing:
        if r["ticker"] == ticker and start <= r["date"] <= end and r["date"] in closes:
            row = {col: "" for col in BENCH_CSV_COLUMNS}
            row.update({"date": r["date"], "collected_at": collected_at, "ticker": ticker})
            for col, v in perf_from_closes(closes, r["date"]).items():
                row[col] = "" if v is None else v
            out.append(row)
            n += 1
        else:
            out.append(r)
    return out, n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ticker", default="SPY")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--replace", action="store_true",
                    help="rewrite EXISTING rows in the range instead of adding missing ones")
    a = ap.parse_args()

    req = urllib.request.Request(CHART_URL.format(sym=a.ticker), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        closes = closes_from_chart(json.load(r))
    with BENCH_CSV.open(newline="") as f:
        existing = list(csv.DictReader(f))
    with SESSIONS_CSV.open(newline="") as f:
        sessions = sorted({r["date"] for r in csv.DictReader(f)})
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.replace:
        rows, n = replaced_rows(existing, a.ticker, a.start, a.end, closes, now)
        new = [r for r in rows if r["collected_at"] == now]
    else:
        new = missing_rows(existing, sessions, a.ticker, a.start, a.end, closes, now)
        rows = existing + new
    for r in new:
        print(r["date"], {k: r[k] for k in ["perf_day", "perf_week", "perf_month", "perf_ytd"]})
    if a.dry_run or not new:
        print(f"{len(new)} rows {'(dry run, not written)' if a.dry_run else ''}")
        return
    # Keep the file in date order (it is today; readers don't depend on it, people do).
    rows = sorted(rows, key=lambda r: r["date"])
    with BENCH_CSV.open("w", newline="") as f:
        # Default CRLF line endings, same as collect.py writes this file.
        w = csv.DictWriter(f, fieldnames=BENCH_CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{'replaced' if a.replace else 'wrote'} {len(new)} rows -> {BENCH_CSV}")


if __name__ == "__main__":
    main()
