# ruff: noqa: B023, F841, F821  (inner functions use the loop iteration that defines them; eval2_locked execs eval2's setup; kept as run)
"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Round 2 part 1: the trade at each bounce level (first day each low reaches a bucket). Two exits. Four US indexes; description, no bar.
import pandas as pd, numpy as np, json
A=pd.read_pickle("data/yahoo_adj.pkl"); E=pd.read_pickle("raw/extra_yahoo.pkl")
def S(f,s):
    for D in (E,A):
        if (f,s) in D.columns:
            x=D[(f,s)].dropna()
            if len(x): return x
R=pd.read_parquet("data/rows.parquet"); R=R[R.mkt.isin(["^GSPC","^NDX","^RUT","^DJI"])&R.held20.notna()]
R["bb"]=pd.cut(R.bounce_atr,[0,1,2,3,4,99],labels=["0-1","1-2","2-3","3-4","4+"])
first=R.sort_values("j").groupby(["low_id","bb"],observed=True).head(1).copy()
vix=S("Close","^VIX")
out=[]
for m,g in first.groupby("mkt"):
    c=S("Close",m); h=S("High",m).reindex(c.index).fillna(c); l=S("Low",m).reindex(c.index).fillna(c); o=S("Open",m).reindex(c.index).fillna(c)
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1); a=tr.ewm(alpha=1/14,adjust=False).mean()
    e21=c.ewm(span=21,adjust=False).mean(); s200=c.rolling(200,min_periods=200).mean(); pos={d:i for i,d in enumerate(c.index)}
    C,H,L,O,AT,EM=c.values,h.values,l.values,o.values,a.values,e21.values
    for _,r in g.iterrows():
        t=pos[r.date]; li=pos[r.low_date]; stop=L[li]-0.1*AT[li]; risk=max(C[t]-stop,0.5*AT[t]); sl=0.04*AT[t]
        def run(kind):
            for k in range(t+1,min(t+61,len(C))):
                if L[k]<=stop: return (min(O[k],stop)-C[t]-sl)/risk,k-t,"stop"
                if kind=="A" and k==t+20: return (C[k]-C[t]-sl)/risk,20,"time"
                if kind=="B" and C[k]<EM[k]: return (C[k]-C[t]-sl)/risk,k-t,"ema21"
                if kind=="B2" and C[k]<EM[k] and (C[t:k]>EM[t:k]).any(): return (C[k]-C[t]-sl)/risk,k-t,"ema21"
            k=min(t+60,len(C)-1); return ((C[k]-C[t]-sl)/risk,k-t,"time") if k-t>=20 else (np.nan,k-t,"open")
        ra,da,xa=run("A"); rb,db,xb=run("B"); r2,d2,x2=run("B2")
        v=vix.asof(r.low_date)
        out.append(dict(mkt=m,low_id=r.low_id,date=r.date,low_date=r.low_date,bb=str(r.bb),held20=r.held20,depth=r.depth,
            ab200=float(C[li]>s200.values[li]) if not np.isnan(s200.values[li]) else np.nan,vix=v,
            RA=ra,daysA=da,exA=xa,RB=rb,daysB=db,exB=xb,RB2=r2,daysB2=d2,exB2=x2,risk_atr=risk/AT[t]))
T=pd.DataFrame(out); T["era"]=np.where(T.low_date<"2009-01-01","1985-2008",np.where(T.low_date<"2023-01-01","2009-2022","2023-26"))
T["vixb"]=pd.cut(T.vix,[0,25,35,999],labels=["<25","25-35",">35"]).astype(str); T["depthb"]=np.select([T.depth<=-0.2,T.depth<=-0.1],["20%+","10-20%"],"5-10%")
T.to_parquet("results/trades.parquet")
def summ(g,col):
    x=g[col].dropna(); w=x[x>0]; lo=x[x<=0]
    return pd.Series(dict(trades=len(x),win=round((x>0).mean(),3),avg_win=round(w.mean(),2),avg_loss=round(lo.mean(),2),meanR=round(x.mean(),3),medR=round(x.median(),2),worst=round(x.min(),2),ge3R=round((x>=3).mean(),3)))
res={}
for col in ("RA","RB","RB2"):
    for key in (["era","bb"],["ab200","bb"],["depthb","bb"],["vixb","bb"]):
        tab=T[T.era!="2023-26"].groupby(key).apply(lambda g:summ(g,col)) if key!=["era","bb"] else T.groupby(key).apply(lambda g:summ(g,col))
        res[f"{col}|{'x'.join(key)}"]=tab.reset_index().to_dict("records"); 
        if col!="RB" and key!=["ab200","bb"] or (col=="RA" and key==["ab200","bb"]): print(col,key,"\n",tab[["trades","win","avg_win","avg_loss","meanR","ge3R"]].to_string())
print("days held B2 median by bb", T[T.era!="2023-26"].groupby("bb").daysB2.median().to_dict(), "A exits", T.exA.value_counts().to_dict(), "B exits", T.exB.value_counts().to_dict())
json.dump(res,open("results/trades.json","w"),indent=1,default=str)
