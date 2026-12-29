"""Pick score cut levels (top 10/25/40/60% by the past year's cut) and a yearly refit (TFM-DATED review 2, 2026-12-29). Ours. Plain means, nothing capped.
Needs $OUT/ev_tf.parquet and, for some, $PANEL. Writes $REVIEW_OUT/pick_score_cuts.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/pick_score_cuts.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from sklearn.ensemble import HistGradientBoostingClassifier
E=pd.read_parquet(OUTD + '/ev_tf.parquet')
PF=["atrpct","rs21","rs63","rs126","rs","depth","ext21","ext50","beta60","corr60","relvol","vars126","risk_atr_a","peer_rs","greens","ret5","ret20","breadth200"]
M='r_a_chand3'; out={}
def st(x): return dict(n=len(x),R=round(x.mean(),2),s5=round((x>=5).mean()*100,1))
for g,m in {'PDH 15%':E.setup=='lb15_pdh','all PDH':E.setup.str.contains('pdh'),'early':E.setup=='early'}.items():
    d=E[m].copy(); tr,te=d[d.year<=2015].copy(),d[d.year>=2016].copy()
    clf=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=100,random_state=7).fit(tr[PF],(tr[M]>=5).astype(int))
    tr['p']=clf.predict_proba(tr[PF])[:,1]; te['p']=clf.predict_proba(te[PF])[:,1]
    allp=pd.concat([tr[['date','p']],te[['date','p']]]).sort_values('date').set_index('date').p
    res={'all':st(te[M])}
    for keep in (0.10,0.25,0.40,0.60):
        thr=allp.rolling('365D',min_periods=200).quantile(1-keep).shift(1).groupby(level=0).first().reindex(te.date).values
        k=te.p.values>=thr; x=te[k][M]
        yrs=sum(1 for y,gy in te.groupby('year') if gy[k[te.index.get_indexer(gy.index)]][M].mean()>gy[M].mean())
        res[f'top {int(keep*100)}%']=dict(kept=round(k.mean()*100,1),**st(x),years_ahead=f"{yrs} of 11",share_10R=round((x>=10).sum()/max((te[M]>=10).sum(),1)*100,1))
    # refit yearly (expanding window)
    pp=[]
    for y in range(2016,2027):
        a=d[d.year<y]; b=d[d.year==y].copy()
        if len(b)==0: continue
        c=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=100,random_state=7).fit(a[PF],(a[M]>=5).astype(int))
        b['p']=c.predict_proba(b[PF])[:,1]; b['thr']=np.quantile(c.predict_proba(a[a.year>=y-1][PF])[:,1],0.75) if (a.year>=y-1).sum()>200 else np.quantile(c.predict_proba(a[PF])[:,1],0.75); pp.append(b)
    pp=pd.concat(pp); k=pp.p>=pp.thr; res['top 25%, refit each year']=dict(kept=round(k.mean()*100,1),**st(pp[k][M]))
    out[g]=res
print(json.dumps(out,indent=0)); json.dump(out,open(RES + '/pick_score_cuts.json','w'))
