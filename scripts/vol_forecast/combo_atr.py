# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import numpy as np, pandas as pd, json
from scipy.stats import spearmanr
pn=pd.read_parquet("/content/mi/panel.parquet"); te=pd.read_parquet("/content/mi/preds_plain6.parquet")
out=[]
for tk,x in pn.groupby(level=0):
    x=x.droplevel(0).sort_index(); pc=x.Close.shift(1)
    tr=pd.concat([x.High-x.Low,(x.High-pc).abs(),(x.Low-pc).abs()],axis=1).max(axis=1)/x.Close
    out.append(pd.DataFrame({"date":x.index,"tk":tk,"atr60":tr.rolling(60).mean().values}))
te=te.merge(pd.concat(out),on=["date","tk"],how="left")
def ics(d,a): return pd.Series({k:spearmanr(g[a],g.fvol20,nan_policy="omit").statistic for k,g in d.groupby("date") if g.fvol20.notna().sum()>=30})
def nw(s,l=6):
    s=s.dropna(); e=s-s.mean(); v=(e*e).mean()
    for L in range(1,l+1): v+=2*(1-L/(l+1))*(e[L:].values*e[:-L].values).mean()
    return round(float(s.mean()/np.sqrt(v/len(s))),2)
res={}
for per,lo,hi in [("val2023","2023-01-01","2023-12-01"),("test2024_26","2024-01-01","2027-01-01")]:
    d=te[(te.date>=lo)&(te.date<hi)].copy(); d["combo"]=d.groupby("date").own_logvol.rank()+d.groupby("date").atr60.rank()
    a=ics(d,"atr60"); o=ics(d,"own_logvol"); c=ics(d,"combo")
    res[per]=dict(atr60=round(a.mean(),4),own=round(o.mean(),4),own_plus_atr60=round(c.mean(),4),own_minus_atr60_NWt=nw(o-a),combo_minus_atr60=round((c-a).mean(),4),combo_minus_atr60_NWt=nw(c-a),combo_wins_share=round(float(((c-a)>0).mean()),3))
print(json.dumps(res))
