"""fetch_splits.py - split history per radar name from Yahoo's chart API (FUND-EARLY, 2026-12-25). Needed to put reported share
counts and split-adjusted prices on one footing (market value, price to sales, 13F shares). Output $FUND_ROOT/splits.csv.
Rerun:  python3 -I scripts/leader_greens/fundamentals/fetch_splits.py        # ~10 min at 4 requests a second
"""
import concurrent.futures as cf
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sec as s

lock, nxt = threading.Lock(), [0.0]


def one(t):
    for k in range(5):
        with lock:
            now = time.time()
            w = max(0, nxt[0] - now)
            nxt[0] = max(now, nxt[0]) + 0.25
        time.sleep(w)
        try:
            r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=10y&interval=3mo&events=split",
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            if r.status_code == 200:
                e = (r.json()["chart"]["result"][0].get("events") or {}).get("splits") or {}
                return [(t, pd.Timestamp(x["date"], unit="s").normalize(), x["numerator"] / x["denominator"]) for x in e.values()]
            if r.status_code == 404:
                return []
        except (requests.RequestException, KeyError, TypeError, ValueError, ZeroDivisionError):
            pass
        time.sleep(5 * (k + 1))
    print("failed", t, flush=True)
    return []


def main():
    names = pd.read_parquet(s.LG / "panel/c.parquet").columns
    with cf.ThreadPoolExecutor(4) as ex:
        rows = [x for r in ex.map(one, names) for x in r]
    pd.DataFrame(rows, columns=["ticker", "date", "ratio"]).to_csv(s.OUT / "splits.csv", index=False)
    print("splits", len(rows))


if __name__ == "__main__":
    main()
