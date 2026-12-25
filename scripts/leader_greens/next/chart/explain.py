"""explain.py — which hand features explain the chart score? (ours)  Target = the chart score's per-date percentile
rank (removes the level shift between walk-forward blocks); LightGBM from the 141 hand features, leave-one-block-out
R^2; gain importances and Spearman rho of the top features; residual (chart rank minus its hand explanation) tested
against every label (AUC / per-date IC). Rerun: python3 -I explain.py  -> out/explain.json
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/explain.py ...`; data is
read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order and
inputs: knowledge/leader-next-2026-12.md § Rerun.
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
import sys, json
sys.path.insert(0, str(CODE))
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
from scipy.stats import spearmanr
import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
sys.path.insert(0, str(_HERE))
from analyze import date_ic
O = Path(f"{LG}/next/chart/out")
T = pd.read_parquet(O / "generic_scored.parquet")
P = {v: pd.concat([pd.read_parquet(O / f"preds_{v}_s{s}.parquet").query("set=='generic'").set_index("i") for s in S]).groupby(level=0).mean(numeric_only=True)
     for v, S in (("img120", (0, 1, 2)), ("seq120", (0, 1, 2)), ("img250", (0, 1)))}
X = pd.read_parquet(f"{LG}/next/chart/data/feat_generic.parquet").loc[T.index]
blk = np.select([T.year <= 2021, T.year <= 2023, T.year <= 2025], [0, 1, 2], 3)
res = {}
for v in P:
    for h in ("y_rank60", "y_nh60", "y_rs90_at63"):
        s = P[v].loc[T.index, f"p_{h}"]
        y = s.groupby(T.date).rank(pct=True)
        pred = pd.Series(np.nan, index=T.index)
        for b in range(4):
            m = lgb.LGBMRegressor(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, max_bin=63,
                                  colsample_bytree=0.5, verbose=-1).fit(X[blk != b], y[blk != b])
            pred[blk == b] = m.predict(X[blk == b])
        r2 = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        m = lgb.LGBMRegressor(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, max_bin=63,
                              colsample_bytree=0.5, verbose=-1, importance_type="gain").fit(X, y)
        imp = pd.Series(m.feature_importances_, index=X.columns).sort_values(ascending=False)
        imp /= imp.sum()
        top = [(c, round(float(imp[c]), 3), round(float(spearmanr(X[c], y, nan_policy="omit")[0]), 3)) for c in imp.index[:12]]
        resid = y - pred
        r = dict(r2_leave_block_out=float(r2), top=top)
        for lab in ("y_nh60", "y_race", "y_rs90_at63"):
            r[f"resid_auc_{lab}"] = float(g.auc(T[lab], resid))
            r[f"chart_auc_{lab}"] = float(g.auc(T[lab], y))
        r["resid_ic_rank60"] = date_ic(resid, T.y_rank60, T.date)[0]
        r["resid_meanR_q5_minus_q1"] = None
        q = resid.groupby(T.date).transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
        R = T["UR_R_st_01atr_daylow_x_s50"]
        dd = pd.DataFrame({"q": q, "R": R, "j": T.j, "k": T.UR_k}).dropna().drop_duplicates(["q", "j", "k"])
        r["resid_R_by_quintile"] = [round(float(x), 3) for x in dd.groupby("q").R.mean()]
        res[f"{v}:{h}"] = r
        print(v, h, round(r2, 3), top[:6], {k: round(x, 3) for k, x in r.items() if k.startswith(("resid_auc", "resid_ic"))}, r["resid_R_by_quintile"], flush=True)
json.dump(res, open(O / "explain.json", "w"), indent=1)
