"""baseline_opt4.py — entry baselines for option 4 (ours). Is the R edge the trigger's, or the entry's own?
Samples random liquid stock-days (all names / RS >= 90 leaders / RS < 50 laggards), runs the same entries
(E0 close, E1 U&R prior-day low within 20, E2 21EMA reclaim within 40, E5 prior-day-high break within 20) and the same
stop/exit subset as the control rows of build_opt4.py. Writes opt4/baseline.parquet and tables/baseline.csv.
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I baseline_opt4.py   (~3 min)
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
sys.path.insert(0, "/mnt/project-files/leader-greens/opt4")
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g
import build_opt4 as b

OUT = Path("/mnt/project-files/leader-greens/opt4")


def main():
    D = g.base(g.load())
    b.D = D
    b.MED = b._medians()
    liq = D["liq"].to_numpy(bool)
    RS = D["RS"].to_numpy(float)
    n = len(liq)
    rng = np.random.default_rng(7)
    rows = []
    for name, cond in (("all_liquid", liq), ("rs90_liquid", liq & (RS >= 90)), ("rs_lt50_liquid", liq & (RS < 50))):
        cand = np.argwhere(cond[260:n - 40]) + [260, 0]
        pick = cand[rng.choice(len(cand), 4000, replace=False)]
        rows.append(pd.DataFrame(dict(t=pick[:, 0], j=pick[:, 1], pk=np.inf, sample=name)))
    E = pd.concat(rows, ignore_index=True)
    chunks = [(E.iloc[p], False) for p in np.array_split(np.arange(len(E)), 24)]
    with Pool(3) as pool:
        Y = pd.concat(pool.map(b.outcomes_chunk, chunks)).sort_index()
    df = pd.concat([E, Y], axis=1)
    df["date"] = D["C"].index[df.t].values
    df["half"] = np.where(pd.to_datetime(df.date).dt.year <= 2021, 1, 2)
    df.to_parquet(OUT / "baseline.parquet")
    out = []
    for s, d in df.groupby("sample"):
        for en in ("E0", "E1", "E2", "E5"):
            for rc in ("R_st_01atr_daylow_x_s50", "R_st_prior_low_x_s50", "R_st_01atr_daylow_x_e21", "R_st_8pct_x_s50",
                       "R_st_15atr_x_tr3"):
                c = f"{en}_{rc}"
                x = g.dist(d[c])
                x.update(sample=s, entry=en, rule=rc, h1=d.loc[d.half == 1, c].mean(), h2=d.loc[d.half == 2, c].mean())
                out.append(x)
        x = dict(sample=s, entry="outcomes", rule="", n=len(d), y_sw252=d.y_sw252.mean(), xs_qqq252_med=d.xs_qqq252.median(),
                 xs_qqq252_mean=d.xs_qqq252.mean(), leg2x_252=d.leg2x_252.mean(), y_rs90_at126=d.y_rs90_at126.mean())
        out.append(x)
    pd.DataFrame(out).to_csv(OUT / "tables" / "baseline.csv", index=False)
    print(pd.DataFrame(out)[["sample", "entry", "rule", "n", "mean", "median", "win", "share_5r", "h1", "h2"]].round(3).to_string())


if __name__ == "__main__":
    main()
