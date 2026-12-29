"""extra_checks.py — the checks behind the doc's day-3, mid-trade and TimesFM 2.5 lines (TFM-DATED). Ours.
Needs $OUT/ev_tf.parquet (assemble.py) and the dated panel. Writes $OUT/results/{day3_progress,midtrade_plain,midtrade_resid,v25_vs_v3}.csv
  day3_progress   the day-3 TimesFM median read in fifths inside quarters of day-3 price progress (R at the day-3 close), by era
  midtrade_plain  trades still open under the chandelier at their first +2R / +5R touch: remaining R by the last 5 sessions'
                  move at the touch (fifths), by touch speed (thirds), and up vs down over the last 5 sessions; by era, $10B+, years
  midtrade_resid  the +2R/+5R TimesFM reads before and after removing touch-day price columns (rank regression)
  v25_vs_v3       rank correlation of TimesFM 2.5 and 3.0 reads on the entries 2.5 covered
Run: python3 -I extra_checks.py
"""
import os
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out")); RES = OUT / "results"; RES.mkdir(parents=True, exist_ok=True)
P = Path(os.environ.get("PANEL", "/mnt/project-files/early-leaders/panel"))
E = pd.read_parquet(OUT / "ev_tf.parquet")
C = pd.DataFrame(np.load(P / "wide_C.npz")["a"]).ffill(limit=5).to_numpy()
H, L = np.load(P / "wide_H.npz")["a"], np.load(P / "wide_L.npz")["a"]
pc = np.vstack([np.full((1, C.shape[1]), np.nan), C[:-1]]); tr = np.fmax(H - L, np.fmax(abs(H - pc), abs(L - pc)))
atr = pd.DataFrame(tr).rolling(14, min_periods=10).mean().to_numpy(); s50 = pd.DataFrame(C).rolling(50, min_periods=40).mean().to_numpy()
cap = lambda x: x.clip(upper=10).mean()
ERAS = [("2003-15", E.year <= 2015), ("2016-26", E.year >= 2016), ("2021-26", E.year >= 2021), ("all", E.year > 0)]

# day 3 inside progress quarters
rows = []
d0 = E[E.d3_logrs256_fc20.notna() & E.setup.isin(["lb15_ur", "lb15_pdh", "lb10_pdh", "early"])].copy()
d0["pq"] = pd.qcut(d0.prog3, 4, labels=[1, 2, 3, 4]).astype(int)
for lab, m in ERAS:
    d = d0[m.loc[d0.index]].copy(); d["f"] = np.ceil(d.groupby("pq").d3_logrs256_fc20.rank(pct=True) * 5)
    for (q, f), g in d.groupby(["pq", "f"]):
        rows.append(dict(years=lab, progress_quarter=q, d3_fifth=int(f), n=len(g), R=g.r_a_chand3.mean(), cap10=cap(g.r_a_chand3), d120=g.r_a_d120.mean(), s5=(g.r_a_chand3 >= 5).mean()))
pd.DataFrame(rows).to_csv(RES / "day3_progress.csv", index=False)

# mid-trade plain and residual
rows, rrows = [], []
for lv in (2, 5):
    d = E[E[f"touch{lv}"].notna() & (E.days_a_chand3 > E[f"touch{lv}"])].copy()
    u = (d.t + d[f"touch{lv}"]).astype(int).to_numpy(); j = d.j.to_numpy()
    d["ret5u"] = C[u, j] / C[u - 5, j] - 1; d["ret20u"] = C[u, j] / C[u - 20, j] - 1; d["atru"] = atr[u, j] / C[u, j]
    d["ext50u"] = (C[u, j] - s50[u, j]) / atr[u, j]; d["speed"] = d[f"touch{lv}"]; d["rem"] = d.r_a_chand3 - lv
    for lab, m in ERAS + [("cap 10B+", E.mcap >= 10e9)]:
        dd = d[m.loc[d.index]]
        f = pd.qcut(dd.ret5u.rank(method="first"), 5, labels=False) + 1; s = pd.qcut(dd.speed.rank(method="first"), 3, labels=["fast", "mid", "slow"])
        for k, g in dd.groupby(f): rows.append(dict(level=lv, years=lab, split="last 5 sessions fifth", bucket=str(k), n=len(g), rem=g.rem.mean(), cap10=cap(g.rem), more5=(g.rem >= 5).mean()))
        for k, g in dd.groupby(s): rows.append(dict(level=lv, years=lab, split="speed to the touch", bucket=str(k), n=len(g), rem=g.rem.mean(), cap10=cap(g.rem), more5=(g.rem >= 5).mean()))
        for k, g in dd.groupby(dd.ret5u > 0): rows.append(dict(level=lv, years=lab, split="up over the last 5 sessions", bucket=str(k), n=len(g), rem=g.rem.mean(), cap10=cap(g.rem), more5=(g.rem >= 5).mean()))
    yy = []
    for y, dd in d.groupby("year"):
        if len(dd) < 200: continue
        f = pd.qcut(dd.ret5u.rank(method="first"), 5, labels=False); g = dd.groupby(f).rem.apply(cap); yy.append((y, g.iloc[-1] - g.iloc[0]))
    for y, v in yy: rows.append(dict(level=lv, years=str(y), split="top minus bottom fifth, by year", bucket="", n=np.nan, rem=np.nan, cap10=v, more5=np.nan))
    ctrl = ["ret5u", "ret20u", "atru", "ext50u", "speed", "atrpct", "risk_atr_a"]
    for col in [f"m{lv}_logrs256_fc20", f"m{lv}_logrs256_skew", f"m{lv}_logrs256_width"]:
        dd = d[d[col].notna()].copy(); rk = lambda c, dd=dd: dd[c].rank(pct=True).fillna(0.5)
        X = np.column_stack([rk(c) for c in ctrl]); y = rk(col).to_numpy(); lr = LinearRegression().fit(X, y); dd["resid"] = y - lr.predict(X)
        for kind in (col, "resid"):
            f = np.ceil(dd[kind].rank(pct=True) * 5)
            for k, g in dd.groupby(f): rrows.append(dict(level=lv, read=col, sorted_by="raw" if kind == col else "after price columns", r2=lr.score(X, y), fifth=int(k), n=len(g), rem=g.rem.mean(), cap10=cap(g.rem)))
pd.DataFrame(rows).to_csv(RES / "midtrade_plain.csv", index=False); pd.DataFrame(rrows).to_csv(RES / "midtrade_resid.csv", index=False)

# TimesFM 2.5 vs 3.0
d = E[E.e_logrs256_v25_q10.notna()]
rows = [dict(read=r, n=len(d), spearman=d[[f"e_logrs256_{r}", f"e_logrs256_v25_{r}"]].corr("spearman").iloc[0, 1]) for r in ["q10", "fc20", "width", "skew", "emin10"]]
pd.DataFrame(rows).to_csv(RES / "v25_vs_v3.csv", index=False)
print("done", len(d))
