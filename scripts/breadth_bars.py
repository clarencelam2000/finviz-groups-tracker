"""breadth_bars.py — Yahoo daily bar cache for the market-breadth study (BREADTH-STUDY, 2026-12-21).

Research only. Fetches daily OHLCV from 2000-01-01 (BREADTH_START) for a list of symbols through
Yahoo's chart v8 endpoint (period1/period2, events=split), applies yahoo_splits.clean_chart
(listed splits Yahoo left unadjusted + the bad-data cut), and writes one compact
`<SYM>.csv.gz` (date, open, high, low, close, volume) per symbol into a cache dir.
A symbol that 404s (delisted, renamed) is recorded in `_missing.txt` so a rerun skips it.

Constants:
  BREADTH_START     2000-01-01  first date requested
  FETCH_WORKERS     4           parallel requests (theme_radar's Throttle spaces them; --gap S sets the least
                                seconds between request starts, for a day Yahoo answers 429 at the default pace)

Usage:
    python scripts/breadth_bars.py --cache DIR SYM [SYM ...]
    python scripts/breadth_bars.py --cache DIR --file symbols.txt
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yahoo_splits  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from theme_radar import Throttle  # noqa: E402

BREADTH_START = "2000-01-01"
FETCH_WORKERS = 4
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}"
       "&interval=1d&events=split")


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch_symbol(sym: str, cache: Path, throttle: Throttle, start=BREADTH_START) -> str:
    out = cache / f"{sym}.csv.gz"
    if out.exists():
        return "cached"
    p1 = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
    p2 = int(time.time()) + 86400
    for attempt in range(3):
        if throttle.aborted:
            return "aborted"
        throttle.wait()
        try:
            payload = _get(URL.format(sym=sym, p1=p1, p2=p2))
            payload, _ = yahoo_splits.clean_chart(payload, trim=True)
            df = ohlc_from_chart(payload)
            if df is None or not len(df):
                return "empty"
            df.index.name = "date"
            df["volume"] = df["volume"].round().astype("Int64")
            df.to_csv(out, compression="gzip", float_format="%.6g")
            return "ok"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "missing"
            if e.code in (429, 403):
                throttle.rate_limited(e.headers.get("Retry-After") if e.headers else None)
                continue
            time.sleep(1.5 * (attempt + 1))
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (attempt + 1))
    return "failed"


def load(cache: Path, sym: str) -> pd.DataFrame | None:
    p = cache / f"{sym}.csv.gz"
    if not p.exists():
        return None
    return pd.read_csv(p, index_col="date")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--file", type=Path)
    ap.add_argument("--gap", type=float, default=None, help="least seconds between requests (default: theme_radar's)")
    ap.add_argument("syms", nargs="*")
    a = ap.parse_args(argv)
    syms = list(a.syms)
    if a.file:
        syms += [s.strip() for s in a.file.read_text().split() if s.strip()]
    a.cache.mkdir(parents=True, exist_ok=True)
    miss_p = a.cache / "_missing.txt"
    known_missing = set(miss_p.read_text().split()) if miss_p.exists() else set()
    syms = [s for s in dict.fromkeys(syms) if s not in known_missing]
    th = Throttle() if a.gap is None else Throttle(gap=a.gap)
    counts: dict[str, int] = {}
    missing = []
    with ThreadPoolExecutor(FETCH_WORKERS) as ex:
        for s, st in zip(syms, ex.map(lambda s: fetch_symbol(s, a.cache, th), syms)):
            counts[st] = counts.get(st, 0) + 1
            if st in ("missing", "empty"):
                missing.append(s)
    if missing:
        with miss_p.open("a") as f:
            f.write("\n".join(missing) + "\n")
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
