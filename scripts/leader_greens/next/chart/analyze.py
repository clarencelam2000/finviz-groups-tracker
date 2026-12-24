"""analyze.py — compare chart readers vs hand-feature LightGBM on the same walk-forward test rows (ours).

Inputs: out/preds_<variant>_s<seed>.parquet (chart_model.py), out/hand_*.parquet (hand_models.py), data/*.
Outputs: out/res_*.csv / out/results.json (every metric family), printed summary.
Rerun: python3 -I analyze.py            (add --cached to reuse out/generic_scored.parquet: blends + stacks, ~15 min to redo)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/analyze.py ...`; data is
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
import sys, json, glob, re
sys.path.insert(0, str(CODE))
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
from scipy.stats import spearmanr
import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

ROOT = Path(f"{LG}/next/chart")
O = ROOT / "out"
HEADS = ["y_nh60", "y_race", "y_rs90_at63", "y_rank60"]
RES = {}


def load_chart():
    P = {}
    for f in sorted(glob.glob(str(O / "preds_*_s*.parquet"))):
        v, s = re.match(r".*preds_(\w+?)_s(\d+)\.parquet", f).groups()
        P.setdefault(v, {})[int(s)] = pd.read_parquet(f)
    return P


def ens(P, v, st):
    """mean over seeds of each head for set st; also returns the per-seed frames."""
    fr = []
    for s, d in P[v].items():
        x = d[d.set == st].set_index("i").sort_index()
        fr.append(x)
    common = fr[0].index
    for x in fr[1:]:
        common = common.intersection(x.index)
    m = sum(x.loc[common, [f"p_{h}" for h in HEADS]] for x in fr) / len(fr)
    m["year"] = fr[0].loc[common, "year"]
    return m, [x.loc[common] for x in fr]


def prank(s, by):
    return s.groupby(by).rank(pct=True)


def prec_at_k(y, s, date, k=10):
    d = pd.DataFrame({"y": y, "s": s, "d": date}).dropna()
    top = d.sort_values("s", ascending=False).groupby("d").head(k)
    return top.y.mean()


def date_ic(a, b, date):
    d = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float), "d": np.asarray(date)}).dropna()
    if len(d) < 20:
        return np.nan, np.nan
    ics = d.groupby("d").apply(lambda x: spearmanr(x.a, x.b)[0] if len(x) > 10 else np.nan, include_groups=False).dropna()
    return float(ics.mean()), float(ics.mean() / ics.std() * np.sqrt(len(ics))) if len(ics) > 2 else np.nan


def brier(y, p):
    m = np.isfinite(y) & np.isfinite(p)
    return float(np.mean((p[m] - y[m]) ** 2)) if m.sum() else np.nan


def rank_block(y, scores, date, prob_cols=()):
    rows = []
    for nm, s in scores.items():
        r = dict(score=nm, auc=g.auc(y, s), lift10=g.lift_top(y, s, 0.1), p_at10=prec_at_k(y, s, date, 10),
                 brier=brier(np.asarray(y, float), np.asarray(s, float)) if nm in prob_cols else np.nan)
        rows.append(r)
    return pd.DataFrame(rows)


def qtab(df, score, by, rcol, cols_extra=()):
    """per-`by` quintile of score; dedupe trades by (j, UR_k) inside each quintile."""
    d = df[[score, by, rcol, "j", "kk"] + list(cols_extra)].dropna(subset=[score])
    d["q"] = d.groupby(by)[score].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1 if len(x) >= 5 else np.nan)
    return d


def main():
    P = load_chart()
    print("chart variants:", {k: sorted(v) for k, v in P.items()})
    mg = pd.read_parquet(ROOT / "data/meta_generic.parquet")
    hg = pd.read_parquet(O / "hand_generic.parquet").set_index("i")
    Xg = pd.read_parquet(ROOT / "data/feat_generic.parquet")
    variants = list(P)
    G = mg.copy()
    G["year"] = pd.to_datetime(G.date).dt.year
    G["kk"] = G["UR_k"]
    for v in variants:
        m, seeds = ens(P, v, "generic")
        for h in HEADS:
            G.loc[m.index, f"{v}_{h}"] = m[f"p_{h}"]
        RES.setdefault("seeds", {})[v] = len(seeds)
        for si, x in enumerate(seeds):
            for h in HEADS:
                G.loc[x.index, f"{v}#s{si}_{h}"] = x[f"p_{h}"]
    for c in hg.columns:
        if c != "year":
            G[c] = hg[c]
    T = G[G.year >= 2020].copy()
    cached = O / "generic_scored.parquet"
    if "--cached" in sys.argv and cached.exists():
        Tc = pd.read_parquet(cached)
        keep = [c for c in Tc.columns if c.startswith(("stack_", "stackbase_"))]
        T = T.join(Tc[keep])  # chart columns fresh (all seeds now on disk); stacks from the cached run
    main_v = "img120" if "img120" in variants else variants[0]
    # blends (per-date rank average, 50/50) and stack later
    for h in HEADS:
        T[f"blend_{h}"] = (prank(T[f"{main_v}_{h}"], T.date) + prank(T[f"hfull_{h}"], T.date)) / 2
        if "seq120" in variants:
            T[f"blendseq_{h}"] = (prank(T[f"seq120_{h}"], T.date) + prank(T[f"hfull_{h}"], T.date)) / 2
    # stacked: hand features + chart score, trained on OOS rows of earlier test years (Y >= 2022), vs hand-only same rows
    feats = list(Xg.columns)  # noqa: F841 (repo lint; kept as run)
    for h in HEADS if "--cached" not in sys.argv else []:
        if h not in ("y_nh60", "y_rank60"):
            T[f"stack_{h}"] = np.nan; T[f"stackbase_{h}"] = np.nan
            continue
        for nm, extra in (("stack", [f"{main_v}_{h}"]), ("stackbase", [])):
            col = pd.Series(np.nan, index=T.index)
            for Y, Y2 in ((2022, 2023), (2024, 2025), (2026, 2026)):
                tY = T.t[T.year == Y].min()
                tr = T.index[(T.t <= tY - 63) & T[h].notna()]
                te = T.index[(T.year >= Y) & (T.year <= Y2)]
                Xtr = pd.concat([Xg.loc[tr], T.loc[tr, extra]], axis=1)
                Xte = pd.concat([Xg.loc[te], T.loc[te, extra]], axis=1)
                prm = dict(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, max_bin=63,
                           subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
                if h == "y_rank60":
                    mdl = lgb.LGBMRegressor(**prm).fit(Xtr, T.loc[tr, h]); col[te] = mdl.predict(Xte)
                else:
                    mdl = lgb.LGBMClassifier(**prm).fit(Xtr, T.loc[tr, h]); col[te] = mdl.predict_proba(Xte)[:, 1]
            T[f"{nm}_{h}"] = col
    if "--cached" not in sys.argv:
        T.to_parquet(O / "generic_scored.parquet")

    # ---------- family 7 ranking: generic ----------
    out = []
    for h in HEADS:
        y = T[h].to_numpy(float)
        if h == "y_rank60":
            yb = (T[h] >= 0.8).astype(float).where(T[h].notna()).to_numpy()  # top quintile of 60d return (ours)
        else:
            yb = y
        sc = {f"{v}": T[f"{v}_{h}"] for v in variants}
        for v in variants:
            for si in range(RES["seeds"][v]):
                sc[f"{v}#s{si}"] = T[f"{v}#s{si}_{h}"]
        sc.update({"hand_full": T[f"hfull_{h}"], "hand_cap20k": T[f"hcap_{h}"], "blend50": T[f"blend_{h}"]})
        if "seq120" in variants:
            sc["blend_seq50"] = T[f"blendseq_{h}"]
        probs = set(variants) | {f"{v}#s{si}" for v in variants for si in range(RES["seeds"][v])} | {"hand_full", "hand_cap20k"}
        if h == "y_rank60":
            probs = set()
        b = rank_block(yb, sc, T.date, probs)
        b["label"] = h + (" (top quintile)" if h == "y_rank60" else "")
        b["n"] = int(np.isfinite(yb).sum()); b["base"] = float(np.nanmean(yb))
        # IC with the continuous label
        b["ic_date"] = [date_ic(s, T[h], T.date)[0] for s in sc.values()]
        # stacked on 2022+ only
        m22 = (T.year >= 2022).to_numpy()
        for nm in ("stack", "stackbase", f"{main_v}", "hfull"):
            cn = f"{nm}_{h}" if nm != main_v else f"{main_v}_{h}"
            s = T[cn].to_numpy()
            out.append(dict(label=h, score=f"[2022+] {nm}", auc=g.auc(yb[m22], s[m22]), lift10=g.lift_top(yb[m22], s[m22], 0.1),
                            p_at10=prec_at_k(yb[m22], s[m22], T.date[m22]), ic_date=date_ic(s[m22], T[h][m22], T.date[m22])[0],
                            n=int(np.isfinite(yb[m22]).sum()), base=float(np.nanmean(yb[m22]))))
        out += b.to_dict("records")
    rk = pd.DataFrame(out)
    rk.to_csv(O / "res_rank_generic.csv", index=False)
    print(rk.round(4).to_string())

    # per-year AUC
    yrs = []
    for h in ["y_nh60", "y_race", "y_rs90_at63"]:
        for Y, d in T.groupby("year"):
            r = dict(label=h, year=Y, n=int(d[h].notna().sum()))
            for v in variants + ["hfull", "blend"]:
                r[v] = g.auc(d[h], d[f"{v}_{h}"])
            yrs.append(r)
    for Y, d in T.groupby("year"):
        r = dict(label="ic_rank60", year=Y, n=int(d["y_rank60"].notna().sum()))
        for v in variants + ["hfull", "blend"]:
            r[v] = date_ic(d[f"{v}_y_rank60"], d["y_rank60"], d.date)[0]
        yrs.append(r)
    pd.DataFrame(yrs).to_csv(O / "res_rank_generic_years.csv", index=False)
    print(pd.DataFrame(yrs).round(3).to_string())

    # chart vs hand correlation (does it see something different?)
    cor = []
    for h in HEADS:
        for v in variants:
            cor.append(dict(head=h, chart=v, rho_vs_hand=date_ic(T[f"{v}_{h}"], T[f"hfull_{h}"], T.date)[0],
                            rho_vs_img120=date_ic(T[f"{v}_{h}"], T[f"{main_v}_{h}"], T.date)[0]))
        for v in variants:
            ss = [c for c in T.columns if c.startswith(f"{v}#s") and c.endswith(h)]
            if len(ss) > 1:
                cor.append(dict(head=h, chart=f"{v} seed-vs-seed", rho_vs_hand=date_ic(T[ss[0]], T[ss[1]], T.date)[0]))
    pd.DataFrame(cor).to_csv(O / "res_corr.csv", index=False)
    print(pd.DataFrame(cor).round(3).to_string())

    # ---------- families 1-6 through quintiles: generic ----------
    R = "UR_R_st_01atr_daylow_x_s50"
    fam = []
    qdist = {}
    for nm in [f"{v}_y_rank60" for v in variants] + [f"{main_v}_y_nh60", "hfull_y_rank60", "hfull_y_nh60", "blend_y_rank60", "blend_y_nh60"]:
        d = T[[nm, "date", "year", "j", "kk", R, "UR_stop_atr_main", "y_nh60", "y_race", "y_fwd60", "y_xs_qqq60", "y_rs90_at63"]
              + [c for c in T.columns if c.startswith("UR_R_") and c.endswith("x_s50")] + ["UR_R_st_01atr_daylow_x_e21", "UR_R_st_01atr_daylow_x_tr3", "UR_R_st_01atr_daylow_x_t60", "UR_R_st_01atr_daylow_x_s50_be1"]].copy()
        d = d.loc[:, ~d.columns.duplicated()]
        d["q"] = d.groupby("date")[nm].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
        for q, dq in d.groupby("q"):
            tr = dq.dropna(subset=[R]).drop_duplicates(["j", "kk"])
            ds = g.dist(tr[R])
            row = dict(score=nm, q=int(q), rows=len(dq), nh60=dq.y_nh60.mean(), race=dq.y_race.mean(), fwd60_med=dq.y_fwd60.median(),
                       xs_qqq60_med=dq.y_xs_qqq60.median(), rs90_at63=dq.y_rs90_at63.mean(), trades=ds["n"], R=ds.get("mean"),
                       R_med=ds.get("median"), win=ds.get("win"), share5r=ds.get("share_5r"),
                       R_h1=tr[tr.year <= 2021][R].mean(), R_h2=tr[tr.year >= 2022][R].mean(),
                       R_st01=tr[tr.UR_stop_atr_main >= 0.1][R].mean())
            for c in [c for c in tr.columns if c.startswith("UR_R_") and c != R]:
                row[c.replace("UR_R_", "R_")] = tr[c].mean()
            fam.append(row)
            if q in (1, 5):
                qdist[f"{nm} Q{q}"] = ds
        # per year Q5 - Q1
        for Y, dy in d.groupby("year"):
            t5 = dy[dy.q == 5].dropna(subset=[R]).drop_duplicates(["j", "kk"])[R]
            t1 = dy[dy.q == 1].dropna(subset=[R]).drop_duplicates(["j", "kk"])[R]
            fam.append(dict(score=nm, q=f"y{Y}", R_q5=t5.mean(), R_q1=t1.mean(), n5=len(t5), n1=len(t1)))
    fm = pd.DataFrame(fam)
    fm.to_csv(O / "res_quintiles_generic.csv", index=False)
    json.dump({k: {a: (float(b) if b is not None else None) for a, b in v.items()} for k, v in qdist.items()}, open(O / "res_dist_generic.json", "w"), indent=1)
    print(fm[fm.q.isin([1, 2, 3, 4, 5])][["score", "q", "rows", "nh60", "race", "fwd60_med", "rs90_at63", "trades", "R", "R_med", "win", "share5r", "R_h1", "R_h2", "R_st01"]].round(3).to_string())
    print(fm[fm.q.astype(str).str.startswith("y")][["score", "q", "R_q5", "R_q1", "n5", "n1"]].round(3).to_string())

    # ---------- events ----------
    for evn, src in (("ev15", "events_15b"), ("ev10", "events_10b")):
        E = pd.read_parquet(f"{LG}/opt1/{src}.parquet")
        E["good250"] = 1 - E["final250"]
        E["year"] = pd.to_datetime(E.date).dt.year
        he = pd.read_parquet(O / f"hand_{evn}.parquet").set_index("i")
        for c in he.columns:
            if c != "year":
                E[c] = he[c]
        E["greens4"] = ((E.d_s200_pct > 10).astype(int) + (E.ret126 >= 30) + (E.vol_ratio < 2) + (E.g_peer_med_rs >= 75))
        for v in variants:
            m, _ = ens(P, v, evn)
            for h in HEADS:
                E.loc[m.index, f"{v}_{h}"] = m[f"p_{h}"]
        Ev = E[E.year >= 2020].copy()
        labs = ["nh60", "nh120", "good250", "leg2x_250", "rs90_at63"]
        # stack: event features + chart score, trained on OOS chart years (2020..Y-1), Y >= 2022; vs same-rows hand only
        efeats = pd.read_csv(O / f"hand_{evn}_features.csv").iloc[:, 0].tolist()
        for lab, hz in dict(nh60=60, nh120=120, good250=250).items():
            for nm, extra in (("stack", [f"{main_v}_y_rank60", f"{main_v}_y_nh60"]), ("stackbase", [])):
                col = pd.Series(np.nan, index=Ev.index)
                for Y in range(2022, 2027):
                    tY = Ev.t[Ev.year == Y].min()
                    tr = Ev.index[(Ev.t <= tY - hz) & Ev[lab].notna()]
                    te = Ev.index[Ev.year == Y]
                    if len(tr) < 200:
                        continue
                    mdl = lgb.LGBMClassifier(n_jobs=2, n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40,
                                             subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
                    mdl.fit(Ev.loc[tr, efeats + extra], Ev.loc[tr, lab])
                    col[te] = mdl.predict_proba(Ev.loc[te, efeats + extra])[:, 1]
                Ev[f"{nm}_{lab}"] = col
        rows = []
        for lab in labs:
            y = Ev[lab].to_numpy(float)
            sc = {v + ":" + h: Ev[f"{v}_{h}"] for v in variants for h in ("y_nh60", "y_rank60")}
            sc["hand_event:" + lab] = Ev[f"hev_{lab}"]
            sc["greens4"] = Ev.greens4 + 1e-6 * np.random.default_rng(0).random(len(Ev))
            sc["blend50(img120 rank60 + hand)"] = (Ev[f"{main_v}_y_rank60"].groupby(Ev.year).rank(pct=True) + Ev[f"hev_{lab}"].groupby(Ev.year).rank(pct=True)) / 2
            for nm, s in sc.items():
                rows.append(dict(set=evn, label=lab, score=nm, n=int(np.isfinite(y).sum()), base=float(np.nanmean(y)), auc=g.auc(y, s),
                                 lift10=g.lift_top(y, s, 0.1), lift20=g.lift_top(y, s, 0.2),
                                 brier=brier(y, s.to_numpy(float)) if nm.startswith("hand") else np.nan))
            if f"stack_{lab}" in Ev:
                m22 = (Ev.year >= 2022).to_numpy()
                for nm in ("stack", "stackbase"):
                    s = Ev[f"{nm}_{lab}"].to_numpy()
                    rows.append(dict(set=evn, label=lab, score=f"[2022+] {nm}", n=int(np.isfinite(y[m22]).sum()), auc=g.auc(y[m22], s[m22]),
                                     lift10=g.lift_top(y[m22], s[m22], 0.1), lift20=g.lift_top(y[m22], s[m22], 0.2)))
                s = Ev[f"{main_v}_y_rank60"].to_numpy()
                rows.append(dict(set=evn, label=lab, score=f"[2022+] {main_v}:y_rank60", n=int(np.isfinite(y[m22]).sum()), auc=g.auc(y[m22], s[m22])))
        er = pd.DataFrame(rows)
        er.to_csv(O / f"res_rank_{evn}.csv", index=False)
        print(er.round(3).to_string())
        # R through E5 by per-year quintile
        RE = "E5_R_st_01atr_daylow_x_s50"
        qr = []
        for nm in [f"{v}_y_rank60" for v in variants] + [f"{main_v}_y_nh60", "hev_nh120", "hev_good250", "greens4"]:
            d = Ev.dropna(subset=[nm]).copy()
            d["q"] = d.groupby("year")[nm].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
            for q, dq in d.groupby("q"):
                ds = g.dist(dq[RE])
                qr.append(dict(set=evn, score=nm, q=int(q), n=ds["n"], R=ds.get("mean"), R_med=ds.get("median"), win=ds.get("win"),
                               share5r=ds.get("share_5r"), R_h1=dq[dq.year <= 2021][RE].mean(), R_h2=dq[dq.year >= 2022][RE].mean(),
                               nh120=dq.nh120.mean(), good250=dq.good250.mean(), leg2x=dq.leg2x_250.mean(), xs_qqq120_med=dq.xs_qqq120.median() if "xs_qqq120" in dq else np.nan))
        qr = pd.DataFrame(qr)
        qr.to_csv(O / f"res_quintiles_{evn}.csv", index=False)
        print(qr.round(3).to_string())
        # inside green-flag strata: does the chart add within greens4 levels?
        st = []
        for k, d in Ev.groupby("greens4"):
            for lab in ("nh120", "good250"):
                st.append(dict(set=evn, greens4=int(k), label=lab, n=int(d[lab].notna().sum()), base=d[lab].mean(),
                               auc_chart=g.auc(d[lab], d[f"{main_v}_y_rank60"]), auc_hand=g.auc(d[lab], d[f"hev_{lab}"])))
        pd.DataFrame(st).to_csv(O / f"res_strata_{evn}.csv", index=False)
        print(pd.DataFrame(st).round(3).to_string())
        Ev.drop(columns=[c for c in Ev.columns if c not in ["t", "j", "date", "ticker", "year"] + labs + [RE, "greens4"] and not c.startswith((tuple(variants) + ("hev_", "stack")))]).to_parquet(O / f"{evn}_scored.parquet")

    # ---------- explain the chart score with hand features ----------
    ex = []  # noqa: F841 (repo lint; kept as run)
    for h in ("y_rank60", "y_nh60"):
        y = T[f"{main_v}_{h}"]
        ok = y.notna()
        X = Xg.loc[T.index[ok]]
        yy = y[ok]
        yrs = T.year[ok]
        pred = pd.Series(np.nan, index=yy.index)
        blk = np.select([yrs <= 2021, yrs <= 2023, yrs <= 2025], [0, 1, 2], 3)
        for Y in range(4):
            mdl = lgb.LGBMRegressor(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, max_bin=63,
                                    colsample_bytree=0.5, verbose=-1).fit(X[blk != Y], yy[blk != Y])
            pred[blk == Y] = mdl.predict(X[blk == Y])
        r2 = 1 - ((yy - pred) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
        mdl = lgb.LGBMRegressor(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, max_bin=63,
                                colsample_bytree=0.5, verbose=-1, importance_type="gain").fit(X, yy)
        imp = pd.Series(mdl.feature_importances_, index=X.columns).sort_values(ascending=False)
        imp = imp / imp.sum()
        rho = {c: spearmanr(X[c], yy, nan_policy="omit")[0] for c in imp.index[:20]}
        # residual: chart score minus its hand-feature explanation -> does the residual still predict?
        resid = yy - pred
        RES[f"explain_{h}"] = dict(r2_leave_block_out=float(r2), top=[(c, float(imp[c]), float(rho[c])) for c in imp.index[:20]])
        for lab in ("y_nh60", "y_race", "y_rs90_at63", "y_rank60"):
            yl = T.loc[yy.index, lab]
            RES[f"explain_{h}"][f"resid_auc_or_ic_{lab}"] = (date_ic(resid, yl, T.loc[yy.index, "date"])[0] if lab == "y_rank60" else g.auc(yl, resid))
        # does the residual add over the hand model?  (rank average hand + residual)
        print("explain", h, RES[f"explain_{h}"])
    json.dump(RES, open(O / "results.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
