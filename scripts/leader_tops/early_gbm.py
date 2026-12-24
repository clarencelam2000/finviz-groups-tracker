"""(a) Early warning on current-leader days: walk-forward GBM for the path label (-20% before +20%)
and for 'top from here' (never 5% higher, then -25%, within 126 days). Usage: python3 -I early_gbm.py <rows.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, json, warnings, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
rows, outd = sys.argv[1:3]
df = pd.read_parquet(rows)
LAB = ["y_top126", "y_top63", "y_dd20_first", "d_to_dd20", "y_rs_lost63", "y_rs_lost126", "xr21", "xr63", "xr126", "fmaxgain126", "fmaxdd126", "h252"]
META = ["date", "ticker", "is_leader", "avail", "step_row"]
F = [c for c in df.columns if c not in LAB + META]
S = df[df.is_leader & df.step_row & df.avail & (df.date >= "2017-12-01")].copy()
S["y_top_here"] = ((S.fmaxgain126 < 0.05) & (S.fmaxdd126 <= -0.25)).astype(int)
S["y_under63"] = (S.xr63 < -0.10).astype(int)
S["year"] = S.date.dt.year
out = {}
for y in ["y_dd20_first", "y_top_here", "y_under63", "y_rs_lost63"]:
    wf = []
    for Y in range(2020, 2027):
        trn = S[S.date < f"{Y-1}-07-01"]; tst = S[S.year == Y]
        if len(tst) < 300: continue
        m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1,
                               colsample_bytree=0.5, reg_lambda=5, verbose=-1).fit(trn[F], trn[y])
        p = m.predict_proba(tst[F])[:, 1]
        d = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).values
        wf.append({"year": Y, "n": len(tst), "auc": roc_auc_score(tst[y], p), "base": tst[y].mean(), "top10": tst[y].values[d == 9].mean(), "bot10": tst[y].values[d == 0].mean(),
                   "top10_xr63": float(np.nanmedian(tst.xr63.values[d == 9])), "bot10_xr63": float(np.nanmedian(tst.xr63.values[d == 0]))})
    W = pd.DataFrame(wf); print(y); print(W.round(3).to_string())
    m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1).fit(S[F], S[y])
    imp = pd.Series(m.booster_.feature_importance("gain"), index=F).sort_values(ascending=False)
    print(imp.head(15).round(0).to_dict())
    out[y] = {"base": float(S[y].mean()), "auc_by_year": W.set_index("year").auc.round(3).to_dict(), "mean_auc": float(W.auc.mean()),
              "top_decile_mean": float(W.top10.mean()), "bottom_decile_mean": float(W.bot10.mean()), "top_features": imp.head(15).index.tolist()}
json.dump(out, open(os.path.join(outd, "early_gbm.json"), "w"), indent=1)
