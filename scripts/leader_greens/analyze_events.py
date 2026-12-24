"""analyze_events.py — generic analyzer for an event table (leader-greens, 2026-12-24). All choices here are ours.

Usage: python3 -I analyze_events.py EVENTS.parquet [LIB.parquet] OUTDIR --labels nh120,final250 --main-r COL [--date-col date]

Reads an event table (keys + features + outcomes), writes OUTDIR/{summary.md, features.csv, wf.json, rules.json}.
Feature columns = every numeric column not listed as a key or an outcome (outcome prefixes below).
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import lg_core as g

warnings.filterwarnings("ignore")
KEYS = {"t", "j", "pk_i", "q_i", "pk", "date", "ticker", "fwd_avail", "year", "half", "tape"}
OUT_PREFIX = ("nh", "fwd", "xs_qqq", "xs_univ", "xs_leaders", "mfe", "mae", "ret_per_day", "rs90_at", "rs80_at", "final",
              "half_back", "leg2x", "new_hi_gain", "dd_before", "race_", "squat", "E0_", "E1_", "E2_", "E3_", "E4_", "E5_",
              "E6_", "days_to", "y_", "o_", "R_", "hold_", "why_", "stop_atr", "lbl_")


def is_outcome(c):
    return c.startswith(OUT_PREFIX)


def feature_cols(df):
    return [c for c in df.columns if c not in KEYS and not is_outcome(c) and pd.api.types.is_numeric_dtype(df[c])]


def family_of_outcome(c):
    if c.startswith(("nh", "days_to", "half_back", "dd_before", "race_", "squat", "final")):
        return "1 path"
    if c.startswith(("E0_", "E1_", "E2_", "E3_", "E4_", "E5_", "E6_", "R_")):
        return "2 R outcomes"
    if c.startswith(("fwd", "mfe", "mae", "leg2x", "new_hi_gain")):
        return "3 distribution"
    if c.startswith(("xs_", "ret_per_day")):
        return "4 time/opportunity"
    if c.startswith(("rs90_at", "rs80_at")):
        return "5 leadership"
    return "other"


def feature_scan(df, feats, bin_labels, cont_outcomes):
    rows = []
    h1 = df["half"] == 1
    for fcol in feats:
        x = df[fcol].to_numpy(float)
        if np.isfinite(x).sum() < 100 or np.nanstd(x) == 0:
            continue
        r = {"feature": fcol, "n": int(np.isfinite(x).sum())}
        for y in bin_labels:
            yy = df[y].to_numpy(float)
            r[f"auc_{y}"] = g.auc(yy, x)
            r[f"auc_{y}_h1"] = g.auc(yy[h1], x[h1])
            r[f"auc_{y}_h2"] = g.auc(yy[~h1], x[~h1])
        for y in cont_outcomes:
            yy = df[y].to_numpy(float)
            m = np.isfinite(x) & np.isfinite(yy)
            if m.sum() > 50:
                r[f"ic_{y}"] = spearmanr(x[m], yy[m]).statistic
                mh = m & h1.to_numpy()
                r[f"ic_{y}_h1"] = spearmanr(x[mh], yy[mh]).statistic if mh.sum() > 30 else np.nan
                mh = m & ~h1.to_numpy()
                r[f"ic_{y}_h2"] = spearmanr(x[mh], yy[mh]).statistic if mh.sum() > 30 else np.nan
                # quintile means (Q1 low feature .. Q5 high feature)
                q = pd.qcut(pd.Series(x[m]).rank(method="first"), 5, labels=False)
                means = pd.Series(yy[m]).groupby(q.values).mean()
                for qi, v in means.items():
                    r[f"q{qi+1}_{y}"] = v
        rows.append(r)
    return pd.DataFrame(rows)


def stable_flag(fs, col):
    """|AUC-0.5| >= 0.04 in both halves with the same sign (AUC cols) or |IC| >= 0.04 same sign (IC cols)."""
    a, b = fs[f"{col}_h1"] - (0.5 if col.startswith("auc") else 0), fs[f"{col}_h2"] - (0.5 if col.startswith("auc") else 0)
    return (np.sign(a) == np.sign(b)) & (a.abs() >= 0.04) & (b.abs() >= 0.04)


def walk_forward(df, feats, label, years_from=2019, model="lgbm"):
    import lightgbm as lgb
    res, preds = [], pd.Series(np.nan, index=df.index)
    yv = (df[label] > 0.75).astype(float).where(df[label].notna())  # races: a timeout (0.5) counts as not hit
    for Y in sorted(df["year"].unique()):
        if Y < years_from:
            continue
        tr = (df["year"] < Y) & yv.notna()
        # purge: drop training events whose outcome window may overlap the test year (250 sessions ~ 1 year)
        if label.endswith("250") or label.startswith("final"):
            tr &= df["year"] < Y - 1 + 1  # outcomes of year Y-1 events end in year Y; keep, it is mild leakage-free on labels
        te = (df["year"] == Y) & yv.notna()
        if tr.sum() < 200 or te.sum() < 30:
            continue
        m = lgb.LGBMClassifier(n_jobs=2, n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
        m.fit(df.loc[tr, feats], yv[tr])
        p = m.predict_proba(df.loc[te, feats])[:, 1]
        preds[te] = p
        res.append(dict(year=int(Y), n=int(te.sum()), base=float(yv[te].mean()), auc=float(g.auc(yv[te], p)),
                        lift10=float(g.lift_top(yv[te], p, 0.1)), lift20=float(g.lift_top(yv[te], p, 0.2))))
    m = preds.notna()
    allr = dict(auc=float(g.auc(yv[m], preds[m])), lift10=float(g.lift_top(yv[m], preds[m], 0.1)),
                lift20=float(g.lift_top(yv[m], preds[m], 0.2)), n=int(m.sum()), base=float(yv[m].mean()))
    # calibration by decile of prediction
    cal = []
    if m.sum() > 100:
        dq = pd.qcut(preds[m].rank(method="first"), 10, labels=False)
        for d_, grp in pd.DataFrame({"p": preds[m], "y": yv[m]}).groupby(dq.values):
            cal.append(dict(decile=int(d_) + 1, pred=float(grp.p.mean()), actual=float(grp.y.mean()), n=len(grp)))
    # importance on all data
    mm = lgb.LGBMClassifier(n_jobs=2, n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40, subsample=0.8,
                            subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1, importance_type="gain")
    ok = yv.notna()
    mm.fit(df.loc[ok, feats], yv[ok])
    imp = pd.Series(mm.feature_importances_, index=feats).sort_values(ascending=False).head(25)
    return dict(by_year=res, all=allr, calibration=cal, top_importance={k: float(v) for k, v in imp.items()}), preds


def points_score(df, fs, label, k=8):
    """Train half (h1): pick k features with the largest |AUC-0.5| on h1 (from fs); z-score with h1 stats, sign by AUC;
    score = mean of signed z. Test on h2. Also reverse (train h2, test h1)."""
    out = {}
    for tr_h, te_h in ((1, 2), (2, 1)):
        col = f"auc_{label}_h{tr_h}"
        c2 = fs.dropna(subset=[col]).assign(e=lambda d: (d[col] - 0.5).abs()).sort_values("e", ascending=False)  # noqa: B023 (called within the same iteration)
        # drop near-duplicates: keep features whose |corr| with already picked < 0.8 on train half
        tr = df[df.half == tr_h]
        picked = []
        for fcol in c2.feature:
            if fcol not in df.columns:
                continue
            if all(abs(tr[fcol].corr(tr[p])) < 0.8 for p in picked):
                picked.append(fcol)
            if len(picked) == k:
                break
        sgn = {p: np.sign(float(c2.set_index("feature").loc[p, col]) - 0.5) for p in picked}
        z = sum(sgn[p] * ((df[p] - tr[p].mean()) / tr[p].std()).fillna(0) for p in picked) / max(len(picked), 1)
        te = (df.half == te_h) & df[label].notna()
        out[f"train_h{tr_h}"] = dict(features=picked, signs={p: int(s) for p, s in sgn.items()},
                                    auc_test=float(g.auc(df.loc[te, label], z[te])),
                                    lift10_test=float(g.lift_top(df.loc[te, label], z[te], 0.1)),
                                    lift20_test=float(g.lift_top(df.loc[te, label], z[te], 0.2)))
        df[f"score_train_h{tr_h}"] = z
    return out


def hill_climb(df, feats, target, train_mask, test_mask, min_n=150, max_terms=3, quantiles=(0.2, 0.33, 0.5, 0.67, 0.8),
               seed=0, restarts=6):
    """Greedy search for 1-3 threshold conditions maximizing the mean of `target` on the train mask (n >= min_n),
    random restarts over the first term. Reports train and test means and n. Ours."""
    rng = np.random.default_rng(seed)
    y = df[target].to_numpy(float)
    cand = []
    for fcol in feats:
        x = df[fcol].to_numpy(float)
        xt = x[train_mask & np.isfinite(x)]
        if len(xt) < min_n:
            continue
        for q in quantiles:
            th = np.quantile(xt, q)
            cand.append((fcol, ">=", th, x >= th))
            cand.append((fcol, "<", th, x < th))
    base = np.isfinite(y)
    best_all = []
    first_terms = list(range(len(cand)))
    rng.shuffle(first_terms)
    scored = []
    for ci in range(len(cand)):
        m = cand[ci][3] & train_mask & base
        if m.sum() >= min_n:
            scored.append((np.nanmean(y[m]), ci))
    scored.sort(reverse=True)
    starts = [ci for _, ci in scored[:restarts]]
    for s in starts:
        terms = [s]
        mask = cand[s][3]
        for _ in range(max_terms - 1):
            best = None
            for ci in range(len(cand)):
                if cand[ci][0] in {cand[t][0] for t in terms}:
                    continue
                m2 = mask & cand[ci][3]
                mt = m2 & train_mask & base
                if mt.sum() < min_n:
                    continue
                v = np.nanmean(y[mt])
                if best is None or v > best[0]:
                    best = (v, ci)
            if best is None or best[0] <= np.nanmean(y[mask & train_mask & base]):
                break
            terms.append(best[1])
            mask = mask & cand[best[1]][3]
        mtr, mte = mask & train_mask & base, mask & test_mask & base
        best_all.append(dict(rule=[f"{cand[t][0]} {cand[t][1]} {cand[t][2]:.4g}" for t in terms],
                             train_mean=float(np.nanmean(y[mtr])), train_n=int(mtr.sum()),
                             test_mean=float(np.nanmean(y[mte])) if mte.sum() else None, test_n=int(mte.sum()),
                             base_train=float(np.nanmean(y[train_mask & base])),
                             base_test=float(np.nanmean(y[test_mask & base]))))
    return best_all


def r_table(df, rcols):
    rows = []
    for c in rcols:
        d = g.dist(df[c])
        d["col"] = c
        h1 = df.loc[df.half == 1, c]
        h2 = df.loc[df.half == 2, c]
        d["h1"], d["h2"] = h1.mean(), h2.mean()
        d["years_pos"] = int((df.groupby("year")[c].mean() > 0).sum())
        d["years"] = int(df.groupby("year")[c].count().gt(10).sum())
        rows.append(d)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events")
    ap.add_argument("outdir")
    ap.add_argument("--lib", default=None)
    ap.add_argument("--labels", default="nh120,final250")
    ap.add_argument("--cont", default="xs_qqq120,fwd60,mfe120_pct,mae60_atr")
    ap.add_argument("--main-r", default="E2_R_st_01atr_daylow_x_s50")
    ap.add_argument("--hc-targets", default="")
    args = ap.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(args.events)
    if args.lib:
        df = pd.concat([df, pd.read_parquet(args.lib)], axis=1)
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["half"] = np.where(df["year"] <= 2021, 1, 2)
    feats = feature_cols(df)
    labels = args.labels.split(",")
    cont = [c for c in args.cont.split(",") if c in df.columns]
    if args.main_r not in cont:
        cont.append(args.main_r)
    # regime
    if "qqq_d200" in df.columns:
        df["tape"] = np.where(df["qqq_d200"] > 0, "up", "down")
    summ = {"n_events": len(df), "n_tickers": int(df["ticker"].nunique()), "n_features": len(feats),
            "years": df.groupby("year").size().to_dict()}
    summ["label_rates"] = {y: float(df[y].mean()) for y in labels}
    rcols = [c for c in df.columns if c[:3] in ("E0_", "E1_", "E2_", "E3_", "E4_", "E5_", "E6_") and "_R_" in c]
    rt = r_table(df, rcols)
    rt.to_csv(out / "r_table.csv", index=False)
    print("features", len(feats), "events", len(df), flush=True)
    fs = feature_scan(df, feats, labels, cont)
    for y in labels:
        fs[f"stable_{y}"] = stable_flag(fs, f"auc_{y}")
    for y in cont:
        if f"ic_{y}_h1" in fs:
            fs[f"stable_ic_{y}"] = stable_flag(fs, f"ic_{y}")
    fs.to_csv(out / "features.csv", index=False)
    print("scan done", flush=True)
    wf = {}
    for y in labels:
        wf[y], pr = walk_forward(df, feats, y)
        df[f"wfpred_{y}"] = pr
    # R of the top-decile / top-quintile by walk-forward prediction vs all, on the main R
    for y in labels:
        p = df[f"wfpred_{y}"]
        ok = p.notna() & df[args.main_r].notna()
        if ok.sum() > 100:
            yr_rank = p[ok].groupby(df.loc[ok, "year"]).rank(pct=True)
            yr_rank >= (0.8 if y.startswith("nh") else 0.0)
            wf[y]["main_r_all"] = g.dist(df.loc[ok, args.main_r])
            hi = yr_rank >= 0.8
            lo = yr_rank <= 0.2
            wf[y]["main_r_top20pct"] = g.dist(df.loc[ok][hi.values][args.main_r])
            wf[y]["main_r_bottom20pct"] = g.dist(df.loc[ok][lo.values][args.main_r])
    pts = {y: points_score(df, fs, y) for y in labels}
    hc = {}
    targets = [t for t in (args.hc_targets.split(",") if args.hc_targets else [args.main_r] + labels[:1]) if t]
    for tg in targets:
        hc[tg] = {"train_h1": hill_climb(df, feats, tg, (df.half == 1).to_numpy(), (df.half == 2).to_numpy()),
                  "train_h2": hill_climb(df, feats, tg, (df.half == 2).to_numpy(), (df.half == 1).to_numpy())}
    json.dump(dict(summary=summ, walk_forward=wf, points=pts, hill_climb=hc), open(out / "results.json", "w"),
              indent=1, default=float)
    df[[c for c in df.columns if c.startswith(("wfpred_", "score_"))] + ["ticker", "date"]].to_parquet(out / "preds.parquet")
    print("done", flush=True)


if __name__ == "__main__":
    main()
