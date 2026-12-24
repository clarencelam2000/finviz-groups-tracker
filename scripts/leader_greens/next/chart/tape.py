"""tape.py — family-7 regime check: AUC / per-date IC by tape (QQQ above vs below its 200SMA at t; ours), plus
family-4 medians by quintile. Rerun: python3 -I tape.py  -> out/res_tape.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/tape.py ...`; data is read
from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch files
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
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(_HERE))
import numpy as np, pandas as pd
import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
from analyze import date_ic
O = f"{LG}/next/chart/out/"
T = pd.read_parquet(O + "generic_scored.parquet")
X = pd.read_parquet(f"{LG}/next/chart/data/feat_generic.parquet", columns=["qqq_d200"]).loc[T.index]
T["tape"] = np.where(X.qqq_d200 > 0, "QQQ>200SMA", "QQQ<200SMA")
rows = []
for tp, d in T.groupby("tape"):
    for h in ("y_nh60", "y_rs90_at63"):
        r = dict(tape=tp, label=h, n=int(d[h].notna().sum()))
        for v in ("img120", "img250", "seq120", "hfull", "blend", "blendseq"):
            r[v] = g.auc(d[h], d[f"{v}_{h}"])
        rows.append(r)
    r = dict(tape=tp, label="ic_rank60", n=int(d.y_rank60.notna().sum()))
    for v in ("img120", "img250", "seq120", "hfull", "blend", "blendseq"):
        r[v] = date_ic(d[f"{v}_y_rank60"], d.y_rank60, d.date)[0]
    rows.append(r)
    R = "UR_R_st_01atr_daylow_x_s50"
    for v in ("img120", "seq120", "hfull", "blend"):
        q = d.groupby("date")[f"{v}_y_rank60"].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
        dd = pd.DataFrame({"q": q, "R": d[R], "j": d.j, "k": d.UR_k}).dropna().drop_duplicates(["q", "j", "k"])
        m = dd.groupby("q").R.mean()
        rows.append(dict(tape=tp, label=f"R_Q5_minus_Q1 {v}_rank60", n=len(dd), **{"Q5": m.get(5), "Q1": m.get(1)}))
out = pd.DataFrame(rows)
out.to_csv(O + "res_tape.csv", index=False)
print(out.round(3).to_string())
