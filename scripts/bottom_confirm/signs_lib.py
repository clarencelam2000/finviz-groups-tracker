"""The function part of signs.py, imported by holdout.py (same code, without the main loop)."""
# Each sign alone (PLAN.md + addendum). Unit = the low; first fire vs lows not yet lit at the same day count and depth tier.
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from calgroups import cal_groups
D=pd.read_parquet("data/rows.parquet").sort_values(["low_id","j"]).reset_index(drop=True)
D=D[D.low_date<"2023-01-01"]            # locked years out (row dates after 2022 belong to lows in 2022 only at the edge)
D=D[D.held20.notna()]
SIG=[c for c in D.columns if len(c)>2 and c[1]=="_" and c[0] in "ABCDEFGHP"]
US=["^GSPC","^NDX","^RUT","^DJI"]; ALL=US+["^FTSE","^GDAXI","^N225","^HSI"]
D["jb"]=pd.cut(D.j,[0,3,7,15],labels=False); D["tier"]=np.select([D.depth<=-0.2,D.depth<=-0.1],[2,1],0); D["cell"]=D.jb*3+D.tier
D["q"]=D.low_date.dt.to_period("Q").astype(str); yr=D.low_date.dt.year
BP=["bounce_atr","j","depth","d50","d200"]
def bprice(tr,te):
    X=tr[BP].fillna(tr[BP].median()); m=LogisticRegression(max_iter=2000).fit(X,tr.held20); return m.predict_proba(te[BP].fillna(tr[BP].median()))[:,1]
def lit(d,s):  # cumulative lit by day j, within low; NaN where undefined
    v=d[s]; f=v.fillna(0).groupby(d.low_id).cummax(); return f.where(v.notna())
def one(d,s,boot=400,seed=0):
    d=d[d[s].notna()]
    if len(d)==0: return None
    L=lit(d,s); first=(L==1)&(L.groupby(d.low_id).shift(1).fillna(0)==0)
    ev=d[first]; co=d[L==0]
    if len(ev)<3: return dict(n=int(len(ev)))
    cr=co.groupby("cell").held20.agg(["sum","size"]); ev=ev[ev.cell.isin(cr.index)]
    if len(ev)<3: return dict(n=int(len(ev)))
    rate=cr["sum"]/cr["size"]; exp=ev.cell.map(rate)
    lift=ev.held20.mean()/exp.mean()
    # cluster bootstrap by quarter: per cluster x cell sums
    qs=sorted(set(ev.q)|set(co.q)); qi={k:i for i,k in enumerate(qs)}; ncell=9
    Eh=np.zeros((len(qs),ncell)); En=np.zeros((len(qs),ncell)); Ch=np.zeros((len(qs),ncell)); Cn=np.zeros((len(qs),ncell))
    np.add.at(Eh,(ev.q.map(qi).values,ev.cell.values.astype(int)),ev.held20.values); np.add.at(En,(ev.q.map(qi).values,ev.cell.values.astype(int)),1)
    np.add.at(Ch,(co.q.map(qi).values,co.cell.values.astype(int)),co.held20.values); np.add.at(Cn,(co.q.map(qi).values,co.cell.values.astype(int)),1)
    rng=np.random.default_rng(seed); W=rng.multinomial(len(qs),np.ones(len(qs))/len(qs),size=boot)
    eh=W@Eh; en=W@En; ch=W@Ch; cn=W@Cn
    with np.errstate(all="ignore"):
        cr_b=np.where(cn>0,ch/cn,np.nan); expb=np.nansum(en*cr_b,1)/np.nansum(np.where(np.isnan(cr_b),0,en),1); obs=np.nansum(np.where(np.isnan(cr_b),0,eh),1)/np.nansum(np.where(np.isnan(cr_b),0,en),1)
        lb=obs/expb
    lb=lb[np.isfinite(lb)]
    p=2*min((lb<=1).mean(),(lb>=1).mean()) if len(lb) else 1.0
    cw=ev.cell.value_counts(normalize=True)
    def cmean(col):
        g=co.groupby("cell")[col].mean(); return float((g.reindex(cw.index)*cw).sum())
    return dict(n=int(len(ev)),eps=int(ev.ep_id.nunique()),held=round(ev.held20.mean(),3),ctrl=round(exp.mean(),3),lift=round(lift,3),
                lo=round(float(np.percentile(lb,2.5)),3) if len(lb) else None,hi=round(float(np.percentile(lb,97.5)),3) if len(lb) else None,p=round(float(max(p,1/boot)),4),
                held40=round(ev.held40.mean(),3),ctrl40=round(cmean("held40"),3),fwd20=round(ev.fwd20.mean(),4),ctrl_fwd20=round(cmean("fwd20"),4),
                fwd60=round(ev.fwd60.mean(),4),ctrl_fwd60=round(cmean("fwd60"),4),R=round(ev.R.mean(),3),ctrl_R=round(cmean("R"),3),jmed=float(ev.j.median()))
def resid(d,s,preds):  # observed / B-price expected on first-fire rows
    d=d[d[s].notna()]; L=lit(d,s); first=(L==1)&(L.groupby(d.low_id).shift(1).fillna(0)==0); ev=d[first]
    return round(ev.held20.mean()/preds.loc[ev.index].mean(),3) if len(ev)>=3 else None
def dll(d,s):  # grouped CV: log loss of B-price vs B-price + lit(s)
    d=d[d[s].notna()].copy(); d["lit"]=lit(d,s); d["cal"]=cal_groups(d)
    if d.cal.nunique()<6 or d.lit.nunique()<2: return None
    k=min(5,d.cal.nunique()); a=b=0.0
    for tr,te in GroupKFold(k).split(d,groups=d.cal):
        TR,TE=d.iloc[tr],d.iloc[te]; med=TR[BP].median()
        if TR.held20.nunique()<2: continue
        m0=LogisticRegression(max_iter=2000).fit(TR[BP].fillna(med),TR.held20); m1=LogisticRegression(max_iter=2000).fit(pd.concat([TR[BP].fillna(med),TR.lit],axis=1),TR.held20)
        p0=np.clip(m0.predict_proba(TE[BP].fillna(med))[:,1],1e-4,1-1e-4); p1=np.clip(m1.predict_proba(pd.concat([TE[BP].fillna(med),TE.lit],axis=1))[:,1],1e-4,1-1e-4); y=TE.held20.values
        a+=-(y*np.log(p0)+(1-y)*np.log(1-p0)).sum(); b+=-(y*np.log(p1)+(1-y)*np.log(1-p1)).sum()
    return round((b-a)/len(d),5)
