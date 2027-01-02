# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# TimesFM 2.5 zero-shot on US stocks: does Google's time-series foundation model carry cross-sectional signal?
# Walk-forward, no look-ahead: context ends at date t (close), targets are t+h closes. Plain means, no capping.
import os, json, time, numpy as np, pandas as pd, yfinance as yf, torch, timesfm
from scipy.stats import spearmanr
OUT="/content/tfm"; os.makedirs(OUT,exist_ok=True)
def log(*a):
    print(*a, flush=True); open(f"{OUT}/log.txt","a").write(" ".join(map(str,a))+"\n")
TICK="""AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL AMD ADBE CRM INTC CSCO QCOM TXN MU AMAT LRCX KLAC NOW INTU IBM
SNPS CDNS PANW CRWD ANET NFLX UBER SHOP PYPL JPM BAC WFC GS MS C SCHW BLK AXP V MA COF USB PNC
UNH JNJ LLY PFE MRK ABBV TMO ABT DHR BMY AMGN GILD ISRG VRTX REGN CVS CI HUM MDT SYK
XOM CVX COP SLB EOG OXY PSX MPC VLO HAL KMI WMB
HD LOW WMT COST TGT MCD SBUX NKE TJX BKNG MAR CMG LULU ROST DG DLTR
PG KO PEP PM MO CL MDLZ KHC GIS
CAT DE BA GE HON UPS UNP LMT RTX NOC GD MMM EMR ETN ITW FDX CSX NSC
LIN APD SHW FCX NEM DD DOW NUE
NEE DUK SO D AEP EXC
AMT PLD CCI EQIX SPG O
DIS CMCSA T VZ TMUS CHTR
SPY QQQ IWM XLK XLF XLE XLV XLY XLP XLI XLB XLU XLRE XLC SMH""".split()
log("tickers",len(TICK))
px=yf.download(TICK,start="2012-01-01",end="2027-01-01",auto_adjust=True,progress=False,threads=True)["Close"]
px=px.dropna(how="all"); px.to_parquet(f"{OUT}/prices.parquet"); log("prices",px.shape,px.index[0].date(),px.index[-1].date())
CTX=512; H=20; STEP=5
m=timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
m.compile(timesfm.ForecastConfig(max_context=CTX,max_horizon=32,normalize_inputs=True,use_continuous_quantile_head=True,force_flip_invariance=True,infer_is_positive=True,fix_quantile_crossing=True,per_core_batch_size=256))
idx=px.index; start=idx.searchsorted(pd.Timestamp("2018-01-02")); dates=list(range(start,len(idx)-1,STEP))
lp=np.log(px); rows=[]; t0=time.time()
for k,i in enumerate(dates):
    ser,meta=[],[]
    for tk in px.columns:
        s=lp[tk].iloc[i-CTX+1:i+1].values
        if len(s)<CTX or np.isnan(s).any(): continue
        ser.append(s); meta.append(tk)
    if not ser: continue
    p,q=m.forecast(horizon=H,inputs=ser)
    for j,tk in enumerate(meta):
        last=ser[j][-1]; col=lp[tk].values
        r=dict(date=idx[i],tk=tk)
        for h in (5,10,20):
            r[f"pred{h}"]=float(p[j,h-1]-last)
            r[f"fwd{h}"]=float(col[i+h]-last) if i+h<len(idx) else np.nan
        r["pband20"]=float(q[j,H-1,-1]-q[j,H-1,1])   # q90-q10 (index 0 is mean) in log space
        r["pq50_20"]=float(q[j,H-1,5]-last)
        c=col[:i+1]
        r["mom12_1"]=float(c[-22]-c[-253]) if i>=253 else np.nan
        r["mom20"]=float(c[-1]-c[-21]); r["rev5"]=float(-(c[-1]-c[-6]))
        r["vol20"]=float(np.std(np.diff(c[-21:])))
        fut=col[i:i+H+1]; r["fvol20"]=float(np.std(np.diff(fut))) if len(fut)==H+1 and not np.isnan(fut).any() else np.nan
        rows.append(r)
    if k%25==0: log(f"date {k+1}/{len(dates)} {idx[i].date()} n={len(meta)} elapsed={time.time()-t0:.0f}s"); pd.DataFrame(rows).to_parquet(f"{OUT}/rows.parquet")
df=pd.DataFrame(rows); df.to_parquet(f"{OUT}/rows.parquet"); log("rows",len(df))
# ---------- evals ----------
stocks=df[~df.tk.isin(["SPY","QQQ","IWM"]) & ~df.tk.str.startswith("XL") & (df.tk!="SMH")].copy()
spy=df[df.tk=="SPY"].set_index("date")
for h in (5,10,20): stocks[f"xfwd{h}"]=stocks[f"fwd{h}"]-stocks.date.map(spy[f"fwd{h}"])
def ic_series(d,sig,tgt):
    out={}
    for dt,g in d.groupby("date"):
        g=g[[sig,tgt]].dropna()
        if len(g)>=30: out[dt]=spearmanr(g[sig],g[tgt]).statistic
    return pd.Series(out)
def tstat(s,h):  # non-overlapping subsample to avoid overlap inflation
    s=s.iloc[::max(1,h//STEP)]; return float(s.mean()/s.std()*np.sqrt(len(s))) if len(s)>2 else np.nan
def spread(d,sig,tgt):
    v=[]
    for dt,g in d.groupby("date"):
        g=g[[sig,tgt]].dropna()
        if len(g)<30: continue
        qn=pd.qcut(g[sig].rank(method="first"),5,labels=False)
        v.append(g[tgt][qn==4].mean()-g[tgt][qn==0].mean())
    return pd.Series(v)
S={}
for h in (5,10,20):
    for sig in (f"pred{h}","pq50_20" if h==20 else f"pred{h}","mom12_1","mom20","rev5"):
        ic=ic_series(stocks,sig,f"xfwd{h}"); sp=spread(stocks,sig,f"xfwd{h}")
        ic_a=ic[ic.index.year>=2024]
        S[f"h{h}|{sig}"]=dict(meanIC=round(float(ic.mean()),4),IC_t=round(tstat(ic,h),2),IC_hit=round(float((ic>0).mean()),3),
            meanIC_2024on=round(float(ic_a.mean()),4),q5_minus_q1_mean=round(float(sp.mean()),5),q5q1_t=round(tstat(sp,h),2),n_dates=int(len(ic)))
# directional hit rate of pred20 sign vs fwd20 sign (time-series use), and SPY alone
S["sign_hit_pred20_all"]=round(float((np.sign(stocks.pred20)==np.sign(stocks.fwd20)).mean()),4)
S["base_rate_up20"]=round(float((stocks.fwd20>0).mean()),4)
sp_=spy.dropna(subset=["fwd20"]); S["SPY_sign_hit_pred20"]=round(float((np.sign(sp_.pred20)==np.sign(sp_.fwd20)).mean()),4); S["SPY_base_up20"]=round(float((sp_.fwd20>0).mean()),4)
# volatility forecasting: does TimesFM's q90-q10 band beat trailing vol at ranking next-20d realized vol?
S["vol|pband20"]=round(float(ic_series(stocks,"pband20","fvol20").mean()),4)
S["vol|trailing20"]=round(float(ic_series(stocks,"vol20","fvol20").mean()),4)
# is pred20 just momentum/reversal? correlations + residual IC
S["corr_pred20_mom20"]=round(float(stocks[["pred20","mom20"]].corr(method="spearman").iloc[0,1]),3)
S["corr_pred20_rev5"]=round(float(stocks[["pred20","rev5"]].corr(method="spearman").iloc[0,1]),3)
S["corr_pred20_mom12_1"]=round(float(stocks[["pred20","mom12_1"]].corr(method="spearman").iloc[0,1]),3)
def resid(g):
    g=g.dropna(subset=["pred20","mom20","rev5","mom12_1"]).copy()
    if len(g)<30: return g.assign(res=np.nan)
    X=np.c_[np.ones(len(g)),g[["mom20","rev5","mom12_1"]].rank().values]; y=g.pred20.rank().values
    g["res"]=y-X@np.linalg.lstsq(X,y,rcond=None)[0]; return g
R=pd.concat([resid(g) for _,g in stocks.groupby("date")])
ric=ic_series(R,"res","xfwd20"); S["h20|pred20_residual_vs_momrev"]=dict(meanIC=round(float(ric.mean()),4),IC_t=round(tstat(ric,20),2))
json.dump(S,open(f"{OUT}/summary.json","w"),indent=1,default=str); log("SUMMARY",json.dumps(S,default=str)); log("DONE",f"{time.time()-t0:.0f}s")
