"""split_day1.py — each trade's R split into the buy day (fill to that close) and the rest, by skew fifth (entry-close and prior-close reads), plus day-1 fifths (TFM-DATED timing check, 2026-12-29). Ours.
Run from /tmp/tfmdated (reads out/ and prior/): python3 -I <repo>/scripts/timesfm_dated/review/split_day1.py; writes c3/decompose.json.
"""
import json, numpy as np, pandas as pd
from pathlib import Path
P=Path('/mnt/project-files/early-leaders/panel')
E=pd.read_parquet('out/ev_tf.parquet'); E['month']=E.date.dt.to_period('M')
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy(); H=np.load(P/"wide_H.npz")["a"]; L=np.load(P/"wide_L.npz")["a"]
pc=np.vstack([np.full((1,C.shape[1]),np.nan),C[:-1]]); tr=np.fmax(H-L,np.fmax(abs(H-pc),abs(L-pc))); atr=pd.DataFrame(tr).rolling(14,min_periods=10).mean().to_numpy()
t=E.t.astype(int).to_numpy(); j=E.j.to_numpy(); risk=E.fill.to_numpy()-(L[t,j]-0.1*atr[t,j])
E['day1R']=(C[t,j]-E.fill.to_numpy())/risk; E['restR']=E.r_a_chand3-E.day1R
pr=pd.read_parquet('prior/jobs_prior.parquet'); 
import glob
rows=[]
for f in glob.glob('prior/vm_out/*.npz'):
    z=np.load(f); R=z['R']; rows.append(pd.DataFrame(dict(jid2=z['jid'],ps=(R[:,26]-R[:,22])-(R[:,22]-R[:,18]))))
pr=pr.merge(pd.concat(rows),on='jid2'); E=E.merge(pr[['eid','ps']],on='eid',how='left')
out={}
for g,m in {'PDH 15%':E.setup=='lb15_pdh','early':E.setup=='early','U&R 15% (buys the close)':E.setup=='lb15_ur'}.items():
    d=E[m].copy()
    for r in ['e_logrs256_skew','ps']:
        if d[r].isna().all(): continue
        dd=d[d[r].notna()]; f=np.ceil(dd.groupby('month')[r].rank(pct=True)*5).clip(1,5)
        out[f'{g} | {r}']={int(k):dict(total=round(x.r_a_chand3.mean(),2),day1=round(x.day1R.mean(),2),rest=round(x.restR.mean(),2),day1_close_up_pct=round((x.day1R>0).mean()*100,1)) for k,x in dd.groupby(f)}
# does a strong first day predict the rest?
for g,m in {'PDH all':E.setup.str.contains('pdh'),'early':E.setup=='early'}.items():
    d=E[m]; f=pd.qcut(d.day1R.rank(method='first'),5,labels=False)+1
    out['day1 fifths | '+g]={int(k):dict(day1=round(x.day1R.mean(),2),rest=round(x.restR.mean(),2),total=round(x.r_a_chand3.mean(),2)) for k,x in d.groupby(f)}
# example trades: top skew fifth PDH 15%, 2023+
d=E[(E.setup=='lb15_pdh')&E.e_logrs256_skew.notna()&(E.year>=2023)].copy()
d['f']=np.ceil(d.groupby('month').e_logrs256_skew.rank(pct=True)*5)
d['fp']=np.ceil(d.groupby('month').ps.rank(pct=True)*5)
ex=d[(d.f==5)&(d.fp<=2)&(d.day1R>1.5)].sort_values('date').head(3)[['ticker','date','day1R','restR','r_a_chand3','f','fp']]
out['examples']=ex.round(2).astype(str).to_dict('records')
print(json.dumps(out,indent=0,default=str)); json.dump(out,open('c3/decompose.json','w'),default=str)
