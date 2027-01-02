# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Follow-up: is TimesFM's forecast band a better next-20-day volatility ranker than standard baselines?
import numpy as np, pandas as pd, json
from scipy.stats import spearmanr
df=pd.read_parquet("/content/tfm/rows.parquet"); px=pd.read_parquet("/content/tfm/prices.parquet")
etf=["SPY","QQQ","IWM","SMH"]; st=df[~df.tk.isin(etf)&~df.tk.str.startswith("XL")].copy()
r=np.log(px).diff()
v60=r.rolling(60).std(); ew=np.sqrt((r**2).ewm(alpha=0.06).mean())  # RiskMetrics-style lambda=0.94
st["vol60"]=[v60.at[d,t] for d,t in zip(st.date,st.tk)]; st["ewma"]=[ew.at[d,t] for d,t in zip(st.date,st.tk)]
st["blend"]=st[["vol20","vol60"]].mean(axis=1)
def ics(sig):
    return pd.Series({d:spearmanr(g[sig],g.fvol20,nan_policy="omit").statistic for d,g in st.groupby("date") if g.fvol20.notna().sum()>=30})
I={s:ics(s) for s in ["pband20","vol20","vol60","ewma","blend"]}
out={}
for s,v in I.items():
    nov=v.iloc[::4]; out[s]=dict(meanIC=round(v.mean(),4),meanIC_2024on=round(v[v.index.year>=2024].mean(),4))
for b in ["vol20","vol60","ewma","blend"]:
    d=(I["pband20"]-I[b]); nov=d.iloc[::4]
    out[f"pband_minus_{b}"]=dict(mean=round(d.mean(),4),t_nonoverlap=round(nov.mean()/nov.std()*np.sqrt(len(nov)),2),share_dates_pband_wins=round((d>0).mean(),3))
# does the band add over the best baseline? rank-regress fvol on both, per date
co=[]
for d,g in st.dropna(subset=["fvol20","pband20","ewma"]).groupby("date"):
    if len(g)<30: continue
    X=np.c_[np.ones(len(g)),g.ewma.rank(),g.pband20.rank()]; y=g.fvol20.rank().values
    co.append(np.linalg.lstsq(X,y,rcond=None)[0][1:])
co=np.array(co); out["rank_regression_coefs_ewma_pband"]=[round(float(x),3) for x in co.mean(0)]
# per year
out["by_year_pband_minus_ewma"]={int(y):round(float(v),4) for y,v in (I["pband20"]-I["ewma"]).groupby(I["pband20"].index.year).mean().items()}
# absolute calibration: does band/ (predicted sigma) track realized sigma level? slope of log(fvol20) on log(pband20) pooled
a=st.dropna(subset=["fvol20","pband20"]); a=a[(a.fvol20>0)&(a.pband20>0)]
out["pooled_corr_log_band_vs_log_realized"]=round(float(np.corrcoef(np.log(a.pband20),np.log(a.fvol20))[0,1]),3)
out["pooled_corr_log_ewma_vs_log_realized"]=round(float(np.corrcoef(np.log(a.ewma),np.log(a.fvol20))[0,1]),3)
json.dump(out,open("/content/tfm/vol_followup.json","w"),indent=1); print(json.dumps(out,indent=1))
