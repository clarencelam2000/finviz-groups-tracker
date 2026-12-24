"""trades_extra.py — option 3: non-R families for the member trades (ours): path (new 252 closing high within 60,
+3 ATR before -1 ATR in 20 sessions), leadership (RS >= 90 / >= 80 at +21/+63/+126), time/opportunity (fwd 63 return
minus QQQ, minus the median liquid name, minus the median liquid RS >= 90 name; return per day held on the main R
trade), inside vs outside ignited groups for every definition, same-date matched.
Writes trades_extra.csv. Rerun: python3 -I trades_extra.py (~3 min)
"""
import sys
import warnings

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

warnings.filterwarnings("ignore")
OUT = Path("/mnt/project-files/leader-greens/opt3")


def main():
    D = g.base(g.load())
    C, H, L, A, RS = (D[k].to_numpy(float) for k in ("C", "H", "L", "A", "RS"))
    hi = D["hi252"].to_numpy(float)
    q = D["qqq"].to_numpy(float)
    n = len(C)
    f63 = (D["C"].shift(-63) / D["C"] - 1) * 100
    med_u = f63.where(D["liq"]).median(axis=1).to_numpy()
    med_l = f63.where(D["liq"] & (D["RS"] >= 90)).median(axis=1).to_numpy()
    f63 = f63.to_numpy()
    T = pd.read_parquet(OUT / "trades.parquet")
    t, j = T.t.to_numpy(), T.j.to_numpy()
    Y = {}
    for h in (21, 63, 126):
        ok = t + h < n
        tt = np.minimum(t + h, n - 1)
        Y[f"y_rs90_at{h}"] = np.where(ok, (RS[tt, j] >= 90).astype(float), np.nan)
        Y[f"y_rs80_at{h}"] = np.where(ok, (RS[tt, j] >= 80).astype(float), np.nan)
    Y["y_xsq63"] = f63[t, j] - (np.r_[q[63:], np.full(63, np.nan)] / q - 1)[t] * 100
    Y["y_xsuniv63"] = f63[t, j] - med_u[t]
    Y["y_xsleaders63"] = f63[t, j] - med_l[t]
    nh60, race = np.full(len(T), np.nan), np.full(len(T), np.nan)
    for r_ in range(len(T)):
        a, b = t[r_], j[r_]
        if a + 60 < n:
            nh60[r_] = float(np.nanmax(C[a + 1:a + 61, b]) > max(hi[a, b], C[a, b]))
        if a + 20 < n:
            up, dn = C[a, b] + 3 * A[a, b], C[a, b] - A[a, b]
            hh, ll = H[a + 1:a + 21, b] >= up, L[a + 1:a + 21, b] <= dn
            iu = np.argmax(hh) if hh.any() else 99
            idn = np.argmax(ll) if ll.any() else 99
            race[r_] = 0.5 if iu == 99 and idn == 99 else float(iu < idn)
    Y["y_nh60"], Y["y_race3_1"] = nh60, race
    Y["y_r_per_day"] = T["R_st_01atr_daylow_x_s50"] / T.hold_main.clip(lower=1)
    for k, v in Y.items():
        T[k] = v
    defs = [c[4:] for c in T.columns if c.startswith("age_")]
    rows = []
    for dn in defs:
        a = T[f"age_{dn}"]
        ins = a < 63
        out_ = (a >= 126) & T.t.isin(set(T.loc[ins, "t"]))
        for y in Y:
            ai = T[ins].groupby("t")[y].agg(["mean", "size"])
            bo = T[out_].groupby("t")[y].mean()
            jn = ai.join(bo.rename("o"), how="inner").dropna()
            rows.append(dict(defn=dn, outcome=y, inside=T.loc[ins, y].mean(), outside=T.loc[out_, y].mean(),
                             matched_diff=float(np.average(jn["mean"] - jn["o"], weights=jn["size"])) if len(jn) else np.nan,
                             n_in=int(T.loc[ins, y].notna().sum())))
    R = pd.DataFrame(rows)
    R.to_csv(OUT / "trades_extra.csv", index=False)
    pd.set_option("display.width", 250)
    print(R.pivot(index="defn", columns="outcome", values="matched_diff").round(3).to_string())
    b = R[R.defn == "C_thrust_40_80_10"]
    print(b.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
