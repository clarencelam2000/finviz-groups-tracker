"""feature_split.py — which flagged names (5-6 points) and which markets paid (ours). Weekly rows from events_{panel}.parquet, thirds/halves of
each input, by era; f126 and f252 minus QQQ, % that doubled. Rerun: python3 -I feature_split.py wide 5"""
import os, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
EL = Path(os.environ.get("EL", "/tmp/el")); OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out"))
p, minp = sys.argv[1], int(sys.argv[2])
E = pd.read_parquet(EL / f"events_{p}.parquet"); E = E[E.pts >= minp].reset_index(drop=True); t, j = E.t.to_numpy(), E.j.to_numpy()
for k in "RS vol off rsl rise peers r21 r5 px_dd x50 x200 grs rslead63 rsnew63 rslead126 z".split():
    E[k] = np.load(EL / f"feat_{p}/{k}.npy", mmap_mode="r")[t, j].astype(float)
m = pd.read_pickle(EL / f"mkt_{p}.pkl"); q = m.qqq
F = pd.DataFrame(dict(q_x200=(q / m.q200 - 1) * 100, q_x50=(q / m.q50 - 1) * 100, q_up200=((m.q200 / m.q200.shift(21) - 1) * 100), q_dd252=(q / q.rolling(252).max() - 1) * 100,
    q_mdd126=(q / q.rolling(252).max() - 1).rolling(126).min() * 100, q_mdd252=(q / q.rolling(252).max() - 1).rolling(252).min() * 100, q_offlow=(q / q.rolling(252).min() - 1) * 100,
    uni50=m.uni50 * 100, uni200=m.uni200 * 100, uni200_min126=m.uni200.rolling(126).min() * 100, uni200_min252=m.uni200.rolling(252).min() * 100, uni200_chg63=(m.uni200 - m.uni200.shift(63)) * 100, lead50=m.lead50 * 100, lead50_21=m.lead50.rolling(21).mean() * 100,
    n_flag_pct=m.n_flag / m.n_uni * 100, n_flag21=(m.n_flag / m.n_uni).rolling(21).mean() * 100, q_vol=q.pct_change().rolling(63).std() * 100))
for k in F: E["M_" + k] = F[k].to_numpy()[t]
E["era"] = pd.cut(E.yr, [2000, 2012, 2017, 2021, 2026], labels=["02-12", "13-17", "18-21", "22-26"])
E["x126"] = (E.f126 - E.q126) * 100; E["x252"] = (E.f252 - E.q252) * 100
rows = []
for k in [c for c in E.columns if c in "RS vol off rsl rise peers r21 r5 px_dd x50 x200 grs rslead63 rsnew63 rslead126 z".split() or c.startswith("M_")]:
    x = E[k]
    try: b = pd.qcut(x, 5, labels=False, duplicates="drop") if x.nunique() > 5 else x
    except ValueError: continue
    for v, g in E.groupby(b):
        r = dict(feat=k, bin=int(v), lo=g[k].min(), hi=g[k].max(), n=len(g), x126=g.x126.mean(), x252=g.x252.mean(), f126=g.f126.mean() * 100, med=g.f126.median() * 100, dbl=g.dbl.mean() * 100)
        for e, h in g.groupby("era", observed=False): r[e] = h.x126.mean(); 
        rows.append(r)
R = pd.DataFrame(rows); R.to_csv(OUT / f"feature_split_{p}_{minp}.csv", index=False)
pd.set_option("display.width", 220); print(R.round(1).to_string())
E.to_parquet(EL / f"events_feat_{p}_{minp}.parquet")
