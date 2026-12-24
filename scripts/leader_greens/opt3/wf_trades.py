"""wf_trades.py — option 3: walk-forward group ranking (wf_group_preds.parquet) tested THROUGH member entries.
Each trade gets its industry's latest out-of-sample prediction rank (weekly, <= k-1). Also the single best group
feature (g_ma200_slope21 rank) for comparison. Writes wf_trades.json. Rerun: python3 -I wf_trades.py (~1 min). Ours."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt3")
MAIN = "R_st_01atr_daylow_x_s50"
T = pd.read_parquet(OUT / "trades.parquet", columns=["t", "date", "ind_gi", MAIN, "R_st_1atr_x_s50", "gs_mk_qqq_ab200"])
pr = pd.read_parquet(OUT / "wf_group_preds.parquet").dropna(subset=["pred"])
pr["prk"] = pr.groupby("t").pred.rank(pct=True)
gf = pd.read_parquet(OUT / "gfeat.parquet", columns=["t", "gi", "g_ma200_slope21"])
gf = gf[gf.t % 5 == 0]
gf["srk"] = gf.groupby("t").g_ma200_slope21.rank(pct=True)
T["tk"] = T.t - 1
T = T.sort_values("tk")
out = {}
for name, src, col in (("wf_model", pr, "prk"), ("ma200_slope_rank", gf, "srk")):
    s = src[["t", "gi", col]].rename(columns={"t": "ts", "gi": "ind_gi"}).sort_values("ts")
    m = pd.merge_asof(T, s, left_on="tk", right_on="ts", by="ind_gi", direction="backward")
    m = m[(m.tk - m.ts) <= 5]
    res = {}
    for lo, hi in ((0.9, 1.01), (0.7, 0.9), (0.3, 0.7), (0.1, 0.3), (0, 0.1)):
        mm = (m[col] >= lo) & (m[col] < hi)
        d = g.dist(m.loc[mm, MAIN])
        res[f"{lo}-{hi}"] = dict(n=d["n"], mean=d["mean"], win=d["win"], avg_win=d["avg_win"], r10=d["share_10r"],
                                 mean_1atr=float(m.loc[mm, "R_st_1atr_x_s50"].mean()))
    top = m[col] >= 0.9
    yr = m.date.dt.year
    res["top_minus_rest_by_year"] = (m[top].groupby(yr[top])[MAIN].mean() - m[~top].groupby(yr[~top])[MAIN].mean()).round(3).to_dict()
    out[name] = res
json.dump(out, open(OUT / "wf_trades.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
