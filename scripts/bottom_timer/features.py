"""Feature builder for our bottom/top timer. Everything uses only data up to each day (rolling windows)."""
import numpy as np, pandas as pd

DATA = "/mnt/project-files/bottom-timer/data/yahoo_adj.pkl"


def rz(s, n=252, minp=126):
    m = s.rolling(n, min_periods=minp).mean(); sd = s.rolling(n, min_periods=minp).std()
    return ((s - m) / sd).clip(-5, 5)


def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def load():
    d = pd.read_pickle(DATA)
    C = d["Close"].copy(); L = d["Low"].copy(); H = d["High"].copy()
    # trading calendar = S&P 500 index days
    idx = C["^GSPC"].dropna().index
    C = C.reindex(idx).ffill(limit=3); L = L.reindex(idx).ffill(limit=3); H = H.reindex(idx).ffill(limit=3)
    return C, L, H


def build(C, L, H):
    f = pd.DataFrame(index=C.index)
    spx = C["^GSPC"]
    # ---- price / momentum
    f["dd252"] = spx / spx.rolling(252, min_periods=60).max() - 1
    f["dd63"] = spx / spx.rolling(63, min_periods=20).max() - 1
    f["ma50"] = spx / spx.rolling(50).mean() - 1
    f["ma200"] = spx / spx.rolling(200).mean() - 1
    f["rsi2"] = rsi(spx, 2); f["rsi14"] = rsi(spx, 14)
    f["ret5"] = spx.pct_change(5); f["ret20"] = spx.pct_change(20)
    lo20 = L["^GSPC"].rolling(20).min()
    f["off_lo20"] = spx / lo20 - 1                    # bounce off 20d low
    # breadth proxy: share of 9 sector SPDRs below their 50d MA
    secs = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLB", "XLY", "XLP", "XLU"]
    below = pd.concat([(C[s] < C[s].rolling(50).mean()).where(C[s].notna()) for s in secs], axis=1)
    f["sect_below50"] = below.mean(axis=1)
    f["rsp_spy"] = np.log(C["RSP"] / C["SPY"]).diff(20)
    f["iwm_rel"] = np.log(C["IWM"] / C["SPY"]).diff(20)
    f["kre_rel"] = np.log(C["KRE"] / C["SPY"]).diff(20)
    # ---- volatility
    vix = C["^VIX"]
    f["vix"] = vix
    f["vix_z"] = rz(np.log(vix))
    f["vix_spike"] = vix / vix.rolling(20).mean() - 1
    f["vix_ts3m"] = vix / C["^VIX3M"] - 1           # >0 = backwardation
    f["vix_ts6m"] = vix / C["^VIX6M"] - 1
    f["vix9d_ts"] = (C["^VIX9D"] / vix - 1)
    f["vvix_z"] = rz(C["^VVIX"])
    f["vxn_z"] = rz(np.log(C["^VXN"]))
    f["move_z"] = rz(C["^MOVE"])
    f["skew_z"] = rz(C["^SKEW"])
    f["vix_off_peak"] = vix / vix.rolling(10).max() - 1   # vol crush from recent peak
    # ---- credit (total-return ETF ratios; FRED OAS was blocked here)
    hy = np.log(C["HYG"] / C["IEF"]); jn = np.log(C["JNK"] / C["IEF"]); ig = np.log(C["LQD"] / C["IEF"])
    hyb = hy.combine_first(jn)
    f["hy_dd63"] = hyb - hyb.rolling(63, min_periods=20).max()
    f["hy_ch20_z"] = rz(hyb.diff(20))
    f["hy_ch5"] = hyb.diff(5)
    f["ig_dd63"] = ig - ig.rolling(63, min_periods=20).max()
    f["em_dd63"] = np.log(C["EMB"] / C["IEF"]) - np.log(C["EMB"] / C["IEF"]).rolling(63, min_periods=20).max()
    f["hy_vs_spx"] = hyb.diff(10) - np.log(spx).diff(10)     # credit holding up vs equities
    # ---- rates / macro
    f["tnx_ch20"] = C["^TNX"].diff(20)
    f["dxy_z"] = rz(C["DX-Y.NYB"].pct_change(20))
    f["cu_au"] = np.log(C["HG=F"] / C["GC=F"]).diff(20)
    return f


# stress-signed versions of the features (higher = more stress) used by the bottom model
STRESS = {
    "dd252": -1, "dd63": -1, "ma50": -1, "ma200": -1, "rsi2": -1, "rsi14": -1, "ret5": -1, "ret20": -1,
    "sect_below50": 1, "rsp_spy": -1, "iwm_rel": -1, "kre_rel": -1,
    "vix_z": 1, "vix_spike": 1, "vix_ts3m": 1, "vix_ts6m": 1, "vix9d_ts": 1, "vvix_z": 1, "vxn_z": 1,
    "move_z": 1, "skew_z": -1, "hy_dd63": -1, "hy_ch20_z": -1, "ig_dd63": -1, "em_dd63": -1,
    "tnx_ch20": -1, "dxy_z": 1, "cu_au": -1,
}


def standardize(f):
    """Rolling z (2y) of each stress-signed feature; NaN (not yet listed) -> 0 so it adds nothing."""
    Z = pd.DataFrame(index=f.index)
    for k, sgn in STRESS.items():
        x = sgn * f[k]
        Z[k] = rz(x, 504, 126).fillna(0)
    return Z
