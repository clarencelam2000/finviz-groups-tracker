"""Entry reads after removing plain columns and inside ATR thirds, plain means (nothing capped) (TFM-DATED review, 2026-12-29). Ours. Plain means, nothing capped (working agreement rule 7).
Needs $OUT/ev_tf.parquet (assemble.py) and, for some, $PANEL. Writes $REVIEW_OUT/after_plain_uncapped.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/after_plain_uncapped.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from sklearn.linear_model import LinearRegression
E=pd.read_parquet(OUTD + '/ev_tf.parquet'); E['month']=E.date.dt.to_period('M')
PL=["atrpct","rs21","rs63","rs126","rs","depth","ext21","ext50","beta60","corr60","relvol","vars126","risk_atr_a","mcap","dv50","peer_rs","greens","ret5","ret20","breadth200"]
G={'all leader breaks':E.setup.str.startswith('lb'),'leader PDH (15%)':E.setup=='lb15_pdh','early leaders':E.setup=='early'}
rows=[]
for g,m in G.items():
  for r in ['e_logrs256_skew','e_logrs256_q10','e_logrs256_fc20','e_logrs256_width']:
    d=E[m & E[r].notna()].copy(); rk=lambda c, d=d: d[c].rank(pct=True).fillna(.5)
    X=np.column_stack([rk(c) for c in PL]); y=rk(r).to_numpy(); lr=LinearRegression().fit(X,y); d['res']=y-lr.predict(X)
    for kind in [r,'res']:
      f=np.ceil(d.groupby('month')[kind].rank(pct=True)*5).clip(1,5)
      R=d.groupby(f).r_a_chand3.mean(); s5=d.groupby(f).r_a_chand3.apply(lambda x:(x>=5).mean()*100)
      yy=[]
      for yv,gy in d.groupby('year'):
        ff=f.loc[gy.index]; a=gy[ff==5].r_a_chand3.mean(); b=gy[ff==1].r_a_chand3.mean(); yy.append(a-b)
      rows.append(dict(group=g,read=r,sorted='raw' if kind==r else 'after plain',r2=round(lr.score(X,y),2),R=[round(v,2) for v in R],s5_1=round(s5.iloc[0],1),s5_5=round(s5.iloc[-1],1),yrs_top_gt_bottom=f"{sum(np.array(yy)>0)} of {len(yy)}"))
    # within ATR terciles
    d['at']=pd.qcut(d.atrpct.rank(method='first'),3,labels=['calm','mid','wild'])
    sp={}
    for a,ga in d.groupby('at',observed=True):
      f=np.ceil(ga.groupby('month')[r].rank(pct=True)*5).clip(1,5); R=ga.groupby(f).r_a_chand3.mean(); sp[str(a)]=round(R.iloc[-1]-R.iloc[0],2)
    rows[-1]['top_minus_bottom_in_ATR_thirds']=sp
for x in rows: print(json.dumps(x))
json.dump(rows,open(RES + '/after_plain_uncapped.json','w'))
