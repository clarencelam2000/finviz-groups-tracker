"""analyze_groups.py — option 3 step 2: ignition events vs controls, group-level metric families, feature scan and
walk-forward group ranking. All choices ours.

Inputs: gfeat.parquet, gevents.parquet (build_groups.py).
Writes: ign_grid.csv (every definition x every outcome vs same-date and matched controls, halves, tape),
        feat_scan_groups.csv (rank IC of every group feature vs forward group excess, by half),
        wf_groups.json (walk-forward LightGBM group ranking: rank IC, top-decile lift, calibration, by regime).
Rerun: python3 -I analyze_groups.py   (~10 min on a shared box; --skip-grid reuses ign_grid.csv, --skip-scan reuses feat_scan_groups.csv; LightGBM single-threaded because a shared box made multi-threaded fits stall)
"""
import json
import sys
import warnings

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt3")
OUTC = ["y_g_xsmed21", "y_g_xsmed63", "y_g_xsmed126", "y_g_xsq63", "y_g_xsq126", "y_g_topdec_at21", "y_g_topdec_at63",
        "y_g_topq_at63", "y_g_top10pct_fwd63", "y_g_new90_63", "y_g_new90_126", "y_g_new90sh_126", "y_g_n90_chg63",
        "y_g_nh21", "y_g_nh63", "y_g_mae63", "y_g_mfe63", "y_g_leg15x_252", "y_g_fwd252"]


def main(skip_grid=False):
    df = pd.read_parquet(OUT / "gfeat.parquet")
    df["year"] = df.date.dt.year
    df["half"] = np.where(df.year <= 2021, 1, 2)
    df["tape"] = np.where(df.mk_qqq_ab200 == 1, "up", "down")
    evcols = [c for c in df.columns if c.startswith("ev_") and df[c].sum() > 0]
    # recent-event mask per def: any event of this def in the last 126 sessions for that group (for the control)
    df = df.sort_values(["gi", "t"]).reset_index(drop=True)
    df["q63"] = pd.qcut(df.groupby("t").rk_g_ret63.rank(pct=True), 5, labels=False, duplicates="drop")
    rows = []
    for ec in ([] if skip_grid else evcols):
        recent = df.groupby("gi")[ec].transform(lambda s: s.astype(float).rolling(126, min_periods=1).max()) > 0
        ev = df[df[ec]]
        ctrl = df[~recent & df.t.isin(ev.t)]
        # matched control: same date and same 63d-return quintile
        key_ev = ev.groupby(["t", "q63"]).size()
        cm = ctrl.set_index(["t", "q63"])
        cm = cm[cm.index.isin(key_ev.index)].reset_index()
        for y in OUTC:
            e, c, m = ev[y].dropna(), ctrl[y].dropna(), cm[y].dropna()
            if len(e) < 10:
                continue
            r = dict(defn=ec[3:], outcome=y, n=len(e), ev_mean=e.mean(), ev_median=e.median(),
                     ctrl_mean=c.mean(), matched_mean=m.mean(), lift_vs_ctrl=e.mean() - c.mean(),
                     lift_vs_matched=e.mean() - m.mean(),
                     ev_pos=(e > 0).mean(), ctrl_pos=(c > 0).mean())
            for h in (1, 2):
                eh, ch = ev.loc[ev.half == h, y].dropna(), ctrl.loc[ctrl.half == h, y].dropna()
                r[f"h{h}_ev"], r[f"h{h}_lift"], r[f"h{h}_n"] = eh.mean(), eh.mean() - ch.mean(), len(eh)
            for tp in ("up", "down"):
                et, ct = ev.loc[ev.tape == tp, y].dropna(), ctrl.loc[ctrl.tape == tp, y].dropna()
                r[f"{tp}_ev"], r[f"{tp}_lift"], r[f"{tp}_n"] = et.mean(), et.mean() - ct.mean(), len(et)
            for gt in ("I", "T"):
                et, ct = ev.loc[ev.gtype == gt, y].dropna(), ctrl.loc[ctrl.gtype == gt, y].dropna()
                r[f"{gt}_lift"], r[f"{gt}_n"] = et.mean() - ct.mean(), len(et)
            yl = ev.groupby("year")[y].mean() - ctrl.groupby("year")[y].mean()
            r["years_pos"] = int((yl > 0).sum())
            r["years"] = int(yl.notna().sum())
            rows.append(r)
    G = pd.DataFrame(rows) if rows else pd.read_csv(OUT / "ign_grid.csv")
    if rows:
        G.to_csv(OUT / "ign_grid.csv", index=False)
    piv = G.pivot(index="defn", columns="outcome", values="lift_vs_matched")
    print(piv[["y_g_xsmed63", "y_g_xsmed126", "y_g_topdec_at63", "y_g_new90_126", "y_g_nh63"]].round(3).to_string())
    print(G[G.outcome == "y_g_xsmed63"][["defn", "n", "ev_mean", "ctrl_mean", "matched_mean", "h1_lift", "h2_lift", "up_lift",
                                          "down_lift", "years_pos", "years"]].round(2).to_string())

    # ---- feature scan: per-date rank IC vs forward group excess, by half (weekly dates; vectorized) ----
    feats = [c for c in df.columns if c.startswith(("g_", "m_", "rk_", "th_"))]
    wk = df[df.t % 5 == 0].copy()
    yrs = wk.groupby("t").year.first()
    scan = []
    ranks_y = {y: wk.groupby("t")[y].rank(pct=True) for y in ("y_g_xsmed21", "y_g_xsmed63", "y_g_xsmed126")}
    for fcol in ([] if "--skip-scan" in sys.argv else feats):
        rx = wk.groupby("t")[fcol].rank(pct=True)
        r = dict(feature=fcol)
        for y, ry in ranks_y.items():
            ok = rx.notna() & ry.notna()
            d = pd.DataFrame({"t": wk.t[ok], "x": rx[ok], "y": ry[ok]})
            d["xm"] = d.x - d.groupby("t").x.transform("mean")
            d["ym"] = d.y - d.groupby("t").y.transform("mean")
            gsum = d.assign(xy=d.xm * d.ym, xx=d.xm ** 2, yy=d.ym ** 2).groupby("t")[["xy", "xx", "yy"]].sum()
            ics = (gsum.xy / np.sqrt(gsum.xx * gsum.yy)).where(d.groupby("t").size() > 20)
            yr = yrs.reindex(ics.index)
            r[f"ic_{y}"] = ics.mean()
            r[f"ic_{y}_h1"] = ics[yr <= 2021].mean()
            r[f"ic_{y}_h2"] = ics[yr > 2021].mean()
            r[f"ic_{y}_pos"] = (ics > 0).mean()
        scan.append(r)
    S = pd.DataFrame(scan).sort_values("ic_y_g_xsmed63", ascending=False) if scan else pd.read_csv(OUT / "feat_scan_groups.csv")
    if scan:
        S.to_csv(OUT / "feat_scan_groups.csv", index=False)
    print(S.head(25).round(3).to_string())
    print(S.tail(10).round(3).to_string())

    # ---- walk-forward LightGBM ranking of groups per date ----
    import lightgbm as lgb
    wkf = wk.copy()
    feats2 = feats + [c for c in df.columns if c.startswith("mk_")]
    _res, preds = [], pd.Series(np.nan, index=wkf.index)
    for Y in range(2019, 2027):
        tr = (wkf.year < Y - 0) & wkf.y_g_xsmed63.notna() & (wkf.t < wkf.loc[wkf.year == Y, "t"].min() - 63 if (wkf.year == Y).any() else True)
        te = (wkf.year == Y)
        if te.sum() == 0:
            continue
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=60, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1, n_jobs=1)
        m.fit(wkf.loc[tr, feats2], wkf.loc[tr, "y_g_xsmed63"].clip(-60, 60))  # clip only the training target (ours)
        preds[te] = m.predict(wkf.loc[te, feats2])
        print("wf year", Y, int(tr.sum()), int(te.sum()), flush=True)
    wkf["pred"] = preds
    ev = wkf[wkf.pred.notna() & wkf.y_g_xsmed63.notna()]
    def per_date(d):
        if len(d) < 20:
            return pd.Series(dict(ic=np.nan))
        top = d.pred >= d.pred.quantile(0.9)
        return pd.Series(dict(ic=spearmanr(d.pred, d.y_g_xsmed63)[0], top_xs=d.loc[top, "y_g_xsmed63"].mean(),
                              top_hit=d.loc[top, "y_g_topdec_at63"].mean(), base_hit=d.y_g_topdec_at63.mean(),
                              top_new90=d.loc[top, "y_g_new90_126"].mean(), base_new90=d.y_g_new90_126.mean(),
                              mom_top_xs=d.loc[d.rk_g_ret63 >= 0.9, "y_g_xsmed63"].mean(),
                              tape=d.tape.iloc[0], year=d.year.iloc[0]))
    P = ev.groupby("t").apply(per_date).dropna(subset=["ic"])
    for c in ("ic", "top_xs", "top_hit", "base_hit", "top_new90", "base_new90", "mom_top_xs"):
        P[c] = P[c].astype(float)
    cal = ev.assign(dq=pd.qcut(ev.groupby("t").pred.rank(pct=True), 10, labels=False, duplicates="drop")).groupby("dq").agg(
        pred=("pred", "mean"), actual=("y_g_xsmed63", "mean"), hit=("y_g_topdec_at63", "mean"), n=("pred", "size"))
    out = dict(all=dict(dates=len(P), ic=P.ic.mean(), ic_pos=(P.ic > 0).mean(), top_xs=P.top_xs.mean(),
                        mom_top_xs=P.mom_top_xs.mean(), top_hit=P.top_hit.mean(), base_hit=P.base_hit.mean(),
                        lift_hit=P.top_hit.mean() / P.base_hit.mean(), top_new90=P.top_new90.mean(), base_new90=P.base_new90.mean()),
               by_year=P.groupby("year")[["ic", "top_xs", "mom_top_xs", "top_hit"]].mean().reset_index().to_dict("records"),
               by_tape=P.groupby("tape")[["ic", "top_xs", "mom_top_xs", "top_hit", "base_hit"]].mean().reset_index().to_dict("records"),
               calibration=cal.reset_index().to_dict("records"))
    m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=60, subsample=0.8,
                          subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1, importance_type="gain", n_jobs=1)
    ok = wkf.y_g_xsmed63.notna()
    m.fit(wkf.loc[ok, feats2], wkf.loc[ok, "y_g_xsmed63"].clip(-60, 60))
    out["top_importance"] = {k: float(v) for k, v in pd.Series(m.feature_importances_, index=feats2).sort_values(ascending=False).head(20).items()}
    out["n_features"] = len(feats2)
    json.dump(out, open(OUT / "wf_groups.json", "w"), indent=1, default=float)
    wkf[["t", "gi", "group", "date", "pred"]].to_parquet(OUT / "wf_group_preds.parquet")
    print(json.dumps(out["all"], default=float, indent=1))
    print(pd.DataFrame(out["by_tape"]).round(3).to_string())
    print(pd.DataFrame(out["by_year"]).round(3).to_string())
    print(cal.round(3).to_string())


if __name__ == "__main__":
    main(skip_grid="--skip-grid" in sys.argv)
