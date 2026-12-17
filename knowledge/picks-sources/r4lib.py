import numpy as np, pandas as pd
from evlib import ev, fmt
T = pd.read_pickle("r4_trades.pkl")
T["both"] = T.t_my_up & T.t_up_or_ftd
T = T.sort_values(["sym", "j", "setup"]).drop_duplicates(["sym", "j"]).reset_index(drop=True)  # same-day setups = same trade
T["exit_j"] = T.j + T.hold
first21 = (T.setup == "uar_ema21") & (T.peak21_atr20 >= 2) & (T.touch21_since == 0)
T["first21"] = first21
CHK = {"rs98": T.rs >= 98, "dvol175": T.dollar_vol_m >= 175, "adr3": T.adr_pct >= 3, "stop1": T.stop_pct >= 1,
       "ext21": (T.ext21_atr >= 0.45) | first21, "fresh": (T.cluster20 <= 2) & (T.days_in20_of20 < 17)}
T["pts"] = sum(v.astype(int) for v in CHK.values())
T["base"] = T.e9_up & T.e21_up & (T.stop_atr <= 1)

def positions(d):
    """One open position per stock: drop an entry while an earlier kept entry in that stock is still open."""
    d = d.sort_values(["sym", "j"]); keep = []; last = {}
    for i, s, j, x in zip(d.index, d.sym.to_numpy(), d.j.to_numpy(), d.exit_j.to_numpy()):
        if j > last.get(s, -1):
            keep.append(i); last[s] = x
    return d.loc[keep]
def show(lab, d, col="r"):
    e = ev(d, rc=col)
    print(f"{lab:60s} {fmt(e)}"); return e
