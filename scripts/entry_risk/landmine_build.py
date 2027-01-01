"""ENTRY-RISK (2027-01-01), research only: see knowledge/entry-risk-2027-01.md. Run once outside the repo on a frozen
price panel (yfinance, 2,153 listed US stocks, 2008-26); input and output paths below are that machine's, kept as run."""
# Build step-2 rows per PLAN.md: weekly setups, mechanical PDH entry, landmine + gap labels, inputs known at close t.
import pandas as pd, numpy as np
pn=pd.read_parquet("panel.parquet")
spy=None
rows=[]
for tk,x in pn.groupby(level=0):
    x=x.droplevel(0).sort_index()
    if len(x)<400: continue
    O,H,L,C,V=[x[c].values.astype(float) for c in ["Open","High","Low","Close","Volume"]]
    n=len(C); pc=np.r_[np.nan,C[:-1]]
    tr=np.nanmax(np.c_[H-L,np.abs(H-pc),np.abs(L-pc)],1)
    atr14=pd.Series(tr).ewm(alpha=1/14,adjust=False).mean().values
    atr60=pd.Series(tr).rolling(60).mean().values
    gap=(O-pc)/np.r_[np.nan,atr14[:-1]]
    g=pd.Series(gap)
    big=(g.abs()>=1).astype(float).rolling(250,min_periods=120).mean().values
    mabs=g.abs().rolling(250,min_periods=120).mean().values
    worst=g.rolling(250,min_periods=120).min().values
    dv=pd.Series(C*V).rolling(20).median().values
    sma50=pd.Series(C).rolling(50).mean().values
    rng5=(pd.Series(H).rolling(5).max()-pd.Series(L).rolling(5).min()).values
    rng20=(pd.Series(H).rolling(20).max()-pd.Series(L).rolling(20).min()).values
    ret126=C/np.r_[np.full(126,np.nan),C[:-126]]-1
    hi252=pd.Series(C).rolling(252).max().values
    dates=x.index.values
    for t in range(260,n-12,5):
        if not(C[t]>=5 and dv[t]>=2e7 and np.isfinite(atr14[t]) and np.isfinite(atr60[t])): continue
        row=dict(tk=tk,date=dates[t],ret126=ret126[t],near_hi=C[t]/hi252[t]-1)
        a=atr14[t]; trig=H[t+1]>H[t]
        row.update(trig=trig)
        # trigger-free gap label
        gg=(O[t+1:t+11]-C[t:t+10])/a; row["y_gap"]=int(np.nanmin(gg)<=-1.0)
        if trig:
            E=max(O[t+1],H[t]); S=L[t]-0.1*a; R=E-S
            if R>=0.2*a:
                row.update(E=E,R_atr=R/a,sameday_stop=int(L[t+1]<=S))
                yl=0; ov=0.0; stopped=0
                if not row["sameday_stop"]:
                    for k in range(t+2,t+12):
                        if L[k]<=S:
                            stopped=1; ov=max(0.0,(S-O[k])/R); yl=int(O[k]<=E-1.5*R); break
                row.update(y_landmine=yl,y_overshoot=ov,stopped10=stopped)
        row.update(gap_share=big[t],gap_mabs=mabs[t],gap_worst=worst[t],atr_ratio=atr14[t]/atr60[t],atr60_pct=atr60[t]/C[t],ldv=np.log(dv[t]),
                   ext50=(C[t]-sma50[t])/a,rng5=rng5[t]/a,rng20=rng20[t]/a)
        rows.append(row)
df=pd.DataFrame(rows); df["date"]=pd.to_datetime(df.date)
# market regime: SPY not in panel (ETF) -> use equal-weight universe median 50-day trend as a stand-in breadth flag
br=df.groupby("date").ext50.apply(lambda s:(s>0).mean()).rename("breadth50"); df=df.merge(br,on="date")
# swing superset: 126d return top 40% that date OR within 15% of 252-day closing high
df["rk126"]=df.groupby("date").ret126.rank(pct=True); df["superset"]=(df.rk126>=0.6)|(df.near_hi>=-0.15)
df.to_parquet("rows.parquet"); print(df.shape, df.trig.mean(), df.y_landmine.mean(), df.y_gap.mean(), df.superset.mean())
