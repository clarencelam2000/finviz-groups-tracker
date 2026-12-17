import numpy as np, pandas as pd
from evlib import ev, fmt
FT = pd.read_pickle("lab_trades.pkl")
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
tr = FT.e9_up & FT.e21_up
rows = []
def show(lab, m):
    e = ev(FT[m]); rows.append({"cut": lab, **e}); print(f"{lab:70s} {fmt(e)}")
for mk, mm in (("both", FT.both), ("any", np.ones(len(FT), bool))):
    print(f"===== market {mk}")
    for su, pk, tc in (("uar_ema21", "peak21_atr20", "touch21_since"), ("uar_ema9", "peak9_atr20", "touch9_since"), ("uar_ema10", "peak9_atr20", "touch9_since")):
        s = (FT.setup == su) & tr & mm
        show(f"{su} trend (no cap)", s); show(f"{su} trend cap1", s & (FT.stop_atr <= 1))
        for ext in (1.5, 2, 3, 4):
            for first in (True, False):
                m = s & (FT[pk] >= ext) & ((FT[tc] == 0) if first else (FT[tc] >= 1))
                show(f"{su} trend, peak ext >= {ext} ATR in 20d, {'FIRST touch' if first else 'later touch'}", m)
                if first: show(f"   ... + cap1", m & (FT.stop_atr <= 1))
    # tightness to 9EMA at entry as score: prior-close distance from 9EMA in ATR, on all U&R best rule
    b = FT.setup.str.startswith("uar") & tr & (FT.stop_atr <= 1) & mm
    for lo, hi in ((-9, 0), (0, 0.3), (0.3, 0.6), (0.6, 1.0), (1.0, 9)):
        show(f"best rule, prior close {lo}..{hi} ATR above 9EMA", b & (FT.ext9_atr >= lo) & (FT.ext9_atr < hi))
    for lo, hi in ((0, 1.25), (1.25, 1.75), (1.75, 2.25), (2.25, 3), (3, 99)):
        show(f"best rule, 5-day range {lo}..{hi} ATR", b & (FT.range5_atr >= lo) & (FT.range5_atr < hi))
pd.DataFrame(rows).to_csv("pullback.csv", index=False)
