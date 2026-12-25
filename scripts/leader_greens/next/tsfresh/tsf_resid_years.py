"""tsf_resid_years.py — year/half/tape split of the tsfresh return-rank head's strict residual (its score rank minus a
leave-one-block-out LightGBM explanation from the 141 hand features), through the chart study's U&R entry (ours).
Rerun: python3 -I tsf_resid_years.py  -> out/res_resid_rank60_years.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/tsfresh/tsf_resid_years.py ...`;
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
import sys
sys.path.insert(0, str(_HERE)); sys.path.insert(0, str(CODE))
import numpy as np, pandas as pd, lightgbm as lgb
import tsf_model as tm, tsf_analyze as ta, lg_core as g  # noqa: F401 (repo lint; kept as run)
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
G = pd.read_parquet(ta.O / "generic_scored.parquet")
Xg = pd.read_parquet(ta.CH / "data/feat_generic.parquet").loc[G.index]
out = []
for nm in ("tsf", "hand_bag", "hand_full"):
    yy = ta.prank(G[f"{nm}_y_rank60"], G.date)
    pp = np.full(len(G), np.nan)
    for Y, Y2 in tm.FOLDS:
        te = ((G.year >= Y) & (G.year <= Y2)).to_numpy()
        pp[te] = lgb.LGBMRegressor(**dict(tm.P, n_estimators=200)).fit(Xg[~te], yy[~te]).predict(Xg[te])
    for kind, s in (("strict_resid", yy - pp), ("raw", yy)):
        q = ta.quint(s, G.date.to_numpy(), G)
        d = pd.DataFrame({"q": q, "R": G[ta.RCOL].to_numpy(), "j": G.j.to_numpy(), "k": G.UR_k.to_numpy(), "year": G.year.to_numpy(),
                          "up": G.tape_up.to_numpy(), "fwd": G.y_fwd60.to_numpy()}).dropna(subset=["q"])
        t = d.dropna(subset=["R"]).drop_duplicates(["q", "j", "k"])
        r = dict(score=nm, kind=kind, Q1=t[t.q == 1].R.mean(), Q5=t[t.q == 5].R.mean(), n5=int((t.q == 5).sum()),
                 Q5_win=(t[t.q == 5].R > 0).mean(), Q1_win=(t[t.q == 1].R > 0).mean(),
                 medfwd60_Q5=d[d.q == 5].fwd.median(), medfwd60_Q1=d[d.q == 1].fwd.median())
        for Yr in range(2020, 2027):
            tt = t[t.year == Yr]; r[f"sp_{Yr}"] = tt[tt.q == 5].R.mean() - tt[tt.q == 1].R.mean()
        for hn, mk in (("h1", t.year <= 2021), ("h2", t.year >= 2022), ("up", t.up.astype(bool)), ("down", ~t.up.astype(bool))):
            tt = t[mk]; r[f"sp_{hn}"] = tt[tt.q == 5].R.mean() - tt[tt.q == 1].R.mean()
        r["sp_ex_max"] = t[t.q == 5].R.drop(t[t.q == 5].R.idxmax()).mean() - t[t.q == 1].R.mean()
        out.append(r)
R = pd.DataFrame(out); R.to_csv(ta.O / "res_resid_rank60_years.csv", index=False)
pd.set_option("display.width", 250); print(R.round(3).to_string())
