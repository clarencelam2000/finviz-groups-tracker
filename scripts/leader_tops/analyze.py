"""Univariate screen, walk-forward GBM, flag grid search + hill climb.
Usage: python3 -I analyze.py <rows.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, json, warnings
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
rows, outd = sys.argv[1], sys.argv[2]
os.makedirs(outd, exist_ok=True)
df = pd.read_parquet(rows)
LABELS = ["y_top126", "y_top63", "y_dd20_first", "d_to_dd20", "y_rs_lost63", "y_rs_lost126", "xr21", "xr63", "xr126", "fmaxgain126", "fmaxdd126", "h252"]
META = ["date", "ticker", "is_leader", "avail", "step_row"]
FEATS = [c for c in df.columns if c not in LABELS + META]
print("features", len(FEATS))
S = df[df.is_leader & df.step_row & df.avail].copy()
S = S[S.date >= "2017-06-01"]
S["train"] = S.date < "2021-07-01"  # 6-month embargo before the 2022+ test
S = S[(S.date < "2021-07-01") | (S.date >= "2022-01-01")]
rep = {"n_features": len(FEATS), "rows": len(S), "tickers": int(S.ticker.nunique()),
       "train_rows": int(S.train.sum()), "test_rows": int((~S.train).sum()),
       "date_min": str(S.date.min().date()), "date_max": str(S.date.max().date())}
for y in ["y_top126", "y_top63", "y_dd20_first", "y_rs_lost63", "y_rs_lost126"]:
    rep[f"base_{y}"] = {"train": float(S.loc[S.train, y].mean()), "test": float(S.loc[~S.train, y].mean())}
for y in ["xr63", "fmaxgain126", "fmaxdd126"]:
    rep[f"median_{y}"] = float(S[y].median())
print(json.dumps(rep, indent=1))


def auc(y, x):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 200 or len(np.unique(y[m])) < 2:
        return np.nan
    return roc_auc_score(y[m], x[m])


# ---------- univariate ----------
res = []
tr, te = S[S.train], S[~S.train]
for f in FEATS:
    r = {"feature": f, "coverage": float(np.isfinite(S[f]).mean())}
    for y in ["y_top126", "y_dd20_first", "y_rs_lost63"]:
        r[f"auc_tr_{y}"] = auc(tr[y].values, tr[f].values.astype(float))
        r[f"auc_te_{y}"] = auc(te[y].values, te[f].values.astype(float))
    # quintile event rates on all
    x = S[f].astype(float)
    try:
        q = pd.qcut(x.rank(method="first"), 5, labels=False)
        g = S.groupby(q)["y_top126"].mean()
        r["top_q1"], r["top_q5"] = float(g.iloc[0]), float(g.iloc[-1])
        g2 = S.groupby(q)["xr63"].median()
        r["xr63_q1"], r["xr63_q5"] = float(g2.iloc[0]), float(g2.iloc[-1])
    except Exception:
        pass
    res.append(r)
U = pd.DataFrame(res)
for y in ["y_top126", "y_dd20_first", "y_rs_lost63"]:
    a, b = U[f"auc_tr_{y}"] - 0.5, U[f"auc_te_{y}"] - 0.5
    U[f"stable_{y}"] = np.where(np.sign(a) == np.sign(b), np.minimum(a.abs(), b.abs()), 0) * np.sign(a)
U = U.sort_values("stable_y_top126", key=lambda s: -s.abs())
U.to_csv(os.path.join(outd, "univariate.csv"), index=False)
print(U.head(40)[["feature", "auc_tr_y_top126", "auc_te_y_top126", "top_q1", "top_q5", "auc_te_y_dd20_first", "auc_te_y_rs_lost63"]].to_string())

# ---------- walk-forward GBM ----------
import lightgbm as lgb
S["year"] = S.date.dt.year
wf = []
imp = pd.Series(0.0, index=FEATS)
preds = pd.Series(np.nan, index=S.index)
for Y in range(2020, 2027):
    trn = S[S.date < f"{Y-1}-07-01"]  # 6-month embargo: labels look 126d ahead
    tst = S[S.year == Y]
    if len(tst) < 200:
        continue
    for y in ["y_top126"]:
        m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
        m.fit(trn[FEATS], trn[y])
        p = m.predict_proba(tst[FEATS])[:, 1]
        preds.loc[tst.index] = p
        imp += pd.Series(m.booster_.feature_importance("gain"), index=FEATS)
        dec = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False).values
        wf.append({"year": Y, "n": len(tst), "auc": auc(tst[y].values, p), "base": float(tst[y].mean()),
                   "top_decile_rate": float(tst[y].values[dec == 9].mean()), "bottom_decile_rate": float(tst[y].values[dec == 0].mean()),
                   "top_decile_xr63_med": float(np.nanmedian(tst.xr63.values[dec == 9])), "bottom_decile_xr63_med": float(np.nanmedian(tst.xr63.values[dec == 0]))})
WF = pd.DataFrame(wf)
print(WF.to_string())
WF.to_csv(os.path.join(outd, "walkforward_gbm.csv"), index=False)
imp.sort_values(ascending=False).head(60).to_csv(os.path.join(outd, "gbm_importance.csv"))
print(imp.sort_values(ascending=False).head(30))
S["gbm_p"] = preds
S[["date", "ticker", "gbm_p", "y_top126", "xr63"]].to_parquet(os.path.join(outd, "gbm_preds.parquet"))

# ---------- flag grid search (train only) + greedy hill climb ----------
cand = U[U.stable_y_top126.abs() >= 0.03].feature.tolist()[:60]
flags = {}
base_tr = tr.y_top126.mean()
for f in cand:
    x = tr[f].astype(float); s = np.sign(U.set_index("feature").loc[f, "auc_tr_y_top126"] - 0.5)
    best = None
    for qq in np.arange(0.5, 0.96, 0.05):
        th = np.nanquantile(x if s > 0 else -x, qq)
        fl = ((x if s > 0 else -x) >= th)
        cov = fl.mean()
        if cov < 0.05:
            continue
        lift = tr.y_top126[fl].mean() / base_tr
        score = (lift - 1) * np.sqrt(cov)
        if best is None or score > best[0]:
            best = (score, th * s, lift, cov, qq)
    if best:
        thr = best[1]
        fte = (te[f] >= thr) if s > 0 else (te[f] <= thr)
        flags[f] = {"dir": ">=" if s > 0 else "<=", "thr": float(thr), "train_lift": float(best[2]), "train_cov": float(best[3]),
                    "test_lift": float(te.y_top126[fte].mean() / te.y_top126.mean()), "test_cov": float(fte.mean()),
                    "test_rate": float(te.y_top126[fte].mean()), "test_xr63_med": float(np.nanmedian(te.xr63[fte])),
                    "test_dd20_rate": float(te.y_dd20_first[fte].mean())}
FL = pd.DataFrame(flags).T.sort_values("test_lift", ascending=False)
FL.to_csv(os.path.join(outd, "flags_grid.csv"))
print(FL.head(40).to_string())


def flagmat(D, fs):
    return np.column_stack([((D[f] >= flags[f]["thr"]) if flags[f]["dir"] == ">=" else (D[f] <= flags[f]["thr"])).values for f in fs]).astype(int)


chosen, path = [], []
pool = list(flags)
for step in range(12):
    best = None
    for f in pool:
        if f in chosen:
            continue
        sc = flagmat(tr, chosen + [f]).sum(1)
        a = auc(tr.y_top126.values, sc.astype(float))
        if best is None or a > best[0]:
            best = (a, f)
    chosen.append(best[1])
    sct = flagmat(te, chosen).sum(1)
    path.append({"step": step + 1, "added": best[1], "train_auc": best[0], "test_auc": auc(te.y_top126.values, sct.astype(float))})
HP = pd.DataFrame(path)
print(HP.to_string())
HP.to_csv(os.path.join(outd, "hillclimb.csv"), index=False)
json.dump(rep, open(os.path.join(outd, "summary.json"), "w"), indent=1, default=str)
