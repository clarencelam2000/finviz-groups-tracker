"""archive_bars.py — weekly 30-minute bar archive (BARS-P2, ADR-015).

Why this exists: Yahoo's chart API keeps 30-minute bars for only ~60 days. Daily bars can
be re-fetched for decades, so they are NOT stored; 30-min bars are the one price series
that is lost for good if nobody saves it. They feed the planned picks scoreboard (which
entry types and stop placements worked on entry days — daily bars can't tell whether the
stop or the move came first that day).

Where it writes: an orphan branch `bars` of this repo, checked out by the workflow as a
separate worktree (`--archive-dir`). Main's checkouts never download it and its pushes
never race the `finviz-data-commit` jobs on main. Layout on that branch:

    30m/YYYY/YYYY-Www.csv.gz      one WRITE-ONCE gzip CSV per ISO week of the run date
                                  (a same-week re-run writes YYYY-Www-2.csv.gz, never
                                  rewrites an existing file)
    columns: ticker, ts_et, open, high, low, close, volume, fetched_at
             ts_et = bar START in exchange-local wall time ("YYYY-MM-DD HH:MM", America/New_York)

Readers glob 30m/**/*.csv.gz and de-duplicate on (ticker, ts_et), keeping the latest
fetched_at. Prices are Yahoo's split-adjusted values as of fetched_at (not dividend
adjusted); a later file can carry a re-adjusted copy after a split and wins on dedupe.

Universe: every ticker in data/picks/picks.csv over the trailing ARCHIVE_UNIVERSE_SESSIONS
picks dates, plus the benchmark ETFs. Public data only — held/watch tickers are never
written here (this repo is public).

Incremental: only bars newer than the latest one already archived for that ticker (read
from the last ARCHIVE_LOOKBACK_FILES files) are written, and only COMPLETED regular-session
bars (a bar still in progress when the job runs is skipped and picked up next week).

Never touches main's data files. Stdlib + pandas only.
"""

import argparse
import csv
import gzip
import io
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))
from delta_config import BENCH_TICKERS  # noqa: E402
from price_history import yahoo_symbol, YAHOO_TIMEOUT_S  # noqa: E402

BASE_DIR = Path(__file__).parent.parent
PICKS_HISTORY_PATH = BASE_DIR / "data" / "picks" / "picks.csv"

# ARCHIVE_INTERVAL — bar size archived. 30m = 13 bars per regular session.
ARCHIVE_INTERVAL = "30m"
# ARCHIVE_RANGE — how far back each weekly fetch reaches. 1 month (~21 sessions) overlaps
# the previous run by ~3 weeks, so a skipped or failed week is recovered by the next one;
# Yahoo's ~60-day retention leaves ~6 weeks of total slack.
# Override per run with --range (e.g. `--range 60d` for a one-time backfill of everything
# Yahoo still holds: ~60 sessions; Yahoo rejects 30m requests beyond that).
ARCHIVE_RANGE = "1mo"
ARCHIVE_CHART_URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
                     "?range={range}&interval=" + ARCHIVE_INTERVAL)
# ARCHIVE_UNIVERSE_SESSIONS — tickers in picks over this many trailing picks dates are
# archived (~590 tickers as of 2026-12; ~29 MB/yr gzip). 10 covers the days AFTER a name
# leaves the list, when an entry would actually be taken. Override per run with
# --universe-sessions; 0 = every ticker ever seen in picks.csv (1,575 as of 2026-12).
ARCHIVE_UNIVERSE_SESSIONS = 10
# ARCHIVE_LOOKBACK_FILES — newest archive files read for the per-ticker high-water mark.
# Must cover ARCHIVE_RANGE (8 weekly files ≈ 2 months > 1 month).
ARCHIVE_LOOKBACK_FILES = 8
ARCHIVE_DELAY_S = 0.2
ARCHIVE_MAX_CONSECUTIVE_FAILURES = 5
BAR_MINUTES = 30
SESSION_FIRST_BAR = (9, 30)   # 09:30 ET
SESSION_LAST_BAR = (15, 30)   # 15:30 ET (bar ends at the 16:00 close)
ET = ZoneInfo("America/New_York")
COLUMNS = ["ticker", "ts_et", "open", "high", "low", "close", "volume", "fetched_at"]
SUBDIR = "30m"


def universe_from_picks(picks_path=PICKS_HISTORY_PATH, n_sessions=ARCHIVE_UNIVERSE_SESSIONS,
                        extra=BENCH_TICKERS):
    """Sorted tickers seen in picks over the last `n_sessions` distinct dates (0 or None =
    every date), plus `extra`. Reads only the date/ticker columns of picks.csv."""
    import pandas as pd
    df = pd.read_csv(picks_path, usecols=["date", "ticker"], dtype=str)
    df = df.dropna()
    dates = sorted(df["date"].unique())
    if n_sessions:
        dates = dates[-n_sessions:]
    tickers = set(df.loc[df["date"].isin(dates), "ticker"].str.strip())
    tickers |= set(extra or [])
    return sorted(t for t in tickers if t)


def bars_from_chart(payload, ticker, now_et):
    """PURE. Yahoo chart JSON → list of bar dicts for COMPLETED regular-session bars.

    Bar times are converted with the exchange's real time zone (not the response's single
    gmtoffset, which would shift every bar on the far side of a DST change by an hour).
    Kept: bars starting on the 30-minute grid between 09:30 and 15:30 ET whose end
    (start + 30 min) is at or before `now_et`; null closes are dropped. Returns [] on a
    malformed payload.
    """
    try:
        res = payload["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        tzname = (res.get("meta") or {}).get("exchangeTimezoneName") or "America/New_York"
        tz = ZoneInfo(tzname)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    opens, highs, lows = q.get("open") or [], q.get("high") or [], q.get("low") or []
    closes, vols = q.get("close") or [], q.get("volume") or []
    out = []
    for i, ts in enumerate(stamps):
        c = closes[i] if i < len(closes) else None
        if c is None:
            continue
        start = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz)
        hm = (start.hour, start.minute)
        if start.minute % BAR_MINUTES or start.second or not (SESSION_FIRST_BAR <= hm <= SESSION_LAST_BAR):
            continue
        if start + timedelta(minutes=BAR_MINUTES) > now_et:
            continue

        def _num(arr):
            v = arr[i] if i < len(arr) else None
            return "" if v is None else f"{float(v):.4f}".rstrip("0").rstrip(".")

        v = vols[i] if i < len(vols) else None
        out.append({
            "ticker": ticker,
            "ts_et": start.strftime("%Y-%m-%d %H:%M"),
            "open": _num(opens), "high": _num(highs), "low": _num(lows), "close": _num(closes),
            "volume": "" if v is None else str(int(v)),
        })
    return out


def archive_files(archive_dir):
    """All archive files under <archive_dir>/30m, oldest name first."""
    root = Path(archive_dir) / SUBDIR
    return sorted(root.glob("*/*.csv.gz")) if root.exists() else []


def read_rows(path):
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def high_water_marks(archive_dir, lookback=ARCHIVE_LOOKBACK_FILES):
    """{ticker: latest ts_et already archived}, from the newest `lookback` files."""
    hw = {}
    for p in archive_files(archive_dir)[-lookback:]:
        for r in read_rows(p):
            t, ts = r.get("ticker"), r.get("ts_et")
            if t and ts and ts > hw.get(t, ""):
                hw[t] = ts
    return hw


def new_rows_only(rows, hw):
    """PURE. Keep rows strictly newer than the ticker's high-water mark."""
    return [r for r in rows if r["ts_et"] > hw.get(r["ticker"], "")]


def target_path(archive_dir, run_date):
    """30m/YYYY/YYYY-Www.csv.gz for the ISO week of run_date; never an existing file
    (a same-week re-run gets -2, -3, ...)."""
    iso_year, iso_week, _ = run_date.isocalendar()
    folder = Path(archive_dir) / SUBDIR / f"{iso_year}"
    base = f"{iso_year}-W{iso_week:02d}"
    p = folder / f"{base}.csv.gz"
    n = 2
    while p.exists():
        p = folder / f"{base}-{n}.csv.gz"
        n += 1
    return p


def write_gz(path, rows):
    """Deterministic gzip CSV (mtime=0), rows sorted by (ticker, ts_et)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    for r in sorted(rows, key=lambda r: (r["ticker"], r["ts_et"])):
        w.writerow({k: r.get(k, "") for k in COLUMNS})
    with open(path, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
            gz.write(buf.getvalue().encode("utf-8"))


def _default_fetch(sym, range_=ARCHIVE_RANGE):
    req = urllib.request.Request(ARCHIVE_CHART_URL.format(sym=sym, range=range_),
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=YAHOO_TIMEOUT_S) as resp:
        return json.load(resp)


def fetch_bars(tickers, now_et, fetch=_default_fetch, delay_s=ARCHIVE_DELAY_S,
               max_consecutive_failures=ARCHIVE_MAX_CONSECUTIVE_FAILURES):
    """Return (rows, n_ok, n_failed). Per-ticker failures are logged, never fatal; after
    N straight failures the rest are skipped (Yahoo blocked/down)."""
    rows, ok, failed, consecutive = [], 0, 0, 0
    for i, t in enumerate(tickers):
        if consecutive >= max_consecutive_failures:
            failed += 1
            continue
        try:
            rows.extend(bars_from_chart(fetch(yahoo_symbol(t)), t, now_et))
            ok += 1
            consecutive = 0
        except Exception as exc:  # network/HTTP/JSON
            print(f"  [warn] 30m fetch failed for {t}: {exc}")
            failed += 1
            consecutive += 1
        if delay_s and i < len(tickers) - 1:
            time.sleep(delay_s)
    if consecutive >= max_consecutive_failures:
        print(f"::warning::30m archive: gave up after {max_consecutive_failures} consecutive "
              f"Yahoo failures")
    return rows, ok, failed


README = """# Price-bar archive (branch `bars`)

Written by `.github/workflows/archive_bars.yml` / `scripts/archive_bars.py` on the default
branch. See knowledge/decisions/ADR-015-price-bar-storage.md there.

- `30m/YYYY/YYYY-Www.csv.gz` — write-once weekly files of 30-minute regular-session bars.
- Columns: ticker, ts_et (bar start, America/New_York), open, high, low, close, volume, fetched_at.
- Read every file and de-duplicate on (ticker, ts_et), keeping the latest fetched_at.
- Prices are Yahoo split-adjusted as of fetched_at. Do not edit or rewrite files here.
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive-dir", required=True, help="Worktree of the `bars` branch.")
    ap.add_argument("--picks", default=str(PICKS_HISTORY_PATH))
    ap.add_argument("--range", default=ARCHIVE_RANGE,
                    help="Yahoo range per ticker (default %(default)s; 60d = all Yahoo keeps).")
    ap.add_argument("--universe-sessions", type=int, default=ARCHIVE_UNIVERSE_SESSIONS,
                    help="Picks dates to take tickers from (default %(default)s; 0 = all).")
    ap.add_argument("--dry-run", action="store_true", help="Fetch and count; write nothing.")
    args = ap.parse_args(argv)

    now_et = datetime.now(ET)
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    tickers = universe_from_picks(args.picks, n_sessions=args.universe_sessions)
    scope = (f"last {args.universe_sessions} picks sessions" if args.universe_sessions
             else "every ticker ever in picks")
    print(f"30m archive: {len(tickers)} tickers ({scope} + benchmarks), range={args.range}")

    rows, ok, failed = fetch_bars(tickers, now_et,
                                  fetch=lambda sym: _default_fetch(sym, args.range))
    print(f"  fetched {ok} tickers ok, {failed} failed, {len(rows)} completed bars")
    if ok == 0:
        print("No ticker fetched — Yahoo unreachable? Writing nothing.", file=sys.stderr)
        return 1

    hw = high_water_marks(args.archive_dir)
    fresh = new_rows_only(rows, hw)
    for r in fresh:
        r["fetched_at"] = fetched_at
    print(f"  {len(fresh)} bars newer than the archive")

    if args.dry_run:
        print("[dry-run] not writing.")
        return 0
    readme = Path(args.archive_dir) / "README.md"
    if not readme.exists():
        readme.write_text(README)
    if not fresh:
        print("Nothing new to archive.")
        return 0
    path = target_path(args.archive_dir, now_et.date())
    write_gz(path, fresh)
    print(f"Wrote {len(fresh)} bars to {path} ({path.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
