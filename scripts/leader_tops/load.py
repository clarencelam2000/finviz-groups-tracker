"""Load the 10-year Yahoo chart cache into adjusted OHLCV panels (dates x tickers).
Usage: python3 -I load.py <dir with TICKER.json> <out dir>
OHLC are adjusted by the adjclose/close ratio (splits + dividends).

Copied into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/load.py.
One change (ours, FINDINGS-AUDIT): it now also writes <out dir>/etfs.txt (the ETF tickers, by Yahoo's
instrumentType), which features.py and timeline.py read. The original pipeline needed that file made by hand.
"""
import json, os, sys
import numpy as np, pandas as pd

src, out = sys.argv[1], sys.argv[2]
cols = {k: {} for k in ["open", "high", "low", "close", "volume"]}
skipped, etfs = [], []
for fn in sorted(os.listdir(src)):
    if not fn.endswith(".json"):
        continue
    t = fn[:-5]
    try:
        r = json.load(open(os.path.join(src, fn)))["chart"]["result"][0]
        kind = r["meta"].get("instrumentType")
        if kind not in ("EQUITY", "ETF"):
            skipped.append(t); continue
        if kind == "ETF":
            etfs.append(t)
        ts = pd.to_datetime(r["timestamp"], unit="s").normalize()
        q = r["indicators"]["quote"][0]
        adj = np.array(r["indicators"]["adjclose"][0]["adjclose"], dtype=float)
        c = np.array(q["close"], dtype=float)
        f = adj / c
        for k in ["open", "high", "low", "close"]:
            v = np.array(q[k], dtype=float) * f
            cols[k][t] = pd.Series(v, index=ts)
        cols["volume"][t] = pd.Series(np.array(q["volume"], dtype=float), index=ts)
    except Exception:
        skipped.append(t)
os.makedirs(out, exist_ok=True)
for k, d in cols.items():
    p = pd.DataFrame(d).sort_index()
    p = p[~p.index.duplicated(keep="last")]
    p.astype("float32").to_parquet(os.path.join(out, f"{k}.parquet"))
    print(k, p.shape)
open(os.path.join(out, "etfs.txt"), "w").write("\n".join(sorted(etfs)) + "\n")
print("etfs", sorted(etfs))
print("skipped", len(skipped), skipped[:20])
