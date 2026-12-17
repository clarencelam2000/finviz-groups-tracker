import numpy as np, pandas as pd
FT = pd.read_pickle("lab_trades.pkl")
FT["both"] = FT.t_my_up & FT.t_up_or_ftd
uar = FT.setup.str.startswith("uar"); tr = FT.e9_up & FT.e21_up; cap = FT.stop_atr <= 1
first21 = (FT.setup == "uar_ema21") & (FT.peak21_atr20 >= 2) & (FT.touch21_since == 0)
C = [FT.rs >= 98, FT.dollar_vol_m >= 175, FT.adr_pct >= 3, FT.stop_pct >= 1, (FT.ext21_atr >= 0.45) | first21,
     (FT.cluster_n <= 2) & (FT.top20_days_of_20 < 17)]
pts = sum(c.astype(int) for c in C)
d = FT[uar & tr & cap & FT.both & (pts == 6)].copy(); r = d.r_close_s50
print("6/6 n", len(d), "mean", r.mean().round(2), "median", r.median().round(2))
g = d.groupby("year").r_close_s50
print(pd.DataFrame({"n": g.size(), "mean": g.mean().round(2), "win%": g.apply(lambda x: (x > 0).mean() * 100).round(1),
   "avgW": g.apply(lambda x: x[x > 0].mean()).round(1), "max": g.max().round(1),
   "sum": g.sum().round(0), "top3share%": g.apply(lambda x: x.nlargest(3).sum() / x.sum() * 100 if x.sum() > 0 else np.nan).round(0),
   "hold_med": d.groupby("year").h_close_s50.median()}).T.to_string())
print("\nbiggest 15 trades:"); print(d.nlargest(15, "r_close_s50")[["sym", "date", "setup", "r_close_s50", "h_close_s50", "rs", "dollar_vol_m"]].to_string())
x = d[d.year != 2020].r_close_s50; print("\nexcl 2020 mean", x.mean().round(2), "halves", d[(d.year <= 2021) & (d.year != 2020)].r_close_s50.mean().round(2), d[d.year >= 2022].r_close_s50.mean().round(2))
# winsorize at 20R
for cap_r in (10, 20, 40):
    w = r.clip(upper=cap_r); print(f"cap {cap_r}R: mean {w.mean():.2f} halves {w[d.year<=2021].mean():.2f}/{w[d.year>=2022].mean():.2f}")
# same per base (not 6/6)
b = FT[uar & tr & cap & FT.both]
print("\nbase by year: ", b.groupby("year").r_close_s50.agg(["size","mean"]).round(2).T.to_string())
print("hold of 10R+ winners by half:", d[d.r_close_s50>=10].groupby(d.year<=2021).h_close_s50.median().to_dict())
