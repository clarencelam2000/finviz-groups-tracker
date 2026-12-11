"""Build per-event feature table for ATRP sensitivity. Output events.parquet."""
import sys,os,json,numpy as np,pandas as pd
S=sys.argv[1]; ROOT=sys.argv[2]
def load(sym):
    try:
        res=json.load(open(f"{S}/yc/{sym.replace('.','-')}.json"))["chart"]["result"][0]
        q=res["indicators"]["quote"][0]; off=res["meta"].get("gmtoffset",0)
        d=pd.to_datetime(pd.Series(res["timestamp"])+off,unit="s").dt.strftime("%Y-%m-%d")
        df=pd.DataFrame({"date":d,"o":q["open"],"h":q["high"],"l":q["low"],"c":q["close"]}).dropna()
        return df.drop_duplicates("date",keep="last").reset_index(drop=True)
    except Exception: return None
def atr_w(h,l,c,n):
    pc=np.r_[np.nan,c[:-1]]; tr=np.fmax(h-l,np.fmax(np.abs(h-pc),np.abs(l-pc)))
    out=np.full(len(c),np.nan)
    if len(c)<=n: return out,tr
    out[n]=tr[1:n+1].mean()
    for i in range(n+1,len(c)): out[i]=(out[i-1]*(n-1)+tr[i])/n
    return out,tr
def variant(b,P,W,warm=42,margin=1.0):
    h,l,c=b.h.to_numpy(),b.l.to_numpy(),b.c.to_numpy()
    a,tr=atr_w(h,l,c,P); v=np.where(~np.isnan(a))[0]; a=a.copy(); a[v[:warm]]=np.nan
    atrp=pd.Series(a/c*100); avg=atrp.rolling(W,min_periods=W).mean()
    above=(atrp>avg*margin).fillna(False).to_numpy()
    st=np.zeros(len(c),int)
    for i in range(len(c)): st[i]=(st[i-1]+1 if i else 1) if above[i] else 0
    # pre-run baseline: avg at the day before streak started
    avgn=avg.to_numpy(); pre=np.full(len(c),np.nan)
    for i in range(len(c)):
        if st[i]>0 and i-st[i]>=0: pre[i]=avgn[i-st[i]]
    return a,atrp.to_numpy(),avgn,st,pre,tr
sys.path.insert(0,f"{ROOT}/scripts"); import picks_store
picks=picks_store.load_history_df(f"{ROOT}/data/picks/history",usecols=["date","ticker"]).dropna().drop_duplicates()
spy=load("SPY"); spy["sma50"]=spy.c.rolling(50).mean()
reg={d:("up" if c>s else "down") for d,c,s in zip(spy.date,spy.c,spy.sma50) if not np.isnan(s)}
VARS=[(14,50),(10,50),(20,50),(14,20),(14,100)]
rows=[]
for t,g in picks.groupby("ticker"):
    b=load(t)
    if b is None or len(b)<170: continue
    c=b.c.to_numpy(); o=b.o.to_numpy(); idx={d:i for i,d in enumerate(b.date)}
    feats={}
    for P,W in VARS:
        a,atrp,avg,st,pre,tr=variant(b,P,W); feats[(P,W)]=(a,atrp,avg,st,pre)
    a,atrp,avg,st,pre=feats[(14,50)]
    _,_,_,stm,_,_=variant(b,14,50,margin=1.05)
    pc=np.r_[np.nan,c[:-1]]; gap=np.abs(o-pc)/np.r_[np.nan,a[:-1]]  # open gap in prior-day ATRs
    for d in g.date:
        i=idx.get(d)
        if i is None or d not in reg or np.isnan(avg[i]): continue
        r={"date":d,"ticker":t,"regime":reg[d]}
        for hh in (5,10): r[f"lr{hh}"]=np.log(c[i+hh]/c[i]) if i+hh<len(c) else np.nan
        r["mae5"]=(c[i]-l_min)/a[i] if (i+5<len(c) and not np.isnan(l_min:=b.l.to_numpy()[i+1:i+6].min())) else np.nan
        for (P,W),(aa,ap,av,ss,pp) in feats.items():
            k=f"p{P}w{W}"; r[f"ratio_{k}"]=ap[i]/av[i] if av[i] else np.nan; r[f"streak_{k}"]=ss[i]
        r["atrp"]=atrp[i]; r["pre_ratio"]=atrp[i]/pre[i] if st[i]>0 and not np.isnan(pre[i]) else np.nan
        r["streak_m105"]=stm[i]
        s=st[i]; r["gap_start"]=float(np.nanmax(gap[max(i-s-2,1):i-s+3])) if s>0 else np.nan  # biggest gap around streak start
        r["ret20"]=np.log(c[i]/c[i-20]) if i>=20 else np.nan
        rows.append(r)
df=pd.DataFrame(rows); df.to_pickle(f"{S}/events.pkl"); print(len(df),df.date.nunique(),df.ticker.nunique())
