"""Is a fundamental effect just volatility / RS in disguise? Within-strata comparisons (OURS).

For each sample (opt1 breaks, opt2 emergence weeks, top-RS weeks) and each rule, compare rule vs complement inside
strata of (RS bucket x per-date ATR% quintile), then average the within-stratum differences weighted by the smaller
group's count. Also the same for a few univariate features (top vs bottom quintile within strata).

Rerun:
    python3 -I scripts/leader_greens/next/fund/followup_strata.py
Output: fund/strata.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/followup_strata.py ...`;
data is read from and written to $LG_ROOT/next/fund/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big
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
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(_HERE))
import fundlib as fl  # noqa

LG = f"{LG}"
RULES = {
    "R1 g>=25 & accel": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_acc1 > 0),
    "R2 g>=25 two qtrs": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_eps_g1 >= 25),
    "R3 g>=25 & beat": lambda e: (e.fd_eps_g0 >= 25) & (e.fd_sur0 > 0),
    "R6 beat>=10 & up reaction": lambda e: (e.fd_sur0 >= 10) & (e.fe_react > 0),
    "R7 losing money": lambda e: e.fd_loss == 1,
    "R9 earnings gap>=5% on 2x vol (<=30d)": lambda e: (e.fe_gap >= 5) & (e.fe_react_vol >= 2) & (e.fd_days_since <= 30),
    "surprise top quintile (date)": None,
    "react volume top quintile (date)": None,
}


def load(name):
    if name == "opt1":
        e = pd.read_parquet(f"{LG}/opt1/events_15b.parquet", columns=["date", "ticker", "rs", "atrp", "nh120", "final250",
                                                                          "leg2x_250", "rs90_at63", "xs_qqq120",
                                                                          "E5_R_st_01atr_daylow_x_s50"])
        e = e.rename(columns={"E5_R_st_01atr_daylow_x_s50": "R", "xs_qqq120": "xs"})
        labs = ["nh120", "final250", "leg2x_250", "rs90_at63"]
        e["trade_ok"] = True
    else:
        path = f"{LG}/opt2/events.parquet" if name == "opt2" else f"{fl.FUND}/top/events.parquet"
        e = pd.read_parquet(path, columns=["date", "ticker", "rs", "atrp", "lbl_big", "lbl_leader63", "lbl_2x252",
                                           "y_nh120", "y_xs_qqq126", "E1_R_st_01atr_daylow_x_s50", "E1_bar"])
        e = e.rename(columns={"E1_R_st_01atr_daylow_x_s50": "R", "y_xs_qqq126": "xs"})
        labs = ["lbl_big", "lbl_leader63", "lbl_2x252", "y_nh120"]
        e["trade_ok"] = e.R.notna() & ~e.duplicated(["ticker", "E1_bar"])
    F = fl.attach(e)
    e = pd.concat([e, F], axis=1)
    e["date"] = pd.to_datetime(e.date)
    e["rsb"] = pd.qcut(e.rs.rank(method="first"), 3, labels=False)
    if name == "opt1":  # few events per date: ATR% quintile by year
        # NOTE (review 2026-12-24): these per-year cut points use the whole calendar year's events, so an event's fifth
        # depends on later events in its year; not live-computable as written (a trailing-window cut would be).
        e["vq"] = e.groupby(e.date.dt.year).atrp.transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
        e["sq"] = e.groupby(e.date.dt.year).fd_sur0.transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
        e["rq"] = e.groupby(e.date.dt.year).fe_react_vol.transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
    else:
        e["vq"] = (e.groupby("date").atrp.rank(pct=True) * 5).clip(0, 4.999).astype(int)
        e["sq"] = (e.groupby("date").fd_sur0.rank(pct=True) * 5).clip(0, 4.999)
        e["rq"] = (e.groupby("date").fe_react_vol.rank(pct=True) * 5).clip(0, 4.999)
    return e, labs


def within(e, on, off, cols):
    res = {c: [0.0, 0.0] for c in cols}
    raw = {}
    for (a, b), gp in e.groupby(["rsb", "vq"]):
        o, f = on[gp.index], off[gp.index]
        for c in cols:
            sub = gp if c != "R" else gp[gp.trade_ok]
            oo, ff = o[sub.index], f[sub.index]
            x1, x0 = sub.loc[oo, c].dropna(), sub.loc[ff, c].dropna()
            w = min(len(x1), len(x0))
            if w < 20:
                continue
            res[c][0] += w * (x1.mean() - x0.mean())
            res[c][1] += w
    for c in cols:
        x1 = e.loc[on & (e.trade_ok if c == "R" else True), c]
        x0 = e.loc[off & (e.trade_ok if c == "R" else True), c]
        raw[c] = x1.mean() - x0.mean()
    return {c: (res[c][0] / res[c][1] if res[c][1] else np.nan) for c in cols}, raw


def main():
    rows = []
    for name in ("opt1", "opt2", "top"):
        e, labs = load(name)
        cols = labs + ["xs", "R"]
        has = e.fd_has == 1
        for nm, fn in RULES.items():
            if fn is None:
                q = e.sq if nm.startswith("surprise") else e.rq
                on = (q >= 4) & has
                off = (q < 1) & has
            else:
                v = fn(e).fillna(False)
                on, off = v & has, ~v & has
            w, raw = within(e, on, off, cols)
            r = dict(sample=name, rule=nm, n_on=int(on.sum()), n_off=int(off.sum()))
            for c in cols:
                r[f"raw_d_{c}"] = raw[c]
                r[f"strat_d_{c}"] = w[c]
            for h, msk in (("17-21", e.date.dt.year <= 2021), ("22-26", e.date.dt.year >= 2022)):
                w2, _ = within(e[msk], on[msk], off[msk], ["R", labs[0]])
                r[f"strat_d_R_{h}"] = w2["R"]
                r[f"strat_d_{labs[0]}_{h}"] = w2[labs[0]]
            rows.append(r)
            print(name, nm, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, flush=True)
    pd.DataFrame(rows).to_csv(f"{fl.FUND}/strata.csv", index=False)


if __name__ == "__main__":
    main()
