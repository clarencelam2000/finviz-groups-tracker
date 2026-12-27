"""TimesFM round 2 — runs ON Colab VM. Fetches bars10y + industry map on-VM (public repo, no token).
Outputs /content/events.csv.gz, /content/monthly2.csv.gz, /content/groups.csv, /content/meta2.json
Exploration only: dose curves/shapes, no cutoffs-as-requirements anywhere."""
import os, glob, json, time, subprocess, urllib.request
import numpy as np, pandas as pd
t0=time.time(); LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def run(c):
    r=subprocess.run(c,shell=True,text=True,capture_output=True)
    log("+",c,"rc",r.returncode); log(r.stdout[-1500:]); log(r.stderr[-800:]); return r
# ---- fetch data on VM ----
if not glob.glob("/content/bars/bars10y/*.json"):
    BASE="https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y"
    run(f"mkdir -p /content/bars10y && cd /content/bars10y && curl -sL -O {BASE}/SHA256SUMS && "
        f"for p in part-00 part-01 part-02; do curl -sL -o bars10y.tar.gz.$p {BASE}/bars10y.tar.gz.$p; done && "
        "sha256sum bars10y.tar.gz.part-* && cat bars10y.tar.gz.part-* > bars10y.tar.gz && sha256sum bars10y.tar.gz && "
        "mkdir -p /content/bars && tar xzf bars10y.tar.gz -C /content/bars && ls /content/bars/bars10y | wc -l")
urllib.request.urlretrieve(
 "https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/claude/elegant-babbage-hlxnfy/data/themes/industry_members.json",
 "/content/industry_members.json")
ind=json.load(open("/content/industry_members.json"))["industries"]
ticker_ind={}
for name,members in ind.items():
    for m in members: ticker_ind.setdefault(m,name)
log("industries",len(ind),"mapped tickers",len(ticker_ind))
# ---- load bars ----
files=sorted(glob.glob("/content/bars/bars10y/*.json"))
def load(f):
    d=json.load(open(f))["chart"]["result"][0]; q=d["indicators"]["quote"][0]
    close=np.array(q["close"],float)
    adj=np.array(d["indicators"]["adjclose"][0]["adjclose"],float) if "adjclose" in d["indicators"] else close.copy()
    if np.all(~np.isfinite(adj)): adj=close.copy()
    ratio=np.where(np.isfinite(close)&(close!=0),adj/close,np.nan)
    return (np.array(d["timestamp"],np.int64),adj,np.array(q["high"],float)*ratio,
            np.array(q["low"],float)*ratio,close,np.array(q["volume"],float))
spy_ts,spy_c,spy_h,spy_l,_,spy_v=load("/content/bars/bars10y/SPY.json")
dates=pd.to_datetime(spy_ts,unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos={int(t):i for i,t in enumerate(spy_ts)}; T=len(spy_ts)
tickers=[]; C=[];H=[];L=[];DV=[];VOL=[]
for f in files:
    tk=os.path.basename(f)[:-5]
    if tk in ("SPY","QQQ"): continue
    try: ts,adj,hi,lo,raw,vol=load(f)
    except Exception: continue
    idx=np.array([pos.get(int(t),-1) for t in ts]); m=idx>=0
    if m.sum()<400: continue
    def arr(v, idx=idx, m=m):
        a=np.full(T,np.nan); a[idx[m]]=v[m]; return a
    tickers.append(tk); C.append(arr(adj)); H.append(arr(hi)); L.append(arr(lo))
    DV.append(arr(raw*vol)); VOL.append(arr(vol))
C=np.array(C,np.float64);H=np.array(H);L=np.array(L);DV=np.array(DV);VOL=np.array(VOL)
N=len(tickers); log("universe",C.shape,dates[0].date(),dates[-1].date())
logC=np.log(C); logSPY=np.log(spy_c); logRS=logC-logSPY[None,:]
rets=np.diff(logC,axis=1,prepend=np.nan)
# rolling helpers via pandas on transpose (N x T)
def roll(a,k,fn="mean"):
    return getattr(pd.DataFrame(a.T).rolling(k,min_periods=max(5,k//2)),fn)().values.T
dv20=roll(DV,20); vol50=roll(VOL,50)
relvol=np.log(np.maximum(VOL,1)/np.maximum(vol50,1))
tr=np.maximum(H-L,np.maximum(np.abs(H-np.roll(C,1,axis=1)),np.abs(L-np.roll(C,1,axis=1))))
atr14=roll(tr,14); atrpct=atr14/C; logatr=np.log(np.maximum(atrpct,1e-5))
sma50=roll(C,50); sma200=roll(C,200)
ema21=pd.DataFrame(C.T).ewm(span=21,adjust=False).mean().values.T
hi52=pd.DataFrame(C.T).rolling(252,min_periods=200).max().values.T
# RS score (app-style weighted) + rating percentile per day among names with data
def mom(a,k):
    out=np.full_like(a,np.nan); out[:,k:]=a[:,k:]-a[:,:-k]; return out
rs_score=(2*mom(logC,63)+mom(logC,126)+mom(logC,189)+mom(logC,252))/5
rs_rating=np.full_like(rs_score,np.nan)
for t in range(260,T):
    v=rs_score[:,t]; ok=np.isfinite(v)
    if ok.sum()>100:
        r=pd.Series(v[ok]).rank(pct=True).values*99
        rs_rating[ok,t]=r
# industry median logRS series
ind_names=sorted(set(ticker_ind.get(tk,"?") for tk in tickers)-{"?"})
ind_idx={name:[i for i,tk in enumerate(tickers) if ticker_ind.get(tk)==name] for name in ind_names}
ind_logrs={}
for name,ix in ind_idx.items():
    if len(ix)>=3: ind_logrs[name]=np.nanmedian(logRS[ix],axis=0)
log("industry series",len(ind_logrs))
cir=np.where((H-L)>0,(C-L)/np.maximum(H-L,1e-9),0.5)  # close in range
# ---- leader-break events (study definition from leader-greens, ours to explore) ----
events=[]
liq=dv20>=20e6
for j in range(N):
    c=C[j]; rating=rs_rating[j]
    was_leader=np.zeros(T,bool)
    # leader recently: rating>=90 sometime in prior 126 sessions (definition, explored as dose too)
    rmax=pd.Series(rating).rolling(126,min_periods=20).max().values
    below=c<=0.85*hi52[j]
    i=300
    while i<T-70:
        if liq[j,i] and np.isfinite(c[i]) and below[i] and rmax[i]>=90 and not below[i-1]:
            # first U&R-style entry within 40 sessions: low under prior low, close back above it (close-bought)
            entry=None
            for e in range(i+1,min(i+41,T-65)):
                if np.isfinite(c[e]) and L[j,e]<L[j,e-1] and c[e]>L[j,e-1]:
                    entry=e; break
            if entry is not None:
                events.append((j,i,entry)); i=entry+40; continue
            i+=20; continue
        i+=1
log("leader-break events with U&R entry",len(events))
# managed R for each event (entry close, stop entry low-0.1ATR, exits 50SMA/21EMA/60d, slip .02ATR/side)
def managed_r(j,e):
    entry=C[j,e]; atr=atr14[j,e]; stop=L[j,e]-0.1*atr; risk=entry-stop
    if not np.isfinite(risk) or risk<=0: return {}
    out={}
    for name,ma,maxd in [("r_50sma",sma50,120),("r_21ema",ema21,120),("r_60d",None,60),("r_20d",None,20)]:
        exitp=None; exitd=None
        for d in range(e+1,min(e+maxd+1,T)):
            if L[j,d]<=stop: exitp,exitd=stop,d; break
            if ma is not None and np.isfinite(ma[j,d]) and C[j,d]<ma[j,d]: exitp,exitd=C[j,d],d; break
        if exitp is None:
            exitd=min(e+maxd,T-1); exitp=C[j,exitd]
        out[name]=float((exitp-entry-0.04*atr)/risk); out[name+"_days"]=int(exitd-e)
    out["risk_atr"]=float(risk/atr); out["mae20_atr"]=float((np.nanmin(L[j,e+1:e+21])-entry)/atr)
    out["mfe20_atr"]=float((np.nanmax(H[j,e+1:e+21])-entry)/atr)
    out["fwd_excess20"]=float((logC[j,e+20]-logC[j,e])-(logSPY[e+20]-logSPY[e]))
    out["fwd_excess60"]=float((logC[j,e+60]-logC[j,e])-(logSPY[e+60]-logSPY[e])) if e+60<T else np.nan
    return out
# ---- build series jobs ----
jobs=[]  # (kind, key, array_or_stack, horizon)
ev_rows=[]
for ei,(j,brk,entry) in enumerate(events):
    tk=tickers[j]; indname=ticker_ind.get(tk)
    peers=[x for x in ind_idx.get(indname,[]) if x!=j]
    peer_rs=np.nanmedian(rs_rating[peers,brk]) if peers else np.nan
    row=dict(event=ei,ticker=tk,industry=indname,break_date=str(dates[brk].date()),
             entry_date=str(dates[entry].date()),year=int(dates[entry].year),
             rs_rating_break=float(rs_rating[j,brk]),rs126=float(logRS[j,brk]-logRS[j,brk-126]),
             rs21=float(logRS[j,brk]-logRS[j,brk-21]),
             g1_above200=float(C[j,brk]/sma200[j,brk]-1),g2_ret126=float(logC[j,brk]-logC[j,brk-126]),
             g3_vol_ratio=float(VOL[j,brk]/vol50[j,brk]),g4_peer_rs=float(peer_rs),
             atrpct=float(atrpct[j,brk]),corr_note=np.nan)
    row.update(managed_r(j,entry)); ev_rows.append(row)
    for origin_name,oi in [("break",brk),("entry",entry)]:
        if oi<520: continue
        jobs.append(("ev_logrs256",f"{ei}|{origin_name}",logRS[j,oi-255:oi+1],20))
        if origin_name=="entry":
            jobs.append(("ev_logrs64",f"{ei}|{origin_name}",logRS[j,oi-63:oi+1],20))
            jobs.append(("ev_logatr128",f"{ei}|{origin_name}",logatr[j,oi-127:oi+1],20))
            jobs.append(("ev_relvol128",f"{ei}|{origin_name}",relvol[j,oi-127:oi+1],20))
        if origin_name=="entry" and indname in ind_logrs:
            mv=np.stack([logRS[j,oi-127:oi+1],ind_logrs[indname][oi-127:oi+1],
                         relvol[j,oi-127:oi+1],cir[j,oi-127:oi+1]])
            if np.all(np.isfinite(mv)): jobs.append(("ev_mv4_128",f"{ei}|{origin_name}",mv,20))
log("event jobs",len(jobs),"elapsed",round(time.time()-t0,1))
# monthly new-input origins (every ~42 sessions, top-200 dollar volume)
monthly=[]; last=None
for i in range(560,T-65):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=42: monthly.append(i); last=i
mo_rows=[]; mo_jobs_start=len(jobs)
for oi in monthly:
    ok=np.isfinite(dv20[:,oi])&np.all(np.isfinite(logC[:,oi-511:oi+1]),axis=1)&np.all(np.isfinite(logC[:,oi+1:oi+61]),axis=1)
    cand=np.where(ok)[0]; sel=cand[np.argsort(-dv20[cand,oi])[:200]]
    for rank,j in enumerate(sel):
        tk=tickers[j]; indname=ticker_ind.get(tk); ri=len(mo_rows)
        mo_rows.append(dict(origin=str(dates[oi].date()),year=int(dates[oi].year),ticker=tk,industry=indname,
            dvol_rank=rank,rs21=float(logRS[j,oi]-logRS[j,oi-21]),rs63=float(logRS[j,oi]-logRS[j,oi-63]),
            rs126=float(logRS[j,oi]-logRS[j,oi-126]),rs_rating=float(rs_rating[j,oi]),
            atrpct=float(atrpct[j,oi]),relvol=float(relvol[j,oi]),
            fwd_excess5=float((logC[j,oi+5]-logC[j,oi])-(logSPY[oi+5]-logSPY[oi])),
            fwd_excess20=float((logC[j,oi+20]-logC[j,oi])-(logSPY[oi+20]-logSPY[oi])),
            fwd_excess60=float((logC[j,oi+60]-logC[j,oi])-(logSPY[oi+60]-logSPY[oi])),
            fwd_atr_ratio20=float(atrpct[j,oi+20]/atrpct[j,oi]),
            fwd_relvol20=float(np.nanmean(relvol[j,oi+1:oi+21]))))
        jobs.append(("mo_logrs64",str(ri),logRS[j,oi-63:oi+1],20))
        jobs.append(("mo_logrs512",str(ri),logRS[j,oi-511:oi+1],20))
        jobs.append(("mo_logrs256_h60",str(ri),logRS[j,oi-255:oi+1],60))
        jobs.append(("mo_logatr128",str(ri),logatr[j,oi-127:oi+1],20))
        jobs.append(("mo_relvol128",str(ri),relvol[j,oi-127:oi+1],20))
        if indname in ind_logrs:
            mv=np.stack([logRS[j,oi-127:oi+1],ind_logrs[indname][oi-127:oi+1],
                         relvol[j,oi-127:oi+1],cir[j,oi-127:oi+1]])
            if np.all(np.isfinite(mv)): jobs.append(("mo_mv4_128",str(ri),mv,20))
log("monthly rows",len(mo_rows),"origins",len(monthly),"total jobs",len(jobs))
# industry group monthly (all origins monthly-ish 21d)
g_origins=[]; last=None
for i in range(560,T-65):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=21: g_origins.append(i); last=i
g_rows=[]
for name,s in ind_logrs.items():
    for oi in g_origins:
        if not np.all(np.isfinite(s[oi-255:oi+61])): continue
        ri=len(g_rows)
        g_rows.append(dict(industry=name,origin=str(dates[oi].date()),year=int(dates[oi].year),
            trail_rs63=float(s[oi]-s[oi-63]),trail_rs126=float(s[oi]-s[oi-126]),
            fwd_rs20=float(s[oi+20]-s[oi]),fwd_rs60=float(s[oi+60]-s[oi])))
        jobs.append(("grp_logrs256",str(ri),s[oi-255:oi+1],20))
log("group rows",len(g_rows),"TOTAL jobs",len(jobs),"prep s",round(time.time()-t0,1))
# ---- model ----
run("pip install -q 'timesfm[torch]' 2>&1 | tail -2")
from timesfm3 import TimesFM3Evaluator, ModelConfig
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",
                                 per_core_batch_size=64,device="cuda"))
log("model loaded",round(time.time()-t0,1))
def run_jobs(joblist,horizon):
    series=[j[2].astype(np.float32) for j in joblist]
    t=time.time(); outs=list(fc.predict_batch(series,horizon=horizon,return_quantiles=True,make_positive=False))
    log("batch h",horizon,"n",len(series),"s",round(time.time()-t,1))
    return outs
results={}
for horizon in (20,60):
    jl=[j for j in jobs if j[3]==horizon]
    # multivariate stacks must batch separately from univariate (shapes differ)
    for mv in (False,True):
        sub=[j for j in jl if (j[2].ndim==2)==mv]
        if not sub: continue
        # group by context length for clean batches
        for ctx in sorted(set(j[2].shape[-1] for j in sub)):
            s2=[j for j in sub if j[2].shape[-1]==ctx]
            outs=run_jobs(s2,horizon)
            for (kind,key,arr,h),o in zip(s2,outs):
                q=np.asarray(o.quantiles,float)
                if q.ndim==3: q=q[0]  # first variate = stock/group RS
                base=float(arr[0,-1]) if arr.ndim==2 else float(arr[-1])
                rec=dict(fc5=float(q[4,4]-base),fc10=float(q[9,4]-base),fc20=float(q[19,4]-base),
                         q10_20=float(q[19,0]-base),q90_20=float(q[19,8]-base),
                         early_min_q50=float(np.min(q[:5,4]-base)),
                         early_min_q10=float(np.min(q[:5,0]-base)))
                if horizon==60: rec["fc60"]=float(q[59,4]-base)
                results[(kind,key)]=rec
log("inference done",round(time.time()-t0,1))
for ei,row in enumerate(ev_rows):
    for origin_name in ("break","entry"):
        for kind in ("ev_logrs256","ev_logrs64","ev_logatr128","ev_relvol128","ev_mv4_128"):
            r=results.get((kind,f"{ei}|{origin_name}"))
            if r:
                for k,v in r.items(): row[f"{kind}_{origin_name}_{k}"]=v
for ri,row in enumerate(mo_rows):
    for kind in ("mo_logrs64","mo_logrs512","mo_logrs256_h60","mo_logatr128","mo_relvol128","mo_mv4_128"):
        r=results.get((kind,str(ri)))
        if r:
            for k,v in r.items(): row[f"{kind}_{k}"]=v
for ri,row in enumerate(g_rows):
    for kind in ("grp_logrs256","grp_logrs64"):
        r=results.get((kind,str(ri)))
        if r:
            for k,v in r.items(): row[f"{kind}_{k}"]=v
pd.DataFrame(ev_rows).to_csv("/content/events.csv.gz",index=False,compression="gzip")
pd.DataFrame(mo_rows).to_csv("/content/monthly2.csv.gz",index=False,compression="gzip")
pd.DataFrame(g_rows).to_csv("/content/groups.csv",index=False)
meta=dict(n_events=len(ev_rows),n_monthly_rows=len(mo_rows),n_monthly_origins=len(monthly),
          n_group_rows=len(g_rows),n_jobs=len(jobs),elapsed_s=round(time.time()-t0,1),log=LOG)
json.dump(meta,open("/content/meta2.json","w"),indent=1)
log("DONE",meta["n_events"],meta["n_monthly_rows"],meta["n_group_rows"],"elapsed",meta["elapsed_s"])
