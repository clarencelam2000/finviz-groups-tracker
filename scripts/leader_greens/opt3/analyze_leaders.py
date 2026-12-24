"""analyze_leaders.py — option 3: "leaders of the leading group". When a group ignites, can its eventual biggest
winners be picked at the ignition close? All choices ours. (No market-cap history in the panel: 50-day dollar volume
is the size/liquidity proxy.)

For every ignition event (gevents.parquet) and every member with bars at t: predictors at t, outcomes after t
(fwd 63/126/252 % return, top-quartile-in-group at 126, became RS >= 90 by +63, 2x within 252).
Writes leaders_scan.csv (per def x predictor: mean within-event Spearman vs fwd126, top-1 / top-3 hit rates and
returns vs the group median) and leader_members.parquet (member rows, used by analyze_trades.py).
Rerun: python3 -I analyze_leaders.py  (~2 min)
"""
import json
import sys
import warnings

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import lg_core as g

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt3")


def main():
    D = g.base(g.load())
    C, H, RS, A, V = (D[k].to_numpy(float) for k in ("C", "H", "RS", "A", "V"))
    DV = D["DV50"].to_numpy(float)
    hi = D["hi252"].to_numpy(float)
    spy = D["spy"].to_numpy(float)
    rl = C / spy[:, None]
    rlhi = pd.DataFrame(rl).rolling(252, min_periods=200).max().to_numpy()
    rs90d = pd.DataFrame((np.nan_to_num(RS) >= 90).astype(float)).rolling(63, min_periods=1).sum().to_numpy()
    v50 = pd.DataFrame(V).rolling(50, min_periods=20).mean().shift(1).to_numpy()
    T = len(C)
    cols = {c: i for i, c in enumerate(D["C"].columns)}
    G = json.load(open(OUT / "groups.json"))
    ev = pd.read_parquet(OUT / "gevents.parquet", columns=["def", "t", "gi", "group", "date"])
    rows = []
    for e in ev.itertuples():
        t = int(e.t)
        jj = np.array([cols[tk] for tk in G[e.group]])
        okm = np.isfinite(RS[t, jj]) & np.isfinite(C[t, jj])
        jj = jj[okm]
        if len(jj) < 5:
            continue
        for j in jj:
            r = dict(defn=e._1, t=t, gi=e.gi, group=e.group, ticker=D["C"].columns[j], j=j,
                     p_rs=RS[t, j], p_rs_chg21=RS[t, j] - RS[t - 21, j], p_rs90_days63=rs90d[t, j],
                     p_dv50=np.log10(max(DV[t, j], 1)), p_atrp=A[t, j] / C[t, j] * 100,
                     p_dd252=(C[t, j] / hi[t, j] - 1) * 100, p_ret21=(C[t, j] / C[t - 21, j] - 1) * 100,
                     p_ret63=(C[t, j] / C[t - 63, j] - 1) * 100, p_ret252=(C[t, j] / C[t - 252, j] - 1) * 100,
                     p_at_hi=float(C[t, j] >= hi[t, j]), p_rsl_hi=float(rl[t, j] >= rlhi[t, j]),
                     p_rsl_before_px=float(rl[t, j] >= rlhi[t, j] and C[t, j] < hi[t, j]),
                     p_vol_ratio5=np.nanmean(V[t - 4:t + 1, j]) / v50[t, j] if v50[t, j] > 0 else np.nan)
            for h in (63, 126, 252):
                if t + h < T:
                    r[f"y_fwd{h}"] = (C[t + h, j] / C[t, j] - 1) * 100
            if t + 63 < T:
                r["y_rs90_at63"] = float(RS[t + 63, j] >= 90)
            if t + 252 < T:
                r["y_2x_252"] = float(np.nanmax(H[t + 1:t + 253, j]) >= 2 * C[t, j])
            rows.append(r)
    M = pd.DataFrame(rows)
    M["y_top_q126"] = (M.groupby(["defn", "t", "gi"]).y_fwd126.rank(pct=True) >= 0.75).astype(float)
    M.loc[M.y_fwd126.isna(), "y_top_q126"] = np.nan
    M["y_best126"] = (M.groupby(["defn", "t", "gi"]).y_fwd126.rank(ascending=False, method="first") == 1).astype(float)
    M.loc[M.y_fwd126.isna(), "y_best126"] = np.nan
    M["p_first90_rank"] = M.groupby(["defn", "t", "gi"]).p_rs90_days63.rank(ascending=False, method="first")
    M.to_parquet(OUT / "leader_members.parquet")
    preds = [c for c in M.columns if c.startswith("p_")]
    out = []
    for dn, Md in M[M.y_fwd126.notna()].groupby("defn"):
        evs = list(Md.groupby(["t", "gi"]))
        for p in preds:
            if p == "p_first90_rank":
                continue
            ics, top1q, top1best, top3ret, med, top1_2x, base2x = [], [], [], [], [], [], []
            for _, d in evs:
                if d[p].notna().sum() < 5:
                    continue
                ics.append(spearmanr(d[p], d.y_fwd126, nan_policy="omit")[0])
                dd = d.sort_values(p, ascending=False)
                top1q.append(float(dd.y_top_q126.iloc[0]))
                top1best.append(float(dd.y_best126.iloc[0]))
                top3ret.append(dd.y_fwd126.iloc[:3].mean())
                med.append(d.y_fwd126.median())
                if dd.y_2x_252.notna().all():
                    top1_2x.append(dd.y_2x_252.iloc[0])
                    base2x.append(d.y_2x_252.mean())
            ics = np.array(ics, float)
            out.append(dict(defn=dn, predictor=p, events=len(ics), ic=np.nanmean(ics), ic_pos=np.nanmean(ics > 0),
                            top1_in_topq=np.mean(top1q), top1_is_best=np.mean(top1best),
                            base_best=float((1 / Md.groupby(["t", "gi"]).size()).mean()),
                            top3_fwd126=np.mean(top3ret), grp_med_fwd126=np.mean(med),
                            top1_2x=np.mean(top1_2x) if top1_2x else np.nan, base_2x=np.mean(base2x) if base2x else np.nan))
    S = pd.DataFrame(out)
    S.to_csv(OUT / "leaders_scan.csv", index=False)
    pv = S.pivot(index="predictor", columns="defn", values="ic")
    print(pv.round(3).to_string())
    print(S.groupby("predictor")[["ic", "ic_pos", "top1_in_topq", "top1_is_best", "base_best", "top3_fwd126", "grp_med_fwd126", "top1_2x", "base_2x"]].mean().sort_values("ic").round(3).to_string())


if __name__ == "__main__":
    main()
