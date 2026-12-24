"""addon_e6.py — E6 = the U&R of the prior-day low FILLED AT THE U&R DAY'S CLOSE (ours), for option 4.

Why: the shared E1 fills at the prior-day low but only on days that CLOSE back above it, and puts the stop under that
day's full low. Both facts are known only at the close, so E1 is optimistic (it drops intraday reclaims that failed by the
close). E6 is the honest version: decide at the close, fill at the close, stop 0.1 ATR under the day's low (owner's U&R
stop) or the other menu stops. Also writes E1/E6 for the random baselines.
Writes opt4/addon_e6.parquet (index = events.parquet index) and opt4/baseline_e6.parquet.
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I addon_e6.py   (~4 min)
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt4")
D = None


def chunk(args):
    E, full = args
    C, H, L, O, A = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A"))
    s50, e21 = D["s50"].to_numpy(float), D["e21"].to_numpy(float)
    n = len(C)
    out = []
    for e in E.itertuples():
        t, j = e.t, e.j
        c, h, l, o, a = C[:, j], H[:, j], L[:, j], O[:, j], A[:, j]
        r = {}
        kk = next((k for k in range(t + 1, min(n - 1, t + 20) + 1) if l[k] < l[k - 1] and c[k] > l[k - 1]), None)
        if kk is None:
            r["E6_lag"] = np.nan
        else:
            r["E6_lag"] = kk - t
            if full:
                mm = g.r_menu(kk, c[kk], h, l, c, o, a, e21[:, j], s50[:, j])
            else:
                mm = {}
                for s in ("st_01atr_daylow", "st_prior_low", "st_8pct", "st_15atr"):
                    sp = g.stop_price(s, kk, c[kk], h, l, a)
                    mm[f"R_{s}_x_s50"] = g.sim2(kk, c[kk], sp, h, l, c, o, a, exit_ma=s50[:, j])[0]
                    mm[f"R_{s}_x_e21"] = g.sim2(kk, c[kk], sp, h, l, c, o, a, exit_ma=e21[:, j])[0]
                    mm[f"R_{s}_x_tr3"] = g.sim2(kk, c[kk], sp, h, l, c, o, a, trail_atr=3.0)[0]
                mm["stop_atr_main"] = (c[kk] - g.stop_price("st_01atr_daylow", kk, c[kk], h, l, a)) / a[kk]
            r.update({f"E6_{x}": v for x, v in mm.items()})
        out.append(r)
    return pd.DataFrame(out, index=E.index)


def main():
    global D
    D = g.base(g.load())
    ev = pd.read_parquet(OUT / "events.parquet", columns=["t", "j", "ex_broad"])
    bl = pd.read_parquet(OUT / "baseline.parquet", columns=["t", "j", "sample"])
    jobs = []
    for ex in (1, 0):
        idx = np.where(ev.ex_broad.values == ex)[0]
        jobs += [(ev.iloc[p], bool(ex)) for p in np.array_split(idx, 24)]
    jobs += [(bl.iloc[p], False) for p in np.array_split(np.arange(len(bl)), 12)]
    with Pool(3) as pool:
        res = pool.map(chunk, jobs)
    nev = 48
    pd.concat(res[:nev]).sort_index().to_parquet(OUT / "addon_e6.parquet")
    b6 = pd.concat(res[nev:]).sort_index()
    pd.concat([bl, b6], axis=1).to_parquet(OUT / "baseline_e6.parquet")
    print("done")


if __name__ == "__main__":
    main()
