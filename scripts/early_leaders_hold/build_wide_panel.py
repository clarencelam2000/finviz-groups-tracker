"""build_wide_panel.py — the dated $1B+ universe for the early-leaders study (EARLY-BASKET, 2026-12-25). Every choice is OURS.

Why: the leader-greens panel holds only today's 2,308 radar names, so names that fell out of the $1B+ club or were delisted
are missing (survivorship). This panel starts from every US symbol in huggingface defeatbeta/yahoo-finance-data (odc-by,
Yahoo daily bars, split-adjusted; it keeps symbols that delisted since about Oct 2024) and gates each date by the market cap
that date (quarterly shares outstanding x price), so a name counts while it was $1B+, whatever it became later.
Still missing: names delisted before about mid-2024 (see delisting.py for the haircut).

Inputs (download, ~490 MB):  HF=/tmp/hf/db ; B=https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/US
  curl -sL -o $HF/prices.parquet $B/stock_prices.parquet ; profile <- stock_profile ; splits <- stock_split_events ;
  shares <- stock_shares_outstanding ; divs <- stock_dividend_events ; tsy <- daily_treasury_yield
Rerun:  python3 -I build_wide_panel.py    (~2-3 min, 8 GB)  -> $EL/wide_{O,H,L,C,V}.npy, wide_meta.pkl
"""
import os, re
from pathlib import Path
import numpy as np, pandas as pd
import pyarrow.parquet as pq, pyarrow.compute as pc

HF = Path(os.environ.get("HF", "/tmp/hf/db")); EL = Path(os.environ.get("EL", "/tmp/el")); EL.mkdir(exist_ok=True)
START = "2001-01-01"         # one warm-up year before RS, MAs and 252-session windows; accounts start 2003+
LIQ_DV = 20e6                # as the app's rule: 50-day average dollar volume
MCAP = 1e9                   # as the app's radar: $1B+ (here on the date itself)

prof = pd.read_parquet(HF / "profile.parquet", columns=["symbol", "industry", "sector"]).drop_duplicates("symbol").set_index("symbol")
sh = pd.read_parquet(HF / "shares.parquet"); sh["report_date"] = pd.to_datetime(sh.report_date)
pf = pq.ParquetFile(HF / "prices.parquet")
COLS = ["symbol", "report_date", "open", "high", "low", "close", "volume"]
spy = pq.read_table(HF / "prices.parquet", columns=["report_date"], filters=[("symbol", "=", "SPY"), ("report_date", ">=", START)])
dates = pd.DatetimeIndex(sorted(pd.to_datetime(spy.column(0).to_pandas()).unique())); T = len(dates)
dkey = {d.strftime("%Y-%m-%d"): i for i, d in enumerate(dates)}
eq = set(prof.index[prof.industry.notna() & (prof.industry != "Shell Companies") & (prof.industry != "")]) | set(sh.symbol.unique())
bad = re.compile(r"(-P[A-Z]?$|-W[TS]?$|-U[N]?$|-R[T]?$|^[A-Z]{4}[WUR]$)")
funds = set(prof.index[prof.industry.fillna("").str.contains("Shell Companies")])
store = {}   # symbol -> (rows, 5 x n float32); the file is sorted by symbol, a symbol may span two batches


def flush(sym, parts):
    ti = np.concatenate([p[0] for p in parts]); X = np.concatenate([p[1] for p in parts], axis=1)
    o = np.argsort(ti, kind="stable"); ti, X = ti[o], X[:, o]
    dv = pd.Series(X[3].astype(float) * X[4]).rolling(50, min_periods=20).mean().max()
    if dv >= LIQ_DV or sym in ("SPY", "QQQ", "IWM"):
        store[sym] = (ti, X)


cur, parts, seen = None, [], 0
for bt in pf.iter_batches(batch_size=1_000_000, columns=COLS):
    bt = bt.filter(pc.greater_equal(bt.column(1).cast("string"), START))
    if not bt.num_rows:
        continue
    d = bt.to_pandas(); syms = d.symbol.to_numpy(); ti = d.report_date.astype(str).map(dkey).fillna(-1).astype(int).to_numpy()
    X = d[["open", "high", "low", "close", "volume"]].astype(np.float32).to_numpy().T
    cutp = np.r_[0, np.where(syms[1:] != syms[:-1])[0] + 1, len(syms)]
    for a, b in zip(cutp[:-1], cutp[1:]):
        s_ = syms[a]
        if s_ != cur:
            if cur is not None and parts:
                flush(cur, parts)
            cur, parts, seen = s_, [], seen + 1
        if s_ in ("SPY", "QQQ", "IWM") or (s_ in eq and s_ not in funds and not bad.search(s_)):
            m = ti[a:b] >= 0
            parts.append((ti[a:b][m], X[:, a:b][:, m]))
if parts:
    flush(cur, parts)
keep = sorted(set(store) - {"SPY", "QQQ", "IWM"}) + ["SPY", "QQQ", "IWM"]
jm = {s: j for j, s in enumerate(keep)}; N = len(keep)
print("symbols", seen, "kept (ever $20M a day, operating company)", N)
for x, k in enumerate("OHLCV"):
    M = np.full((T, N), np.nan, np.float32)
    for s_, (ti, X) in store.items():
        M[ti, jm[s_]] = X[x]
    np.save(EL / f"wide_{k}.npy", M)
store.clear(); del M
C = np.load(EL / "wide_C.npy")
# dated shares -> market cap (shares are split-adjusted like the prices); a count is used from its report date on
SHR = np.full((T, N), np.nan, np.float32)
for s, g in sh[sh.symbol.isin(jm)].groupby("symbol"):
    j = jm[s]; g = g.sort_values("report_date")
    ser = pd.Series(g.shares_outstanding.to_numpy(float), index=g.report_date); ser = ser[~ser.index.duplicated(keep="last")]
    v = ser.reindex(ser.index.union(dates)).ffill().bfill(limit=260).reindex(dates)   # bfill: first count used up to a year earlier (ours)
    SHR[:, j] = v.to_numpy(np.float32)
# split factor after each date -> the price printed that day (for the $5 floor)
sp = pd.read_parquet(HF / "splits.parquet"); sp = sp[sp.symbol.isin(jm)].copy(); sp["d"] = pd.to_datetime(sp.report_date)
F = np.ones((T, N), np.float32)
for s, d, f in zip(sp.symbol, sp.d, sp.split_factor):
    try:
        a, b = (float(x) for x in f.split(":"))
    except ValueError:
        continue
    if a > 0 and b > 0:
        F[: dates.searchsorted(d), jm[s]] *= a / b
raw = C * F
# dividends -> total-return factor (cumulative, 1 at the end)
dv = pd.read_parquet(HF / "divs.parquet"); dv = dv[dv.symbol.isin(jm)].copy(); dv["d"] = pd.to_datetime(dv.report_date)
TR = np.ones((T, N), np.float64)
Cff = pd.DataFrame(C).ffill(limit=5).to_numpy()
for s, d, a in zip(dv.symbol, dv.d, dv.amount.astype(float)):
    k = dates.searchsorted(d); j = jm[s]
    if 0 < k < T and np.isfinite(Cff[k - 1, j]) and Cff[k - 1, j] > 0 and 0 < a < 0.5 * Cff[k - 1, j]:
        TR[:k, j] *= 1 - a / Cff[k - 1, j]
np.save(EL / "wide_SHR.npy", SHR); np.save(EL / "wide_RAW.npy", raw.astype(np.float32)); np.save(EL / "wide_TR.npy", TR.astype(np.float32))
tsy = pd.read_parquet(HF / "tsy.parquet"); tsy["d"] = pd.to_datetime(tsy.report_date)
rf = tsy.set_index("d").bc_3month.astype(float).reindex(dates).ffill().to_numpy()
last = np.array([np.where(np.isfinite(C[:, j]))[0].max() if np.isfinite(C[:, j]).any() else -1 for j in range(N)])
pd.to_pickle(dict(dates=dates, names=keep, industry=[prof.industry.get(s) if s in prof.index else None for s in keep],
                  sector=[prof.sector.get(s) if s in prof.index else None for s in keep], rf=rf, last=last), EL / "wide_meta.pkl")
print("panel", T, N, dates[0].date(), dates[-1].date(), "ended before Dec 2026:", int((last < T - 15).sum()))
