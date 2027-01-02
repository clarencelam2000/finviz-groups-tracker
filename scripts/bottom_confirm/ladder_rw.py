"""BOTTOM-CONFIRM round 2 review (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# ruff: noqa: F821, E401, E702
# Distance-only baseline for the ladder (review of round 2): from each real row, 500 driftless random-walk paths of 20 sessions
# with the index's own 60-day daily return std at t; "held" if no simulated close under the low. Excess = real minus this.
import pandas as pd, numpy as np
A=pd.read_pickle("data/yahoo_adj.pkl"); E=pd.read_pickle("raw/extra_yahoo.pkl")
def S(s):
    for D in (E,A):
        if ("Close",s) in D.columns:
            x=D[("Close",s)].dropna()
            if len(x): return x
R=pd.read_parquet("data/rows.parquet"); R=R[R.mkt.isin(["^GSPC","^NDX","^RUT","^DJI"])&R.held20.notna()]
R["bb"]=pd.cut(R.bounce_atr,[0,1,2,3,4,99],labels=["0-1","1-2","2-3","3-4","4+"])
F=R.sort_values("j").groupby(["low_id","bb"],observed=True).head(1).copy()
sd={m:np.log(S(m)).diff().rolling(60,min_periods=40).std() for m in F.mkt.unique()}
rng=np.random.default_rng(0); sims=[]
for _,r in F.iterrows():
    s=sd[r.mkt].get(r.date); c=S(r.mkt); Lc=c[r.low_date]; ct=c[r.date]
    z=rng.standard_normal((500,20))*s; path=np.log(ct)+np.cumsum(z,1); sims.append(float((path.min(1)>np.log(Lc)).mean()))
F["rw"]=sims; F["per"]=np.where(F.low_date>="2023-01-01","locked","1985-2022")
t=F.groupby(["per","bb"],observed=True).agg(real=("held20","mean"),random_walk=("rw","mean"),lows=("held20","size")).round(3); t["excess"]=(t.real-t.random_walk).round(3)
t.to_csv("results/ladder_rw.csv"); print(t)
