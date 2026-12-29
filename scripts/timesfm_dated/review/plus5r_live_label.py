"""Second reader's check (2026-12-29): the +5R fast-bounce label known at the touch (the +5R level under the close 5 sessions back) or at the prior close, vs taking +5R. Prints only.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel REVIEW_OUT=knowledge/timesfm_dated/review python3 -I scripts/timesfm_dated/review/plus5r_live_label.py
"""
import os
import numpy as np, pandas as pd
from pathlib import Path
P=Path('/mnt/project-files/early-leaders/panel')
E=pd.read_parquet(os.environ.get('OUT','/tmp/tfmdated/out')+'/ev_tf.parquet')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
d=E[E.touch5.notna()&(E.days_a_chand3>E.touch5)].copy()
u=(d.t+d.touch5).astype(int).to_numpy(); j=d.j.to_numpy(); t=d.t.astype(int).to_numpy()
risk=d.fill.to_numpy()-(L[t,j]-0.1*atr[t,j]); lvl=d.fill.to_numpy()+5*risk
# check risk matches build_events
print('risk_atr match', np.nanmedian(np.abs(risk/atr[t,j]-d.risk_atr_a.to_numpy())))
code=(d.touch5<=5)&((C[u,j]/C[u-5,j]-1)<0)
live=(d.touch5<=5)&(C[u-5,j]>lvl)            # +5R level still under the close 5 sessions earlier: known at the touch
live2=(d.touch5<=5)&(C[u-1,j]<C[u-6,j])       # prior close under the close 5 before that: known at the open
for nm,m in [('coded (touch-day close)',code),('live: +5R level under close 5 back',live),('live: prior day down on week',live2)]:
    g=d[m].r_a_chand3; o=d[~m].r_a_chand3
    print(nm,'n',m.sum(),'hold',round(g.mean(),2),'med',round(g.median(),2),'vs take 5.0 | others hold',round(o.mean(),2))
    yy=[(y,(gy[m.loc[gy.index]].r_a_chand3.mean()-5)) for y,gy in d.groupby('year') if m.loc[gy.index].sum()>=15]
    print('   years hold<5', sum(v<0 for _,v in yy), len(yy))
