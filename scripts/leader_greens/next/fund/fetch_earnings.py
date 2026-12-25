"""Fetch Yahoo earnings-calendar history (report date, EPS estimate, reported EPS, surprise %) per ticker.

Point-in-time by report date: each row is a quarterly report with the timestamp Yahoo lists for it.
Raw parsed tables are cached as CSV under fund/raw/<TICKER>.csv (one Yahoo page request per ticker,
limit=100 rows = about 25 years). Throttled: one request then a sleep; backs off on errors that look like
rate limits and stops after repeated ones.

Rerun:
    python3 -I scripts/leader_greens/next/fund/fetch_earnings.py WORKER NWORKERS
    (e.g. 0 2 and 1 2 in parallel; already-cached tickers are skipped)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/fetch_earnings.py ...`;
data is read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big
scratch files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full
order and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import sys, os, time, json  # noqa: F401 (repo lint; kept as run)
import pandas as pd
import yfinance as yf

FUND = f"{LG}/next/fund"
RAW = f"{FUND}/raw"
os.makedirs(RAW, exist_ok=True)


def universe():
    lg = f"{LG}"
    a = list(pd.read_parquet(f"{lg}/opt1/events_15b.parquet", columns=["ticker"]).ticker.unique())
    m = pd.read_csv(f"{REPO}/knowledge/leader_greens/model_book.csv")
    b = list(pd.read_parquet(f"{lg}/opt2/preds.parquet", columns=["ticker"]).ticker.unique())
    c = list(pd.read_parquet(f"{lg}/panel/c.parquet").columns)
    order = []
    for t in list(m.ticker.unique()) + a + b + c:  # model book first, then opt1, opt2, rest of radar
        if t not in order and t not in ("SPY", "QQQ"):
            order.append(t)
    return order


def main(w, nw):
    tick = universe()[w::nw]
    log = open(f"{FUND}/fetch_{w}.log", "a")
    fails = 0
    for i, t in enumerate(tick):
        out = f"{RAW}/{t}.csv"
        if os.path.exists(out) or os.path.exists(out + ".none"):
            continue
        for attempt in range(3):
            try:
                df = yf.Ticker(t).get_earnings_dates(limit=100)
                if df is None or len(df) == 0:
                    open(out + ".none", "w").write("no table\n")
                else:
                    df.reset_index().to_csv(out, index=False)
                fails = 0
                break
            except Exception as e:  # noqa
                msg = str(e)
                log.write(f"{t} attempt {attempt} err {msg[:200]}\n"); log.flush()
                if "429" in msg or "Too Many" in msg or "rate" in msg.lower():
                    fails += 1
                    time.sleep(30 * (attempt + 1))
                else:
                    time.sleep(2)
        else:
            open(out + ".none", "w").write("failed\n")
        if fails >= 6:
            log.write("stopping: repeated rate limits\n"); break
        if i % 50 == 0:
            log.write(f"{i}/{len(tick)} {t}\n"); log.flush()
        time.sleep(0.6)
    log.write("done\n"); log.close()


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
