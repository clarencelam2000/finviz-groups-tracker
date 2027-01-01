# ruff: noqa: B023, F841  (lambdas are used inside the loop iteration that defines them; kept as run)
"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# Check the climbed scores (and sparse logistic, LightGBM) on years they never saw. Locked years unused.
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
import sys; sys.argv=["x"]
from climb import D, US, BP, litm, fit, pred, ll, usable
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegressionCV
from sklearn.model_selection import GroupKFold
import lightgbm as lgb
from calgroups import cal_groups
C=json.load(open("results/climb.json")); usd=D[D.mkt.isin(US)]
spec={"long":(usd[usd.low_date<"2009-01-01"],[usd[(usd.low_date>="2009-01-01")],D[(D.mkt=="^GSPC")&(D.low_date>="2009-01-01")]],["2009-22 US","2009-22 S&P"]),
      "modern":(usd[(usd.low_date>="2009-01-01")&(usd.low_date<"2016-01-01")],[usd[usd.low_date>="2016-01-01"],D[(D.mkt=="^GSPC")&(D.low_date>="2016-01-01")]],["2016-22 US","2016-22 S&P"])}
def terc(p,d):
    q=pd.qcut(pd.Series(p).rank(method="first"),3,labels=False).values; g=pd.DataFrame(dict(q=q,h=d.held20.values,R=d.R.values,f20=d.fwd20.values))
    a=g.groupby("q").agg(held=("h","mean"),R=("R","mean"),fwd20=("f20","mean"),n=("h","size")); return a
out={}
for name,(tr,tests,labels) in spec.items():
    sigs=C[name]["signs"]; allsig=usable(tr)
    med=tr[BP].median(); B=tr[BP].fillna(med).values; mu=B.mean(0); sd=B.std(0)+1e-9; Bz=lambda d:(d[BP].fillna(med).values-mu)/sd
    cnt=lambda d: litm(d,sigs).sum(1)[:,None]
    w0=fit(Bz(tr),tr.held20.values); w1=fit(np.c_[Bz(tr),cnt(tr)],tr.held20.values)
    # sparse logistic over all usable signs + BP
    Xa=lambda d: np.c_[Bz(d),litm(d,allsig)]
    l1=LogisticRegressionCV(Cs=10,l1_ratios=(1.0,),solver="saga",cv=list(GroupKFold(5).split(tr,groups=cal_groups(tr))),scoring="neg_log_loss",max_iter=2000).fit(Xa(tr),tr.held20)
    gb=lgb.LGBMClassifier(n_estimators=300,learning_rate=0.03,num_leaves=7,min_child_samples=40,subsample=0.8,subsample_freq=1,colsample_bytree=0.5,verbose=-1,random_state=0).fit(Xa(tr),tr.held20)
    # worse half of finding years: gap top-bottom third (in-sample by half)
    yrs=sorted(tr.low_date.dt.year.unique()); half=yrs[len(yrs)//2]
    gaps=[]
    for part in (tr[tr.low_date.dt.year<half],tr[tr.low_date.dt.year>=half]):
        t=terc(pred(w1,np.c_[Bz(part),cnt(part)]),part); gaps.append(round(float(t.held.iloc[2]-t.held.iloc[0]),3))
    res=dict(signs=sigs,l1_nonzero=[s for s,c in zip(BP+allsig,l1.coef_[0]) if abs(c)>1e-6 and s in allsig],worse_half_gap=min(gaps),half_gaps=gaps)
    for te,lab in zip(tests,labels):
        y=te.held20.values; p0=pred(w0,Bz(te)); p1=pred(w1,np.c_[Bz(te),cnt(te)]); pl=l1.predict_proba(Xa(te))[:,1]; pg=gb.predict_proba(Xa(te))[:,1]
        r=dict(n_rows=len(te),n_lows=te.low_id.nunique(),n_eps=te.ep_id.nunique(),auc_bprice=round(roc_auc_score(y,p0),3),auc_count=round(roc_auc_score(y,p1),3),auc_l1=round(roc_auc_score(y,pl),3),auc_lgb=round(roc_auc_score(y,pg),3),
               ll_bprice=round(ll(p0,y).mean(),4),ll_count=round(ll(p1,y).mean(),4),ll_l1=round(ll(pl,y).mean(),4),ll_lgb=round(ll(pg,y).mean(),4))
        tc=terc(p1,te); t0=terc(p0,te); r["terciles_count"]=tc.round(3).to_dict(); r["terciles_bprice"]=t0.round(3).to_dict()
        # the count itself as shown in the app: held by number of lit signs
        k=cnt(te)[:,0]; r["held_by_count"]={int(c):[round(float(y[k==c].mean()),3),int((k==c).sum())] for c in np.unique(k)}
        res[lab]=r
    out[name]=res; print(name,json.dumps(res,default=str)[:3000],"\n")
json.dump(out,open("results/check.json","w"),indent=1,default=str)
