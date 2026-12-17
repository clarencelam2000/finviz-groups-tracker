import pandas as pd, numpy as np
from evlib import ev, fmt
FT = pd.read_pickle("feat_trades.pkl")
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
base = FT.setup.str.startswith("uar") & FT.e9_up & FT.e21_up & (FT.stop_atr <= 1)
for mk, mm in (("both", FT.both), ("any", True)):
    d = FT[base & mm]
    print(f"===== market {mk}  base: {fmt(ev(d))}")
    bins = {
      "rs": [0, 90, 93, 95, 96, 97, 98, 99, 100],
      "dollar_vol_m": [0, 50, 75, 100, 125, 175, 250, 400, 700, 1500, 1e9],
      "ret20": [-100, 0, 5, 10, 15, 20, 30, 45, 1e9],
      "adr_pct": [0, 3, 4, 5, 6, 7, 8, 10, 1e9],
      "ext21_atr": [-9, 0.25, 0.45, 0.7, 1.0, 1.4, 2.0, 1e9],
      "ext9_atr": [-9, 0, 0.15, 0.3, 0.5, 0.75, 1.0, 1e9],
      "stop_pct": [0, 1, 1.5, 2, 2.5, 3, 4, 1e9],
      "stop_atr": [0, 0.2, 0.35, 0.5, 0.65, 0.8, 1.01],
      "price": [0, 10, 20, 35, 50, 100, 200, 1e9],
      "rs_rank": [0, 3, 6, 10, 14, 17, 21],
      "ret120": [-100, 25, 50, 75, 100, 150, 250, 1e9],
      "br_above50_chg10": [-100, -10, -5, 0, 5, 10, 17.5, 1e9],
      "range5_atr": [0, 1.25, 1.5, 1.75, 2, 2.5, 3, 1e9],
    }
    for f, b in bins.items():
        print(f"-- {f}")
        cut = pd.cut(d[f], b, right=False)
        for k, g in d.groupby(cut, observed=True):
            if len(g) >= 40: print(f"  {str(k):22s} {fmt(ev(g))}")
