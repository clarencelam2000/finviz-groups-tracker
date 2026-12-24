import sys; sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
import numpy as np, pandas as pd, lg_core as g
mine = pd.read_parquet("/mnt/project-files/leader-greens/review/replication/opt1/events_15b.parquet")
theirs = pd.read_parquet("/mnt/project-files/leader-greens/opt1/events_15b.parquet")
common = [c for c in mine.columns if c in theirs.columns and mine[c].dtype.kind in "fiub"]
diff = [c for c in common if not np.allclose(mine[c].to_numpy(float), theirs[c].to_numpy(float), equal_nan=True, atol=1e-4)]
print("shape", mine.shape, theirs.shape, "numeric cols compared", len(common), "differ", diff[:10])
E = mine; E["year"] = pd.to_datetime(E.date).dt.year
print("base", {k: round(E[k].mean(), 3) for k in ["nh20","nh60","nh120","nh250","final250","half_back60","race_2_1","rs90_at63","leg2x_250"]}, "xs_qqq120 med", round(E.xs_qqq120.median(), 2))
for name in ["E0","E2","E5","E6","E1"]:
    col = f"{name}_R_st_01atr_daylow_x_s50"; r = E[col]; d = g.dist(r)
    h1, h2 = E[E.year<=2021][col].mean(), E[E.year>2021][col].mean()
    yp = (E.groupby("year")[col].mean() > 0).sum()
    print(name, d["n"], f"{d['mean']:+.3f} med {d['median']:+.2f} win {d['win']:.2f} aw {d['avg_win']:.2f} al {d['avg_loss']:.2f} 10R {d['share_10r']:.3f} max {d['max']:.0f} halves {h1:+.2f}/{h2:+.2f} years+ {yp}/{E.year.nunique()}")
for x in ["x_t60","x_tr3","x_s50","x_e21"]:
    print("E5", x, round(E[f"E5_R_st_01atr_daylow_{x}"].mean(), 3))
print("E5 daylow no buffer", round(E.E5_R_st_daylow_x_s50.mean(), 3), "median stop atr", round(E.E5_stop_atr_main.median(), 3))
w = E.E5_stop_atr_main; M = E.E5_R_st_01atr_daylow_x_s50
for lo, hi in [(0.1,0.25),(0.25,0.5),(0.5,1),(1,99)]:
    s = (w>=lo)&(w<hi); print("width", lo, hi, s.sum(), round(M[s].mean(),3), round((M[s]>=10).mean(),3))
print("width <=0.5 all", round(M[w<=0.5].mean(),3), ">0.5", round(M[w>0.5].mean(),3))
print("why", E.E5_why_main.value_counts(normalize=True).round(3).to_dict(), E.groupby("E5_why_main").E5_R_st_01atr_daylow_x_s50.mean().round(2).to_dict(), "hold med", E.E5_hold_main.median())
q = E.qqq_d200 > 0; print("tape up", q.sum(), round(M[q].mean(),3), "down", (~q).sum(), round(M[~q].mean(),3))
