import numpy as np, pandas as pd
from evlib import ev, fmt
FT = pd.read_pickle("lab_trades.pkl")
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
uar = FT.setup.str.startswith("uar"); tr = FT.e9_up & FT.e21_up; cap = FT.stop_atr <= 1
first21 = (FT.setup == "uar_ema21") & (FT.peak21_atr20 >= 2) & (FT.touch21_since == 0)
C = {
  "RS rating >= 98": FT.rs >= 98,
  "$vol >= $175M/day": FT.dollar_vol_m >= 175,
  "ADR >= 3%": FT.adr_pct >= 3,
  "stop >= 1% of price": FT.stop_pct >= 1,
  "close >= 0.45 ATR over 21EMA (or first 21EMA pullback)": (FT.ext21_atr >= 0.45) | first21,
  "not crowded (<=2 list names in industry) & not stale (<17/20 days)": (FT.cluster_n <= 2) & (FT.top20_days_of_20 < 17),
}
rows = []
def show(lab, m):
    e = ev(FT[m]); rows.append({"cut": lab, **e}); print(f"{lab:72s} {fmt(e)}")
for mk, mm in (("both", FT.both), ("any", pd.Series(True, index=FT.index))):
    b = uar & tr & cap & mm
    print(f"===== market {mk}"); show("base: U&R + 9/21 rising + stop <= 1 ATR", b)
    m = b.copy()
    for k, v in C.items():
        m = m & v; show(f"  + {k}", m)
    # leave-one-out
    allc = np.logical_and.reduce([v for v in C.values()])
    for k in C:
        rest = np.logical_and.reduce([v for kk, v in C.items() if kk != k])
        show(f"  all but [{k}]", b & rest)
    # points score
    pts = sum(v.astype(int) for v in C.values())
    for s in range(7):
        show(f"  score = {s} of 6", b & (pts == s))
    show("  score >= 5", b & (pts >= 5)); show("  score >= 4", b & (pts >= 4))
    d = FT[b & allc]; print("  ALL six by year:", d.groupby("year")["r_close_s50"].agg(["mean", "size"]).round(2).T.to_string())
    d = FT[b & (pts >= 5)]; print("  score>=5 by year:", d.groupby("year")["r_close_s50"].agg(["mean", "size"]).round(2).T.to_string())
pd.DataFrame(rows).to_csv("combo.csv", index=False)
