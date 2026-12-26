"""TimesFM round 3 WIDE FAN — runs ON Colab VM only.
Data fetched on-VM: public research-data bars10y (sha256 verified), industry map,
yfinance extra index/ETF tickers. Small script up, small results down, no credentials.
Outputs /content/: setups.csv.gz, forecasts.csv.gz, market_daily.csv.gz,
market_tf.csv.gz, tonight.csv, meta3.json, feature_defs.json
Exploration: dose curves/shapes only, no cutoffs-as-requirements, no park/kill.
Methodology: see round3 README (cold-replication). Definitions labelled OURS where invented.
"""
import os, glob, json, time, subprocess, urllib.request
import numpy as np, pandas as pd
t0=time.time(); LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def run(c):
    r=subprocess.run(c,shell=True,text=True,capture_output=True)
    log("+",c[:160],"rc",r.returncode); log(r.stdout[-1200:]); log(r.stderr[-600:]); return r

# ---------- fetch on VM ----------
if not glob.glob("/content/bars/bars10y/*.json"):
    BASE="https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y"
    run(f"mkdir -p /content/bars10y && cd /content/bars10y && curl -sL -O {BASE}/SHA256SUMS && "
        f"for p in part-00 part-01 part-02; do curl -sL -o bars10y.tar.gz.$p {BASE}/bars10y.tar.gz.$p; done && "
        "cat SHA256SUMS && sha256sum bars10y.tar.gz.part-* && cat bars10y.tar.gz.part-* > bars10y.tar.gz && "
        "sha256sum bars10y.tar.gz && mkdir -p /content/bars && tar xzf bars10y.tar.gz -C /content/bars && ls /content/bars/bars10y | wc -l")
urllib.request.urlretrieve(
 "https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/claude/elegant-babbage-hlxnfy/data/themes/industry_members.json",
 "/content/industry_members.json")
ind=json.load(open("/content/industry_members.json"))["industries"]
ticker_ind={}
for name,members in ind.items():
    for m in members: ticker_ind.setdefault(m,name)
log("industries",len(ind),"mapped",len(ticker_ind))

files=sorted(glob.glob("/content/bars/bars10y/*.json"))
bar_tickers=sorted(os.path.basename(f)[:-5] for f in files)
log("bars files",len(files),"has QQQ/TQQQ/VIX",[t for t in ("QQQ","TQQQ","VIX","HYG","TLT","IWM") if t in bar_tickers])
def load(f):
    d=json.load(open(f))["chart"]["result"][0]; q=d["indicators"]["quote"][0]
    close=np.array(q["close"],float)
    adj=np.array(d["indicators"]["adjclose"][0]["adjclose"],float) if "adjclose" in d["indicators"] else close.copy()
    if np.all(~np.isfinite(adj)): adj=close.copy()
    ratio=np.where(np.isfinite(close)&(close!=0),adj/close,np.nan)
    return (np.array(d["timestamp"],np.int64),adj,np.array(q["high"],float)*ratio,
            np.array(q["low"],float)*ratio,close,np.array(q["volume"],float))
spy_ts,spy_c,spy_h,spy_l,spy_raw,spy_v=load("/content/bars/bars10y/SPY.json")
dates=pd.to_datetime(spy_ts,unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos={int(t):i for i,t in enumerate(spy_ts)}; T=len(spy_ts)
tickers=[];C=[];H=[];L=[];DV=[];VOL=[];RAW=[]
for f in files:
    tk=os.path.basename(f)[:-5]
    if tk in ("SPY","QQQ"): continue
    try: ts,adj,hi,lo,raw,vol=load(f)
    except Exception: continue
    idx=np.array([pos.get(int(t),-1) for t in ts]); m=idx>=0
    if m.sum()<400: continue
    def arr(v, idx=idx, m=m):
        a=np.full(T,np.nan); a[idx[m]]=v[m]; return a
    tickers.append(tk);C.append(arr(adj));H.append(arr(hi));L.append(arr(lo))
    DV.append(arr(raw*vol));VOL.append(arr(vol));RAW.append(arr(raw))
C=np.array(C,float);H=np.array(H);L=np.array(L);DV=np.array(DV);VOL=np.array(VOL);RAW=np.array(RAW)
N=len(tickers); log("universe",C.shape,str(dates[0].date()),str(dates[-1].date()))
logC=np.log(C); logSPY=np.log(spy_c); logRS=logC-logSPY[None,:]
rets=np.diff(logC,axis=1,prepend=np.nan); spy_ret=np.diff(logSPY,prepend=np.nan)
def roll(a,k,fn="mean"):
    return getattr(pd.DataFrame(a.T).rolling(k,min_periods=min(k,max(5,k//2))),fn)().values.T
def rolls(s,k,fn="mean"):
    return getattr(pd.Series(s).rolling(k,min_periods=min(k,max(5,k//2))),fn)().values
dv20=roll(DV,20); vol50=roll(VOL,50)
relvol=np.log(np.maximum(VOL,1)/np.maximum(vol50,1))
tr=np.maximum(H-L,np.maximum(np.abs(H-np.roll(C,1,axis=1)),np.abs(L-np.roll(C,1,axis=1))))
atr14=roll(tr,14); atrpct=atr14/C; logatr=np.log(np.maximum(atrpct,1e-5))
sma20=roll(C,20); sma50=roll(C,50); sma200=roll(C,200)
ema21=pd.DataFrame(C.T).ewm(span=21,adjust=False).mean().values.T
hi52=pd.DataFrame(C.T).rolling(252,min_periods=200).max().values.T
lo52=pd.DataFrame(C.T).rolling(252,min_periods=200).min().values.T
def mom(a,k):
    out=np.full_like(a,np.nan); out[:,k:]=a[:,k:]-a[:,:-k]; return out
rs_score=(2*mom(logC,63)+mom(logC,126)+mom(logC,189)+mom(logC,252))/5
rs_rating=np.full_like(rs_score,np.nan)
for t in range(260,T):
    v=rs_score[:,t]; ok=np.isfinite(v)
    if ok.sum()>100: rs_rating[ok,t]=pd.Series(v[ok]).rank(pct=True).values*99
ind_idx={}
for i,tk in enumerate(tickers): ind_idx.setdefault(ticker_ind.get(tk,"?"),[]).append(i)
ind_logrs={}; peer_rating=np.full_like(rs_rating,np.nan)
for name,ix in ind_idx.items():
    if name!="?" and len(ix)>=3:
        ind_logrs[name]=np.nanmedian(logRS[ix],axis=0)
        med=np.nanmedian(rs_rating[ix],axis=0)
        for i in ix: peer_rating[i]=med
# corr60
R=np.nan_to_num(rets); Y=np.nan_to_num(spy_ret)
def csum(a): return np.cumsum(np.pad(a,((0,0),(1,0))),axis=1)
def win(a,k):
    cs=csum(a); out=np.full_like(a,np.nan,dtype=float); out[:,k:]=cs[:,k+1:]-cs[:,1:cs.shape[1]-k]; return out
k=60; sx=win(R,k); sy=win(np.tile(Y,(N,1)),k); sxx=win(R*R,k); syy=win(np.tile(Y*Y,(N,1)),k); sxy=win(R*Y[None,:],k)
corr60=np.clip((k*sxy-sx*sy)/np.sqrt(np.maximum((k*sxx-sx**2)*(k*syy-sy**2),1e-12)),-1,1)
breadth200=np.nanmean(C>sma200,axis=0); breadth50=np.nanmean(C>sma50,axis=0); breadth20=np.nanmean(C>sma20,axis=0)
ext50=np.clip((C-sma50)/np.maximum(atr14,1e-9),-10,10)/5.0
spy_tr=np.maximum(spy_h-spy_l,np.abs(spy_h-np.roll(spy_c,1)))
spy_atrpct=rolls(spy_tr,14)/spy_c
score=(rets/np.maximum(atrpct,1e-4))>(spy_ret/np.maximum(spy_atrpct,1e-4))[None,:]
vars126=roll(score.astype(float),126)
liq=dv20>=20e6
log("base arrays built",round(time.time()-t0,1))

# ---------- extra tickers via yfinance on VM ----------
run("pip install -q yfinance 'timesfm[torch]' 2>&1 | tail -2")
extra={}
try:
    import yfinance as yf
    want=["^VIX","^VIX3M","QQQ","TQQQ","HYG","LQD","TLT","IEF","UUP","GLD","IWM","DIA","^TNX","^IRX","SQQQ","SPXL","^VIX9D","^VVIX","^SKEW","RSP","SMH","ARKK","FFTY","KRE","XLY","XLP","XLK","XLU","XBI","SOXL","CPER","BTC-USD"]
    df=yf.download(want,start="2016-12-01",end="2026-12-31",auto_adjust=False,progress=False,group_by="ticker",threads=True)
    for tk in want:
        try:
            sub=df[tk]; s=pd.Series(sub["Adj Close"].values,index=pd.to_datetime(sub.index).normalize())
            v=pd.Series(sub["Volume"].values,index=pd.to_datetime(sub.index).normalize())
            extra[tk]=(s.reindex(dates).values.astype(float),v.reindex(dates).values.astype(float))
            log("yf",tk,"finite",int(np.isfinite(extra[tk][0]).sum()))
        except Exception as e: log("yf fail",tk,repr(e)[:200])
except Exception as e: log("yfinance failed",repr(e)[:300])
def ex(tk):
    return extra.get(tk,(np.full(T,np.nan),np.full(T,np.nan)))[0]
def exv(tk):
    return extra.get(tk,(np.full(T,np.nan),np.full(T,np.nan)))[1]
qqq_c=ex("QQQ")
if not np.isfinite(qqq_c).sum():
    _,qqq_c,_,_,_,qqq_v=load("/content/bars/bars10y/QQQ.json")
else: qqq_v=exv("QQQ")

# ---------- market daily feature panel (100+) ----------
F={}; DEFS={}
def add(name,arr,definition):
    F[name]=np.asarray(arr,float); DEFS[name]=definition
def rsi(s,k=14):
    d=np.diff(s,prepend=np.nan); up=rolls(np.maximum(d,0),k); dn=rolls(np.maximum(-d,0),k)
    return 100-100/(1+up/np.maximum(dn,1e-12))
def vol_ratios(prefix,vol):
    for a in (1,2,3,5,10):
        for b in (10,20,50,100):
            if a<b: add(f"{prefix}_vol_{a}d_{b}d",rolls(vol,a)/np.maximum(rolls(vol,b),1),f"mean volume {a}d / mean volume {b}d")
    for k in (3,5,10,20):
        v=rolls(vol,k); add(f"{prefix}_volroc{k}",v/np.maximum(np.roll(v,k),1)-1,f"{k}d mean volume ROC over {k}d")
for nm,px,vol in [("spy",spy_c,spy_v),("qqq",qqq_c,qqq_v),("tqqq",ex("TQQQ"),exv("TQQQ")),("iwm",ex("IWM"),exv("IWM"))]:
    lp=np.log(px)
    for kk in (5,10,21,50,63,126,252): add(f"{nm}_ret{kk}",lp-np.roll(lp,kk),f"log return {kk}d")
    for kk in (20,50,200): add(f"{nm}_vs_sma{kk}",px/rolls(px,kk)-1,f"price/SMA{kk}-1")
    add(f"{nm}_rsi14",rsi(px,14),"RSI14 Wilder approx SMA gains/losses")
    add(f"{nm}_rsi5",rsi(px,5),"RSI5")
    add(f"{nm}_dd252",px/rolls(px,252,"max")-1,"drawdown from 252d high")
    add(f"{nm}_above_lo252",px/rolls(px,252,"min")-1,"above 252d low")
    vol_ratios(nm,vol)
vix=ex("^VIX"); vix3m=ex("^VIX3M")
for nm,s in [("vix",vix),("vix3m",vix3m)]:
    add(nm,s,"level"); add(f"{nm}_log",np.log(s),"log level")
    for kk in (5,10,21,63): add(f"{nm}_chg{kk}",s-np.roll(s,kk),f"change {kk}d")
    for kk in (20,50,200): add(f"{nm}_vs_sma{kk}",s/rolls(s,kk)-1,f"level/SMA{kk}-1")
    add(f"{nm}_pct252",pd.Series(s).rolling(252,min_periods=100).rank(pct=True).values,"252d percentile rank")
add("vix_vix3m_ratio",vix/np.maximum(vix3m,1e-9),"VIX/VIX3M")
add("vix_vix3m_spread",vix-vix3m,"VIX-VIX3M")
add("vix_term_slope",(vix3m-vix)/np.maximum(vix,1e-9),"(VIX3M-VIX)/VIX")
for nm,b in [("breadth20",breadth20),("breadth50",breadth50),("breadth200",breadth200)]:
    add(nm,b,"fraction universe close>SMA")
    for kk in (5,10,21,63): add(f"{nm}_chg{kk}",b-np.roll(b,kk),f"change {kk}d")
    add(f"{nm}_vs_sma50",b-rolls(b,50),"level - 50d mean")
adv=np.nanmean(rets>0,axis=0); add("adv_frac",adv,"fraction names up today")
for kk in (5,10,21): add(f"adv_frac_ma{kk}",rolls(adv,kk),f"{kk}d mean advancer fraction")
nh=np.nanmean(C>=hi52*0.999,axis=0); nl=np.nanmean(C<=lo52*1.001,axis=0)
add("newhigh_frac",nh,"fraction at 252d high"); add("newlow_frac",nl,"fraction at 252d low")
add("nh_nl_diff",nh-nl,"new high minus new low fraction")
add("nh_nl_ratio",nh/np.maximum(nl,1e-4),"new high/new low")
upvol=np.nansum(np.where(rets>0,VOL,0),axis=0); dnvol=np.nansum(np.where(rets<0,VOL,0),axis=0)
add("up_down_vol_ratio",upvol/np.maximum(dnvol,1),"universe up-day volume/down-day volume")
for kk in (5,10,21): add(f"up_down_vol_ma{kk}",rolls(upvol/np.maximum(dnvol,1),kk),f"{kk}d mean up/down vol ratio")
med_ret=np.nanmedian(rets,axis=0); add("median_ret",med_ret,"median stock log return")
for kk in (5,21): add(f"median_ret{kk}",rolls(med_ret,kk)*kk,f"sum median return {kk}d approx")
disp=np.nanstd(rets,axis=0); add("dispersion",disp,"cross-sectional sd of returns")
add("dispersion_vs50",disp/rolls(disp,50)-1,"dispersion vs 50d mean")
med_atr=np.nanmedian(atrpct,axis=0); add("median_atrpct",med_atr,"median ATR%")
add("median_atrpct_vs50",med_atr/rolls(med_atr,50)-1,"median ATR% vs 50d")
add("pct_rsi5_gt70",np.nanmean(roll(np.maximum(rets,0),5)>0,axis=0),"placeholder breadth momentum proxy (see defs note)")
for a,b,nm in [("HYG","LQD","hyg_lqd"),("HYG","IEF","hyg_ief"),("TLT","IEF","tlt_ief"),("IWM","SPYx","iwm_spy"),("QQQ","SPYx","qqq_spy"),("GLD","UUP","gld_uup"),("TQQQ","QQQ","tqqq_qqq")]:
    pa=ex(a); pb=spy_c if b=="SPYx" else ex(b); lr=np.log(pa/pb)
    add(f"{nm}_logratio",lr,f"log({a}/{b})")
    for kk in (21,63,126): add(f"{nm}_ret{kk}",lr-np.roll(lr,kk),f"log ratio change {kk}d")
tnx=ex("^TNX"); irx=ex("^IRX")
add("tnx",tnx,"10y yield"); add("tnx_chg21",tnx-np.roll(tnx,21),"10y change 21d")
add("curve_10y_3m",tnx-irx,"10y-3m spread")
# AGY brainstorm additions
for nm,tk in [("vix9d","^VIX9D"),("vvix","^VVIX"),("skew","^SKEW")]:
    v=ex(tk); add(nm,v,"level"); add(f"{nm}_pct252",pd.Series(v).rolling(252,min_periods=100).rank(pct=True).values,"252d pct rank")
add("vix9d_vix_ratio",ex("^VIX9D")/np.maximum(vix,1e-9),"VIX9D/VIX")
add("vvix_vix_ratio",ex("^VVIX")/np.maximum(vix,1e-9),"VVIX/VIX")
for a,b,nm in [("RSP","SPYx","rsp_spy"),("SMH","QQQ","smh_qqq"),("ARKK","QQQ","arkk_qqq"),("FFTY","SPYx","ffty_spy"),("KRE","SPYx","kre_spy"),("XLY","XLP","xly_xlp"),("XLK","XLU","xlk_xlu"),("XBI","SPYx","xbi_spy"),("CPER","GLD","cper_gld"),("BTC-USD","QQQ","btc_qqq")]:
    pa=ex(a); pb=spy_c if b=="SPYx" else ex(b); lr=np.log(pa/pb)
    for kk in (10,21,63): add(f"{nm}_ret{kk}",lr-np.roll(lr,kk),f"log ratio change {kk}d")
sma5=roll(C,5); sma10=roll(C,10)
for nm,b in [("breadth5",np.nanmean(C>sma5,axis=0)),("breadth10",np.nanmean(C>sma10,axis=0))]:
    add(nm,b,"fraction close>SMA"); add(f"{nm}_chg5",b-np.roll(b,5),"5d change")
add("breadth_slope_20_200",breadth20-breadth200,"breadth20-breadth200")
advdec=np.nanmean(rets>0,axis=0)-np.nanmean(rets<0,axis=0)
mcc=pd.Series(advdec).ewm(span=19,adjust=False).mean().values-pd.Series(advdec).ewm(span=39,adjust=False).mean().values
add("mcclellan_osc",mcc,"EMA19-EMA39 adv-dec fraction"); add("mcclellan_sum",np.nancumsum(mcc),"cumsum McClellan")
up4=np.nanmean(rets>=0.04,axis=0); dn4=np.nanmean(rets<=-0.04,axis=0)
add("stockbee_4pct_ratio",rolls(up4,5)/np.maximum(rolls(dn4,5),1e-4),"5d mean up4% frac / down4% frac")
add("stockbee_4pct_net",up4-dn4,"up4-down4 fraction")
add("deep_washout_pct",np.nanmean(C<0.90*roll(C,40),axis=0),"fraction <0.9*SMA40")
add("spy_qqq_vol_ratio",spy_v/np.maximum(qqq_v,1),"SPY volume/QQQ volume")
add("tqqq_qqq_vol_ratio",exv("TQQQ")/np.maximum(qqq_v,1),"TQQQ volume/QQQ volume")
add("sqqq_tqqq_vol_ratio",exv("SQQQ")/np.maximum(exv("TQQQ"),1),"SQQQ/TQQQ volume")
mkt=pd.DataFrame({"date":[str(d.date()) for d in dates]})
for kk,v in F.items(): mkt[kk]=v
for h in (5,20,60,126):
    mkt[f"fwd_spy{h}"]=np.roll(np.log(spy_c),-h)-np.log(spy_c)
    mkt[f"fwd_qqq{h}"]=np.roll(np.log(qqq_c),-h)-np.log(qqq_c)
mkt.iloc[:-126].to_csv("/content/market_daily.csv.gz",index=False,compression="gzip")
json.dump(DEFS,open("/content/feature_defs.json","w"),indent=1)
log("market features",len(F),"rows",len(mkt))

# ---------- setups ----------
def managed(j,e):
    entry=C[j,e]; atr=atr14[j,e]; stop=L[j,e]-0.1*atr; risk=entry-stop
    if not np.isfinite(risk) or risk<=0: return None
    out=dict(entry_px=float(entry),stop_px=float(stop),risk_atr=float(risk/atr),atrpct_e=float(atrpct[j,e]))
    for name,ma,maxd in [("r_50sma",sma50,120),("r_21ema",ema21,120),("r_60d",None,60)]:
        exitp=None;exitd=None
        for d in range(e+1,min(e+maxd+1,T)):
            if np.isfinite(L[j,d]) and L[j,d]<=stop: exitp,exitd=stop,d;break
            if ma is not None and np.isfinite(ma[j,d]) and C[j,d]<ma[j,d]: exitp,exitd=C[j,d],d;break
        if exitp is None: exitd=min(e+maxd,T-1);exitp=C[j,exitd]
        out[name]=float((exitp-entry-0.04*atr)/risk); out[name+"_days"]=int(exitd-e); out[name+"_exit_date"]=str(dates[exitd].date())
    # early path (first 20 sessions or to stop)
    seg=slice(e+1,min(e+21,T))
    out["mae20_atr"]=float((np.nanmin(L[j,seg])-entry)/atr); out["mfe20_atr"]=float((np.nanmax(H[j,seg])-entry)/atr)
    out["mae5_r"]=float((np.nanmin(L[j,e+1:e+6])-entry)/risk); out["mfe5_r"]=float((np.nanmax(H[j,e+1:e+6])-entry)/risk)
    out["green_d1"]=float(C[j,e+1]>entry) if e+1<T else np.nan
    out["squat3"]=float(np.nanmin(L[j,e+1:e+4])<L[j,e]); out["squat5"]=float(np.nanmin(L[j,e+1:e+6])<L[j,e])
    # days to +1R/+2R/+5R (high based), revisit entry after +1R, MAE before MFE
    for mult in (1,2,5):
        hit=None
        for d in range(e+1,min(e+121,T)):
            if np.isfinite(L[j,d]) and L[j,d]<=stop: break
            if H[j,d]>=entry+mult*risk: hit=d-e;break
        out[f"days_to_{mult}r"]=float(hit) if hit is not None else np.nan
        out[f"hit_{mult}r"]=float(hit is not None)
    rev=np.nan
    if np.isfinite(out["days_to_1r"]):
        d0=e+int(out["days_to_1r"]); seg=L[j,d0+1:min(e+61,T)]
        rev=float(np.nanmin(seg)<=entry) if len(seg) and np.isfinite(seg).any() else np.nan
    out["revisit_entry_after_1r"]=rev
    out["fwd_excess20"]=float((logC[j,e+20]-logC[j,e])-(logSPY[e+20]-logSPY[e])) if e+20<T else np.nan
    out["fwd_excess60"]=float((logC[j,e+60]-logC[j,e])-(logSPY[e+60]-logSPY[e])) if e+60<T else np.nan
    return out

setups=[]  # (setup,j,origin,entry)
# leader break U&R (round2 definition)
for j in range(N):
    rmax=pd.Series(rs_rating[j]).rolling(126,min_periods=20).max().values
    below=C[j]<=0.85*hi52[j]; i=300
    while i<T-70:
        if liq[j,i] and np.isfinite(C[j,i]) and below[i] and rmax[i]>=90 and not below[i-1]:
            entry=None
            for e in range(i+1,min(i+41,T-65)):
                if np.isfinite(C[j,e]) and L[j,e]<L[j,e-1] and C[j,e]>L[j,e-1]: entry=e;break
            if entry is not None: setups.append(("leader_break_ur",j,i,entry)); i=entry+40; continue
            i+=20; continue
        i+=1
log("leader events",sum(1 for s in setups if s[0]=="leader_break_ur"))
def scan(name,cond,cooldown,cap=9000):
    got=[]
    for j in range(N):
        i=560; last=-999
        while i<T-70:
            if i-last>cooldown and liq[j,i] and cond(j,i):
                got.append((name,j,i,i)); last=i
            i+=1
    if len(got)>cap:
        step=len(got)/cap; got=[got[int(x*step)] for x in range(cap)]
    log(name,len(got)); return got
setups+=scan("ema21_ur",lambda j,i: rs_rating[j,i]>=80 and L[j,i]<ema21[j,i-1] and C[j,i]>ema21[j,i] and C[j,i-1]>ema21[j,i-1],20)
setups+=scan("breakout52",lambda j,i: rs_rating[j,i]>=80 and C[j,i]>hi52[j,i-1] and C[j,i-1]<=hi52[j,i-2],60)
setups+=scan("ma_tag21",lambda j,i: rs_rating[j,i]>=80 and abs(L[j,i]-ema21[j,i])<=0.25*atr14[j,i] and C[j,i]>ema21[j,i] and np.nanmean(C[j,i-20:i]>ema21[j,i-20:i])>=0.8,20)
atr_med126=roll(atrpct,126)
setups+=scan("rested_leg_proxy",lambda j,i: rs_rating[j,i]>=90 and C[j,i]>ema21[j,i]>sma50[j,i] and -0.05<(logC[j,i]-logC[j,i-20])<0.10 and atrpct[j,i]<atr_med126[j,i],40)
# early leader monthly basket entries
monthly=[];last=None
for i in range(560,T-130):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=21: monthly.append(i);last=i
for oi in monthly:
    cand=[j for j in range(N) if liq[j,oi] and 80<=rs_rating[j,oi]<=97 and np.isfinite(rs_rating[j,oi-63])
          and rs_rating[j,oi]>rs_rating[j,oi-63] and peer_rating[j,oi]>=75 and C[j,oi]>sma50[j,oi]]
    cand=sorted(cand,key=lambda j:-(rs_rating[j,oi]-rs_rating[j,oi-63]))[:30]
    for j in cand: setups.append(("early_leader",j,oi,oi))
log("early_leader entries",sum(1 for s in setups if s[0]=="early_leader"),"total setups",len(setups))

rows=[]; jobs=[]
def add_job(kind,key,arr,horizon=20,base=None):
    arr=np.asarray(arr,float)
    if arr.shape[-1]<32 or not np.all(np.isfinite(arr)): return
    jobs.append(dict(kind=kind,key=key,arr=arr,horizon=horizon,base=float(arr[0,-1] if arr.ndim==2 else arr[-1]) if base is None else base))
for si,(setup,j,origin,entry) in enumerate(setups):
    m=managed(j,entry)
    if m is None: continue
    peers=[x for x in ind_idx.get(ticker_ind.get(tickers[j]),[]) if x!=j]
    row=dict(sid=si,setup=setup,ticker=tickers[j],industry=ticker_ind.get(tickers[j]),
             origin_date=str(dates[origin].date()),entry_date=str(dates[entry].date()),year=int(dates[entry].year),
             rs_rating=float(rs_rating[j,entry]),rs126=float(logRS[j,entry]-logRS[j,entry-126]),
             rs21=float(logRS[j,entry]-logRS[j,entry-21]),corr60=float(corr60[j,entry]),
             peer_rs=float(np.nanmedian(rs_rating[peers,entry])) if peers else np.nan,
             ind_first=float(rs_rating[j,entry]>=np.nanmax(rs_rating[peers+[j],entry])) if peers else np.nan,
             breadth200=float(breadth200[entry]),breadth50=float(breadth50[entry]),
             g1=float(C[j,entry]/sma200[j,entry]-1),g2=float(logC[j,entry]-logC[j,entry-126]),
             g3=float(VOL[j,entry]/vol50[j,entry]),vars126=float(vars126[j,entry]))
    row.update(m); rows.append(row)
    if entry>=520:
        add_job("logrs256",str(si),logRS[j,entry-255:entry+1])
        add_job("logatr128",str(si),logatr[j,entry-127:entry+1])
        add_job("relvol128",str(si),relvol[j,entry-127:entry+1])
    if setup=="leader_break_ur":
        for dd in (2,3):
            if entry+dd+65<T: add_job(f"logrs256_d{dd}",str(si),logRS[j,entry+dd-255:entry+dd+1])
        # mid-trade origins at first +2R/+5R high touch
        entry_px=C[j,entry]; risk=entry_px-(L[j,entry]-0.1*atr14[j,entry])
        for mult in (2,5):
            for d in range(entry+1,min(entry+121,T)):
                if L[j,d]<=L[j,entry]-0.1*atr14[j,entry]: break
                if H[j,d]>=entry_px+mult*risk:
                    add_job(f"mid{mult}r_logrs256",str(si),logRS[j,d-255:d+1])
                    add_job(f"mid{mult}r_logatr128",str(si),logatr[j,d-127:d+1])
                    break
log("setup rows",len(rows),"jobs so far",len(jobs))
# market TF weekly origins
weekly=[i for i in range(560,T-65,5) if dates[i]>=pd.Timestamp("2020-01-01")]
mkt_series=dict(breadth200=breadth200,breadth50=breadth50,vix_log=np.log(vix),
                vix_ratio=vix/np.maximum(vix3m,1e-9),qqq_ext=(qqq_c-rolls(qqq_c,50))/np.maximum(rolls(np.abs(np.diff(qqq_c,prepend=np.nan)),14),1e-9),
                spy_relvol=np.log(np.maximum(spy_v,1)/np.maximum(rolls(spy_v,50),1)),
                nh_nl=nh-nl,median_atr=med_atr)
for oi in weekly:
    for nm,s in mkt_series.items():
        if np.all(np.isfinite(s[oi-255:oi+1])): add_job(f"mkt_{nm}",str(dates[oi].date()),s[oi-255:oi+1])
    wash=np.stack([breadth200[oi-127:oi+1],breadth50[oi-127:oi+1],np.log(vix[oi-127:oi+1]),
                   (qqq_c[oi-127:oi+1]/rolls(qqq_c,200)[oi-127:oi+1]-1)])
    if np.all(np.isfinite(wash)): add_job("mkt_washout_mv",str(dates[oi].date()),wash)
log("after market jobs",len(jobs))
# surprise scanner monthly top200 (round2 origins style, every 42d)
mo=[];last=None
for i in range(560,T-130):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=42: mo.append(i);last=i
surp_rows=[]
for oi in mo:
    ok=np.isfinite(dv20[:,oi])&np.all(np.isfinite(logC[:,oi-255:oi+1]),axis=1)
    cand=np.where(ok)[0]; sel=cand[np.argsort(-dv20[cand,oi])[:200]]
    for j in sel:
        key=f"{dates[oi].date()}|{tickers[j]}"
        surp_rows.append(dict(origin=str(dates[oi].date()),ticker=tickers[j],industry=ticker_ind.get(tickers[j]),
            actual_rs20=float(logRS[j,oi+20]-logRS[j,oi]),
            fwd_excess_21_60=float((logC[j,oi+60]-logC[j,oi+20])-(logSPY[oi+60]-logSPY[oi+20])),
            rs_rating=float(rs_rating[j,oi])))
        add_job("surprise_logrs256",key,logRS[j,oi-255:oi+1])
pd.DataFrame(surp_rows).to_csv("/content/surprise.csv.gz",index=False,compression="gzip")
log("surprise rows",len(surp_rows),"jobs",len(jobs))
# LOCO feature rows + counterfactual on leader subset
leader_rows=[r for r in rows if r["setup"]=="leader_break_ur"]
def feat_stack(j,oi,drop=None,extra=False):
    chans=[logRS[j,oi-127:oi+1],rs_rating[j,oi-127:oi+1]/100,corr60[j,oi-127:oi+1],ext50[j,oi-127:oi+1],
           relvol[j,oi-127:oi+1],breadth200[oi-127:oi+1],peer_rating[j,oi-127:oi+1]/100,vars126[j,oi-127:oi+1]]
    names=["logrs","rating","corr60","ext50","relvol","breadth200","peer_rs","vars126"]
    if extra:
        ind_first_series=(rs_rating[j,oi-127:oi+1]>=peer_rating[j,oi-127:oi+1]).astype(float)
        chans+= [ind_first_series,(C[j,oi-127:oi+1]>sma200[j,oi-127:oi+1]).astype(float)]
        names+=["ind_first_proxy","above200"]
    keep=[c for n,c in zip(names,chans) if n!=drop]
    return np.stack(keep)
ticker_to_j={tk:i for i,tk in enumerate(tickers)}
date_to_i={str(d.date()):i for i,d in enumerate(dates)}
for r in leader_rows[::4]:
    j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
    for drop in [None,"logrs","rating","corr60","ext50","relvol","breadth200","peer_rs","vars126"]:
        add_job("loco_full" if drop is None else f"loco_drop_{drop}",str(r["sid"]),feat_stack(j,oi,drop))
    add_job("loco_extra",str(r["sid"]),feat_stack(j,oi,extra=True))
log("after loco jobs",len(jobs))
# tonight candidates: recent setup entries + early leaders latest
recent=[r for r in rows if r["entry_date"]>=str(dates[-15].date())]
pd.DataFrame(recent).to_csv("/content/tonight.csv",index=False)
log("tonight rows",len(recent))
pd.DataFrame(rows).to_csv("/content/setups.csv.gz",index=False,compression="gzip")

# ---------- model ----------
from timesfm3 import TimesFM3Evaluator, ModelConfig
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=64,device="cuda"))
log("model loaded",round(time.time()-t0,1))
# embeddings feasibility probe (documented, not forced)
try:
    log("forecaster attrs",[a for a in dir(fc) if not a.startswith("_")][:40])
    inner=getattr(fc,"model",None) or getattr(fc,"_model",None)
    log("inner model type",type(inner).__name__ if inner is not None else None)
except Exception as e: log("embedding probe",repr(e)[:200])
out_rows=[]
def emit(kind,key,q,base):
    out_rows.append(dict(kind=kind,key=key,fc5=float(q[4,4]-base),fc10=float(q[9,4]-base),
        fc20=float(q[19,4]-base),q10_20=float(q[19,0]-base),q90_20=float(q[19,8]-base),
        width20=float(q[19,8]-q[19,0]),skew20=float((q[19,8]-q[19,4])-(q[19,4]-q[19,0])),
        early_min_q50=float(np.min(q[:5,4]-base)),early_min_q10=float(np.min(q[:5,0]-base)),
        early_max_q50=float(np.max(q[:5,4]-base))))
for mv in (False,True):
    sub=[j for j in jobs if (j["arr"].ndim==2)==mv]
    for ctx in sorted(set(j["arr"].shape[-1] for j in sub)):
        for nch in sorted(set(j["arr"].shape[0] if mv else 1 for j in sub if j["arr"].shape[-1]==ctx)):
            s2=[j for j in sub if j["arr"].shape[-1]==ctx and (j["arr"].shape[0] if mv else 1)==nch]
            if not s2: continue
            tt=time.time()
            outs=list(fc.predict_batch([j["arr"].astype(np.float32) for j in s2],horizon=20,
                                       return_quantiles=True,make_positive=False))
            log("batch mv",mv,"ctx",ctx,"ch",nch,"n",len(s2),"s",round(time.time()-tt,1))
            for job,o in zip(s2,outs):
                q=np.asarray(o.quantiles,float)
                if q.ndim==3: q=q[0]
                emit(job["kind"],job["key"],q,job["base"])
# counterfactual SPY past-future covariate (leader subset every 3rd)
cf_log="not run"
try:
    subset=leader_rows[::3][:1500]
    for scen,drift in [("calm",0.0),("up",0.05),("down",-0.10)]:
        ctxs=[];covs=[];keys=[]
        for r in subset:
            j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
            ctx=logRS[j,oi-127:oi+1]
            fut=logSPY[oi]+drift*np.arange(1,21)/20
            cov=np.concatenate([logSPY[oi-127:oi+1],fut])[None,:]
            if np.all(np.isfinite(ctx)) and np.all(np.isfinite(cov)):
                ctxs.append(ctx.astype(np.float32));covs.append(cov.astype(np.float32));keys.append(r["sid"])
        outs=list(fc.predict_batch(contexts=ctxs,horizon=20,past_future_covariates=covs,
                                   return_quantiles=True,make_positive=False))
        for sid,o,ctx in zip(keys,outs,ctxs):
            q=np.asarray(o.quantiles,float)
            if q.ndim==3: q=q[0]
            emit(f"counterfactual_spy_{scen}",str(sid),q,float(ctx[-1]))
        cf_log=f"ran {scen} n={len(keys)}"
        log("counterfactual",scen,len(keys))
except Exception as e:
    cf_log="failed: "+repr(e)[:500]; log("counterfactual failed",cf_log)
pd.DataFrame(out_rows).to_csv("/content/forecasts.csv.gz",index=False,compression="gzip")
meta=dict(n_setups=len(rows),setup_counts=pd.Series([r["setup"] for r in rows]).value_counts().to_dict(),
          n_jobs=len(jobs),n_forecasts=len(out_rows),n_market_features=len(F),n_surprise=len(surp_rows),
          counterfactual=cf_log,elapsed_s=round(time.time()-t0,1),log=LOG,
          dates=[str(dates[0].date()),str(dates[-1].date())],universe=int(N))
json.dump(meta,open("/content/meta3.json","w"),indent=1)
log("DONE",meta["n_setups"],meta["n_jobs"],meta["n_forecasts"],"elapsed",meta["elapsed_s"])
