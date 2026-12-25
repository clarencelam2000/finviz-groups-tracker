"""By-year read of the main fundamental rules through entries (rule vs complement, both with fundamentals). OURS.

Rerun:
    python3 -I scripts/leader_greens/next/fund/followup_years.py
Output: fund/years.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/fund/followup_years.py ...`;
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
    for name in ("opt1", "opt2", "top"):
        e, labs = fs.load(name)
        e["year"] = e.date.dt.year
        has = e.fd_has == 1
        for nm, fn in fs.RULES.items():
            if fn is None:
                q = e.sq if nm.startswith("surprise") else e.rq
                on, off = (q >= 4) & has, (q < 1) & has
            else:
                v = fn(e).fillna(False)
                on, off = v & has, ~v & has
            for y, gp in e.groupby("year"):
                t = gp[gp.trade_ok]
                r1, r0 = t.loc[on[t.index], "R"], t.loc[off[t.index], "R"]
                rows.append(dict(sample=name, rule=nm, year=y, n_on=len(r1), n_off=len(r0), R_on=r1.mean(), R_off=r0.mean(),
                                 d_R=r1.mean() - r0.mean(), lab=labs[0], lab_on=gp.loc[on[gp.index], labs[0]].mean(),
                                 lab_off=gp.loc[off[gp.index], labs[0]].mean(),
                                 xs_on=gp.loc[on[gp.index], "xs"].median(), xs_off=gp.loc[off[gp.index], "xs"].median()))
    Y = pd.DataFrame(rows)
    Y.to_csv(f"{fl.FUND}/years.csv", index=False)
    pv = Y.pivot_table(index=["sample", "rule"], columns="year", values="d_R").round(2)
    pd.set_option("display.width", 250)
    print(pv.to_string())
    print(Y.pivot_table(index=["sample", "rule"], columns="year", values="xs_on").round(1).sub(
        Y.pivot_table(index=["sample", "rule"], columns="year", values="xs_off").round(1)).to_string())


if __name__ == "__main__":
    main()
