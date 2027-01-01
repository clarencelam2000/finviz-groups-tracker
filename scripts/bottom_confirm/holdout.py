# ruff: noqa: B023, F841  (lambdas are used inside the loop iteration that defines them; kept as run)
"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# The one read of the locked years (2023-26), after signs.py, climb.py and check.py were frozen.
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.metrics import roc_auc_score
import climb as K
A=pd.read_parquet("data/rows.parquet").sort_values(["low_id","j"]).reset_index(drop=True); A=A[A.held20.notna()]
US=K.US; BP=K.BP; pre=A[(A.low_date<"2023-01-01")&A.mkt.isin(US)]; hold=A[(A.low_date>="2023-01-01")&A.mkt.isin(US)]; hs=hold[hold.mkt=="^GSPC"]
T=pd.read_csv("results/signs_table.csv"); C=json.load(open("results/climb.json"))
med=pre[BP].median(); mu=pre[BP].fillna(med).values.mean(0); sd=pre[BP].fillna(med).values.std(0)+1e-9; Bz=lambda d:(d[BP].fillna(med).values-mu)/sd
w0=K.fit(Bz(pre),pre.held20.values)
out={"n":dict(us_rows=len(hold),us_lows=hold.low_id.nunique(),us_eps=hold.ep_id.nunique(),spx_lows=hs.low_id.nunique(),spx_eps=hs.ep_id.nunique())}
for lab,d in (("US",hold),("S&P",hs)):
    p=K.pred(w0,Bz(d)); out[f"bprice_auc_{lab}"]=round(roc_auc_score(d.held20,p),3)
    q=pd.qcut(pd.Series(p).rank(method="first"),3,labels=False).values
    out[f"bprice_terciles_{lab}"]=pd.DataFrame(dict(q=q,h=d.held20.values,R=d.R.values,f=d.fwd20.values)).groupby("q").agg(held=("h","mean"),R=("R","mean"),fwd20=("f","mean"),n=("h","size")).round(3).to_dict()
# combined scores, refit on everything before their check ended? No: frozen as fit on their finding years
for name,trmask in (("long",pre.low_date<"2009-01-01"),("modern",(pre.low_date>="2009-01-01")&(pre.low_date<"2016-01-01"))):
    tr=pre[trmask]; m2=tr[BP].median(); mu2=tr[BP].fillna(m2).values.mean(0); sd2=tr[BP].fillna(m2).values.std(0)+1e-9; Bz2=lambda d:(d[BP].fillna(m2).values-mu2)/sd2
    sig=C[name]["signs"]; w1=K.fit(np.c_[Bz2(tr),K.litm(tr,sig).sum(1)[:,None]],tr.held20.values); wb=K.fit(Bz2(tr),tr.held20.values)
    for lab,d in (("US",hold),("S&P",hs)):
        out[f"{name}_auc_{lab}"]=dict(count=round(roc_auc_score(d.held20,K.pred(w1,np.c_[Bz2(d),K.litm(d,sig).sum(1)[:,None]])),3),bprice_same_years=round(roc_auc_score(d.held20,K.pred(wb,Bz2(d))),3))

# sparse logistic and LightGBM, fit exactly as check.py on their finding years (review of PR 797: they were not scored here)
from sklearn.linear_model import LogisticRegressionCV
from sklearn.model_selection import GroupKFold
import lightgbm as lgb
from calgroups import cal_groups
for name,trmask in (("long",pre.low_date<"2009-01-01"),("modern",(pre.low_date>="2009-01-01")&(pre.low_date<"2016-01-01"))):
    tr=pre[trmask]; allsig=K.usable(tr); m2=tr[BP].median(); B=tr[BP].fillna(m2).values; mu2=B.mean(0); sd2=B.std(0)+1e-9
    Xa=lambda d,m2=m2,mu2=mu2,sd2=sd2,allsig=allsig: np.c_[(d[BP].fillna(m2).values-mu2)/sd2,K.litm(d,allsig)]
    l1=LogisticRegressionCV(Cs=10,l1_ratios=(1.0,),solver="saga",cv=list(GroupKFold(5).split(tr,groups=cal_groups(tr))),scoring="neg_log_loss",max_iter=2000).fit(Xa(tr),tr.held20)
    gb=lgb.LGBMClassifier(n_estimators=300,learning_rate=0.03,num_leaves=7,min_child_samples=40,subsample=0.8,subsample_freq=1,colsample_bytree=0.5,verbose=-1,random_state=0).fit(Xa(tr),tr.held20)
    for lab,d in (("US",hold),("S&P",hs)):
        out[f"{name}_auc_{lab}"].update(l1=round(roc_auc_score(d.held20,l1.predict_proba(Xa(d))[:,1]),3),lgb=round(roc_auc_score(d.held20,gb.predict_proba(Xa(d))[:,1]),3))
# passing signs, first fire vs not yet lit (pooled US, quarter clusters)
import signs_lib as SG  # the function part of signs.py (everything before its main loop)
hold2=hold.copy(); hold2["jb"]=pd.cut(hold2.j,[0,3,7,15],labels=False); hold2["tier"]=np.select([hold2.depth<=-0.2,hold2.depth<=-0.1],[2,1],0); hold2["cell"]=hold2.jb*3+hold2.tier; hold2["q"]=hold2.low_date.dt.to_period("Q").astype(str)
out["signs"]={}
for s in T[T["pass"]|T.warn].sign:
    r=SG.one(hold2,s,boot=400); out["signs"][s]={k:r.get(k) for k in ("n","eps","held","ctrl","lift","lo","hi","fwd20","ctrl_fwd20","R","ctrl_R")} if r else None
json.dump(out,open("results/holdout.json","w"),indent=1,default=float); print(json.dumps(out,indent=0,default=float)[:5000])
