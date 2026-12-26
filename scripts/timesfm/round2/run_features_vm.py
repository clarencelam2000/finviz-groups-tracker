"""Round-2b: repo features as TimesFM multivariate rows / past-only covariates.
Channels (all known only up to origin => past-only): logRS, RS rating, corr60, extension vs 50SMA in ATRs,
relative volume, breadth200, industry peer median RS rating, VARS-style ATR-move win fraction.
Runs ON Colab VM, data already at /content/bars. Outputs /content/features_ev.csv.gz, features_mo.csv.gz, meta_feat.json"""
import os, glob, json, time
import numpy as np, pandas as pd
t0=time.time(); LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
ind=json.load(open("/content/industry_members.json"))["industries"]
ticker_ind={}
for name,members in ind.items():
    for m in members: ticker_ind.setdefault(m,name)
files=sorted(glob.glob("/content/bars/bars10y/*.json"))
def load(f):
    d=json.load(open(f))["chart"]["result"][0]; q=d["indicators"]["quote"][0]
    close=np.array(q["close"],float)
    adj=np.array(d["indicators"]["adjclose"][0]["adjclose"],float) if "adjclose" in d["indicators"] else close.copy()
    if np.all(~np.isfinite(adj)): adj=close.copy()
    ratio=np.where(np.isfinite(close)&(close!=0),adj/close,np.nan)
    return (np.array(d["timestamp"],np.int64),adj,np.array(q["high"],float)*ratio,
            np.array(q["low"],float)*ratio,close,np.array(q["volume"],float))
spy_ts,spy_c,spy_h,spy_l,_,_=load("/content/bars/bars10y/SPY.json")
dates=pd.to_datetime(spy_ts,unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos={int(t):i for i,t in enumerate(spy_ts)}; T=len(spy_ts)
tickers=[];C=[];H=[];L=[];DV=[];VOL=[]
for f in files:
    tk=os.path.basename(f)[:-5]
    if tk in ("SPY","QQQ"): continue
    try: ts,adj,hi,lo,raw,vol=load(f)
    except Exception: continue
    idx=np.array([pos.get(int(t),-1) for t in ts]); m=idx>=0
    if m.sum()<400: continue
    def arr(v, idx=idx, m=m):
        a=np.full(T,np.nan); a[idx[m]]=v[m]; return a
    tickers.append(tk);C.append(arr(adj));H.append(arr(hi));L.append(arr(lo));DV.append(arr(raw*vol));VOL.append(arr(vol))
C=np.array(C);H=np.array(H);L=np.array(L);DV=np.array(DV);VOL=np.array(VOL); N=len(tickers)
logC=np.log(C); logSPY=np.log(spy_c); logRS=logC-logSPY[None,:]
rets=np.diff(logC,axis=1,prepend=np.nan); spy_ret=np.diff(logSPY,prepend=np.nan)
def roll(a,k,fn="mean"):
    return getattr(pd.DataFrame(a.T).rolling(k,min_periods=max(5,k//2)),fn)().values.T
dv20=roll(DV,20); vol50=roll(VOL,50)
relvol=np.log(np.maximum(VOL,1)/np.maximum(vol50,1))
tr=np.maximum(H-L,np.maximum(np.abs(H-np.roll(C,1,axis=1)),np.abs(L-np.roll(C,1,axis=1))))
atr14=roll(tr,14); atrpct=atr14/C
sma50=roll(C,50); sma200=roll(C,200)
ext50=np.clip((C-sma50)/np.maximum(atr14,1e-9),-10,10)/5.0
def mom(a,k):
    out=np.full_like(a,np.nan); out[:,k:]=a[:,k:]-a[:,:-k]; return out
rs_score=(2*mom(logC,63)+mom(logC,126)+mom(logC,189)+mom(logC,252))/5
rs_rating=np.full_like(rs_score,np.nan)
for t in range(260,T):
    v=rs_score[:,t]; ok=np.isfinite(v)
    if ok.sum()>100: rs_rating[ok,t]=pd.Series(v[ok]).rank(pct=True).values*99
# corr60 rolling (cumulative-sum method, nan->0 with counts approx: fill nan rets with 0 after listing)
R=np.nan_to_num(rets); Y=np.nan_to_num(spy_ret)
def csum(a): return np.cumsum(np.pad(a,((0,0),(1,0))),axis=1)
def win(a,k):
    cs=csum(a); out=np.full_like(a,np.nan,dtype=float); out[:,k:]=cs[:,k+1:]-cs[:,1:cs.shape[1]-k]; return out
k=60; sx=win(R,k); sy=win(np.tile(Y,(N,1)),k); sxx=win(R*R,k); syy=win(np.tile(Y*Y,(N,1)),k); sxy=win(R*Y[None,:],k)
corr60=(k*sxy-sx*sy)/np.sqrt(np.maximum((k*sxx-sx**2)*(k*syy-sy**2),1e-12))
corr60=np.clip(corr60,-1,1)
breadth200=np.nanmean(C>sma200,axis=0)
# peer median RS rating per industry
ind_idx={}
for i,tk in enumerate(tickers): ind_idx.setdefault(ticker_ind.get(tk,"?"),[]).append(i)
peer_rating=np.full_like(rs_rating,np.nan)
for name,ix in ind_idx.items():
    if name!="?" and len(ix)>=3:
        med=np.nanmedian(rs_rating[ix],axis=0)
        for i in ix: peer_rating[i]=med
# VARS-style: fraction of last 126d stock ATR-move beat SPY ATR-move
spy_tr=np.maximum(spy_h-spy_l,np.abs(spy_h-np.roll(spy_c,1)))
spy_atrpct=pd.Series(spy_tr).rolling(14).mean().values/spy_c
score=(rets/np.maximum(atrpct,1e-4))>(spy_ret/np.maximum(spy_atrpct,1e-4))[None,:]
vars126=roll(score.astype(float),126)
log("features built",round(time.time()-t0,1))
# origins: same leader-break events + monthly as run_round2_vm
hi52=pd.DataFrame(C.T).rolling(252,min_periods=200).max().values.T
liq=dv20>=20e6; events=[]
for j in range(N):
    rmax=pd.Series(rs_rating[j]).rolling(126,min_periods=20).max().values
    below=C[j]<=0.85*hi52[j]; i=300
    while i<T-70:
        if liq[j,i] and np.isfinite(C[j,i]) and below[i] and rmax[i]>=90 and not below[i-1]:
            entry=None
            for e in range(i+1,min(i+41,T-65)):
                if np.isfinite(C[j,e]) and L[j,e]<L[j,e-1] and C[j,e]>L[j,e-1]: entry=e;break
            if entry is not None: events.append((j,i,entry)); i=entry+40; continue
            i+=20; continue
        i+=1
monthly=[];last=None
for i in range(560,T-65):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=42: monthly.append(i);last=i
log("events",len(events),"monthly origins",len(monthly))
def stack(j,oi):
    return np.stack([logRS[j,oi-127:oi+1],rs_rating[j,oi-127:oi+1]/100.0,corr60[j,oi-127:oi+1],
                     ext50[j,oi-127:oi+1],relvol[j,oi-127:oi+1],
                     np.tile(breadth200[oi-127:oi+1],(1,)),peer_rating[j,oi-127:oi+1]/100.0,
                     vars126[j,oi-127:oi+1]])
jobs=[]; ev_keys=[]; mo_keys=[]
for ei,(j,brk,entry) in enumerate(events):
    if entry<520: continue
    s=stack(j,entry)
    if np.all(np.isfinite(s)): jobs.append(("ev_mvfeat",f"ev|{ei}",s))
    jobs.append(("ev_rating",f"ev|{ei}",rs_rating[j,entry-127:entry+1]/100.0))
    jobs.append(("ev_ext",f"ev|{ei}",ext50[j,entry-127:entry+1]))
    ev_keys.append(dict(event=ei,ticker=tickers[j],entry_date=str(dates[entry].date())))
for oi in monthly:
    ok=np.isfinite(dv20[:,oi])&np.all(np.isfinite(logC[:,oi-511:oi+1]),axis=1)&np.all(np.isfinite(logC[:,oi+1:oi+61]),axis=1)
    cand=np.where(ok)[0]; sel=cand[np.argsort(-dv20[cand,oi])[:200]]
    for j in sel:
        key=f"mo|{dates[oi].date()}|{tickers[j]}"
        s=stack(j,oi)
        if np.all(np.isfinite(s)): jobs.append(("mo_mvfeat",key,s))
        jobs.append(("mo_rating",key,rs_rating[j,oi-127:oi+1]/100.0))
        jobs.append(("mo_ext",key,ext50[j,oi-127:oi+1]))
        mo_keys.append(dict(origin=str(dates[oi].date()),ticker=tickers[j]))
log("jobs",len(jobs))
from timesfm3 import TimesFM3Evaluator, ModelConfig
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=64,device="cuda"))
results={}
for mv in (False,True):
    sub=[j for j in jobs if (j[2].ndim==2)==mv]
    if not sub: continue
    t=time.time()
    outs=list(fc.predict_batch([j[2].astype(np.float32) for j in sub],horizon=20,return_quantiles=True,make_positive=False))
    log("batch mv",mv,"n",len(sub),"s",round(time.time()-t,1))
    for (kind,key,arr),o in zip(sub,outs):
        q=np.asarray(o.quantiles,float)
        if q.ndim==3: q=q[0]
        base=float(arr[0,-1]) if arr.ndim==2 else float(arr[-1])
        results[(kind,key)]=dict(fc5=float(q[4,4]-base),fc10=float(q[9,4]-base),fc20=float(q[19,4]-base),
                                 q10_20=float(q[19,0]-base),q90_20=float(q[19,8]-base),
                                 early_min_q50=float(np.min(q[:5,4]-base)))
for row in ev_keys:
    for kind in ("ev_mvfeat","ev_rating","ev_ext"):
        r=results.get((kind,f"ev|{row['event']}"))
        if r:
            for kk,v in r.items(): row[f"{kind}_{kk}"]=v
for row in mo_keys:
    for kind in ("mo_mvfeat","mo_rating","mo_ext"):
        r=results.get((kind,f"mo|{row['origin']}|{row['ticker']}"))
        if r:
            for kk,v in r.items(): row[f"{kind}_{kk}"]=v
pd.DataFrame(ev_keys).to_csv("/content/features_ev.csv.gz",index=False,compression="gzip")
pd.DataFrame(mo_keys).to_csv("/content/features_mo.csv.gz",index=False,compression="gzip")
json.dump(dict(n_jobs=len(jobs),n_ev=len(ev_keys),n_mo=len(mo_keys),elapsed_s=round(time.time()-t0,1),log=LOG),
          open("/content/meta_feat.json","w"),indent=1)
log("DONE features",len(jobs),"elapsed",round(time.time()-t0,1))
