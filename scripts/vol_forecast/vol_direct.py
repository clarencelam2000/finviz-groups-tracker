# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Round 2: use TimesFM the way it's built for: forecast the |daily return| series itself, then rank next-20d vol.
import numpy as np, pandas as pd, json, timesfm, time
from scipy.stats import spearmanr
px=pd.read_parquet("/content/tfm/prices.parquet"); df=pd.read_parquet("/content/tfm/rows.parquet")
r=np.log(px).diff(); ab=r.abs()
m=timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
m.compile(timesfm.ForecastConfig(max_context=512,max_horizon=32,normalize_inputs=True,use_continuous_quantile_head=True,force_flip_invariance=False,infer_is_positive=True,fix_quantile_crossing=True,per_core_batch_size=256))
etf=["SPY","QQQ","IWM","SMH"]; cols=[c for c in px.columns if c not in etf and not c.startswith("XL")]
idx=px.index; pos={d:i for i,d in enumerate(idx)}; out=[]; t0=time.time()
for d in sorted(df.date.unique()):
    i=pos[pd.Timestamp(d)]; ser,tk=[],[]
    for c in cols:
        s=ab[c].iloc[i-511:i+1].values
        if len(s)==512 and not np.isnan(s).any(): ser.append(s); tk.append(c)
    p,_=m.forecast(horizon=20,inputs=ser)
    for j,c in enumerate(tk): out.append((d,c,float(p[j].mean())))
print("forecast secs",round(time.time()-t0))
f=pd.DataFrame(out,columns=["date","tk","tfm_absret"])
st=df.merge(f,on=["date","tk"])
v60=r.rolling(60).std(); st["vol60"]=[v60.at[pd.Timestamp(d),t] for d,t in zip(st.date,st.tk)]
st["blend"]=st[["vol20","vol60"]].mean(axis=1)
def ics(sig): return pd.Series({d:spearmanr(g[sig],g.fvol20,nan_policy="omit").statistic for d,g in st.groupby("date") if g.fvol20.notna().sum()>=30})
I={s:ics(s) for s in ["tfm_absret","pband20","vol60","blend"]}
res={s:dict(meanIC=round(v.mean(),4),meanIC_2024on=round(v[v.index.year>=2024].mean(),4)) for s,v in I.items()}
for b in ["vol60","blend"]:
    dd=I["tfm_absret"]-I[b]; n=dd.iloc[::4]; res[f"tfm_absret_minus_{b}"]=dict(mean=round(dd.mean(),4),t_nonoverlap=round(n.mean()/n.std()*np.sqrt(len(n)),2),share_wins=round((dd>0).mean(),3))
st["combo"]=st.groupby("date").tfm_absret.rank()+st.groupby("date").vol60.rank()
c=ics("combo"); dd=c-I["vol60"]; n=dd.iloc[::4]
res["combo_tfm_plus_vol60"]=dict(meanIC=round(c.mean(),4),minus_vol60=round(dd.mean(),4),t_nonoverlap=round(n.mean()/n.std()*np.sqrt(len(n)),2),share_wins=round((dd>0).mean(),3))
json.dump(res,open("/content/tfm/vol_direct.json","w"),indent=1); print("RESULT",json.dumps(res))
