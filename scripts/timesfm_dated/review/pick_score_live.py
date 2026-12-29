"""+5R slip anatomy and a live-legal pick score (threshold from the past year of scores, known each day) (TFM-DATED review, 2026-12-29). Ours. Plain means, nothing capped (working agreement rule 7).
Needs $OUT/ev_tf.parquet (assemble.py) and, for some, $PANEL. Writes $REVIEW_OUT/pick_score_live.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/pick_score_live.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
P=Path(os.environ.get('PANEL', '/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD + '/ev_tf.parquet'); E['week']=E.date.dt.to_period('W')
cap=lambda x: x.clip(upper=10).mean()
def st(x): x=x.dropna(); return dict(n=len(x),R=round(x.mean(),2),cap=round(cap(x),2),med=round(x.median(),2),s5=round((x>=5).mean()*100,1))
out={}
print('vix' in E.columns)
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
# +5R slipping anatomy
d=E[E.touch5.notna()&(E.days_a_chand3>E.touch5)].copy()
t=d.t.astype(int).to_numpy(); j=d.j.to_numpy(); u=(d.t+d.touch5).astype(int).to_numpy()
stop=L[t,j]-0.1*atr[t,j]; risk=d.fill.to_numpy()-stop
rc=lambda k:(C[k,j]-d.fill.to_numpy())/risk
d['Rc_u']=rc(u); d['Rc_u5']=rc(u-5); d['Rh_u']=(H[u,j]-d.fill.to_numpy())/risk
d['Rmaxclose_before']=[np.nanmax((C[tt+1:uu,jj]-f)/r) if uu>tt+1 else np.nan for tt,uu,jj,f,r in zip(t,u,j,d.fill.to_numpy(),risk)]
d['down5']=(C[u,j]/C[u-5,j]-1)<0; d['rem']=d.r_a_chand3-5
g=d[d.down5]; h=d[~d.down5]
out['slip']=dict(n_all=len(d),n_down=len(g),share=round(len(g)/len(d)*100,1),
  down_Rclose5before=round(g.Rc_u5.median(),2),down_Rclose_touch=round(g.Rc_u.median(),2),down_Rhigh=round(g.Rh_u.median(),2),down_maxclose_before=round(g.Rmaxclose_before.median(),2),
  down_touchday=round(g.touch5.median(),1), up_touchday=round(h.touch5.median(),1),
  up_Rclose5before=round(h.Rc_u5.median(),2),up_Rclose_touch=round(h.Rc_u.median(),2),
  down_close_below5_on_touch=round((g.Rc_u<5).mean()*100,1),
  down_rem=st(g.rem),up_rem=st(h.rem))
# example
ex=g.sort_values('date').iloc[[len(g)//3]][['ticker','date','touch5','Rc_u5','Rmaxclose_before','Rh_u','Rc_u','rem']]
out['slip_example']=ex.to_dict('records')
# live pick score
PF=["atrpct","rs21","rs63","rs126","rs","depth","ext21","ext50","beta60","corr60","relvol","vars126","risk_atr_a","peer_rs","greens","ret5","ret20","breadth200"]+(['vix'] if 'vix' in E else [])
MAIN='r_a_chand3'
for gname,m in {'leader PDH (15%)':E.setup=='lb15_pdh','early leaders':E.setup=='early','all leader breaks':E.setup.str.startswith('lb')}.items():
    dd=E[m].copy(); trn,te=dd[dd.year<=2015],dd[dd.year>=2016].copy()
    clf=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=100,random_state=7).fit(trn[PF],(trn[MAIN]>=5).astype(int))
    trn=trn.copy(); trn['p']=clf.predict_proba(trn[PF])[:,1]; te['p']=clf.predict_proba(te[PF])[:,1]
    wk=te.p.groupby(te.week).rank(ascending=False,method='first')<=5
    share=wk.mean()
    thr=te.p.quantile(1-share)  # same share, but fixed threshold from test itself (for reference only)
    thr_tr=trn.p.quantile(1-share)  # threshold set on training years: live-legal
    # rolling: threshold = (1-share) quantile of p over the prior 52 weeks of entries, known live
    te=te.sort_values('date'); allp=pd.concat([trn[['date','p']],te[['date','p']]]).sort_values('date').set_index('date').p
    roll=allp.rolling('365D',min_periods=200).quantile(1-share).shift(1)
    te['thr_roll']=roll.groupby(level=0).first().reindex(te.date).values
    live1=te.p>=thr_tr; live2=te.p>=te.thr_roll
    out['pick_'+gname]=dict(share_kept=round(share*100,1),all=st(te[MAIN]),top5_week=st(te[wk][MAIN]),fixed_thr_from_2003_15=dict(kept=round(live1.mean()*100,1),**st(te[live1][MAIN])),
        rolling_thr_past_year=dict(kept=round(live2.mean()*100,1),**st(te[live2][MAIN])),
        recent_2021_26=dict(all=st(te[te.year>=2021][MAIN]),live=st(te[live2&(te.year>=2021)][MAIN])))
    yrs=[]
    for y,gy in te.groupby('year'):
        a=gy[MAIN]; b=gy[live2.loc[gy.index]][MAIN]
        if len(b)>20: yrs.append((int(y),round(b.mean()-a.mean(),2)))
    out['pick_'+gname]['years_live_minus_all']=yrs
json.dump(out,open(RES + '/pick_score_live.json','w'),default=str,indent=0); print(json.dumps(out,default=str))
