"""eval_model.py - do fundamentals make the price model rank better? Walk-forward by year (FUND-EARLY, 2026-12-25). OURS.

Same LightGBM, same training rows, five input sets: price (option 2's 193 + 160 library inputs), price + SEC numbers (fs_, fv_, fg_),
price + ownership (fh_, fi_), price + everything, and everything WITHOUT price (+ the RS rating). Trained on years before the
test year minus a one-year purge; every 2x-leader row kept plus 50,000 others (ours), weights undo the sampling.
Reads: AUC, AUC inside RS buckets, share of the nightly top 10 / 20 / 50 that became 2x leaders and that doubled, 126-session
return and R of each night's top 10% through honest entries; date-block bootstrap (13-week blocks) of the AUC difference.
Outputs: model_preds_<set>.parquet, model_table.csv.
Rerun: for s in price price_fs price_own all fund; do python3 -I .../eval_model.py fit $s & done; wait; python3 -I .../eval_model.py table
"""
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "edges")]
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
SETS = ["price", "price_fs", "price_own", "all", "fund"]
KEYS = ["t", "j", "date", "ticker"]
YEARS = range(2020, 2027)
LABS = ["lbl_big", "lbl_2x252"]


def price_cols():
    g = pd.read_json(LG / "opt2/feature_meta.json", typ="series").index.tolist()
    sch = pq.read_schema(LG / "opt2/events.parquet")
    have = {f.name for f in sch if str(f.type) in ("double", "float", "int64", "int32", "bool", "int8")}
    return [c for c in g if c in have]


def fit(which):
    import lightgbm as lgb
    t0 = time.time()
    b = pd.read_parquet(OUT / "base.parquet", columns=["date", "ticker", "rs"] + LABS)
    F = pd.read_parquet(OUT / "features_filed.parquet")
    fs = [c for c in F if c[:3] in ("fs_", "fv_", "fg_")]
    own = [c for c in F if c[:3] in ("fh_", "fi_")]
    P = pd.DataFrame(index=b.index)
    if which != "fund":
        pc = [c for c in price_cols() if not c.startswith(("lbl", "y_", "E"))]
        P = pd.concat([pd.read_parquet(LG / "opt2/events.parquet", columns=pc).astype("float32"), pd.read_parquet(LG / "opt2/lib.parquet").astype("float32")], axis=1)
    X = {"price": P, "price_fs": pd.concat([P, F[fs]], axis=1), "price_own": pd.concat([P, F[own]], axis=1),
         "all": pd.concat([P, F[fs + own]], axis=1), "fund": pd.concat([b[["rs"]].astype("float32"), F[fs + own]], axis=1)}[which]
    names = list(X.columns)
    X = X.to_numpy("float32")
    print(which, X.shape, round(time.time() - t0), flush=True)
    out = b[["date", "ticker"]].copy()
    imp = np.zeros(len(names))
    for lab in LABS:
        y = b[lab].to_numpy(float)
        s = np.full(len(b), np.nan)
        for Y in YEARS:
            tr = np.flatnonzero((b.date < pd.Timestamp(f"{Y - 1}-01-01")).to_numpy() & np.isfinite(y))
            rng = np.random.default_rng(Y)
            pos, neg = tr[y[tr] == 1], tr[y[tr] == 0]
            k = min(50000, len(neg))
            ix = np.concatenate([pos, rng.choice(neg, k, replace=False)])
            w = np.where(y[ix] == 1, 1.0, len(neg) / k)
            te = np.flatnonzero((b.date.dt.year == Y).to_numpy())
            m = lgb.LGBMClassifier(n_jobs=1, n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1,
                                   colsample_bytree=0.3, reg_lambda=5, verbose=-1, random_state=7).fit(X[ix], y[ix], sample_weight=w)
            s[te] = m.predict_proba(X[te])[:, 1]
            imp += m.booster_.feature_importance("gain") / 1e3
        out[lab] = s
        print(which, lab, round(time.time() - t0), flush=True)
    out.to_parquet(OUT / f"model_preds_{which}.parquet")
    pd.Series(imp, names).sort_values(ascending=False).round(1).to_csv(OUT / f"model_importance_{which}.csv")


def table():
    import eval_scan as es
    b = pd.read_parquet(OUT / "base.parquet")
    P = {k: pd.read_parquet(OUT / f"model_preds_{k}.parquet") for k in SETS if (OUT / f"model_preds_{k}.parquet").exists()}
    P["points"] = pd.DataFrame({l: b.PTS + b.LOGIT.rank(pct=True) * 1e-3 for l in LABS})
    P["blend"] = pd.DataFrame({l: P["price"][l].groupby(b.date).rank(pct=True) + P["fund"][l].groupby(b.date).rank(pct=True) for l in LABS})
    rows = []
    import common as c
    for lab in LABS:
        w = b.year.ge(2020) & b[lab].notna()
        d = b[w]
        blk = ((d.date - d.date.min()).dt.days // 91).to_numpy()
        ub = np.unique(blk)
        rng = np.random.default_rng(3)
        boots = [rng.choice(ub, len(ub)) for _ in range(200)]
        ixb = {u: np.flatnonzero(blk == u) for u in ub}
        y = d[lab].to_numpy(float)
        base = None
        for k, p in P.items():
            s = p[lab][w].to_numpy(float)
            r = dict(label=lab, inputs=k, n=len(d), base=round(y.mean() * 100, 2), auc=round(es.auc(y, s), 4))
            for nm, m in (("20_21", d.year.to_numpy() <= 2021), ("22_26", d.year.to_numpy() >= 2022)):
                r[f"auc_{nm}"] = round(es.auc(y[m], s[m]), 4)
            num = den = 0
            r5 = (d.rs // 5).to_numpy()
            for v in np.unique(r5):
                m = r5 == v
                a = es.auc(y[m], s[m])
                if np.isfinite(a):
                    num += a * y[m].sum()
                    den += y[m].sum()
            r["auc_in_rs5"] = round(num / den, 4)
            o = d.assign(_s=s).sort_values("_s", ascending=False).groupby("date")
            for n in (10, 20, 50):
                r[f"p@{n}"] = round(o.head(n)[lab].mean() * 100, 1)
            bs = np.array([es.auc(y[i], s[i]) for i in (np.concatenate([ixb[u] for u in bt]) for bt in boots[:100])])
            if base is None:
                base = bs
            r["d_auc_lo"], r["d_auc_hi"] = np.round(np.quantile(bs - base, [0.05, 0.95]), 4)
            q = b[b.year >= 2020].assign(_s=p[lab])
            top = q[q.groupby("date")._s.rank(pct=True) > 0.9]
            for en in ("pdh", "close"):
                for st in (c.MAIN, es.PL):
                    x = c.dedup(top, f"{en}_bar")
                    v = x[f"{en}_{st}"]
                    nm = f"{en}_{'own' if st == c.MAIN else 'prl'}"
                    r[nm] = round(v.mean(), 3)
                    r[nm + "_e1"], r[nm + "_e2"] = round(v[x.year <= 2021].mean(), 3), round(v[x.year >= 2022].mean(), 3)
            r["xs126_mean"], r["xs126_med"] = round(top.y_xs_qqq126.mean(), 2), round(top.y_xs_qqq126.median(), 2)
            rows.append(r)
            print(r, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "model_table.csv", index=False)


if __name__ == "__main__":
    fit(sys.argv[2]) if sys.argv[1] == "fit" else table()
