"""patch_ended.py — the Hugging Face file stops early for some symbols that still trade (QQQ stops 2026-09-11). For every symbol whose last bar is
before mid-Dec 2026, ask Yahoo's chart feed (scale check on the overlap, median close ratio 0.98-1.02 after rescale); extend the panel where Yahoo has later bars.
Run after build_wide_panel.py, before signals.py. Rerun: python3 -I patch_ended.py (~2 min) -> patches wide_*.npy, $OUT/ended_symbols.csv"""
import json, os, time, urllib.request, concurrent.futures as cf
from pathlib import Path
import numpy as np, pandas as pd
EL = Path(os.environ.get("EL", "/tmp/el")); OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); m = pd.read_pickle(EL / "wide_meta.pkl"); D = pd.DatetimeIndex(m["dates"]); T = len(D)
X = {k: np.load(EL / f"wide_{k}.npy") for k in "OHLCV"}; RAW = np.load(EL / "wide_RAW.npy"); TR = np.load(EL / "wide_TR.npy")
def y(s):
    for k in range(4):
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=5y&interval=1d&events=split%2Cdiv"
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]
            q = r["indicators"]["quote"][0]; ix = pd.to_datetime(r["timestamp"], unit="s").tz_localize("UTC").tz_convert("America/New_York").normalize().tz_localize(None)
            d = pd.DataFrame({c: q[c] for c in ("open", "high", "low", "close", "volume")}, index=ix); d["adj"] = r["indicators"]["adjclose"][0]["adjclose"]; return d[~d.index.duplicated()].dropna(subset=["close"])
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (k + 1))
        except (KeyError, TypeError, IndexError): return None      # Yahoo answers with no bars: gone
        except Exception: time.sleep(1.5 * (k + 1))
    return None
fin = np.isfinite(X["C"]); last = np.array([np.max(np.where(fin[:, j])[0], initial=-1) for j in range(fin.shape[1])]); J = [j for j in range(len(last)) if last[j] < T - 8]
with cf.ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda j: y(m["names"][j]), J))
rows = []
for j, d in zip(J, R):
    s = m["names"][j]; o = dict(ticker=s, last=D[last[j]].date(), last_close=float(X["C"][last[j], j]), status="gone")
    if d is not None and len(d):
        d = d.reindex(D); new = np.where(d.close.notna().to_numpy() & (np.arange(T) > last[j]))[0]; ov = np.where(d.close.notna().to_numpy() & fin[:, j])[0][-60:]
        if len(new) > 3 and len(ov) >= 20:
            k = np.median(X["C"][ov, j] / d.close.to_numpy()[ov]); disp = np.std(np.log(X["C"][ov, j] / d.close.to_numpy()[ov]))
            if disp < .02 and new[0] - last[j] <= 10:
                if abs(k - 1) > .02:      # a split since: rescale the old history to Yahoo's current basis
                    for c in "OHLC": X[c][:, j] /= k
                    X["V"][:, j] *= k
                for c, n in zip("OHLCV", ("open", "high", "low", "close", "volume")): X[c][new, j] = d[n].to_numpy()[new] 
                RAW[new, j] = X["C"][new, j]; f = (d.adj / d.close).to_numpy(); TR[:last[j] + 1, j] *= f[new[0] - 1] if np.isfinite(f[new[0] - 1]) else 1; TR[new, j] = f[new]
                o |= dict(status="still trades: extended", bars=len(new), scale=round(float(k), 4))
            else: o["status"] = "ticker reused or gap: left ended"
    rows.append(o)
E = pd.DataFrame(rows); E.to_csv(OUT / "ended_symbols.csv", index=False); print(E.status.value_counts()); print(E[E.status.str.startswith("still")].head(12).to_string())
for k in "OHLCV": np.save(EL / f"wide_{k}.npy", X[k])
np.save(EL / "wide_RAW.npy", RAW); np.save(EL / "wide_TR.npy", TR)
