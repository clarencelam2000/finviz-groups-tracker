"""Do IBD-style fundamentals add lift over price-only features for early emergence (option 2 stock-weeks)?

All definitions, thresholds and tuning OURS. Sample = option 2's 248,996 stock-weeks (RS 40-89, fresh emergence).
Price features = option 2's event features + its 160 library features. Walk-forward by year 2020-2026, training rows
capped (same rows for every feature set), horizon purge by calendar days.

Rerun:
    python3 -I scripts/leader_greens/next/fund/eval_opt2.py [--quick]
Outputs in fund/opt2/.
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/eval_opt2.py ...`; data is
read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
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
import json, os, sys, warnings
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(CODE))
import fundlib as fl  # noqa
import lg_core as g  # noqa
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
from analyze_events import is_outcome, KEYS  # noqa

warnings.filterwarnings("ignore")
LG = f"{LG}"
TOP = "--sample=top" in sys.argv
OUT = f"{fl.FUND}/top" if TOP else f"{fl.FUND}/opt2"
os.makedirs(OUT, exist_ok=True)
EVENTS = f"{OUT}/events.parquet" if TOP else f"{LG}/opt2/events.parquet"
LABELS = ["lbl_2x252", "lbl_big"] if TOP else ["lbl_big", "lbl_leader63"]
PURGE = {"lbl_big": 365, "lbl_leader63": 95, "lbl_2x252": 365}
MAINR = "E1_R_st_01atr_daylow_x_s50"
CAP = 30000
WF_LABELS = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--wf-labels=")), None)


def load():
    sch = pq.read_schema(EVENTS)
    feats = [f.name for f in sch if f.name not in KEYS and not is_outcome(f.name)
             and str(f.type) in ("double", "float", "int64", "int32", "bool", "int8")]
    outs = ["lbl_big", "lbl_leader63", "lbl_2x252", "lbl_rs90_63", "y_xs_qqq126", "y_fwd252", "y_nh120", "y_rs90_at63",
            "y_mfe252", MAINR, "E1_bar", "E1_R_st_1atr_x_s50", "E1_R_st_7pct_x_s50", "E1_R_st_01atr_daylow_x_tr3",
            "E1_R_st_swing10_x_s50", "E3_R_st_01atr_daylow_x_s50"]
    e = pd.read_parquet(EVENTS, columns=["t", "j", "date", "ticker"] + feats + outs)
    for c in feats:
        e[c] = e[c].astype("float32")
    if TOP:
        pf = list(feats)
    else:
        lib = pd.read_parquet(f"{LG}/opt2/lib.parquet").astype("float32")
        pf = feats + list(lib.columns)
        e = pd.concat([e, lib], axis=1)
        del lib
    F = fl.attach(e)
    for c in F.columns:
        e[c] = F[c].astype("float32") if c != "fd_any" else F[c]
    del F
    e["date"] = pd.to_datetime(e.date)
    e["year"] = e.date.dt.year
    e["half"] = np.where(e.year <= 2021, "2017-21", "2022-26")
    e["rsb"] = (pd.cut(e.rs, [0, 93, 96, 99], labels=["90-93", "94-96", "97-99"]) if TOP else
                pd.cut(e.rs, [0, 59, 74, 99], labels=["40-59", "60-74", "75-89"])).astype(str)
    e["rs5"] = (e.rs // 5).astype(int)
    if not TOP:
        pr = pd.read_parquet(f"{LG}/opt2/preds.parquet", columns=["date", "ticker", "flag10_all_lbl_big", "wf_all_lbl_big"])
        pr["date"] = pd.to_datetime(pr.date)
        e = e.merge(pr, on=["date", "ticker"], how="left")
    else:
        e["flag10_all_lbl_big"] = np.nan
    C = pd.read_parquet(f"{fl.PANEL}/c.parquet")
    q = C["QQQ"]
    up = (q > q.rolling(200).mean())
    up.index = up.index.astype("datetime64[ns]")
    e["tape"] = np.where(up.reindex(e.date.astype("datetime64[ns]")).to_numpy(), "QQQ>200", "QQQ<200")
    return e, pf


def auc_rs(y, s, rs5):
    d = pd.DataFrame({"y": y, "s": s, "b": rs5}).dropna()
    num = den = 0.0
    for _, gp in d.groupby("b"):
        a = g.auc(gp.y, gp.s)
        if np.isfinite(a):
            w = gp.y.sum() * (1 - gp.y).sum()
            num += a * w
            den += w
    return num / den if den else np.nan


def coverage(e):
    rows = []
    for key, grp in [("all", e)] + [(f"year {y}", gp) for y, gp in e.groupby("year")] + \
                    [(f"RS {b}", gp) for b, gp in e.groupby("rsb")] + \
                    [(f"{lab}={v}", gp) for lab in ["lbl_big", "lbl_leader63"] for v, gp in e.groupby(lab)]:
        rows.append(dict(slice=key, n=len(grp), has_yoy=float(grp.fd_has.mean()), has_surprise=float(grp.fd_sur0.notna().mean()),
                         has_react=float(grp.fe_react.notna().mean())))
    return pd.DataFrame(rows)


def scan(e, feats):
    rows = []
    for f in feats:
        r = dict(feature=f, n=int(e[f].notna().sum()))
        for lab in LABELS + ["lbl_rs90_63"] if not TOP else LABELS + ["y_nh120"]:
            r[f"auc_{lab}"] = g.auc(e[lab], e[f])
            r[f"aucRS_{lab}"] = auc_rs(e[lab], e[f], e.rs5)
            for h, gp in e.groupby("half"):
                r[f"aucRS_{lab}_{h}"] = auc_rs(gp[lab], gp[f], gp.rs5)
        ic, t, nd = fl.ic_by_date(e.date, e[f], e.y_xs_qqq126)
        r["ic_xs126"], r["ic_xs126_t"], r["ic_dates"] = ic, t, nd
        ok = e[f].notna() & e[MAINR].notna()
        r["ic_E1R"] = e.loc[ok, f].rank().corr(e.loc[ok, MAINR].rank())
        rows.append(r)
        print("scan", f, round(r.get("aucRS_lbl_big", np.nan), 3), flush=True)
    return pd.DataFrame(rows)


def dose(e, feats):
    rows = []
    tr = e.drop_duplicates(["ticker", "E1_bar"]) if "E1_bar" in e else e  # noqa: F841 (repo lint; kept as run)
    for f in feats:
        ok = e[f].notna()
        x = e.loc[ok, f]
        qq = x if x.nunique() <= 5 else pd.qcut(x.rank(method="first"), 5, labels=False) + 1
        for v, gp in e[ok].groupby(qq.values):
            r = gp.dropna(subset=["E1_bar"]).drop_duplicates(["ticker", "E1_bar"])[MAINR].dropna()
            rows.append(dict(feature=f, bin=v, n=len(gp), lo=float(gp[f].min()), hi=float(gp[f].max()),
                             big=gp.lbl_big.mean(), leader63=gp.lbl_leader63.mean(), rs90_63=gp.lbl_rs90_63.mean(),
                             xs126_med=gp.y_xs_qqq126.median(), E1_n=len(r), E1_mean=r.mean(), E1_win=(r > 0).mean()))
        gp = e[~ok]
        r = gp.dropna(subset=["E1_bar"]).drop_duplicates(["ticker", "E1_bar"])[MAINR].dropna()
        rows.append(dict(feature=f, bin="missing", n=len(gp), big=gp.lbl_big.mean(), leader63=gp.lbl_leader63.mean(),
                         rs90_63=gp.lbl_rs90_63.mean(), xs126_med=gp.y_xs_qqq126.median(), E1_n=len(r), E1_mean=r.mean(),
                         E1_win=(r > 0).mean()))
    return pd.DataFrame(rows)


def wf(e, sets, labels, years=range(2020, 2027)):
    preds = {}
    rng = np.random.default_rng(7)
    for lab in labels:
        yv = e[lab].astype(float)
        for Y in years:
            start = pd.Timestamp(f"{Y}-01-01")
            tr_idx = np.flatnonzero(((e.date < start - pd.Timedelta(days=PURGE[lab])) & yv.notna()).to_numpy())
            if len(tr_idx) > CAP:
                tr_idx = np.sort(rng.choice(tr_idx, CAP, replace=False))
            te = ((e.year == Y) & yv.notna()).to_numpy()
            for name, feats in sets.items():
                key = (lab, name)
                if key not in preds:
                    preds[key] = np.full(len(e), np.nan)
                m = fl.lgbm(seed=0, n_jobs=2)
                m.fit(e.iloc[tr_idx][feats], yv.iloc[tr_idx])
                preds[key][te] = m.predict_proba(e.loc[te, feats])[:, 1]
            print(lab, Y, "done", flush=True)
    return {k: pd.Series(v, index=e.index) for k, v in preds.items()}


def summarize(e, preds):
    rows, cal = [], {}
    rng = np.random.default_rng(0)
    tr = e[MAINR].notna() & e.E1_bar.notna()
    first = ~e.duplicated(["ticker", "E1_bar"]) & tr
    for (lab, name), p in preds.items():
        yv = e[lab].astype(float)
        m = p.notna() & yv.notna()
        tab, brier, ece = fl.calib(yv[m].to_numpy(), p[m].to_numpy())
        cal[f"{lab}|{name}"] = tab
        r = dict(label=lab, set=name, n=int(m.sum()), base=float(yv[m].mean()), auc=g.auc(yv[m], p[m]),
                 aucRS=auc_rs(yv[m], p[m], e.rs5[m]), lift10=g.lift_top(yv[m], p[m], 0.1), brier=brier, ece=ece,
                 p_at_20=fl.prec_at_k_by_date(e.date[m], yv[m], p[m], 20),
                 p_at_50=fl.prec_at_k_by_date(e.date[m], yv[m], p[m], 50))
        for h in ("2017-21", "2022-26"):
            mh = m & (e.half == h)
            r[f"auc_{h}"] = g.auc(yv[mh], p[mh])
        for t in ("QQQ>200", "QQQ<200"):
            mt = m & (e.tape == t)
            r[f"auc_{t}"] = g.auc(yv[mt], p[mt])
        ic, t_, nd = fl.ic_by_date(e.date[m], p[m], e.y_xs_qqq126[m])
        r["ic_xs126"], r["ic_xs126_t"] = ic, t_
        # top decile per date vs rest, and per-date quintiles, through E1 entries (deduplicated trades)
        pr = p.where(m).groupby(e.date).rank(pct=True)
        for nmq, msk in [("top10", pr > 0.9), ("rest", pr <= 0.9), ("q5", pr > 0.8), ("q1", pr <= 0.2)]:
            rr = e.loc[msk & first, MAINR]
            r[f"E1_{nmq}_n"], r[f"E1_{nmq}_mean"], r[f"E1_{nmq}_win"] = len(rr), rr.mean(), (rr > 0).mean()
            r[f"E1_{nmq}_10R"] = (rr >= 10).mean()
        for y_ in sorted(e.year[m].unique()):
            my = m & (e.year == y_)
            r[f"auc_{y_}"] = g.auc(yv[my], p[my])
        rows.append(r)
        print(lab, name, round(r["auc"], 4), round(r["aucRS"], 4), round(r["p_at_20"], 4), flush=True)
    T = pd.DataFrame(rows)
    # date-block bootstrap of AUC differences vs price
    B = []
    dates = e.date.unique()  # noqa: F841 (repo lint; kept as run)
    for lab in sorted({k[0] for k in preds}):
        base = preds.get((lab, "price"))
        if base is None:
            continue
        for name in [s for (l_, s) in preds if l_ == lab and s != "price"]:
            p2 = preds[(lab, name)]
            yv = e[lab].astype(float)
            m = (base.notna() & p2.notna() & yv.notna()).to_numpy()
            sub = pd.DataFrame({"d": e.date[m].values, "y": yv[m].values, "a": base[m].values, "b": p2[m].values})
            ud = sub.d.unique()
            grp = {d: ix for d, ix in sub.groupby("d").indices.items()}
            diffs = []
            for _ in range(150):
                pick = rng.choice(ud, len(ud), replace=True)
                ix = np.concatenate([grp[d] for d in pick])
                diffs.append(g.auc(sub.y.values[ix], sub.b.values[ix]) - g.auc(sub.y.values[ix], sub.a.values[ix]))
            diffs = np.array(diffs)
            B.append(dict(label=lab, set=name, d_auc=g.auc(sub.y, sub.b) - g.auc(sub.y, sub.a),
                          lo=np.percentile(diffs, 5), hi=np.percentile(diffs, 95), p_le0=float((diffs <= 0).mean())))
    return T, cal, pd.DataFrame(B)


RULES = {
    "R1 EPS g>=25% & accelerating": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_acc1 > 0),
    "R2 EPS g>=25% two quarters": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_eps_g1 >= 25),
    "R3 EPS g>=25% & beat": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_sur0 > 0),
    "R4 CAN-SLIM-ish: g>=25, accel, TTM g>=25": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_acc1 > 0) & (e.fd_ttm_g >= 25),
    "R5 2-3 quarters accelerating": lambda e: e.fd_acc_n >= 2,
    "R6 big beat >=10% & positive reaction": lambda e: (e.fd_sur0 >= 10) & (e.fe_react > 0),
    "R7 losing money (EPS<=0)": lambda e: e.fd_loss == 1,
    "R8 EPS falling YoY (g<0)": lambda e: e.fd_eps_g0 < 0,
    "R9 earnings gap-up >=5% on 2x vol (react)": lambda e: (e.fe_gap >= 5) & (e.fe_react_vol >= 2) & (e.fd_days_since <= 30),
}


def rules(e):
    rows = []
    tr = e[e[MAINR].notna() & e.E1_bar.notna()]
    tr = tr[~tr.duplicated(["ticker", "E1_bar"])]
    rcols = [MAINR, "E1_R_st_1atr_x_s50", "E1_R_st_7pct_x_s50", "E1_R_st_01atr_daylow_x_tr3", "E1_R_st_swing10_x_s50",
             "E3_R_st_01atr_daylow_x_s50"]
    for nm, fn in RULES.items():
        on_all = fn(e).fillna(False) & (e.fd_has == 1)
        on_tr = fn(tr).fillna(False) & (tr.fd_has == 1)
        for grpname, ma, mt in [("rule", on_all, on_tr), ("complement (has fund)", (~fn(e).fillna(False)) & (e.fd_has == 1),
                                                          (~fn(tr).fillna(False)) & (tr.fd_has == 1)),
                                ("no fundamentals", e.fd_has == 0, tr.fd_has == 0)]:
            gp, gt = e[ma], tr[mt]
            d = fl.rdist(gt[MAINR])
            r = dict(rule=nm, group=grpname, weeks=len(gp), big=gp.lbl_big.mean(), leader63=gp.lbl_leader63.mean(),
                     rs90_63=gp.lbl_rs90_63.mean(), x2_252=gp.lbl_2x252.mean(), nh120=gp.y_nh120.mean(),
                     xs126_med=gp.y_xs_qqq126.median(), fwd252_med=gp.y_fwd252.median(), mfe252_med=gp.y_mfe252.median(),
                     **{f"R_{k}": v for k, v in d.items()})
            for c in rcols[1:]:
                r[f"mean_{c}"] = gt[c].mean()
            for h in ("2017-21", "2022-26"):
                r[f"R_mean_{h}"] = gt.loc[gt.half == h, MAINR].mean()
                r[f"big_{h}"] = gp.loc[gp.half == h, "lbl_big"].mean()
            for t in ("QQQ>200", "QQQ<200"):
                r[f"R_mean_{t}"] = gt.loc[gt.tape == t, MAINR].mean()
            for b in sorted(e.rsb.unique()):
                r[f"R_mean_RS{b}"] = gt.loc[gt.rsb == b, MAINR].mean()
                r[f"big_RS{b}"] = gp.loc[gp.rsb == b, "lbl_big"].mean()
            rows.append(r)
    # cross with option 2's own flag (top 10% of its all-feature big model)
    cross = []
    for flag in (1.0, 0.0):
        for nm in ["R1 EPS g>=25% & accelerating", "R3 EPS g>=25% & beat", "R7 losing money (EPS<=0)"]:
            for lab_, msk in [("rule", RULES[nm](tr).fillna(False) & (tr.fd_has == 1)),
                              ("not rule (has fund)", ~RULES[nm](tr).fillna(False) & (tr.fd_has == 1)),
                              ("no fund", tr.fd_has == 0)]:
                gt = tr[(tr.flag10_all_lbl_big == flag) & msk]
                gw = e[(e.flag10_all_lbl_big == flag)]  # noqa: F841 (repo lint; kept as run)
                d = fl.rdist(gt[MAINR])
                cross.append(dict(opt2_flag=int(flag), rule=nm, group=lab_, trades=d.get("n", 0), mean=d.get("mean"),
                                  win=d.get("win"), r10=d.get("share_10r"),
                                  R_2017_21=gt.loc[gt.half == "2017-21", MAINR].mean(),
                                  R_2022_26=gt.loc[gt.half == "2022-26", MAINR].mean()))
    return pd.DataFrame(rows), pd.DataFrame(cross)


def main():
    quick = "--quick" in sys.argv  # noqa: F841 (repo lint; kept as run)
    e, pf = load()
    print("loaded", e.shape, len(pf), "price features", flush=True)
    fd = [c for c in fl.FD if c in e.columns]
    fe = [c for c in fl.FE if c in e.columns]
    coverage(e).to_csv(f"{OUT}/coverage.csv", index=False)
    if "--skip-scan" in sys.argv and os.path.exists(f"{OUT}/scan.csv"):
        return wf_part(e, pf, fd, fe)
    rl, cr = rules(e)
    rl.to_csv(f"{OUT}/rules.csv", index=False)
    cr.to_csv(f"{OUT}/rules_x_opt2flag.csv", index=False)
    print(rl[["rule", "group", "weeks", "big", "leader63", "R_n", "R_mean"]].round(3).to_string(), flush=True)
    dose(e, ["fd_eps_g0", "fd_acc1", "fd_sur0", "fd_beat_n", "fd_dE_p", "fd_ttm_g", "fd_acc_n", "fd_turn", "fd_loss",
             "fd_ttm_ep", "fd_est_g", "fe_react", "fe_gap", "fd_nq"]).to_csv(f"{OUT}/dose.csv", index=False)
    scan(e, fd + fe).to_csv(f"{OUT}/scan.csv", index=False)
    wf_part(e, pf, fd, fe)


def wf_part(e, pf, fd, fe):
    sets = {"price": pf, "price+fund+react": pf + fd + fe}  # lighter run (CPU shared)
    labels = WF_LABELS or LABELS
    preds = wf(e, sets, labels)
    if not TOP:  # fundamentals alone (plus raw RS so it can be read inside RS levels), big only
        preds.update(wf(e, {"fund+react+RS": fd + fe + ["rs"]}, [LABELS[0]]))
    T, cal, B = summarize(e, preds)
    T.to_csv(f"{OUT}/wf_table.csv", index=False)
    B.to_csv(f"{OUT}/wf_boot.csv", index=False)
    json.dump(cal, open(f"{OUT}/calibration.json", "w"), indent=1, default=float)
    pd.DataFrame({f"{a}|{b}": p.astype("float32") for (a, b), p in preds.items()}).assign(
        ticker=e.ticker.values, date=e.date.values).to_parquet(f"{OUT}/preds.parquet")
    print(T.round(4).to_string())
    print(B.round(4).to_string())


if __name__ == "__main__":
    main()
