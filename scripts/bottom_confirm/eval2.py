"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Round 2 judging: every sign (round 1's 214 + 45 new) matched on bounce bucket x day bucket x depth tier; held odds and R. Calendar folds.
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from calgroups import cal_groups
D=pd.read_parquet("data/rows2.parquet").sort_values(["low_id","j"]).reset_index(drop=True)
D=D[(D.low_date<"2023-01-01")&D.held20.notna()]
SIG=[c for c in D.columns if len(c)>2 and c[1]=="_" and c[0] in "ABCDEFGHPN" and not c.startswith("P_bounce") and not c.startswith("A_bounce")]
US=["^GSPC","^NDX","^RUT","^DJI"]; ALL=US+["^FTSE","^GDAXI","^N225","^HSI"]
D["bb"]=pd.cut(D.bounce_atr,[0,1,2,3,4,99],labels=False); D["jb"]=pd.cut(D.j,[0,3,7,15],labels=False); D["tier"]=np.select([D.depth<=-0.2,D.depth<=-0.1],[2,1],0)
D["cell"]=(D.bb*9+D.jb*3+D.tier).astype(int); NC=45; D["q"]=D.low_date.dt.to_period("Q").astype(str)
BP=["bounce_atr","j","depth","d50","d200"]
def lit(d,s): v=d[s]; return v.fillna(0).groupby(d.low_id).cummax().where(v.notna())
def one(d,s,boot=400,seed=0):
    d=d[d[s].notna()]
    if not len(d): return None
    Lt=lit(d,s); first=(Lt==1)&(Lt.groupby(d.low_id).shift(1).fillna(0)==0); ev=d[first]; co=d[Lt==0]
    cr=co.groupby("cell").agg(h=("held20","sum"),n=("held20","size"),R=("R","mean")); ev=ev[ev.cell.isin(cr.index)]
    if len(ev)<3: return dict(n=int(len(ev)))
    rate=ev.cell.map(cr.h/cr.n); lift=ev.held20.mean()/rate.mean(); dR=ev.R.mean()-ev.cell.map(cr.R).mean()
    qs=sorted(set(ev.q)|set(co.q)); qi={k:i for i,k in enumerate(qs)}
    def acc(x,val): Z=np.zeros((len(qs),NC)); np.add.at(Z,(x.q.map(qi).values,x.cell.values),val); return Z
    Eh,En,ER=acc(ev,ev.held20.values),acc(ev,1.0),acc(ev,ev.R.fillna(0).values); Ch,Cn,CR=acc(co,co.held20.values),acc(co,1.0),acc(co,co.R.fillna(0).values)
    W=np.random.default_rng(seed).multinomial(len(qs),np.ones(len(qs))/len(qs),size=boot)
    eh,en,eR,ch,cn,cR=W@Eh,W@En,W@ER,W@Ch,W@Cn,W@CR
    with np.errstate(all="ignore"):
        ok=cn>0; crb=np.where(ok,ch/np.where(ok,cn,1),0); crR=np.where(ok,cR/np.where(ok,cn,1),0); enk=np.where(ok,en,0)
        lb=(np.where(ok,eh,0).sum(1)/enk.sum(1))/((enk*crb).sum(1)/enk.sum(1)); rb=(np.where(ok,eR,0).sum(1)-(enk*crR).sum(1))/enk.sum(1)
    lb=lb[np.isfinite(lb)]; rb=rb[np.isfinite(rb)]
    if not len(lb) or not len(rb): return dict(n=int(len(ev)),lift=round(lift,3))
    p=max(2*min((lb<=1).mean(),(lb>=1).mean()),1/boot) if len(lb) else 1.0
    return dict(n=int(len(ev)),held=round(ev.held20.mean(),3),ctrl=round(rate.mean(),3),lift=round(lift,3),lo=round(float(np.percentile(lb,2.5)),3),hi=round(float(np.percentile(lb,97.5)),3),p=round(p,4),
                dR=round(dR,3),dR_lo=round(float(np.percentile(rb,2.5)),3),dR_hi=round(float(np.percentile(rb,97.5)),3),R=round(ev.R.mean(),3))
def dll(d,s):
    d=d[d[s].notna()].copy(); d["lit"]=lit(d,s); d["cal"]=cal_groups(d)
    if d.cal.nunique()<6 or d.lit.nunique()<2: return None
    a=b=0.0
    for tr,te in GroupKFold(min(5,d.cal.nunique())).split(d,groups=d.cal):
        TR,TE=d.iloc[tr],d.iloc[te]; med=TR[BP].median()
        if TR.held20.nunique()<2: continue
        X0,X1=TR[BP].fillna(med),pd.concat([TR[BP].fillna(med),TR.lit],axis=1)
        m0=LogisticRegression(max_iter=2000).fit(X0,TR.held20); m1=LogisticRegression(max_iter=2000).fit(X1,TR.held20)
        y=TE.held20.values; p0=np.clip(m0.predict_proba(TE[BP].fillna(med))[:,1],1e-4,1-1e-4); p1=np.clip(m1.predict_proba(pd.concat([TE[BP].fillna(med),TE.lit],axis=1))[:,1],1e-4,1-1e-4)
        a+=-(y*np.log(p0)+(1-y)*np.log(1-p0)).sum(); b+=-(y*np.log(p1)+(1-y)*np.log(1-p1)).sum()
    return round((b-a)/len(d),5)
spx=D[D.mkt=="^GSPC"]; usd=D[D.mkt.isin(US)]
sets={"spx_find":spx[spx.low_date<"2009-01-01"],"spx_check":spx[spx.low_date>="2009-01-01"],"us_find_mod":usd[(usd.low_date>="2009-01-01")&(usd.low_date<"2016-01-01")],"us_check_mod":usd[usd.low_date>="2016-01-01"]}
T=[]; res={}
for i,s in enumerate(SIG):
    f=one(sets["spx_find"],s); route="long" if f and f.get("n",0)>=15 else "modern"
    fk,ck=("spx_find","spx_check") if route=="long" else ("us_find_mod","us_check_mod")
    F=one(sets[fk],s) or {}; Cc=one(sets[ck],s,seed=1) or {}
    us_only=s[0] in "CDEFG" or s in [c for c in SIG if c.startswith("N_") and D[D.mkt=="^FTSE"][c].notna().mean()<0.5]
    rep=[(one(D[D.mkt==m],s,boot=50) or {}).get("lift") for m in (US if us_only else ALL)]; rep=[x for x in rep if x is not None]
    row=dict(sign=s,route=route,n=F.get("n"),held=F.get("held"),ctrl=F.get("ctrl"),lift=F.get("lift"),lo=F.get("lo"),hi=F.get("hi"),p=F.get("p",1.0),dR=F.get("dR"),dR_lo=F.get("dR_lo"),
             n_chk=Cc.get("n"),lift_chk=Cc.get("lift"),dR_chk=Cc.get("dR"),dll=dll(sets[fk],s),rep_up=sum(x>1 for x in rep),rep_n=len(rep),new=s.startswith("N_"))
    T.append(row); res[s]=dict(find=F,check=Cc)
    if i%40==0: print(i,s,route,row["lift"],flush=True)
T=pd.DataFrame(T); ok=T.n.fillna(0)>=15; pv=T.p.where(ok,1.0).fillna(1.0).values; m=ok.sum(); o=np.argsort(pv); q=np.empty(len(pv)); prev=1.0
for rank,i in list(enumerate(o,1))[::-1]: prev=min(prev,pv[i]*m/rank); q[i]=prev
T["q"]=np.where(ok,q,np.nan); need=np.where(T.rep_n<=4,3,5)
T["pass_held"]=ok&(T.lift>=1.10)&(T.lo>1.0)&(T.q<0.10)&(T.lift_chk>=1.05)&(T.dll<0)&(T.rep_up>=need)
T["pass_R"]=ok&(T.dR>=0.10)&(T.dR_chk>=0.10)
T["warn"]=ok&(T.lift<=1/1.10)&(T.hi<1.0)&(T.q<0.10)&(T.lift_chk<=1/1.05)
T.sort_values("lift",ascending=False).to_csv("results/signs2_table.csv",index=False); json.dump(res,open("results/signs2.json","w"),indent=1,default=float)
print(T[["pass_held","pass_R","warn"]].sum().to_dict())
c=["sign","route","n","held","ctrl","lift","lo","q","lift_chk","dll","dR","dR_chk","rep_up","rep_n"]
print(T[T.pass_held|T.pass_R|T.warn][c+["pass_held","pass_R","warn"]].to_string())
