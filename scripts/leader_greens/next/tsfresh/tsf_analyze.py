"""tsf_analyze.py — every metric family for the tsfresh comparison (leader-greens next/tsfresh, 2026-12-24; all ours).

Inputs: out/pred_generic.parquet, out/pred_ev15.parquet, out/pred_ev10.parquet (tsf_model.py), the chart study's
data/meta_*, data/feat_generic, out/hand_generic.parquet (hand_full), out/preds_seq120_s*.parquet (1D-CNN), and
out/ev15_scored.parquet / ev10_scored.parquet (greens4, event LightGBM hev_*, seq120 on breaks, E5 R).
Outputs: out/res_*.csv / out/res_*.json; printed summary (out/analyze.log).
Rerun:  python3 -I tsf_analyze.py generic ; python3 -I tsf_analyze.py events ev15 ; python3 -I tsf_analyze.py events ev10
        python3 -I tsf_analyze.py features      (which tsfresh features carry the lift, and are they hand features in disguise)
        python3 -I tsf_analyze.py stack         (2022+ stack: hand + tsf + seq120 score)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/tsfresh/tsf_analyze.py ...`;
data is read from and written to $LG_ROOT/next/tsfresh/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big
scratch files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full
order and inputs: knowledge/leader-next-2026-12.md § Rerun.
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
import sys, json, glob, re, time, warnings  # noqa: F401 (repo lint; kept as run)
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(_HERE))
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")
import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

ROOT = Path(f"{LG}/next/tsfresh")
O = ROOT / "out"
CH = Path(f"{LG}/next/chart")
HEADS = ["y_nh60", "y_race", "y_rs90_at63", "y_rank60"]
RCOL = "UR_R_st_01atr_daylow_x_s50"
STOPS = ["st_01atr_daylow", "st_prior_low", "st_daylow", "st_swing10", "st_7pct", "st_1atr", "st_2atr"]
EXITS = ["x_e21", "x_s50", "x_tr3", "x_t60"]


def prank(s, by):
    return pd.Series(np.asarray(s, float)).groupby(np.asarray(by)).rank(pct=True).to_numpy()


def date_ic(a, b, d):
    x = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float), "d": np.asarray(d)}).dropna()
    ics = x.groupby("d").apply(lambda z: spearmanr(z.a, z.b)[0] if len(z) > 10 else np.nan, include_groups=False).dropna()
    if len(ics) < 3:
        return np.nan, np.nan
    return float(ics.mean()), float(ics.mean() / ics.std() * np.sqrt(len(ics)))


def prec_at_k(y, s, d, k=10):
    x = pd.DataFrame({"y": np.asarray(y, float), "s": np.asarray(s, float), "d": np.asarray(d)}).dropna()
    return float(x.sort_values("s", ascending=False).groupby("d").head(k).y.mean())


def calib(y, p, nb=10):
    y, p = np.asarray(y, float), np.asarray(p, float)
    m = np.isfinite(y) & np.isfinite(p)
    y, p = y[m], p[m]
    q = pd.qcut(pd.Series(p).rank(method="first"), nb, labels=False)
    t = pd.DataFrame({"q": q, "p": p, "y": y}).groupby("q").agg(pred=("p", "mean"), obs=("y", "mean"), n=("y", "size"))
    ece = float((t.n * (t.pred - t.obs).abs()).sum() / t.n.sum())
    return t, ece, float(np.mean((p - y) ** 2))


def resid_on(a, b, d):
    """per-date OLS residual of rank(a) on rank(b)."""
    ra, rb = prank(a, d), prank(b, d)
    x = pd.DataFrame({"a": ra, "b": rb, "d": np.asarray(d)})
    def f(z):
        z = z.dropna()
        if len(z) < 5:
            return pd.Series(np.nan, index=z.index)
        bb = z.b - z.b.mean()
        beta = (bb * (z.a - z.a.mean())).sum() / max((bb ** 2).sum(), 1e-12)
        return z.a - z.a.mean() - beta * bb
    r = x.groupby("d", group_keys=False).apply(f, include_groups=False)
    return r.reindex(x.index).to_numpy()


def quint(score, by, df):
    q = pd.Series(np.asarray(score, float)).groupby(np.asarray(by)).transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1 if x.notna().sum() >= 5 else np.nan)
    return q.to_numpy()


def rtab(df, score, by, rcol=RCOL):
    """mean R by quintile, trades deduped by (j, entry bar) inside each quintile."""
    d = df[["j", "UR_k", rcol]].copy()
    d["q"] = quint(df[score].to_numpy(), df[by].to_numpy(), df)
    d = d.dropna(subset=["q", rcol])
    d = d.drop_duplicates(["q", "j", "UR_k"])
    return d


def tape_flag():
    D = g.load()
    q = D["C"]["QQQ"]
    up = (q > q.rolling(200).mean()).to_numpy()
    return up


def ens_seq(st):
    fr = []
    for f in sorted(glob.glob(str(CH / "out/preds_seq120_s*.parquet"))):
        x = pd.read_parquet(f)
        fr.append(x[x.set == st].set_index("i").sort_index())
    common = fr[0].index
    for x in fr[1:]:
        common = common.intersection(x.index)
    return sum(x.loc[common, [f"p_{h}" for h in HEADS]] for x in fr) / len(fr)


# ------------------------------------------------------------------------------------------------ generic
def build_generic():
    pr = pd.read_parquet(O / "pred_generic.parquet")
    m = pd.read_parquet(CH / "data/meta_generic.parquet").loc[pr.index]
    hf = pd.read_parquet(CH / "out/hand_generic.parquet").set_index("i")
    sq = ens_seq("generic")
    G = pd.concat([m, pr.drop(columns="year")], axis=1)
    G["year"] = pr.year
    for h in HEADS:
        G[f"hand_full_{h}"] = hf.loc[G.index, f"hfull_{h}"]
        G[f"seq120_{h}"] = sq[f"p_{h}"].reindex(G.index)
    up = tape_flag()
    G["tape_up"] = up[G.t.to_numpy()]
    G = G[G.year >= 2020].copy()
    d = G.date.to_numpy()
    for h in HEADS:
        G[f"blend_handfull_tsf_{h}"] = (prank(G[f"hand_full_{h}"], d) + prank(G[f"tsf_{h}"], d)) / 2
        G[f"blend_handfull_seq_{h}"] = (prank(G[f"hand_full_{h}"], d) + prank(G[f"seq120_{h}"], d)) / 2
        G[f"blend_handfull_tsf_seq_{h}"] = (prank(G[f"hand_full_{h}"], d) + prank(G[f"tsf_{h}"], d) + prank(G[f"seq120_{h}"], d)) / 3
        G[f"blend_handtsf_seq_{h}"] = (prank(G[f"hand_tsf_{h}"], d) + prank(G[f"seq120_{h}"], d)) / 2
        G[f"resid_tsf_on_hand_{h}"] = resid_on(G[f"tsf_{h}"], G[f"hand_{h}"], d)
        # CONTROLS (ours): a second hand model with other seeds; any blend/residual "gain" it also shows is noise averaging
        G[f"blend_hand_handbag_{h}"] = (prank(G[f"hand_{h}"], d) + prank(G[f"hand_bag_{h}"], d)) / 2
        G[f"blend_handfull_handbag_{h}"] = (prank(G[f"hand_full_{h}"], d) + prank(G[f"hand_bag_{h}"], d)) / 2
        G[f"blend_hand_tsf_{h}"] = (prank(G[f"hand_{h}"], d) + prank(G[f"tsf_{h}"], d)) / 2
        G[f"resid_handbag_on_hand_{h}"] = resid_on(G[f"hand_bag_{h}"], G[f"hand_{h}"], d)
        G[f"resid_tsf_on_handfull_{h}"] = resid_on(G[f"tsf_{h}"], G[f"hand_full_{h}"], d)
        G[f"resid_handtsf_on_hand_{h}"] = resid_on(G[f"hand_tsf_{h}"], G[f"hand_{h}"], d)
        G[f"resid_tsf_on_handfull_seq_{h}"] = resid_on(G[f"tsf_{h}"], G[f"blend_handfull_seq_{h}"], d)
    return G


SCORES = ["hand", "hand_bag", "blend_hand_handbag", "blend_hand_tsf", "blend_handfull_handbag", "resid_handbag_on_hand",
          "tsf", "hand_tsf", "hand_full", "seq120", "blend_handfull_tsf", "blend_handfull_seq",
          "blend_handfull_tsf_seq", "blend_handtsf_seq", "resid_tsf_on_hand", "resid_tsf_on_handfull",
          "resid_handtsf_on_hand", "resid_tsf_on_handfull_seq"]
PROB = {"hand", "hand_bag", "tsf", "hand_tsf", "hand_full", "seq120"}


def generic():
    G = build_generic()
    G.to_parquet(O / "generic_scored.parquet")
    d = G.date.to_numpy()
    rows, yrs, cal = [], [], {}
    for h in HEADS:
        yb = (G[h] >= 0.8).astype(float).where(G[h].notna()).to_numpy() if h == "y_rank60" else G[h].to_numpy(float)
        for s in SCORES:
            sc = G[f"{s}_{h}"].to_numpy(float)
            r = dict(label=h + (" top fifth" if h == "y_rank60" else ""), score=s, n=int(np.isfinite(yb).sum()),
                     base=float(np.nanmean(yb)), auc=g.auc(yb, sc), lift10=g.lift_top(yb, sc, 0.1),
                     p_at10=prec_at_k(yb, sc, d), ic_date=date_ic(sc, G[h], d)[0], ic_t=date_ic(sc, G[h], d)[1])
            for nm, mk in (("h1_2020_21", G.year <= 2021), ("h2_2022_26", G.year >= 2022), ("tape_up", G.tape_up),
                           ("tape_down", ~G.tape_up)):
                mk = mk.to_numpy()
                r[f"auc_{nm}"] = g.auc(yb[mk], sc[mk])
            if s in PROB and h != "y_rank60":
                t, ece, br = calib(yb, sc)
                r["brier"], r["ece"] = br, ece
                cal[f"{h}|{s}"] = t.round(4).to_dict("list")
            rows.append(r)
            if s in ("hand", "tsf", "hand_tsf", "hand_full", "seq120", "blend_handfull_tsf", "resid_tsf_on_hand"):
                for Y, gg in G.groupby("year"):
                    yy = (gg[h] >= 0.8).astype(float).where(gg[h].notna()) if h == "y_rank60" else gg[h]
                    yrs.append(dict(label=h, score=s, year=Y, n=int(yy.notna().sum()), auc=g.auc(yy, gg[f"{s}_{h}"]),
                                    ic=date_ic(gg[f"{s}_{h}"], gg[h], gg.date)[0]))
    R = pd.DataFrame(rows)
    R.to_csv(O / "res_rank_generic.csv", index=False)
    pd.DataFrame(yrs).to_csv(O / "res_rank_generic_years.csv", index=False)
    json.dump(cal, open(O / "res_calib_generic.json", "w"), indent=0)
    print(R[["label", "score", "n", "base", "auc", "lift10", "p_at10", "ic_date", "auc_h1_2020_21", "auc_h2_2022_26",
             "auc_tape_up", "auc_tape_down", "ece"]].round(4).to_string(), flush=True)
    Y = pd.DataFrame(yrs).pivot_table(index=["label", "year"], columns="score", values="auc")
    print(Y.round(3).to_string(), flush=True)

    # ---- R through the chart study's entry (families 2, 3, 4, 5, 6) ----
    qrows, dist = [], {}
    for h in ("y_rank60", "y_nh60", "y_rs90_at63"):
        for s in ("hand", "hand_bag", "blend_hand_handbag", "blend_hand_tsf", "tsf", "hand_tsf", "hand_full", "seq120",
                  "blend_handfull_tsf", "blend_handfull_handbag", "blend_handfull_tsf_seq", "resid_tsf_on_hand",
                  "resid_tsf_on_handfull", "resid_handbag_on_hand"):
            col = f"{s}_{h}"
            q = quint(G[col].to_numpy(), d, G)
            base = dict(head=h, score=s)
            for st in STOPS:
                for ex in EXITS:
                    rc = f"UR_R_{st}_{ex}"
                    if rc not in G:
                        continue
                    if not (st == "st_01atr_daylow" or ex == "x_s50"):
                        continue
                    x = G[["j", "UR_k", rc, "year", "tape_up", "y_fwd60", "y_xs_qqq60", "y_nh60", "y_rs90_at63"]].copy()
                    x["q"] = q
                    x = x.dropna(subset=["q"])
                    t = x.dropna(subset=[rc]).drop_duplicates(["q", "j", "UR_k"])
                    rec = dict(base, stop=st, exit=ex)
                    for k in range(1, 6):
                        tk = t[t.q == k][rc]
                        rec[f"Q{k}"] = tk.mean(); rec[f"n{k}"] = len(tk)
                    rec["spread"] = rec["Q5"] - rec["Q1"]
                    if st == "st_01atr_daylow" and ex == "x_s50":
                        for nm, mk in (("h1", t.year <= 2021), ("h2", t.year >= 2022), ("up", t.tape_up), ("down", ~t.tape_up)):
                            tt = t[mk]
                            rec[f"Q5_{nm}"] = tt[tt.q == 5][rc].mean(); rec[f"Q1_{nm}"] = tt[tt.q == 1][rc].mean()
                        for Yr in range(2020, 2027):
                            tt = t[t.year == Yr]
                            rec[f"spread_{Yr}"] = tt[tt.q == 5][rc].mean() - tt[tt.q == 1][rc].mean()
                        rec["spread_ex_max"] = (t[t.q == 5][rc].drop(t[t.q == 5][rc].idxmax()).mean() - t[t.q == 1][rc].mean())
                        # path / opportunity / leadership by quintile (rows, not deduped)
                        for k in (1, 5):
                            xk = x[x.q == k]
                            rec[f"nh60_Q{k}"] = xk.y_nh60.mean(); rec[f"rs90_Q{k}"] = xk.y_rs90_at63.mean()
                            rec[f"medfwd60_Q{k}"] = xk.y_fwd60.median(); rec[f"medxsqqq_Q{k}"] = xk.y_xs_qqq60.median()
                        dist[f"{h}|{s}|Q5"] = {k: (float(v) if np.isfinite(v) else None) for k, v in g.dist(t[t.q == 5][rc]).items()}
                        dist[f"{h}|{s}|Q1"] = {k: (float(v) if np.isfinite(v) else None) for k, v in g.dist(t[t.q == 1][rc]).items()}
                    qrows.append(rec)
    Q = pd.DataFrame(qrows)
    Q.to_csv(O / "res_quintiles_generic.csv", index=False)
    json.dump(dist, open(O / "res_dist_generic.json", "w"), indent=1)
    main = Q[(Q.stop == "st_01atr_daylow") & (Q.exit == "x_s50")]
    print(main[["head", "score", "Q1", "Q2", "Q3", "Q4", "Q5", "n5", "spread", "spread_ex_max", "Q5_h1", "Q1_h1", "Q5_h2",
                "Q1_h2", "Q5_up", "Q1_up", "Q5_down", "Q1_down"]].round(3).to_string(), flush=True)
    print(main[["head", "score"] + [f"spread_{y}" for y in range(2020, 2027)] + ["nh60_Q5", "nh60_Q1", "rs90_Q5", "rs90_Q1",
                                                                              "medxsqqq_Q5", "medxsqqq_Q1"]].round(3).to_string())
    sm = Q[Q["head"] == "y_rank60"].pivot_table(index=["stop", "exit"], columns="score", values="spread")
    print(sm.round(3).to_string())


# ------------------------------------------------------------------------------------------------ stack (2022+)
def stack():
    """LightGBM on hand + tsfresh (selected on training rows) + seq120 score vs without the seq score; trained on 2020+
    out-of-sample seq rows only, blocks 2022-23, 2024-25, 2026 (like the chart study's stack). Heads nh60, rs90, rank60."""
    import tsf_model as tm
    Xt = tm.load_tsf("generic")
    m = pd.read_parquet(CH / "data/meta_generic.parquet").loc[Xt.index]
    Xh = pd.read_parquet(CH / "data/feat_generic.parquet").loc[Xt.index]
    sq = ens_seq("generic").reindex(Xt.index)
    yr = pd.to_datetime(m.date).dt.year.to_numpy(); t = m.t.to_numpy()
    ok = (yr >= 2020) & sq["p_y_nh60"].notna().to_numpy()
    out = pd.DataFrame(index=Xt.index[ok]); out["year"] = yr[ok]
    Xt, Xh, sq, m, yr, t = Xt[ok], Xh[ok], sq[ok], m[ok], yr[ok], t[ok]
    for h in ("y_nh60", "y_rs90_at63", "y_rank60"):
        reg = h == "y_rank60"; y = m[h].to_numpy(float)
        for nm in ("stack_all", "stack_noseq", "stack_handseq"):
            out[f"{nm}_{h}"] = np.nan
        for Y, Y2 in ((2022, 2023), (2024, 2025), (2026, 2026)):
            tY = t[yr == Y].min()
            tr = np.where((t <= tY - 63) & np.isfinite(y))[0]; te = np.where((yr >= Y) & (yr <= Y2))[0]
            sel, _ = tm.select(Xt.iloc[tr], y[tr], reg, seed=Y)
            s = sq[[f"p_{h}"]].rename(columns={f"p_{h}": "seq_score"})
            for nm, XX in (("stack_all", pd.concat([Xh, Xt[sel], s], axis=1)), ("stack_noseq", pd.concat([Xh, Xt[sel]], axis=1)),
                           ("stack_handseq", pd.concat([Xh, s], axis=1))):
                out.iloc[te, out.columns.get_loc(f"{nm}_{h}")] = tm.fit_pred(XX.iloc[tr], y[tr], XX.iloc[te], reg)
            print("stack", h, Y, len(tr), flush=True)
    out.to_parquet(O / "pred_stack.parquet")
    G = pd.read_parquet(O / "generic_scored.parquet")
    G = G.join(out.drop(columns="year"), how="inner")
    G = G[G.year >= 2022]
    rows = []
    for h in ("y_nh60", "y_rs90_at63", "y_rank60"):
        yb = (G[h] >= 0.8).astype(float).where(G[h].notna()).to_numpy() if h == "y_rank60" else G[h].to_numpy(float)
        for s in ("stack_all", "stack_noseq", "stack_handseq", "hand", "hand_tsf", "hand_full", "seq120"):
            sc = G[f"{s}_{h}"].to_numpy(float)
            rows.append(dict(label=h, score=s, n=int(np.isfinite(yb).sum()), auc=g.auc(yb, sc), lift10=g.lift_top(yb, sc, .1),
                             p_at10=prec_at_k(yb, sc, G.date), ic=date_ic(sc, G[h], G.date)[0]))
            if h == "y_rank60":
                t2 = rtab(G, f"{s}_{h}", "date")
                rows[-1]["R_Q5"] = t2[t2.q == 5][RCOL].mean(); rows[-1]["R_Q1"] = t2[t2.q == 1][RCOL].mean()
    R = pd.DataFrame(rows)
    R.to_csv(O / "res_stack_2022plus.csv", index=False)
    print(R.round(4).to_string())


# ------------------------------------------------------------------------------------------------ events
def events(name):
    d = int(name[2:])
    E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet",
                        columns=["t", "j", "date", "nh60", "nh120", "final250", "leg2x_250", "rs90_at63", "xs_qqq120",
                                 "E5_R_st_01atr_daylow_x_s50", "E5_R_prior_low_x_s50"] if False else None)
    pr = pd.read_parquet(O / f"pred_{name}.parquet")
    sc = pd.read_parquet(CH / f"out/{name}_scored.parquet")
    keep = ["t", "j", "greens4", "hev_nh60", "hev_nh120", "hev_good250", "hev_leg2x_250", "hev_rs90_at63",
            "seq120_y_nh60", "seq120_y_rs90_at63", "seq120_y_rank60", "img120_y_nh60"]
    E["good250"] = 1 - E["final250"]
    X = E.join(pr.drop(columns="year"))
    X = X.merge(sc[keep], on=["t", "j"], how="left")
    X["year"] = pd.to_datetime(X.date).dt.year
    X = X[X.year >= 2020].copy()
    rcols = [c for c in X.columns if c.startswith("E5_R_") and ("x_s50" in c)]
    yrd = X.year.to_numpy()
    for lab in ("nh60", "nh120", "good250", "leg2x_250", "rs90_at63"):
        X[f"blend_hand_tsf_{lab}"] = (prank(X[f"hand_{lab}"], yrd) + prank(X[f"tsf_{lab}"], yrd)) / 2
        X[f"blend_greens_tsf_{lab}"] = (prank(X["greens4"] + 1e-6 * prank(X[f"hand_{lab}"], yrd), yrd) + prank(X[f"tsf_{lab}"], yrd)) / 2
        X[f"resid_tsf_on_hand_{lab}"] = resid_on(X[f"tsf_{lab}"], X[f"hand_{lab}"], yrd)
        X[f"blend_hand_handbag_{lab}"] = (prank(X[f"hand_{lab}"], yrd) + prank(X[f"hand_bag_{lab}"], yrd)) / 2
        X[f"blend_handbag_tsf_{lab}"] = (prank(X[f"hand_bag_{lab}"], yrd) + prank(X[f"tsf_{lab}"], yrd)) / 2
        X[f"resid_tsf_on_handbag_{lab}"] = resid_on(X[f"tsf_{lab}"], X[f"blend_hand_handbag_{lab}"], yrd)
        X[f"resid_tsf_on_greens_hand_{lab}"] = resid_on(X[f"tsf_{lab}"], (prank(X.greens4, yrd) + prank(X[f"hand_{lab}"], yrd)) / 2, yrd)
        X[f"resid_tsf_on_greens_{lab}"] = resid_on(X[f"tsf_{lab}"], X["greens4"], yrd)
    rows = []
    for lab in ("nh60", "nh120", "good250", "leg2x_250", "rs90_at63"):
        y = X[lab].to_numpy(float)
        scores = {"greens4": X.greens4, "hev (chart study event LGBM)": X[f"hev_{lab}"], "hand (retrained)": X[f"hand_{lab}"],
                  "tsf": X[f"tsf_{lab}"], "hand_tsf": X[f"hand_tsf_{lab}"], "seq120 (new-high head)": X["seq120_y_nh60"],
                  "blend hand+tsf": X[f"blend_hand_tsf_{lab}"], "CONTROL blend hand+hand(other seeds)": X[f"blend_hand_handbag_{lab}"],
                  "blend hand(other seeds)+tsf": X[f"blend_handbag_tsf_{lab}"], "resid tsf|hand+hand(seeds)": X[f"resid_tsf_on_handbag_{lab}"],
                  "resid tsf|greens+hand": X[f"resid_tsf_on_greens_hand_{lab}"], "blend greens+tsf": X[f"blend_greens_tsf_{lab}"],
                  "resid tsf|hand": X[f"resid_tsf_on_hand_{lab}"], "resid tsf|greens": X[f"resid_tsf_on_greens_{lab}"]}
        for nm, s in scores.items():
            s = s.to_numpy(float)
            r = dict(label=lab, score=nm, n=int(np.isfinite(y).sum()), base=float(np.nanmean(y)), auc=g.auc(y, s),
                     lift10=g.lift_top(y, s, .1), auc_h1=g.auc(y[yrd <= 2021], s[yrd <= 2021]),
                     auc_h2=g.auc(y[yrd >= 2022], s[yrd >= 2022]))
            if nm == "tsf":
                r["auc_within_greens_levels"] = json.dumps({int(k): round(g.auc(y[(X.greens4 == k).to_numpy()],
                                                            s[(X.greens4 == k).to_numpy()]), 3) for k in range(5)})
            rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(O / f"res_rank_{name}.csv", index=False)
    print(R.round(3).to_string())
    # E5 R by per-year quintile
    qrows, dist = [], {}
    for rc in rcols:
        for nm in ("greens4", "hev_nh120", "hand_nh120", "tsf_nh120", "hand_tsf_nh120", "tsf_good250", "hand_tsf_good250",
                   "blend_greens_tsf_nh120", "resid_tsf_on_greens_nh120", "resid_tsf_on_hand_nh120", "blend_hand_tsf_nh120",
                   "blend_hand_handbag_nh120", "tsf_leg2x_250", "blend_hand_tsf_leg2x_250", "blend_hand_handbag_leg2x_250"):
            s = X[nm].to_numpy(float)
            if nm == "greens4":
                s = s + 1e-6 * prank(X["hev_nh120"], yrd)  # break ties for quintiles (ours)
            q = pd.Series(s).groupby(yrd).transform(lambda z: pd.qcut(z.rank(method="first"), 5, labels=False) + 1
                                                    if z.notna().sum() >= 5 else z * np.nan).to_numpy()
            rec = dict(rcol=rc, score=nm)
            for k in range(1, 6):
                v = X[rc].to_numpy()[q == k]
                rec[f"Q{k}"] = np.nanmean(v); rec[f"n{k}"] = int(np.isfinite(v).sum())
            for hn, mk in (("h1", yrd <= 2021), ("h2", yrd >= 2022)):
                rec[f"Q5_{hn}"] = np.nanmean(X[rc].to_numpy()[(q == 5) & mk]); rec[f"Q1_{hn}"] = np.nanmean(X[rc].to_numpy()[(q == 1) & mk])
            rec["nh120_Q5"] = np.nanmean(X.nh120.to_numpy()[q == 5]); rec["nh120_Q1"] = np.nanmean(X.nh120.to_numpy()[q == 1])
            rec["final_Q5"] = np.nanmean(X.final250.to_numpy()[q == 5]); rec["final_Q1"] = np.nanmean(X.final250.to_numpy()[q == 1])
            if "xs_qqq120" in X:
                rec["xsqqq_Q5"] = np.nanmedian(X.xs_qqq120.to_numpy()[q == 5]); rec["xsqqq_Q1"] = np.nanmedian(X.xs_qqq120.to_numpy()[q == 1])
            qrows.append(rec)
            if rc == "E5_R_st_01atr_daylow_x_s50":
                dist[f"{nm}|Q5"] = {k: (float(v) if np.isfinite(v) else None) for k, v in g.dist(X[rc].to_numpy()[q == 5]).items()}
    Q = pd.DataFrame(qrows)
    Q.to_csv(O / f"res_quintiles_{name}.csv", index=False)
    json.dump(dist, open(O / f"res_dist_{name}.json", "w"), indent=1)
    print(Q.round(3).to_string())


# ------------------------------------------------------------------------------------------------ features
TRADER = {  # plain words for the series (ours)
    "ret": "daily close returns", "chi": "close vs the window's closing high", "vol": "volume vs its 50-day average",
    "rng": "day range in ATR", "rs": "RS line (close / SPY) vs today's value"}


def features():
    import tsf_model as tm
    imp = pd.read_csv(O / "imp_generic.csv")
    Xt = tm.load_tsf("generic")
    m = pd.read_parquet(CH / "data/meta_generic.parquet").loc[Xt.index]  # noqa: F841 (repo lint; kept as run)
    Xh = pd.read_parquet(CH / "data/feat_generic.parquet").loc[Xt.index]
    G = pd.read_parquet(O / "generic_scored.parquet")
    tsf_names = set(Xt.columns)
    ht = imp[(imp.model == "hand_tsf")]
    share = ht.assign(is_tsf=ht.feature.isin(tsf_names)).groupby(["head", "is_tsf"]).gain_share.sum().unstack()
    print("gain share of tsfresh vs hand features inside hand+tsf (sum over 4 folds, /4):\n", (share / 4).round(3))
    top = (imp[(imp.model == "tsf")].groupby("feature").gain_share.sum().sort_values(ascending=False) / 16).head(25)
    top2 = (ht[ht.feature.isin(tsf_names)].groupby("feature").gain_share.sum().sort_values(ascending=False) / 16).head(25)
    feats = list(dict.fromkeys(list(top.index) + list(top2.index)))
    rng = np.random.default_rng(0)
    samp = rng.choice(len(Xt), min(20000, len(Xt)), replace=False)
    Hs = Xh.iloc[samp].rank(pct=True)
    te = G.index
    rows = []
    for f in feats:
        x = Xt[f]
        xs = x.iloc[samp].rank(pct=True)
        cors = Hs.corrwith(xs).abs().sort_values(ascending=False)
        xt = x.loc[te].to_numpy(float)
        r = dict(feature=f, gain_tsf_model=float(top.get(f, np.nan)), gain_in_hand_tsf=float(top2.get(f, np.nan)),
                 best_hand_match=cors.index[0], abs_spearman=float(cors.iloc[0]), second_match=cors.index[1],
                 abs_spearman2=float(cors.iloc[1]))
        for h in ("y_nh60", "y_rs90_at63"):
            a = g.auc(G[h], xt)
            r[f"auc_{h}"] = a
            r[f"resid_auc_{h}"] = g.auc(G[h], resid_on(xt, G[f"hand_full_{h}"], G.date))
        r["ic_rank60"] = date_ic(xt, G.y_rank60, G.date)[0]
        r["resid_ic_rank60"] = date_ic(resid_on(xt, G["hand_full_y_rank60"], G.date), G.y_rank60, G.date)[0]
        w, s, calc = f.split("_", 1)[0], f.split("_", 1)[1].split("__")[0], f.split("__", 1)[1]
        r["series"] = f"{TRADER.get(s, s)}, last {w[1:]} sessions"
        r["calculator"] = calc
        rows.append(r)
    F = pd.DataFrame(rows)
    F.to_csv(O / "res_features.csv", index=False)
    pd.set_option("display.width", 250)
    print(F.round(3).to_string())
    # how much of the tsf model is the hand model: R^2 of tsf score rank from hand features (leave-one-block-out)
    out = {}
    for h in ("y_nh60", "y_rs90_at63", "y_rank60"):
        y = prank(G[f"tsf_{h}"], G.date)
        Xg = Xh.loc[G.index]
        pred = np.full(len(G), np.nan)
        for Y, Y2 in tm.FOLDS:
            te_ = ((G.year >= Y) & (G.year <= Y2)).to_numpy()
            M = lgb.LGBMRegressor(**dict(tm.P, n_estimators=150)).fit(Xg[~te_], y[~te_])
            pred[te_] = M.predict(Xg[te_])
        ok = np.isfinite(y)
        out[h] = dict(r2=float(1 - np.mean((y[ok] - pred[ok]) ** 2) / np.var(y[ok])),
                      rho_tsf_vs_handfull=date_ic(G[f"tsf_{h}"], G[f"hand_full_{h}"], G.date)[0],
                      rho_tsf_vs_hand=date_ic(G[f"tsf_{h}"], G[f"hand_{h}"], G.date)[0],
                      rho_tsf_vs_seq=date_ic(G[f"tsf_{h}"], G[f"seq120_{h}"], G.date)[0],
                      rho_handtsf_vs_hand=date_ic(G[f"hand_tsf_{h}"], G[f"hand_{h}"], G.date)[0])
        # strict residual (as chart/explain.py): score rank minus its leave-one-block-out LightGBM explanation from the
        # 141 hand features; same for the hand_bag CONTROL score
        for nm in ("tsf", "hand_bag", "seq120"):
            yy = prank(G[f"{nm}_{h}"], G.date)
            pp = np.full(len(G), np.nan)
            for Y, Y2 in tm.FOLDS:
                te_ = ((G.year >= Y) & (G.year <= Y2)).to_numpy()
                ok_ = np.isfinite(yy) & ~te_
                M = lgb.LGBMRegressor(**dict(tm.P, n_estimators=200)).fit(Xg[ok_], yy[ok_])
                pp[te_] = M.predict(Xg[te_])
            rr = yy - pp
            out[h][f"strict_resid_{nm}"] = {lab: float(g.auc(G[lab], rr)) for lab in ("y_nh60", "y_race", "y_rs90_at63")}
            out[h][f"strict_resid_{nm}"]["ic_rank60"] = date_ic(rr, G.y_rank60, G.date)[0]
            out[h][f"strict_resid_{nm}"]["r2"] = float(1 - np.nanmean((yy - pp) ** 2) / np.nanvar(yy))
            dd = pd.DataFrame({"q": quint(rr, G.date.to_numpy(), G), "R": G[RCOL].to_numpy(), "j": G.j.to_numpy(),
                               "k": G.UR_k.to_numpy()}).dropna().drop_duplicates(["q", "j", "k"])
            out[h][f"strict_resid_{nm}"]["R_by_quintile"] = [round(float(x), 3) for x in dd.groupby("q").R.mean()]
            print(h, nm, out[h][f"strict_resid_{nm}"], flush=True)
    json.dump(out, open(O / "res_explain.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "generic":
        generic()
    elif cmd == "events":
        events(sys.argv[2])
    elif cmd == "features":
        features()
    elif cmd == "stack":
        stack()


def evfeatures(name):
    """top tsfresh features in the event models (gain share in the tsf-only model, summed over years) and their best
    match among the event table's ~340 hand features (|Spearman|), plus univariate test AUC."""
    import tsf_model as tm
    import analyze_events as ae
    d = int(name[2:])
    E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet")
    E["good250"] = 1 - E["final250"]
    Xt = tm.load_tsf(name).reindex(E.index)
    hf = [c for c in ae.feature_cols(E) if c != "good250"]
    H = E[hf].rank(pct=True)
    imp = pd.read_csv(O / f"imp_{name}.csv")
    yr = pd.to_datetime(E.date).dt.year.to_numpy()
    te = yr >= 2020
    rows = []
    for lab in ("nh60", "nh120", "good250", "leg2x_250", "rs90_at63"):
        top = imp[(imp.model == "tsf") & (imp["head"] == lab)].groupby("feature").gain_share.sum().sort_values(ascending=False)
        top = top / max(1, imp[(imp.model == "tsf") & (imp["head"] == lab)].groupby("feature").ngroups and 7)
        for f in top.index[:8]:
            c = H.corrwith(Xt[f].rank(pct=True)).abs().sort_values(ascending=False)
            rows.append(dict(label=lab, feature=f, gain=float(top[f]), auc_test=g.auc(E[lab].to_numpy(float)[te], Xt[f].to_numpy(float)[te]),
                             best_hand=c.index[0], abs_rho=float(c.iloc[0]), second=c.index[1], abs_rho2=float(c.iloc[1])))
    F = pd.DataFrame(rows)
    F.to_csv(O / f"res_features_{name}.csv", index=False)
    pd.set_option("display.width", 250)
    print(F.round(3).to_string())


if __name__ == "__main__" and sys.argv[1] == "evfeatures":
    evfeatures(sys.argv[2])
