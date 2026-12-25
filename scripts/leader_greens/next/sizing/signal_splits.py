"""signal_splits.py — trade-level read behind each static sizing rule (leader-greens next/sizing, 2026-12-24).

For every static rule's '+' tier (1 = more risk) on every set: n, mean R, median, win %, 10R+ share, mean R without the
top 3, for tier 1 vs tier 0, in 2018-21 and 2022-26. All signals, no account (so capacity plays no part). Ours.
Rerun: python3 -I signal_splits.py   (after prep_sizing.py; writes signal_splits.csv)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/sizing/signal_splits.py ...`;
data is read from and written to $LG_ROOT/next/sizing/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big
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
from pathlib import Path

sys.path.insert(0, str(_HERE))
import numpy as np
import pandas as pd

import sim_sizing as M

HERE = Path(f"{LG}/next/sizing")


def d(r):
    r = r[np.isfinite(r)]
    if len(r) == 0:
        return dict(n=0)
    s = np.sort(r)[::-1]
    return dict(n=len(r), mean=r.mean(), median=np.median(r), win=(r > 0).mean(), r10=(r >= 10).mean(),
                ex_top3=s[3:].mean() if len(r) > 3 else np.nan)


rows = []
for name in ("brk_all", "brk_g3", "lab30"):
    X = pd.read_parquet(HERE / f"trades_{name}.parquet")
    if name == "lab30":
        X = M.etype_stream(X)
    h = np.where(X.year <= 2021, "2018-21", "2022-26")
    for fam, rule, st, dr, t in M.static_rules(X, name):
        if dr != "+":
            continue
        for half in ("all", "2018-21", "2022-26"):
            m = np.ones(len(X), bool) if half == "all" else (h == half)
            for lab_, sel in (("tier1", t >= 0.999), ("tier0", t <= 0.001)):
                rows.append(dict(set=name, family=fam, rule=rule, setting=st, half=half, side=lab_, **d(X.R.to_numpy()[m & sel])))
S = pd.DataFrame(rows)
S.to_csv(HERE / "signal_splits.csv", index=False)
P = S.pivot_table(index=["set", "family", "rule", "setting", "half"], columns="side", values=["n", "mean", "ex_top3"]).round(2)
pd.set_option("display.width", 250)
print(P.to_string())
