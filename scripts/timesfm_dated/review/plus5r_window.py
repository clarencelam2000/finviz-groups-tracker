"""+5R check split by whether the last-5-session window starts before entry (TFM-DATED review, 2026-12-29). Ours. Plain means, nothing capped (working agreement rule 7).
Needs $OUT/ev_tf.parquet (assemble.py) and, for some, $PANEL. Writes $REVIEW_OUT/plus5r_window.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel python3 -I scripts/timesfm_dated/review/plus5r_window.py
"""
import os
OUTD = os.environ.get("OUT", "/tmp/tfmdated/out"); RES = os.environ.get("REVIEW_OUT", "knowledge/timesfm_dated/review")
import numpy as np, pandas as pd, json
from pathlib import Path
P=Path(os.environ.get('PANEL', '/mnt/project-files/early-leaders/panel'))
E=pd.read_parquet(OUTD + '/ev_tf.parquet')
cap=lambda x: x.clip(upper=10).mean()
def st(x): x=x.dropna(); return dict(n=len(x),R=round(x.mean(),2),cap=round(cap(x),2),med=round(x.median(),2),more5=round((x>=5).mean()*100,1))
C=pd.DataFrame(np.load(P/"wide_C.npz")["a"]).ffill(limit=5).to_numpy()
d=E[E.touch5.notna()&(E.days_a_chand3>E.touch5)].copy()
u=(d.t+d.touch5).astype(int).to_numpy(); j=d.j.to_numpy()
d['r5']=C[u,j]/C[u-5,j]-1; d['rem']=d.r_a_chand3-5
out={}
out['touch_by_day']={str(k):v for k,v in d.groupby(pd.cut(d.touch5,[0,1,2,5,10,20,60,121])).apply(lambda g: dict(n=len(g),down=round((g.r5<0).mean()*100,1)),include_groups=False).to_dict().items()}
for lab,m in [('touch day 1-5 (window starts before entry)',d.touch5<=5),('touch day 6+ (window inside the trade)',d.touch5>=6)]:
    g=d[m]; out[lab]={'down':st(g[g.r5<0].rem),'up':st(g[g.r5>=0].rem)}
    f=pd.qcut(g.r5.rank(method='first'),5,labels=False)+1
    out[lab]['fifths']={int(k):st(x.rem) for k,x in g.groupby(f)}
    yy=[]
    for y,gy in g.groupby('year'):
        a=gy[gy.r5<0].rem; b=gy[gy.r5>=0].rem
        if len(a)>=15: yy.append((int(y),round(cap(b)-cap(a),2)))
    out[lab]['years_up_minus_down_cap']=yy
    out[lab]['years_right']=f"{sum(v>0 for _,v in yy)} of {len(yy)}"
    for sl,mm in [('2016-26',g.year>=2016),('10B+',g.mcap>=10e9)]:
        gg=g[mm]; out[lab][sl]={'down':st(gg[gg.r5<0].rem),'up':st(gg[gg.r5>=0].rem)}
print(json.dumps(out,default=str,indent=0))
json.dump(out,open(RES + '/plus5r_window.json','w'),default=str)
