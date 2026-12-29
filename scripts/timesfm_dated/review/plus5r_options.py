"""Entry filters (close vs last week, 50SMA) and exit options at a fast +5R bounce (TFM-DATED review 2, 2026-12-29). Ours. Plain means, nothing capped.
Needs $OUT/ev_tf.parquet and, for some, $PANEL. Writes $REVIEW_OUT/plus5r_options.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/plus5r_options.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from pathlib import Path
P=Path(os.environ.get('PANEL', '/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD + '/ev_tf.parquet')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
def st(x): x=pd.Series(x).dropna(); return dict(n=len(x),R=round(x.mean(),2),med=round(x.median(),2),s5=round((x>=5).mean()*100,1),s10=round((x>=10).mean()*100,1))
out={}
lb=E[E.setup.str.startswith('lb')|(E.setup=='early')].copy()
# entry-side filters
t=lb.t.astype(int).to_numpy(); j=lb.j.to_numpy()
lb['vs_week']=C[t,j]/C[t-5,j]-1   # entry-day close vs 5 sessions earlier
for g,m in {'PDH leader breaks':lb.setup.str.contains('pdh'),'U&R leader breaks':lb.setup.str.contains('_ur'),'early leaders':lb.setup=='early'}.items():
    d=lb[m]; tot10=(d.r_a_chand3>=10).sum(); totR=d.r_a_chand3.clip(lower=0).sum()
    rows={}
    for lab,k in [('all',d.index==d.index),('close above last week',d.vs_week>0),('close below last week',d.vs_week<=0),('above 50SMA',d.above50==1),('above 50SMA and last week',(d.above50==1)&(d.vs_week>0))]:
        x=d[k].r_a_chand3; rows[lab]=dict(kept=round(k.mean()*100,1),**st(x),share_of_10R_winners=round((x>=10).sum()/max(tot10,1)*100,1),share_of_gains=round(x.clip(lower=0).sum()/totR*100,1))
    out['entry_'+g]=rows
# exit-side at a fast +5R touch (touch<=5, window starts before entry, still under last week's close)
d=E[E.touch5.notna()&(E.days_a_chand3>E.touch5)].copy()
u=(d.t+d.touch5).astype(int).to_numpy(); j=d.j.to_numpy(); t=d.t.astype(int).to_numpy()
stop=L[t,j]-0.1*atr[t,j]; risk=d.fill.to_numpy()-stop
d['Rc_u']=(C[u,j]-d.fill.to_numpy())/risk; d['bounce']=(d.touch5<=5)&((C[u,j]/C[u-5,j]-1)<0)
for lab,g in [('fast bounce under last week',d[d.bounce]),('other +5R touches',d[~d.bounce])]:
    fin=g.r_a_chand3
    out['exit_'+lab]=dict(n=len(g),hold_chandelier=st(fin),sell_all_at_5R=5.0,sell_at_touch_close=st(g.Rc_u),half_at_5R_rest_held=st(0.5*5+0.5*fin),share_that_ran_past_10R=round((fin>=10).mean()*100,1))
json.dump(out,open(RES + '/plus5r_options.json','w'),default=str); print(json.dumps(out,default=str,indent=0))
