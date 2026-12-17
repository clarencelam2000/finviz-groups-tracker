"""Winners vs losers feature study on Top-RS trades (owner ask 2026-12-17) + 2021 deep dive.
Builds a feature table per trade (entry-time facts only) -> feat_trades.pkl."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
src = open(OUT / "exits.py").read().split("# ── exit variants")[0]
exec(src)  # F, C, A, SPY, QQQ, S, gate, s50, dv, tt, rs_lag, SETS (numpy), E9/E21/S50...
cols = list(C.columns)
T = pd.read_pickle(OUT / "exits_trades.pkl")
T = T[T["in_top20"]].reset_index(drop=True)
# tape from tune.py
tsrc = open(OUT / "tune.py").read().split("pj = T[\"j\"]")[0].replace('T = pd.read_pickle(OUT / "trades_engine.pkl")', "")
ns = {}
exec(tsrc, ns)
tape = ns["tape"]
H, L, O, V = F["high"], F["low"], F["open"], F["volume"]
ci = T["sym"].map({s: i for i, s in enumerate(cols)}).to_numpy()
j = T["j"].to_numpy(); p = j - 1
def at(df, rows):
    return df.to_numpy()[rows, ci]
c_p = at(C, p); a_p = at(A, p)
feat = {}
feat["stop_atr"] = T["stop_atr"].to_numpy(); feat["stop_pct"] = T["stop_pct"].to_numpy()
feat["atr_pct"] = a_p / c_p * 100
feat["ext50_atr"] = (c_p - at(S50, p)) / a_p
feat["ext21_atr"] = (c_p - at(E21, p)) / a_p
feat["ext9_atr"] = (c_p - at(E9, p)) / a_p
feat["rs"] = at(tt["rs"], p)
rk = rs_lag.where(pre).rank(axis=1, ascending=False, method="first")
feat["rs_rank"] = at(rk, p)
feat["h52"] = at(tt["h52"], p)  # % below 52w closing high (<=0)
r20 = C / C.shift(20) - 1; r60 = C / C.shift(60) - 1; r5 = C / C.shift(5) - 1; r120 = C / C.shift(120) - 1
feat["ret5"] = at(r5, p) * 100; feat["ret20"] = at(r20, p) * 100; feat["ret60"] = at(r60, p) * 100; feat["ret120"] = at(r120, p) * 100
adr = ((H - L) / C).rolling(20).mean() * 100
feat["adr_pct"] = at(adr, p)
rng5 = (H.rolling(5).max() - L.rolling(5).min()) / A
feat["range5_atr"] = at(rng5, p)
v50 = V.rolling(50).mean()
feat["vol_entry_x"] = at(V, j) / at(v50, p)
feat["vol_prior_x"] = at(V, p) / at(v50, p)
feat["dollar_vol_m"] = at(dv, p)
feat["price"] = c_p
hj, lj, cj, oj = at(H, j), at(L, j), at(C, j), at(O, j)
feat["close_pos"] = (cj - lj) / np.where(hj > lj, hj - lj, np.nan)
feat["entry_chg"] = (cj / c_p - 1) * 100
feat["gap_pct"] = (oj / c_p - 1) * 100
feat["undercut_atr"] = (at(L, p) - lj) / a_p if True else None  # how far under the prior low (uar_pdl meaning)
feat["tt_met"] = at(tt["met"], p)
in20 = SETS["top20"].astype(float)
streak = pd.DataFrame(in20).rolling(20, min_periods=1).sum().to_numpy()
feat["top20_days_of_20"] = streak[p, ci]
# days since 52w closing high
hi = C.rolling(252, min_periods=60).max()
is_hi = (C >= hi).to_numpy()
last_hi = np.full(is_hi.shape, np.nan)
for k in range(is_hi.shape[0]):
    last_hi[k] = np.where(is_hi[k], k, last_hi[k - 1] if k else np.nan)
feat["days_since_high"] = p - last_hi[p, ci]
# group cluster: how many top20 names share the industry that day
ind = np.array([mem_of.get(s, "") for s in cols])
t20 = SETS["top20"]
cl = np.zeros(len(T))
for r in range(len(T)):
    g = ind[ci[r]]
    cl[r] = (t20[p[r]] & (ind == g)).sum() if g else 0
feat["cluster_n"] = cl
# market facts
for nm, x in (("spy", SPY["close"]), ("qqq", QQQ["close"])):
    feat[f"{nm}_ext50_pct"] = ((x / x.rolling(50).mean() - 1) * 100).to_numpy()[p]
    feat[f"{nm}_ret20"] = ((x / x.shift(20) - 1) * 100).to_numpy()[p]
    feat[f"{nm}_dd"] = ((x / x.rolling(252, min_periods=60).max() - 1) * 100).to_numpy()[p]
# breadth of the radar universe (all ~2,300 names)
ok = C.notna()
feat["br_above50"] = ((C > s50).sum(axis=1) / ok.sum(axis=1) * 100).to_numpy()[p]
feat["br_tt"] = ((tt["met"] >= 8).sum(axis=1) / ok.sum(axis=1) * 100).to_numpy()[p]
feat["br_newhigh"] = ((C >= hi).sum(axis=1) / ok.sum(axis=1) * 100).to_numpy()[p]
br50 = pd.Series((C > s50).sum(axis=1) / ok.sum(axis=1) * 100)
feat["br_above50_chg10"] = (br50 - br50.shift(10)).to_numpy()[p]
# top-20 basket quality that day: median ret20 of top20 names and how many of yesterday's top20 broke their 21EMA in last 5d
t20df = pd.DataFrame(t20, index=C.index, columns=cols)
med20 = r20.where(t20df).median(axis=1) * 100
feat["top20_med_ret20"] = med20.to_numpy()[p]
below21 = (C < E21).where(t20df)
feat["top20_share_below21"] = (below21.sum(axis=1) / t20df.sum(axis=1).replace(0, np.nan) * 100).to_numpy()[p]
# recent outcome of the list: mean 10-session forward return of top20 names entered 10..20 sessions ago (known at p)
fwd10 = (C.shift(-10) / C - 1)
lagged = fwd10.where(t20df).mean(axis=1).shift(10) * 100  # realised by p
feat["top20_recent_fwd10"] = lagged.to_numpy()[p]
for k, v in tape.items():
    feat[f"t_{k}"] = v[p]
FT = pd.DataFrame(feat)
FT = pd.concat([T[["sym", "j", "setup", "date", "e9_up", "e21_up", "r_close_s50", "r_eng_no20", "r_engine", "h_close_s50", "w_close_s50"]].reset_index(drop=True), FT], axis=1)
FT["year"] = FT["date"].dt.year
FT["industry"] = ind[ci]
FT.to_pickle(OUT / "feat_trades.pkl")
print("rows", len(FT))
