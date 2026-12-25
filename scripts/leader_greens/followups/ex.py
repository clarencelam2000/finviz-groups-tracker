import pandas as pd
P="/mnt/project-files/leader-greens/"
ev=pd.read_csv("/tmp/cmt/ev.csv")
hb=pd.read_parquet(P+"opt5/hourly/hourly.parquet")
L=pd.read_parquet(P+"panel/l.parquet"); H=pd.read_parquet(P+"panel/h.parquet"); C=pd.read_parquet(P+"panel/c.parquet"); O=pd.read_parquet(P+"panel/o.parquet")
fav=["NVDA","PLTR","APP","HOOD","MU","SNDK","DELL","AVGO","META","TSLA","AMD","CRWD","ANET","CVNA","RKLB","VST","CEG","NFLX"]
def show(r):
    t,j=int(r.t),int(r.j); tk=r.ticker; d=str(r.date)[:10]
    print(f"== {tk} {d} prior day: H {H.iat[t-1,j]:.2f} L {L.iat[t-1,j]:.2f} C {C.iat[t-1,j]:.2f}; ATR {r.atr:.2f}; day O {O.iat[t,j]:.2f} H {H.iat[t,j]:.2f} L {L.iat[t,j]:.2f} C {C.iat[t,j]:.2f}")
    b=hb[(hb.ticker==tk)&(hb.date.astype(str).str[:10]==d)]
    for _,x in b.iterrows(): print("  ",str(x.ts)[11:16],f"O {x.o:.2f} H {x.h:.2f} L {x.l:.2f} C {x.c:.2f}")
    print("  filled",r.h_filled,"stop",r.h_stop,"sameday",r.h_sameday,"hR",r.hR_st_01atr_daylow_x_s50,"dailyR(p)",r.R_st_01atr_daylow_x_s50)
e=ev[ev.ticker.isin(fav)]
win=e[(e.h_filled==1)&(e.h_sameday==0)&(e.hR_st_01atr_daylow_x_s50>5)].head(3)
sd=e[(e.h_filled==1)&(e.h_sameday==1)].head(3)
nf=e[(e.h_filled==0)].head(2)
for df in (win,sd,nf):
    for _,r in df.iterrows(): show(r)
