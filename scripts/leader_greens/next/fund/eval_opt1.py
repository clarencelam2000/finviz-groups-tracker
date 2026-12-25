"""Do IBD-style fundamentals add lift over price-only features at a leader's first 15% break (option 1 events)?

All definitions, thresholds and tuning OURS. Price features = the 174 option-1 event features + the 160 repo library
features (334). Fundamentals = fd_* (EPS growth/acceleration/surprise, from Yahoo's earnings calendar, point in time);
fe_* = earnings-reaction features (price moves around the report, timed by the report date).

Rerun:
    python3 -I scripts/leader_greens/next/fund/eval_opt1.py
Outputs in fund/opt1/: coverage.csv, scan.csv, dose.csv, wf.json, wf_table.csv, rules.csv, rules_stops.csv, resid.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/eval_opt1.py ...`; data is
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

sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(CODE))
import fundlib as fl  # noqa
import lg_core as g  # noqa
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
from analyze_events import feature_cols  # noqa

warnings.filterwarnings("ignore")
LG = f"{LG}"
OUT = f"{fl.FUND}/opt1"
os.makedirs(OUT, exist_ok=True)
LABELS = ["nh120", "final250", "leg2x_250", "rs90_at63"]
PURGE = {"nh120": 180, "final250": 365, "leg2x_250": 365, "rs90_at63": 95}
MAINR = "E5_R_st_01atr_daylow_x_s50"
CONT = ["xs_qqq120", "fwd250", MAINR]


def load():
    e = pd.read_parquet(f"{LG}/opt1/events_15b.parquet")
    lib = pd.read_parquet(f"{LG}/opt1/lib_15.parquet")
    pf = feature_cols(e) + list(lib.columns)
    e = pd.concat([e, lib], axis=1)
    F = fl.attach(e)
    e = pd.concat([e, F], axis=1)
    e["date"] = pd.to_datetime(e.date)
    e["year"] = e.date.dt.year
    e["half"] = np.where(e.year <= 2021, "2017-21", "2022-26")
    C = pd.read_parquet(f"{fl.PANEL}/c.parquet")
    q = C["QQQ"]
    up = (q > q.rolling(200).mean())
    up.index = up.index.astype("datetime64[ns]")
    e["tape"] = np.where(up.reindex(e.date.astype("datetime64[ns]")).to_numpy(), "QQQ>200", "QQQ<200")
    return e, pf


def coverage(e):
    rows = []
    for key, grp in [("all", e)] + [(f"year {y}", gp) for y, gp in e.groupby("year")] + \
                    [(f"{lab}={v}", gp) for lab in LABELS for v, gp in e.groupby(lab)]:
        rows.append(dict(slice=key, n=len(grp), any_report=grp.fd_any.mean(), has_yoy=grp.fd_has.mean(),
                         has_surprise=grp.fd_sur0.notna().mean(), has_react=grp.fe_react.notna().mean()))
    r = pd.DataFrame(rows)
    # is missingness predictive? outcome rates with vs without
    miss = []
    for lab in LABELS + [MAINR]:
        a = e.loc[e.fd_has == 1, lab].mean()
        b = e.loc[e.fd_has == 0, lab].mean()
        miss.append(dict(outcome=lab, with_fund=a, without_fund=b))
    return r, pd.DataFrame(miss)


def scan(e, feats):
    rows = []
    for f in feats:
        x = e[f]
        r = dict(feature=f, n=int(x.notna().sum()))
        for lab in LABELS:
            r[f"auc_{lab}"] = g.auc(e[lab], x)
            for h, gp in e.groupby("half"):
                r[f"auc_{lab}_{h}"] = g.auc(gp[lab], gp[f])
        for c in CONT:
            ok = x.notna() & e[c].notna()
            r[f"ic_{c}"] = x[ok].rank().corr(e.loc[ok, c].rank()) if ok.sum() > 50 else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def dose(e, feats):
    rows = []
    for f in feats:
        ok = e[f].notna()
        if ok.sum() < 200:
            continue
        x = e.loc[ok, f]
        if x.nunique() <= 5:
            qq = x
        else:
            qq = pd.qcut(x.rank(method="first"), 5, labels=False) + 1
        for v, gp in e[ok].groupby(qq.values):
            d = dict(feature=f, bin=v, n=len(gp), lo=float(gp[f].min()), hi=float(gp[f].max()))
            for lab in LABELS:
                d[lab] = gp[lab].mean()
            d["xs_qqq120_med"] = gp.xs_qqq120.median()
            r = gp[MAINR].dropna()
            d["E5_n"], d["E5_mean"], d["E5_win"] = len(r), r.mean(), (r > 0).mean()
            rows.append(d)
        r = e.loc[~ok, MAINR].dropna()
        rows.append(dict(feature=f, bin="missing", n=int((~ok).sum()), **{lab: e.loc[~ok, lab].mean() for lab in LABELS},
                         xs_qqq120_med=e.loc[~ok, "xs_qqq120"].median(), E5_n=len(r), E5_mean=r.mean(), E5_win=(r > 0).mean()))
    return pd.DataFrame(rows)


def wf(e, sets, labels, seeds=(0, 1, 2), years=range(2019, 2027)):
    preds = {}
    for lab in labels:
        yv = e[lab].astype(float)
        for name, feats in sets.items():
            p = pd.Series(np.nan, index=e.index)
            for Y in years:
                start = pd.Timestamp(f"{Y}-01-01")
                tr = (e.date < start - pd.Timedelta(days=PURGE[lab])) & yv.notna()
                te = (e.year == Y) & yv.notna()
                if tr.sum() < 300 or te.sum() < 30:
                    continue
                ps = []
                for s in seeds:
                    m = fl.lgbm(seed=s)
                    m.fit(e.loc[tr, feats], yv[tr])
                    ps.append(m.predict_proba(e.loc[te, feats])[:, 1])
                p[te] = np.mean(ps, axis=0)
            preds[(lab, name)] = p
            print(lab, name, "auc", round(g.auc(yv[p.notna()], p[p.notna()]), 3), flush=True)
    return preds


def summarize(e, preds, rng=np.random.default_rng(0)):
    rows, cal = [], {}
    for (lab, name), p in preds.items():
        yv = e[lab].astype(float)
        m = p.notna() & yv.notna()
        y_, p_ = yv[m].to_numpy(), p[m].to_numpy()
        tab, brier, ece = fl.calib(y_, p_)
        cal[f"{lab}|{name}"] = tab
        r = dict(label=lab, set=name, n=int(m.sum()), base=float(y_.mean()), auc=g.auc(y_, p_),
                 lift10=g.lift_top(y_, p_, 0.1), lift20=g.lift_top(y_, p_, 0.2), brier=brier, ece=ece)
        # precision@k inside each test year (top 10% / top 50 per year)
        r["prec_top10pct"] = float(y_[p_ >= np.quantile(p_, 0.9)].mean())
        for h in ("2017-21", "2022-26"):
            mh = m & (e.half == h)
            r[f"auc_{h}"] = g.auc(yv[mh], p[mh])
        # R through entries by prediction quintile (E5, owner stop, 50SMA exit)
        qn = pd.qcut(p[m].rank(method="first"), 5, labels=False) + 1
        R = e.loc[m, MAINR]
        for qv in (1, 5):
            rr = R[qn == qv].dropna()
            r[f"E5_q{qv}_n"], r[f"E5_q{qv}_mean"], r[f"E5_q{qv}_win"] = len(rr), rr.mean(), (rr > 0).mean()
        r["xs_qqq120_q5_med"] = e.loc[m, "xs_qqq120"][qn == 5].median()
        r["xs_qqq120_q1_med"] = e.loc[m, "xs_qqq120"][qn == 1].median()
        rows.append(r)
    T = pd.DataFrame(rows)
    # paired bootstrap of AUC differences vs price-only
    boots = []
    for lab in T.label.unique():
        base = preds[(lab, "price")]
        for name in T[T.label == lab].set.unique():
            if name == "price":
                continue
            p2 = preds[(lab, name)]
            yv = e[lab].astype(float)
            m = base.notna() & p2.notna() & yv.notna()
            y_, a_, b_ = yv[m].to_numpy(), base[m].to_numpy(), p2[m].to_numpy()
            d = []
            for _ in range(300):
                ix = rng.integers(0, len(y_), len(y_))
                d.append(g.auc(y_[ix], b_[ix]) - g.auc(y_[ix], a_[ix]))
            d = np.array(d)
            boots.append(dict(label=lab, set=name, d_auc=g.auc(y_, b_) - g.auc(y_, a_), lo=np.nanpercentile(d, 5),
                              hi=np.nanpercentile(d, 95), p_le0=float((d <= 0).mean())))
    return T, cal, pd.DataFrame(boots)


RULES = {
    "R1 EPS g>=25% & accelerating": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_acc1 > 0),
    "R2 EPS g>=25% two quarters": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_eps_g1 >= 25),
    "R3 EPS g>=25% & beat": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_sur0 > 0),
    "R4 CAN-SLIM-ish: g>=25, accel, TTM g>=25": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_acc1 > 0) & (e.fd_ttm_g >= 25),
    "R5 2-3 quarters accelerating": lambda e: e.fd_acc_n >= 2,
    "R6 big beat >=10% & positive reaction": lambda e: (e.fd_sur0 >= 10) & (e.fe_react > 0),
    "R7 losing money (EPS<=0)": lambda e: e.fd_loss == 1,
    "R8 EPS falling YoY (g<0)": lambda e: e.fd_eps_g0 < 0,
}


def rules(e):
    rows, srows = [], []
    rcols = [c for c in e.columns if c.startswith("E5_R_st_") and c.endswith("_x_s50")] + \
            ["E5_R_st_01atr_daylow_x_e21", "E5_R_st_01atr_daylow_x_tr3", "E5_R_st_01atr_daylow_x_t60",
             "E5_R_st_01atr_daylow_x_s50_be1"]
    for nm, fn in RULES.items():
        on = fn(e).fillna(False) & (e.fd_has == 1)
        off = (~fn(e).fillna(False)) & (e.fd_has == 1)
        for grpname, msk in [("rule", on), ("complement (has fund)", off), ("no fundamentals", e.fd_has == 0)]:
            gp = e[msk]
            d = fl.rdist(gp[MAINR].dropna())
            r = dict(rule=nm, group=grpname, events=len(gp), **{lab: gp[lab].mean() for lab in LABELS + ["nh60", "nh250"]},
                     xs_qqq120_med=gp.xs_qqq120.median(), fwd250_med=gp.fwd250.median(),
                     days_to_nh_med=gp.days_to_nh.median(), **{f"R_{k}": v for k, v in d.items()})
            for h in ("2017-21", "2022-26"):
                r[f"R_mean_{h}"] = gp.loc[gp.half == h, MAINR].mean()
                r[f"nh120_{h}"] = gp.loc[gp.half == h, "nh120"].mean()
            for t in ("QQQ>200", "QQQ<200"):
                r[f"R_mean_{t}"] = gp.loc[gp.tape == t, MAINR].mean()
            rows.append(r)
            if grpname != "no fundamentals":
                for c in rcols:
                    srows.append(dict(rule=nm, group=grpname, col=c, n=int(gp[c].notna().sum()), mean=gp[c].mean(),
                                      win=(gp[c].dropna() > 0).mean()))
    return pd.DataFrame(rows), pd.DataFrame(srows)


def resid(e, preds):
    """Within quintiles of the price-only walk-forward score, does the IBD rule still separate outcomes?"""
    rows = []
    for lab in ["nh120", "final250"]:
        p = preds[(lab, "price")]
        m = p.notna() & (e.fd_has == 1)
        qn = pd.qcut(p[m].rank(method="first"), 5, labels=False) + 1
        sub = e[m].assign(q=qn.values)
        on = RULES["R1 EPS g>=25% & accelerating"](sub)
        for qv, gp in sub.groupby("q"):
            o = on[gp.index]
            rows.append(dict(label=lab, price_q=qv, n_on=int(o.sum()), n_off=int((~o).sum()), rate_on=gp.loc[o, lab].mean(),
                             rate_off=gp.loc[~o, lab].mean(), E5_on=gp.loc[o, MAINR].mean(), E5_off=gp.loc[~o, MAINR].mean()))
    return pd.DataFrame(rows)


def main():
    e, pf = load()
    fd = [c for c in fl.FD if c in e.columns]
    fe = [c for c in fl.FE if c in e.columns]
    cov, miss = coverage(e)
    cov.to_csv(f"{OUT}/coverage.csv", index=False)
    miss.to_csv(f"{OUT}/missing_vs_outcome.csv", index=False)
    print(cov.head(12).to_string(), flush=True)
    sc = scan(e, fd + fe)
    sc.to_csv(f"{OUT}/scan.csv", index=False)
    dz = dose(e, ["fd_eps_g0", "fd_acc1", "fd_eps_g1", "fd_sur0", "fd_beat_n", "fd_dE_p", "fd_ttm_g", "fd_acc_n", "fd_turn",
                  "fd_loss", "fd_ttm_ep", "fe_react", "fe_react_xs", "fe_gap", "fd_est_g", "fd_nq"])
    dz.to_csv(f"{OUT}/dose.csv", index=False)
    rl, rs = rules(e)
    rl.to_csv(f"{OUT}/rules.csv", index=False)
    rs.to_csv(f"{OUT}/rules_stops.csv", index=False)
    sets = {"price": pf, "price+fund": pf + fd, "price+fund+react": pf + fd + fe, "fund+react only": fd + fe,
            "fund only": fd}
    preds = wf(e, sets, LABELS)
    T, cal, B = summarize(e, preds)
    T.to_csv(f"{OUT}/wf_table.csv", index=False)
    B.to_csv(f"{OUT}/wf_boot.csv", index=False)
    json.dump(cal, open(f"{OUT}/calibration.json", "w"), indent=1, default=float)
    resid(e, preds).to_csv(f"{OUT}/resid.csv", index=False)
    pd.DataFrame({f"{a}|{b}": p for (a, b), p in preds.items()}).assign(ticker=e.ticker, date=e.date).to_parquet(
        f"{OUT}/preds.parquet")
    print(T.round(3).to_string())
    print(B.round(3).to_string())


if __name__ == "__main__":
    main()
