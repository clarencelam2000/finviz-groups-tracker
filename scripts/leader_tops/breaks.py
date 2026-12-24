"""(b) Confirmation: at the first close 15% below a leader's peak, which features tell a final top from a pullback?
Also the same comparison on the peak day itself. Usage: python3 -I breaks.py <rows.parquet> <episodes.csv> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, json, warnings
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
import lightgbm as lgb
warnings.filterwarnings("ignore")
rows, epf, outd = sys.argv[1:4]
df = pd.read_parquet(rows)
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
LABELS = ["y_top126", "y_top63", "y_dd20_first", "d_to_dd20", "y_rs_lost63", "y_rs_lost126", "xr21", "xr63", "xr126", "fmaxgain126", "fmaxdd126", "h252"]
META = ["date", "ticker", "is_leader", "avail", "step_row"]
FEATS = [c for c in df.columns if c not in LABELS + META]
df = df.drop_duplicates(["ticker", "date"])
out = {}


def auc(y, x):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 60 or len(np.unique(y[m])) < 2:
        return np.nan
    return roc_auc_score(y[m], x[m])


for when, col in (("break", "break_date"), ("peak", "peak_date")):
    E = EP.merge(df, left_on=["ticker", col], right_on=["ticker", "date"], how="inner")
    E = E[E[col] >= "2017-06-01"]
    allE = E.copy()
    E = E[E.outcome.isin(["final", "recovered"])].copy()
    E["y"] = (E.outcome == "final").astype(int)
    E["train"] = E[col] < "2021-01-01"  # 12-month embargo
    E = E[(E[col] < "2021-01-01") | (E[col] >= "2022-01-01")]
    tr, te = None, None
    tr, te = E[E.train], E[~E.train]
    info = {"n": len(E), "n_final": int(E.y.sum()), "n_recovered": int((1 - E.y).sum()), "n_train": len(tr), "n_test": len(te),
            "base_final_train": float(tr.y.mean()), "base_final_test": float(te.y.mean()),
            "outcomes_all": allE.outcome.value_counts().to_dict()}
    print(when, json.dumps(info))
    r = []
    for f in FEATS:
        a, b = auc(tr.y.values, tr[f].values.astype(float)), auc(te.y.values, te[f].values.astype(float))
        r.append({"feature": f, "auc_train": a, "auc_test": b,
                  "med_final": float(E.loc[E.y == 1, f].median()), "med_recovered": float(E.loc[E.y == 0, f].median())})
    R = pd.DataFrame(r)
    R["stable"] = np.where(np.sign(R.auc_train - .5) == np.sign(R.auc_test - .5), np.minimum((R.auc_train - .5).abs(), (R.auc_test - .5).abs()), 0) * np.sign(R.auc_train - .5)
    R = R.sort_values("stable", key=lambda s: -s.abs())
    R.to_csv(os.path.join(outd, f"{when}_univariate.csv"), index=False)
    print(R.head(35).to_string())
    # walk-forward GBM by year of event
    E["year"] = E[col].dt.year
    wf, preds = [], pd.Series(np.nan, index=E.index)
    for Y in range(2020, 2026):
        trn = E[E[col] < f"{Y-(2 if col=='peak_date' else 1)}-01-01"]  # embargo: 1 yr for breaks, 2 yrs for peaks: outcomes look up to 252d ahead
        tst = E[E.year == Y]
        if len(tst) < 40 or len(trn) < 150:
            continue
        m = lgb.LGBMClassifier(n_estimators=250, learning_rate=0.03, num_leaves=7, min_child_samples=30, subsample=0.8, subsample_freq=1,
                               colsample_bytree=0.4, reg_lambda=5, verbose=-1).fit(trn[FEATS], trn.y)
        p = m.predict_proba(tst[FEATS])[:, 1]
        preds.loc[tst.index] = p
        wf.append({"year": Y, "n_train": len(trn), "n": len(tst), "auc": auc(tst.y.values, p), "base": float(tst.y.mean()),
                   "top_third_final_rate": float(tst.y.values[p >= np.quantile(p, 2 / 3)].mean()),
                   "bottom_third_final_rate": float(tst.y.values[p <= np.quantile(p, 1 / 3)].mean())})
    WF = pd.DataFrame(wf)
    print(WF.to_string())
    WF.to_csv(os.path.join(outd, f"{when}_walkforward.csv"), index=False)
    info["wf_auc_mean"] = float(WF.auc.mean()) if len(WF) else None
    info["wf_auc_pooled"] = float(auc(E.y.values, preds.values)) if preds.notna().sum() > 60 else None
    # simple rules: grid on train, test out of sample
    cand = R[R.stable.abs() >= 0.04].feature.tolist()[:40]
    rules = []
    for f in cand:
        s = 1 if R.set_index("feature").loc[f, "auc_train"] > .5 else -1
        x = tr[f].astype(float) * s
        best = None
        for q in np.arange(0.3, 0.86, 0.05):
            th = np.nanquantile(x, q); fl = x >= th
            if fl.mean() < 0.15:
                continue
            sc = (tr.y[fl].mean() - tr.y.mean()) * np.sqrt(fl.mean())
            if best is None or sc > best[0]:
                best = (sc, th, tr.y[fl].mean(), fl.mean())
        if best is None:
            continue
        ft = (te[f].astype(float) * s) >= best[1]
        rules.append({"feature": f, "dir": ">=" if s > 0 else "<=", "thr": float(best[1] * s), "train_final_rate_if_on": float(best[2]),
                      "train_cov": float(best[3]), "test_final_rate_if_on": float(te.y[ft].mean()), "test_final_rate_if_off": float(te.y[~ft].mean()),
                      "test_cov": float(ft.mean()), "test_n_on": int(ft.sum())})
    RU = pd.DataFrame(rules).sort_values("test_final_rate_if_on", ascending=False)
    RU.to_csv(os.path.join(outd, f"{when}_rules.csv"), index=False)
    print(RU.head(25).to_string())
    # final model on all closed events -> score open (live) events
    m = lgb.LGBMClassifier(n_estimators=250, learning_rate=0.03, num_leaves=7, min_child_samples=30, subsample=0.8, subsample_freq=1,
                           colsample_bytree=0.4, reg_lambda=5, verbose=-1).fit(E[FEATS], E.y)
    imp = pd.Series(m.booster_.feature_importance("gain"), index=FEATS).sort_values(ascending=False)
    imp.head(40).to_csv(os.path.join(outd, f"{when}_gbm_importance.csv"))
    O = allE[allE.outcome.isin(["open", "mixed"])].copy()
    O["p_final"] = m.predict_proba(O[FEATS])[:, 1]
    keep = ["ticker", "peak_date", "break_date", "outcome", "peak_close", "run_gain", "trough_vs_peak", "p_final"] + R.feature.head(12).tolist()
    O[keep].sort_values(col).to_csv(os.path.join(outd, f"{when}_open_scored.csv"), index=False)
    E["p_wf"] = preds
    E[["ticker", "peak_date", "break_date", "outcome", "run_gain", "trough_vs_peak", "days_peak_to_break", "p_wf"] + R.feature.head(12).tolist()].to_csv(os.path.join(outd, f"{when}_events.csv"), index=False)
    out[when] = info
json.dump(out, open(os.path.join(outd, "breaks_summary.json"), "w"), indent=1, default=str)
