# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Is the "free rule" just ADR? Compare ADR% and ATR% (20/60 day) with Parkinson and our model on the same test set.
import numpy as np, pandas as pd, json
from scipy.stats import spearmanr
pn=pd.read_parquet("/content/mi/panel.parquet"); te=pd.read_parquet("/content/mi/preds_plain6.parquet")
out=[]
for tk,x in pn.groupby(level=0):
    x=x.droplevel(0).sort_index(); pc=x.Close.shift(1)
    tr=pd.concat([x.High-x.Low,(x.High-pc).abs(),(x.Low-pc).abs()],axis=1).max(axis=1)/x.Close
    d=pd.DataFrame(index=x.index); adr=x.High/x.Low-1
    for w in (14,20,60): d[f"adr{w}"]=adr.rolling(w).mean(); d[f"atr{w}"]=tr.rolling(w).mean()
    d["park60"]=np.sqrt((np.log(x.High/x.Low)**2).rolling(60).mean()/(4*np.log(2)))
    d["tk"]=tk; out.append(d.reset_index().rename(columns={"Date":"date","index":"date"}))
F=pd.concat(out); te=te.merge(F,on=["date","tk"],how="left")
d=te[te.date>="2024-01-01"]
def ic(a): return np.nanmean([spearmanr(g[a],g.fvol20,nan_policy="omit").statistic for _,g in d.groupby("date") if g.fvol20.notna().sum()>=30])
res={k:round(float(ic(k)),4) for k in ["own_logvol","park60","adr14","adr20","adr60","atr14","atr20","atr60","logvol60"]}
res["rank_corr_adr60_park60"]=round(float(d[["adr60","park60"]].corr(method="spearman").iloc[0,1]),4)
print(json.dumps(res))
