import pandas as pd
P="/mnt/project-files/leader-greens/"
ev=pd.read_csv(P+"opt5/hourly_fill_events.csv")
ev=ev[ev.entry=="URPDLp"].copy()
O=pd.read_parquet(P+"panel/o.parquet").to_numpy(float); L=pd.read_parquet(P+"panel/l.parquet").to_numpy(float)
H=pd.read_parquet(P+"panel/h.parquet").to_numpy(float); C=pd.read_parquet(P+"panel/c.parquet").to_numpy(float)
t=ev.t.to_numpy(); j=ev.j.to_numpy()
pl=L[t-1,j]; op=O[t,j]
ev["open_vs_pl_atr"]=(op-pl)/ev.atr
ev["opened_above"]=op>=pl
print("n",len(ev),"opened at/above prior low",ev.opened_above.mean().round(3))
print("hourly fill rate",ev.h_filled.mean().round(3),"same-day stop among fills",ev[ev.h_filled==1].h_sameday.mean().round(3))
f=ev[ev.h_filled==1]
bins=[-99,0,0.25,0.5,1,1.5,99]
f["b"]=pd.cut(f.open_vs_pl_atr,bins)
g=f.groupby("b",observed=True).agg(n=("hR_st_01atr_daylow_x_s50","size"),R=("hR_st_01atr_daylow_x_s50","mean"),sameday=("h_sameday","mean"),stopatr=("h_stop_atr","median"))
print(g.round(3))
# also daily "p" R by same buckets (all touches)
ev["b"]=pd.cut(ev.open_vs_pl_atr,bins)
print(ev.groupby("b",observed=True).agg(n=("R_st_01atr_daylow_x_s50","size"),Rp=("R_st_01atr_daylow_x_s50","mean"),fill=("h_filled","mean")).round(3))
# examples
hb=pd.read_parquet(P+"opt5/hourly/hourly.parquet"); print(hb.columns.tolist(), hb.shape); print(hb.head(3))
f.to_csv("/tmp/cmt/fills.csv",index=False); ev.to_csv("/tmp/cmt/ev.csv",index=False)
