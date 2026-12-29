"""Pick score rebuilt from features read at the close before the entry day (TFM-DATED timing check, 2026-12-29). Ours. Writes $REVIEW_OUT/pick_score_prebuy.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel REVIEW_OUT=knowledge/timesfm_dated/review python3 -I scripts/timesfm_dated/review/pick_score_prebuy.py
"""
import os, json, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
OUTD=os.environ.get("OUT","/tmp/tfmdated/out"); RES=os.environ.get("REVIEW_OUT","knowledge/timesfm_dated/review")
P=Path(os.environ.get('PANEL','/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD+'/ev_tf.parquet'); S=np.load(OUTD+'/series_keys.npz')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5)
Ca=C.to_numpy(); E21=C.ewm(span=21,adjust=False,min_periods=15).mean().to_numpy(); HC=C.rolling(252,min_periods=120).max().to_numpy()
H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,Ca.shape[1]),np.nan),Ca[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); ATR=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
t=E.t.astype(int).to_numpy()-1; j=E.j.to_numpy()   # every feature read at the close BEFORE the entry day
F=pd.DataFrame(index=E.index)
F['atr_p']=S['logatr'][t,j]; F['ext50_p']=S['ext50'][t,j]; F['relvol_p']=S['relvol'][t,j]; F['rs_p']=S['rating'][t,j]; F['breadth_p']=S['breadth'][t]
lr=S['logrs']; F['rs21_p']=lr[t,j]-lr[t-21,j]; F['rs63_p']=lr[t,j]-lr[t-63,j]; F['rs126_p']=lr[t,j]-lr[t-126,j]
F['depth_p']=Ca[t,j]/HC[t,j]-1; F['ext21_p']=(Ca[t,j]-E21[t,j])/ATR[t,j]; F['ret5_p']=Ca[t,j]/Ca[t-5,j]-1; F['ret20_p']=Ca[t,j]/Ca[t-20,j]-1
F['greens_p']=E.greens; F['risk_b']=E.risk_atr_b   # prior-day-low stop and the fill are known when the order goes in
PF=list(F.columns); E=pd.concat([E,F],axis=1)
def st(x): return dict(n=int(len(x)),R=round(float(x.mean()),2),s5=round(float((x>=5).mean()*100),1))
out={'features':PF}
for g,m in {'all PDH':E.setup.str.contains('pdh'),'PDH 15%':E.setup=='lb15_pdh','early':E.setup=='early'}.items():
    for Rcol in ['r_a_chand3','r_b_chand3']:
        d=E[m & E[Rcol].notna()].copy(); trn,te=d[d.year<=2015].copy(),d[d.year>=2016].copy()
        clf=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=100,random_state=7).fit(trn[PF],(trn[Rcol]>=5).astype(int))
        trn['p']=clf.predict_proba(trn[PF])[:,1]; te['p']=clf.predict_proba(te[PF])[:,1]
        allp=pd.concat([trn[['date','p']],te[['date','p']]]).sort_values('date').set_index('date').p
        res={'all':st(te[Rcol])}
        for keep in (0.10,0.25,0.40):
            thr=allp.rolling('365D',min_periods=200).quantile(1-keep).shift(1).groupby(level=0).first().reindex(te.date).values
            k=te.p.values>=thr; x=te[k][Rcol]
            yrs=sum(1 for y,gy in te.groupby('year') if gy[k[te.index.get_indexer(gy.index)]][Rcol].mean()>gy[Rcol].mean())
            res[f'top {int(keep*100)}%']=dict(kept=round(float(k.mean()*100),1),**st(x),years_ahead=f"{yrs} of {te.year.nunique()}",share_10R=round(float((x>=10).sum()/max((te[Rcol]>=10).sum(),1)*100),1))
        out[f'{g} | {Rcol}']=res
json.dump(out,open(RES+'/pick_score_prebuy.json','w'),indent=0); print(json.dumps(out,indent=0))
