"""Beyond the price model: inside per-date quintiles of the price-only walk-forward score, do fundamental rules still
separate outcomes (E1 R, excess vs QQQ 126, label rate)? OURS.

Rerun (after eval_opt2.py for opt2 and top):
    python3 -I scripts/leader_greens/next/fund/followup_resid.py
Output: fund/resid_opt2_top.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/followup_resid.py ...`;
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
import numpy as np  # noqa: F401 (repo lint; kept as run)
import pandas as pd

sys.path.insert(0, str(_HERE))
import followup_strata as fs  # noqa
import fundlib as fl  # noqa


def main():
    rows = []
    for name, lab in (("opt2", "lbl_big"), ("top", "lbl_2x252")):
        e, labs = fs.load(name)
        P = pd.read_parquet(f"{fl.FUND}/{name}/preds.parquet")
        P["date"] = pd.to_datetime(P.date)
        e = e.merge(P[["date", "ticker", f"{lab}|price"]], on=["date", "ticker"], how="left")
        e = e[e[f"{lab}|price"].notna()].copy()
        e["pq"] = (e.groupby("date")[f"{lab}|price"].rank(pct=True) * 5).clip(0, 4.999).astype(int) + 1
        e["sq"] = (e.groupby("date").fd_sur0.rank(pct=True) * 5).clip(0, 4.999)
        e["rq"] = (e.groupby("date").fe_react_vol.rank(pct=True) * 5).clip(0, 4.999)
        has = e.fd_has == 1
        for nm, fn in fs.RULES.items():
            if fn is None:
                q = e.sq if nm.startswith("surprise") else e.rq
                on, off = (q >= 4) & has, (q < 1) & has
            else:
                v = fn(e).fillna(False)
                on, off = v & has, ~v & has
            for pq, gp in e.groupby("pq"):
                t = gp[gp.trade_ok]
                r1, r0 = t.loc[on[t.index], "R"], t.loc[off[t.index], "R"]
                rows.append(dict(sample=name, rule=nm, price_q=pq, n_on=len(r1), n_off=len(r0), R_on=r1.mean(), R_off=r0.mean(),
                                 d_R=r1.mean() - r0.mean(), lab_on=gp.loc[on[gp.index], lab].mean(),
                                 lab_off=gp.loc[off[gp.index], lab].mean(), xs_on=gp.loc[on[gp.index], "xs"].mean(),
                                 xs_off=gp.loc[off[gp.index], "xs"].mean(),
                                 R_on_h2=t.loc[on[t.index] & (t.date.dt.year >= 2022), "R"].mean(),
                                 R_off_h2=t.loc[off[t.index] & (t.date.dt.year >= 2022), "R"].mean()))
    R = pd.DataFrame(rows)
    R.to_csv(f"{fl.FUND}/resid_opt2_top.csv", index=False)
    pd.set_option("display.width", 250)
    print(R.round(3).to_string())


if __name__ == "__main__":
    main()
