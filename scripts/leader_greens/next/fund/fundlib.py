"""Shared helpers for the fundamentals study (leader-greens next/fund). All choices OURS.

attach(events): adds point-in-time EPS features (fd_*) and earnings-reaction features (fe_*) to an event table that has
`date` and `ticker`, using the latest quarter whose availability session (first session after the report date) is
<= the event date. Quarters older than 200 calendar days are treated as missing (stale).
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/fundlib.py ...`; data is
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
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(CODE))
import lg_core as g  # noqa
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

FUND = f"{LG}/next/fund"
PANEL = f"{LG}/panel"

FD = ["fd_eps_g0", "fd_eps_g1", "fd_eps_g2", "fd_acc1", "fd_acc2", "fd_acc_n", "fd_g0_ge25", "fd_g01_ge25", "fd_turn",
      "fd_loss", "fd_ttm_g", "fd_sur0", "fd_sur1", "fd_sur_avg4", "fd_beat_n", "fd_est_g", "fd_nq", "fd_days_since",
      "fd_dE_p", "fd_ttm_ep", "fd_has"]
FE = ["fe_react", "fe_react_xs", "fe_gap", "fe_react_vol", "fe_react_prev", "fe_react_avg4", "fe_since_react"]


def attach(ev, stale_days=200):
    Q = pd.read_parquet(f"{FUND}/quarters.parquet")
    Q = Q.sort_values("avail_date")
    Q["avail_date"] = pd.to_datetime(Q.avail_date).astype("datetime64[ns]")
    e = ev[["date", "ticker"]].copy()
    e["_row"] = np.arange(len(e))
    e["date"] = pd.to_datetime(e.date).astype("datetime64[ns]")
    e = e.sort_values("date")
    cols = ["ticker", "avail_date", "eps", "e4", "ttm"] + [c for c in FD + FE if c in Q.columns]
    m = pd.merge_asof(e, Q[cols], left_on="date", right_on="avail_date", by="ticker", direction="backward")
    m = m.sort_values("_row").reset_index(drop=True)
    m["fd_days_since"] = (m.date - m.avail_date).dt.days
    stale = m.fd_days_since > stale_days
    # price at the event (raw close) for the scale-free features
    C = pd.read_parquet(f"{PANEL}/c.parquet")
    C.index = C.index.astype("datetime64[ns]")
    ci = C.index.get_indexer(m.date)
    cj = C.columns.get_indexer(m.ticker)
    px = np.where((ci >= 0) & (cj >= 0), C.to_numpy()[np.clip(ci, 0, None), np.clip(cj, 0, None)], np.nan)
    m["fd_dE_p"] = (m.eps - m.e4) / px * 100
    m["fd_ttm_ep"] = m.ttm / px * 100
    m["fe_since_react"] = m.fd_days_since
    m["fd_has"] = m.fd_eps_g0.notna().astype(float)
    allc = [c for c in FD + FE if c in m.columns]
    for c in allc:
        if c != "fd_has":
            m.loc[stale, c] = np.nan
    m.loc[stale | m.fd_eps_g0.isna(), "fd_has"] = 0.0
    m["fd_any"] = m.avail_date.notna() & ~stale  # any report on file (EPS may lack a YoY base)
    out = m[allc + ["fd_any"]]
    out.index = ev.index
    return out


def lgbm(seed=0, n_jobs=2, n_estimators=300):
    import lightgbm as lgb
    return lgb.LGBMClassifier(n_jobs=n_jobs, n_estimators=n_estimators, learning_rate=0.03, num_leaves=15,
                              min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5,
                              verbose=-1, random_state=seed)


def calib(y, p, k=10):
    d = pd.DataFrame({"y": y, "p": p}).dropna()
    if len(d) < 100:
        return [], np.nan, np.nan
    q = pd.qcut(d.p.rank(method="first"), k, labels=False)
    tab = [dict(decile=int(i) + 1, pred=float(gp.p.mean()), actual=float(gp.y.mean()), n=len(gp)) for i, gp in d.groupby(q)]
    brier = float(((d.p - d.y) ** 2).mean())
    ece = float(np.mean([abs(t["pred"] - t["actual"]) for t in tab]))
    return tab, brier, ece


def prec_at_k_by_date(dates, y, p, k):
    d = pd.DataFrame({"d": dates, "y": y, "p": p}).dropna()
    top = d.sort_values("p", ascending=False).groupby("d").head(k)
    return float(top.y.mean())


def ic_by_date(dates, x, y, min_n=20):
    d = pd.DataFrame({"d": dates, "x": x, "y": y}).dropna()
    ics = d.groupby("d").apply(lambda z: z.x.rank().corr(z.y.rank()) if len(z) >= min_n else np.nan,
                               include_groups=False).dropna()
    if len(ics) < 5:
        return np.nan, np.nan, 0
    return float(ics.mean()), float(ics.mean() / (ics.std() / np.sqrt(len(ics)))), int(len(ics))


def rdist(r):
    d = g.dist(r)
    return {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in d.items()}


def fmt_d(d):
    if d.get("n", 0) == 0:
        return "n 0"
    return (f"n {d['n']}, mean {d['mean']:+.2f}R, med {d['median']:+.2f}, win {d['win']*100:.1f}%, avg win {d['avg_win']:+.2f}, "
            f"avg loss {d['avg_loss']:+.2f}, 5R+ {d['share_5r']*100:.1f}%, 10R+ {d['share_10r']*100:.1f}%, max {d['max']:.0f}, PF {d['pf']:.2f}")
