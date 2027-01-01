"""Pick score as a keep-or-sell-at-the-entry-close tool (TFM-DATED timing check, 2026-12-29). Ours. Writes $REVIEW_OUT/pick_score_close.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel REVIEW_OUT=knowledge/timesfm_dated/review python3 -I scripts/timesfm_dated/review/pick_score_close.py
"""
import os, json, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
OUTD=os.environ.get("OUT","/tmp/tfmdated/out"); RES=os.environ.get("REVIEW_OUT","knowledge/timesfm_dated/review")
P=Path(os.environ.get('PANEL','/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD+'/ev_tf.parquet')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
t=E.t.astype(int).to_numpy(); j=E.j.to_numpy(); risk=E.fill.to_numpy()-(L[t,j]-0.1*atr[t,j]); E['r_close_t']=(C[t,j]-E.fill.to_numpy())/risk
PF=["atrpct","rs21","rs63","rs126","rs","depth","ext21","ext50","beta60","corr60","relvol","vars126","risk_atr_a","peer_rs","greens","ret5","ret20","breadth200"]
M='r_a_chand3'; out={'note':'score uses the entry-day close, so it is known at that close: keep the trade or sell it at that close'}
for g,m in {'all PDH':E.setup.str.contains('pdh'),'PDH 15%':E.setup=='lb15_pdh','early':E.setup=='early'}.items():
    d=E[m].copy(); trn,te=d[d.year<=2015].copy(),d[d.year>=2016].copy()
    clf=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=100,random_state=7).fit(trn[PF],(trn[M]>=5).astype(int))
    trn['p']=clf.predict_proba(trn[PF])[:,1]; te['p']=clf.predict_proba(te[PF])[:,1]
    allp=pd.concat([trn[['date','p']],te[['date','p']]]).sort_values('date').set_index('date').p
    res={'hold all':round(float(te[M].mean()),2)}
    for keep in (0.10,0.25,0.40):
        thr=allp.rolling('365D',min_periods=200).quantile(1-keep).shift(1).groupby(level=0).first().reindex(te.date).values
        k=te.p.values>=thr
        sysR=np.where(k,te[M].values,te.r_close_t.values)
        res[f'keep top {int(keep*100)}%, sell the rest at the entry close']=dict(R_per_entry=round(float(np.nanmean(sysR)),2),kept_R=round(float(te[M].values[k].mean()),2),cut_R_if_held=round(float(te[M].values[~k].mean()),2),cut_R_sold_at_close=round(float(np.nanmean(te.r_close_t.values[~k])),2))
    out[g]=res
json.dump(out,open(RES+'/pick_score_close.json','w'),indent=0); print(json.dumps(out,indent=0))
