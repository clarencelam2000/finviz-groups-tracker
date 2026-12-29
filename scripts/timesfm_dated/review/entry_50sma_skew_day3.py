"""Leader breaks above vs under the 50SMA at entry, uncapped skew doses by setup and slice, day-3 read inside progress quarters (TFM-DATED review, 2026-12-29). Ours. Plain means, nothing capped (working agreement rule 7).
Needs $OUT/ev_tf.parquet (assemble.py) and, for some, $PANEL. Writes $REVIEW_OUT/entry_50sma_skew_day3.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/entry_50sma_skew_day3.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from pathlib import Path
E=pd.read_parquet(OUTD + '/ev_tf.parquet'); E['week']=E.date.dt.to_period('W'); E['month']=E.date.dt.to_period('M')
cap=lambda x: x.clip(upper=10).mean()
def st(x): x=x.dropna(); return dict(n=len(x),R=round(x.mean(),2),cap=round(cap(x),2),med=round(x.median(),2),s5=round((x>=5).mean()*100,1),win=round((x>0).mean()*100,1),top1pct_share=round(x[x>=x.quantile(.99)].sum()/max(x[x>0].sum(),1e-9)*100,1))
out={}
lb=E[E.setup.str.startswith('lb')]
# 1. below/above 50 at entry
for s in ['lb15_ur','lb15_pdh','lb10_pdh','lb20_ur','lb10_ur','lb20_pdh']:
    d=E[E.setup==s]
    if len(d)==0: continue
    out['ab50_'+s]=dict(share_above=round(d.above50.mean()*100,1), **{f'{ex}_{k}':st(d[d.above50==k][f'r_a_{ex}']) for ex in ['chand3','a50','old50','d120'] for k in [0,1]})
d=lb
out['ab50_alllb']={f'{ex}_{k}':st(d[d.above50==k][f'r_a_{ex}']) for ex in ['chand3','a50','old50','d120'] for k in [0,1]}
out['ab50_alllb']['share_above']=round(d.above50.mean()*100,1)
# by year, chand3 cap10 above minus below
yy=[]
for y,g in lb.groupby('year'):
    a=g[g.above50==1].r_a_chand3; b=g[g.above50==0].r_a_chand3
    if len(a)>30 and len(b)>30: yy.append((y,round(a.mean()-b.mean(),2),round(cap(a)-cap(b),2)))
out['ab50_years']=yy
out['ab50_10B']={k:st(lb[(lb.mcap>=10e9)&(lb.above50==k)].r_a_chand3) for k in [0,1]}
out['ab50_recent']={k:st(lb[(lb.year>=2016)&(lb.above50==k)].r_a_chand3) for k in [0,1]}
# ext50 bands
lb2=lb.copy(); lb2['b']=pd.cut(lb2.ext50,[-99,-2,-1,0,1,2,99])
out['ext50_bands']={str(k):st(g.r_a_chand3) for k,g in lb2.groupby('b',observed=True)}
# 2. skew dose uncapped vs capped, by setup
def fifth(d,col): return np.ceil(d.groupby('month')[col].rank(pct=True)*5).clip(1,5)
for gname,m in {'all lb':E.setup.str.startswith('lb'),'early':E.setup=='early','lb15_pdh':E.setup=='lb15_pdh','lb15_ur':E.setup=='lb15_ur'}.items():
    d=E[m & E.e_logrs256_skew.notna()].copy(); d['f']=fifth(d,'e_logrs256_skew')
    out['skew_'+gname]={int(f):dict(**st(g.r_a_chand3),d120=round(g.r_a_d120.mean(),2),dbl=round(g.double252.mean()*100,1),fell30=round(g.fell30_252.mean()*100,1),xs126=round(g.xs_qqq126.mean()*100,2),atr=round(g.atrpct.mean()*100,2),rs21=round(g.rs21.mean(),3),ext50=round(g.ext50.mean(),2),depth=round(g.depth.mean(),3)) for f,g in d.groupby('f')}
    # recent slices
    for sl,mm in [('2016-26',d.year>=2016),('2021-26',d.year>=2021),('2003-15',d.year<=2015)]:
        dd=d[mm]; out[f'skew_{gname}_{sl}']={int(f):st(g.r_a_chand3) for f,g in dd.groupby('f')}
# 3. day3 inside progress quarters, uncapped
d0=E[E.d3_logrs256_fc20.notna() & E.setup.isin(["lb15_ur","lb15_pdh","lb10_pdh","early"])].copy()
d0['pq']=pd.qcut(d0.prog3,4,labels=[1,2,3,4]).astype(int); d0['f']=np.ceil(d0.groupby('pq').d3_logrs256_fc20.rank(pct=True)*5)
out['day3']={f'q{q}_f{int(f)}':dict(**st(g.r_a_chand3),d120=round(g.r_a_d120.mean(),2)) for (q,f),g in d0.groupby(['pq','f']) if f in (1,5)}
out['day3_q4_all']=st(d0[d0.pq==4].r_a_chand3)
out['day3_prog_cut']=[round(x,2) for x in d0.prog3.quantile([.25,.5,.75])]
for sl,mm in [('2016-26',d0.year>=2016),('2003-15',d0.year<=2015)]:
    dd=d0[mm&(d0.pq==4)]; out['day3_q4_'+sl]={int(f):st(g.r_a_chand3) for f,g in dd.groupby('f') if f in (1,5)}
json.dump(out,open(RES + '/entry_50sma_skew_day3.json','w'),indent=0,default=str)
print(json.dumps(out,default=str)[:20000])
