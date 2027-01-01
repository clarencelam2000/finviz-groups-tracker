"""ENTRY-RISK (2027-01-01), research only: see knowledge/entry-risk-2027-01.md. Run once outside the repo on a frozen
price panel (yfinance, 2,153 listed US stocks, 2008-26); input and output paths below are that machine's, kept as run."""
import pandas as pd, numpy as np, json
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
P=pd.read_parquet("bars.parquet"); P["Date"]=pd.to_datetime(P["Date"]).dt.tz_localize(None)
C=P.pivot(index="Date",columns="tk",values="Adj Close").sort_index()
Cl=P.pivot(index="Date",columns="tk",values="Close").sort_index().reindex(C.index)
H=P.pivot(index="Date",columns="tk",values="High").reindex(C.index); L=P.pivot(index="Date",columns="tk",values="Low").reindex(C.index)
V=P.pivot(index="Date",columns="tk",values="Volume").reindex(C.index)
adj=C/Cl; Ladj=L*adj; Hadj=H*adj  # adjust highs/lows to the adjusted close scale
r=np.log(C).diff(); spy=r["SPY"]
pc=C.shift(1); tr=pd.concat([Hadj-Ladj,(Hadj-pc).abs(),(Ladj-pc).abs()]).groupby(level=0).max().reindex(C.index)
atr=tr.ewm(alpha=1/14,adjust=False).mean()
dv=(Cl*V).rolling(20).median(); mom=C/C.shift(126)-1
idx=C.index; pos={d:i for i,d in enumerate(idx)}
hist=pd.read_csv("picks_history.csv"); hist["date"]=pd.to_datetime(hist.date)
ver=pd.concat([pd.read_csv(f,usecols=["date","selector_version"]) for f in __import__("glob").glob("data/picks/history/*.csv")]).drop_duplicates("date")
ver["date"]=pd.to_datetime(ver.date); vmap=dict(zip(ver.date,ver.selector_version))
def period(v): return "v1-v2" if v in("v1","v2") else ("v3" if v=="v3" else "v4-v10")
def one_date(d,tks,cut):
    i=pos.get(d)
    if i is None or i<61 or i+10>=len(idx): return None
    w=r.iloc[i-59:i+1]; tks=[t for t in tks if t in w.columns and w[t].notna().sum()>=55 and t!="SPY"]
    if len(tks)<10: return None
    s=w["SPY"]; R=w[tks]; b=R.apply(lambda y: np.cov(y.fillna(0),s.fillna(0))[0,1]/s.var())
    res=R.sub(np.outer(s.values,b.values),axis=None) if False else R-np.outer(s.fillna(0).values,b.values)
    rho=res.corr().fillna(0).values.copy(); np.fill_diagonal(rho,1); rho=np.clip((rho+rho.T)/2,-1,1)
    Z=linkage(squareform(1-rho,checks=False),"average"); g=fcluster(Z,1-cut,"distance")
    stop=(C[tks].iloc[i]-1.0*atr[tks].iloc[i]).values
    fmin=C[tks].iloc[i+1:i+11].min().values; st=(fmin<=stop)&np.isfinite(fmin)&np.isfinite(stop)
    fr=(r[tks].iloc[i+1:i+11].sum()-np.asarray(b)*r['SPY'].iloc[i+1:i+11].sum()).values; z=(fr-np.nanmean(fr))/np.nanstd(fr); z=np.nan_to_num(z); zz=np.outer(z,z)
    same=(g[:,None]==g[None,:]); np.fill_diagonal(same,False); diff=~same; np.fill_diagonal(diff,False)
    A=st[:,None]; B=st[None,:]
    return dict(date=d,n=len(tks),base=st.mean(),cov_same=zz[same].mean() if same.any() else np.nan,cov_diff=zz[diff].mean(),s_num=(A&B&same).sum(),s_den=(A&same).sum(),d_num=(A&B&diff).sum(),d_den=(A&diff).sum(),groups=len(set(g)),big=np.bincount(g).max())
def boot(df,n=2000,seed=0):
    rng=np.random.default_rng(seed); wk=df.date.dt.isocalendar().week.astype(str)+df.date.dt.year.astype(str); W=df.groupby(wk)[["s_num","s_den","d_num","d_den"]].sum().values
    L=[]
    for _ in range(n):
        s=W[rng.integers(0,len(W),len(W))].sum(0)
        if s[1]>0 and s[3]>0 and s[2]>0: L.append((s[0]/s[1])/(s[2]/s[3]))
    return np.percentile(L,[2.5,97.5])
out={}
dates=sorted(hist.date.unique())
for cut in (0.4, 0.5, 0.6):
    rows=[]
    for d in dates:
        x=one_date(pd.Timestamp(d),hist[hist.date==d].ticker.astype(str).unique(),cut)
        if x: v=vmap.get(pd.Timestamp(d))
        if x and v is None: continue
        if x: x["period"]=period(v); rows.append(x)
    df=pd.DataFrame(rows)
    # rule-free list on the same dates
    rf=[]
    for d in dates:
        i=pos.get(pd.Timestamp(d))
        if i is None: continue
        ok=(dv.iloc[i]>=2e7)&mom.iloc[i].notna(); cand=mom.iloc[i][ok].drop("SPY",errors="ignore").nlargest(300).index
        x=one_date(pd.Timestamp(d),list(cand),cut)
        if x: x["period"]="rule-free"; rf.append(x)
    df=pd.concat([df,pd.DataFrame(rf)])
    for p,g in df.groupby("period"):
        S=g[["s_num","s_den","d_num","d_den"]].sum(); ps=S.s_num/S.s_den; pd_=S.d_num/S.d_den; lo,hi=boot(g)
        out[f"cut{cut}|{p}"]=dict(dates=len(g),avg_names=round(g.n.mean()),base_stop=round(g.base.mean(),3),p_same=round(ps,3),p_diff=round(pd_,3),lift=round(ps/pd_,2),ci95=[round(lo,2),round(hi,2)],avg_groups=round(g.groups.mean(),1),fwd_comove_same=round(g.cov_same.mean(),3),fwd_comove_diff=round(g.cov_diff.mean(),3),avg_biggest_group=round(g.big.mean(),1))
json.dump(out,open("results_addendum.json","w"),indent=1); print(json.dumps(out,indent=1))
