"""wf_light.py — light walk-forward ranking for option 4 (ours; the shared analyzer is the full version).
LightGBM (150 trees, 2 threads) trained on all ex-leader trigger events of earlier years, tested on each year 2019-2025.
Labels y_sw252 / y_peak252 (censored). Reports AUC, lift@10/20%, calibration, AUC by tape, and managed R of the top vs
bottom quintile of the prediction (ranked within year) on honest entries. Writes tables/wf_light.json.
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I wf_light.py
"""
import json
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import lightgbm as lgb
import numpy as np
import pandas as pd

import analyze_events as a
import lg_core as g

OUT = "/mnt/project-files/leader-greens/opt4/"
df = pd.read_parquet(OUT + "pooled.parquet").join(pd.read_parquet(OUT + "addon_e6.parquet"))
df["date"] = pd.to_datetime(df.date)
df["year"] = df.date.dt.year
for c in [c for c in df.columns if c.startswith(("y_sw", "y_peak", "nh"))]:
    df.loc[df.fwd_avail < int("".join(ch for ch in c if ch.isdigit())), c] = np.nan
feats = a.feature_cols(df)
RC = ["E0_R_st_01atr_daylow_x_s50", "E6_R_st_01atr_daylow_x_s50", "E5_R_st_prior_low_x_s50", "E0_R_st_8pct_x_s50",
      "E2_R_st_01atr_daylow_x_s50"]
res = {"n_features": len(feats)}
for label in ("y_sw252", "y_peak252"):
    pr = pd.Series(np.nan, index=df.index)
    by = []
    for Y in range(2019, 2026):
        tr = (df.year < Y) & df[label].notna()
        te = (df.year == Y) & df[label].notna()
        m = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=15, min_child_samples=40, subsample=0.8,
                               subsample_freq=1, colsample_bytree=0.4, reg_lambda=5, n_jobs=2, verbose=-1)
        m.fit(df.loc[tr, feats], df.loc[tr, label])
        p = m.predict_proba(df.loc[te, feats])[:, 1]
        pr[te] = p
        by.append(dict(year=Y, n=int(te.sum()), base=float(df.loc[te, label].mean()), auc=float(g.auc(df.loc[te, label], p)),
                       lift10=float(g.lift_top(df.loc[te, label], p, 0.1)), lift20=float(g.lift_top(df.loc[te, label], p, 0.2))))
        print(label, by[-1], flush=True)
    ok = pr.notna()
    y = df.loc[ok, label]
    out = dict(by_year=by, auc_all=float(g.auc(y, pr[ok])), lift10=float(g.lift_top(y, pr[ok], 0.1)),
               lift20=float(g.lift_top(y, pr[ok], 0.2)), base=float(y.mean()), n=int(ok.sum()))
    up = ok & (df.qqq_d200 > 0)
    out["auc_up_tape"] = float(g.auc(df.loc[up, label], pr[up]))
    out["auc_down_tape"] = float(g.auc(df.loc[ok & ~(df.qqq_d200 > 0), label], pr[ok & ~(df.qqq_d200 > 0)]))
    dq = pd.qcut(pr[ok].rank(method="first"), 10, labels=False)
    out["calibration"] = [dict(decile=int(k) + 1, pred=float(v.p.mean()), actual=float(v.y.mean()), n=len(v))
                          for k, v in pd.DataFrame({"p": pr[ok], "y": y}).groupby(dq.values)]
    yr = pr[ok].groupby(df.loc[ok, "year"]).rank(pct=True)
    q = {}
    for c in RC:
        q[c] = {"top20": g.dist(df.loc[ok][(yr >= 0.8).values][c]), "bottom20": g.dist(df.loc[ok][(yr <= 0.2).values][c]),
                "all": g.dist(df.loc[ok][c])}
    out["r_by_pred_quintile"] = q
    # other outcomes by prediction quintile
    out["outcomes_top20_vs_bottom20"] = {c: (float(df.loc[ok][(yr >= 0.8).values][c].mean()),
                                             float(df.loc[ok][(yr <= 0.2).values][c].mean()))
                                         for c in ("leg2x_252", "xs_qqq252", "y_rs90_at126", "mfe252_pct")}
    m = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=15, min_child_samples=40, subsample=0.8,
                           subsample_freq=1, colsample_bytree=0.4, reg_lambda=5, n_jobs=2, verbose=-1, importance_type="gain")
    okk = df[label].notna()
    m.fit(df.loc[okk, feats], df.loc[okk, label])
    out["top_importance"] = {k: float(v) for k, v in
                             pd.Series(m.feature_importances_, index=feats).sort_values(ascending=False).head(20).items()}
    res[label] = out
    df[f"wf_{label}"] = pr
json.dump(res, open(OUT + "tables/wf_light.json", "w"), indent=1, default=float)
df[["ticker", "date", "trig", "wf_y_sw252", "wf_y_peak252"]].to_parquet(OUT + "wf_light_preds.parquet")
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("auc_all", "lift10", "lift20", "base", "n", "auc_up_tape",
                                                                "auc_down_tape", "outcomes_top20_vs_bottom20")}
                  for k, v in res.items() if isinstance(v, dict)}, indent=1, default=float))
for lab in ("y_sw252", "y_peak252"):
    for c, v in res[lab]["r_by_pred_quintile"].items():
        print(lab, c, {k: (round(x.get("mean", np.nan), 3), round(x.get("median", np.nan), 2), round(x.get("win", np.nan), 3), x.get("n"))
                       for k, x in v.items()})
    print(lab, "top imp", list(res[lab]["top_importance"])[:12])
    print(lab, "calibration", [(c["decile"], round(c["pred"], 2), round(c["actual"], 2)) for c in res[lab]["calibration"]])
