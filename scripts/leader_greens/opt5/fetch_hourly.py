"""fetch_hourly.py — Yahoo 60-minute bars (last ~730 days) for every ticker with an intraday-fill entry on the Top 30
since 2024-02, to measure fill realism (option 5). Writes opt5/hourly/hourly.parquet (long format).
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/fetch_hourly.py
"""
from pathlib import Path

import pandas as pd
import yfinance as yf

OUT = Path("/mnt/project-files/leader-greens/opt5")
(OUT / "hourly").mkdir(exist_ok=True)
E = pd.read_parquet(OUT / "events.parquet", columns=["entry", "date", "ticker", "top30"])
x = E[(E.date >= "2024-02-01") & E.entry.isin(["URPDLp", "UR21p", "UR50p", "PDH", "INNR"]) & E.top30]
tick = sorted(x.ticker.unique())
parts = []
for k in range(0, len(tick), 40):
    b = tick[k:k + 40]
    d = yf.download(b, period="730d", interval="60m", progress=False, auto_adjust=False, group_by="ticker", threads=True)
    for t in b:
        try:
            s = d[t][["Open", "High", "Low", "Close"]].dropna()
        except KeyError:
            continue
        s = s.reset_index()
        s.columns = ["ts", "o", "h", "l", "c"]
        s["ticker"] = t
        parts.append(s)
    print(k, len(parts), flush=True)
H = pd.concat(parts, ignore_index=True)
H["ts"] = pd.to_datetime(H.ts, utc=True).dt.tz_convert("America/New_York")
H["date"] = H.ts.dt.tz_localize(None).dt.normalize()
H.to_parquet(OUT / "hourly" / "hourly.parquet")
print("done", H.shape, H.ticker.nunique())
