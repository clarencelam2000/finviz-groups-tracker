"""edge1_variant.py — checklist item 'pieces point the same way': RS and RS-rise each point the wrong way on R in one half
alone, so re-run the live comparison with the 4 inputs that point the right way on both lbl_big and R in both halves
(vol63, off_low252, rsl_dd252, peers_rs90). Ours. Rerun: python3 -I edge1_variant.py (~2 min, after edge1_emergence.py)."""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import sys, json
import numpy as np, pandas as pd  # noqa: F401  (study code kept as run)
sys.path.insert(0, LG_ROOT + "/next/edges")
import edge1_emergence as e1, common as c, lg_core as g
full = dict(e1.INPUTS)
e1.INPUTS = {k: v for k, v in full.items() if k in ("vol63", "off_low252", "rsl_dd252", "peers_rs90")}
df = e1.load()
df["PTS"] = np.nan
for Y in range(2020, 2027):
    tr = df[(df.year < Y - 1) & df.lbl_big.notna()]
    df.loc[df.year == Y, "PTS"] = e1.score_points(df[df.year == Y], e1.fit_points(tr))
w = df[(df.year >= 2020) & df.lbl_big.notna() & df.PTS.notna()]
out = {"auc_big": round(g.auc(w.lbl_big.values, w.PTS.values), 3), "dose": w.groupby("PTS").lbl_big.agg(["size", "mean"]).round(4).reset_index().to_dict("records")}
D = c.load_D()
E = c.entries_R(D, df.t.values, df.j.values, look=20, cols={c.MAIN, "R_st_prior_low_x_s50"}); E.index = df.index
for k in (3, 4):
    f = (df.PTS >= k) & (df.year >= 2020)
    rest = (df.PTS < k) & (df.year >= 2020)
    for en in ("pdh", "close"):
        a = c.dedup(df[f].join(E), f"{en}_bar"); b = c.dedup(df[rest].join(E), f"{en}_bar")
        out[f"k{k}_{en}"] = dict(flag=c.ev(a[f"{en}_{c.MAIN}"]), rest_mean=round(b[f"{en}_{c.MAIN}"].mean(), 3),
                                 h=[round(a[f"{en}_{c.MAIN}"][a.half == h].mean(), 3) for h in (1, 2)],
                                 prior_low=[round(a[f"{en}_R_st_prior_low_x_s50"].mean(), 3), round(b[f"{en}_R_st_prior_low_x_s50"].mean(), 3)],
                                 big=round(df[f & df.lbl_big.notna()].lbl_big.mean() * 100, 2), per_night=float(df[f].groupby("date").size().median()),
                                 years=(a.groupby("year")[f"{en}_{c.MAIN}"].mean() - b.groupby("year")[f"{en}_{c.MAIN}"].mean()).round(2).to_dict())
json.dump(out, open(c.HERE / "edge1_variant4.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
