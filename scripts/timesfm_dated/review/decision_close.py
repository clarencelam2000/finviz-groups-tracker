"""Day-3 and +5R TimesFM reads measured from the decision-day close; 50SMA and last-week reads at the prior close (TFM-DATED timing check, 2026-12-29). Ours. Writes $REVIEW_OUT/decision_close.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel REVIEW_OUT=knowledge/timesfm_dated/review python3 -I scripts/timesfm_dated/review/decision_close.py
"""
import os, json, numpy as np, pandas as pd
from pathlib import Path
OUTD=os.environ.get("OUT","/tmp/tfmdated/out"); RES=os.environ.get("REVIEW_OUT","knowledge/timesfm_dated/review")
P=Path(os.environ.get('PANEL','/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD+'/ev_tf.parquet'); E['month']=E.date.dt.to_period('M'); S=np.load(OUTD+'/series_keys.npz')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
t=E.t.astype(int).to_numpy(); j=E.j.to_numpy(); risk=E.fill.to_numpy()-(L[t,j]-0.1*atr[t,j])
def st(x): x=pd.Series(x).dropna(); return dict(n=int(len(x)),R=round(float(x.mean()),2),med=round(float(x.median()),2))
out={}
# day 3: remaining R from the day-3 close
d0=E[E.d3_logrs256_fc20.notna() & E.setup.isin(["lb15_ur","lb15_pdh","lb10_pdh","early"])].copy()
d0['rem3']=d0.r_a_chand3-d0.prog3
d0['pq']=pd.qcut(d0.prog3,4,labels=[1,2,3,4]).astype(int); d0['f']=np.ceil(d0.groupby('pq').d3_logrs256_fc20.rank(pct=True)*5)
q=d0[d0.pq==4]; out['day3_best_quarter_remaining_from_day3_close']={int(f):st(g.rem3) for f,g in q.groupby('f')}
out['day3_years_scared_ahead']=f"{sum(1 for y,g in q.groupby('year') if (g.f==1).sum()>=10 and (g.f==5).sum()>=10 and g[g.f==1].rem3.mean()>g[g.f==5].rem3.mean())} of {sum(1 for y,g in q.groupby('year') if (g.f==1).sum()>=10 and (g.f==5).sum()>=10)}"
# +5R TimesFM reads: remaining from the touch-day close
d=E[E.touch5.notna()&(E.days_a_chand3>E.touch5)].copy()
u=(d.t+d.touch5).astype(int).to_numpy(); jj=d.j.to_numpy(); tt=d.t.astype(int).to_numpy(); rk=d.fill.to_numpy()-(L[tt,jj]-0.1*atr[tt,jj])
d['remc']=d.r_a_chand3-(C[u,jj]-d.fill.to_numpy())/rk
for col in ['m5_logrs256_fc20','m5_logrs256_skew']:
    x=d[d[col].notna()].copy(); f=np.ceil(x[col].rank(pct=True)*5); out['plus5_from_close_'+col]={int(k):st(g.remc) for k,g in x.groupby(f)}
# 50SMA and last week, read at the prior close (known before a prior-day-high buy)
pd_=E[E.setup.str.contains('pdh')].copy(); tp=pd_.t.astype(int).to_numpy()-1; jp=pd_.j.to_numpy()
pd_['above50_p']=S['ext50'][tp,jp]>0; pd_['vsweek_p']=C[tp,jp]/C[tp-5,jp]-1
for nm,col in [('above 50SMA at the prior close','above50_p')]:
    out['pdh_'+nm]={'above':st(pd_[pd_[col]].r_a_chand3),'under':st(pd_[~pd_[col]].r_a_chand3),'share_above':round(float(pd_[col].mean()*100),1)}
    yy=[g[g[col]].r_a_chand3.mean()-g[~g[col]].r_a_chand3.mean() for y,g in pd_.groupby('year')]; out['pdh_'+nm]['years_above_ahead']=f"{sum(np.array(yy)>0)} of {len(yy)}"
out['pdh_prior close above last week']={'above':st(pd_[pd_.vsweek_p>0].r_a_chand3),'below':st(pd_[pd_.vsweek_p<=0].r_a_chand3)}
pd_['upw']=pd_.vsweek_p>0
yy=[g[g.upw].r_a_chand3.mean()-g[~g.upw].r_a_chand3.mean() for y,g in pd_.groupby('year') if g.upw.sum()>=20]
out['pdh_prior close above last week'].update(share=round(float(pd_.upw.mean()*100),1),years_above_ahead=f"{sum(np.array(yy)>0)} of {len(yy)}",
    share_of_10R_winners=round(float((pd_[pd_.upw].r_a_chand3>=10).sum()/(pd_.r_a_chand3>=10).sum()*100),1),
    y2016_26={'above':st(pd_[pd_.upw&(pd_.year>=2016)].r_a_chand3),'below':st(pd_[~pd_.upw&(pd_.year>=2016)].r_a_chand3)},
    cap10B={'above':st(pd_[pd_.upw&(pd_.mcap>=10e9)].r_a_chand3),'below':st(pd_[~pd_.upw&(pd_.mcap>=10e9)].r_a_chand3)})
json.dump(out,open(RES+'/decision_close.json','w'),indent=0); print(json.dumps(out,indent=0))
