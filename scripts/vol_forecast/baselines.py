# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Fair-baseline check (after Gemini's code review): is our model better than strong, OHLC-aware vol forecasts?
# HAR-style ridge fitted on data before 2023 only; Parkinson/Garman-Klass range vol; Newey-West t-stats.
import numpy as np, pandas as pd, json, sys
from scipy.stats import spearmanr
import os; name=os.environ.get("MODEL","plain6")
pn=pd.read_parquet("/content/mi/panel.parquet"); te=pd.read_parquet(f"/content/mi/preds_{name}.parquet")
feats=[]
for tk,x in pn.groupby(level=0):
    x=x.droplevel(0).sort_index(); c=np.log(x.Close); r=c.diff()
    hl=np.log(x.High/x.Low); co=np.log(x.Close/x.Open)
    park=hl**2/(4*np.log(2)); gk=0.5*hl**2-(2*np.log(2)-1)*co**2
    d=pd.DataFrame(index=x.index)
    for w in (5,20,60,252): d[f"lv{w}"]=np.log(r.rolling(w).std())
    for w in (20,60): d[f"lpark{w}"]=0.5*np.log(park.rolling(w).mean()); d[f"lgk{w}"]=0.5*np.log(gk.clip(lower=1e-12).rolling(w).mean())
    d["lewma"]=0.5*np.log((r**2).ewm(alpha=0.06).mean())
    fv=r[::-1].rolling(20).std()[::-1].shift(-1); d["y"]=np.log(fv)
    d["tk"]=tk; feats.append(d.reset_index().rename(columns={"index":"date","Date":"date"}))
F=pd.concat(feats); F=F.replace([np.inf,-np.inf],np.nan)
X=["lv5","lv20","lv60","lv252","lpark20","lpark60","lgk20","lgk60","lewma"]
tr=F[(F.date<pd.Timestamp("2022-12-01"))].dropna(subset=X+["y"]).sample(400000,random_state=0)
A=np.c_[np.ones(len(tr)),tr[X].values]; lam=1.0
w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@tr.y.values)
F["har"]=np.c_[np.ones(len(F)),F[X].fillna(0).values]@w
te=te.merge(F[["date","tk"]+X+["har"]],on=["date","tk"],how="left")
def ic(d,a): 
    out={}
    for k,g in d.groupby("date"):
        g=g[[a,"fvol20"]].replace([np.inf,-np.inf],np.nan).dropna()
        if len(g)>=30: out[k]=spearmanr(g[a],g.fvol20).statistic
    return pd.Series(out)
def nw_t(s,lags=6):
    s=s.dropna(); n=len(s); e=s-s.mean(); g0=(e*e).mean(); v=g0
    for L in range(1,lags+1): v+=2*(1-L/(lags+1))*(e[L:].values*e[:-L].values).mean()
    return float(s.mean()/np.sqrt(v/n))
res={"model":name,"har_weights":dict(zip(["const"]+X,[round(float(x),3) for x in w]))}
for per,lo,hi in [("val2023","2023-01-01","2023-12-01"),("test2024_26","2024-01-01","2027-01-01")]:
    d=te[(te.date>=lo)&(te.date<hi)]; own=ic(d,"own_logvol"); row={"own":round(own.mean(),4)}
    for b in ["logvol60","lv20","lewma","lpark20","lpark60","lgk20","lgk60","har"]:
        s=ic(d,b); row[b]=round(s.mean(),4); row[f"own_minus_{b}_NWt"]=round(nw_t(own-s),2); row[f"own_wins_{b}"]=round(float(((own-s)>0).mean()),3)
    d=d.copy(); d["own_plus_har"]=d.groupby("date").own_logvol.rank()+d.groupby("date").har.rank()
    s=ic(d,"own_plus_har"); row["own_plus_har"]=round(s.mean(),4); row["own_plus_har_minus_har_NWt"]=round(nw_t(s-ic(d,"har")),2)
    res[per]=row
json.dump(res,open(f"/content/mi/baselines_{name}.json","w"),indent=1); print(json.dumps(res,indent=1))
