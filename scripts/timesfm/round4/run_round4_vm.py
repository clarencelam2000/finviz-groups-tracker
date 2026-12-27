"""TimesFM ROUND 4 wide fan — runs ON Colab VM only.
Data fetched on-VM: public research-data bars10y (sha256 printed), industry map,
yfinance extras (index/ETF, hourly subset, earnings subset, fundamentals subset).
Small script up, results down, no credentials. Dose curves only, no cutoffs-as-
requirements, no park/kill. Methodology: round4 README (cold replication).
Definitions labelled repo-exact / repo-approx / ours in README.
Outputs /content/: setups4.csv.gz forecasts4.csv.gz market_daily4.csv.gz
early_pool.csv.gz groups4.csv.gz surprise4.csv.gz tonight4.csv meta4.json
feature_defs4.json embeddings4.csv.gz (if probe works) probe4.json
"""
import os, glob, json, time, subprocess, urllib.request, hashlib, math
import numpy as np, pandas as pd
t0=time.time(); LOG=[]
def log(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); LOG.append(s)
def run(c):
    r=subprocess.run(c,shell=True,text=True,capture_output=True)
    log("+",c[:160],"rc",r.returncode); log(r.stdout[-1500:]); log(r.stderr[-600:]); return r

# ---------- fetch ----------
if not glob.glob("/content/bars/bars10y/*.json"):
    BASE="https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y"
    run(f"mkdir -p /content/bars10y && cd /content/bars10y && curl -sL -O {BASE}/SHA256SUMS && "
        f"for p in part-00 part-01 part-02; do curl -sL -o bars10y.tar.gz.$p {BASE}/bars10y.tar.gz.$p; done && "
        "cat SHA256SUMS && sha256sum bars10y.tar.gz.part-* && cat bars10y.tar.gz.part-* > bars10y.tar.gz && "
        "sha256sum bars10y.tar.gz && mkdir -p /content/bars && tar xzf bars10y.tar.gz -C /content/bars && ls /content/bars/bars10y | wc -l")
for _try in range(8):
    try:
        urllib.request.urlretrieve(
         "https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/claude/elegant-babbage-hlxnfy/data/themes/industry_members.json",
         "/content/industry_members.json"); break
    except Exception as e:
        print("industry fetch retry",_try,repr(e)[:160],flush=True); time.sleep(15)
ind=json.load(open("/content/industry_members.json"))["industries"]
ticker_ind={}
for name,members in ind.items():
    for m in members: ticker_ind.setdefault(m,name)
log("industries",len(ind),"mapped",len(ticker_ind))
files=sorted(glob.glob("/content/bars/bars10y/*.json"))
def load(f):
    d=json.load(open(f))["chart"]["result"][0]; q=d["indicators"]["quote"][0]
    close=np.array(q["close"],float)
    adj=np.array(d["indicators"]["adjclose"][0]["adjclose"],float) if "adjclose" in d["indicators"] else close.copy()
    if np.all(~np.isfinite(adj)): adj=close.copy()
    ratio=np.where(np.isfinite(close)&(close!=0),adj/close,np.nan)
    return (np.array(d["timestamp"],np.int64),adj,np.array(q["open"],float)*ratio,
            np.array(q["high"],float)*ratio,np.array(q["low"],float)*ratio,close,np.array(q["volume"],float))
spy_ts,spy_c,spy_o,spy_h,spy_l,spy_raw,spy_v=load("/content/bars/bars10y/SPY.json")
dates=pd.to_datetime(spy_ts,unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos={int(t):i for i,t in enumerate(spy_ts)}; T=len(spy_ts)
tickers=[];C=[];O=[];H=[];L=[];DV=[];VOL=[];RAW=[]
for f in files:
    tk=os.path.basename(f)[:-5]
    if tk in ("SPY","QQQ"): continue
    try: ts,adj,op,hi,lo,raw,vol=load(f)
    except Exception: continue
    idx=np.array([pos.get(int(t),-1) for t in ts]); m=idx>=0
    if m.sum()<400: continue
    def arr(v):
        a=np.full(T,np.nan); a[idx[m]]=v[m]; return a
    tickers.append(tk);C.append(arr(adj));O.append(arr(op));H.append(arr(hi));L.append(arr(lo))
    DV.append(arr(raw*vol));VOL.append(arr(vol));RAW.append(arr(raw))
C=np.array(C,float);O=np.array(O);H=np.array(H);L=np.array(L);DV=np.array(DV);VOL=np.array(VOL);RAW=np.array(RAW)
N=len(tickers); log("universe",C.shape,str(dates[0].date()),str(dates[-1].date()))
logC=np.log(C); logSPY=np.log(spy_c); logRS=logC-logSPY[None,:]
rets=np.diff(logC,axis=1,prepend=np.nan); spy_ret=np.diff(logSPY,prepend=np.nan)
def roll(a,k,fn="mean"):
    return getattr(pd.DataFrame(a.T).rolling(k,min_periods=min(k,max(5,k//2))),fn)().values.T
def rolls(s,k,fn="mean"):
    return getattr(pd.Series(s).rolling(k,min_periods=min(k,max(5,k//2))),fn)().values
dv20=roll(DV,20); dv50=roll(DV,50); vol50=roll(VOL,50)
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
ind_logrs={}; peer_rating=np.full_like(rs_rating,np.nan); peers90=np.zeros_like(rs_rating)
for name,ix in ind_idx.items():
    if name!="?" and len(ix)>=3:
        ind_logrs[name]=np.nanmedian(logRS[ix],axis=0)
        med=np.nanmedian(rs_rating[ix],axis=0)
        cnt=np.nansum(rs_rating[ix]>=90,axis=0)
        for i in ix: peer_rating[i]=med; peers90[i]=cnt-(rs_rating[i]>=90)
R=np.nan_to_num(rets); Y=np.nan_to_num(spy_ret)
def csum(a): return np.cumsum(np.pad(a,((0,0),(1,0))),axis=1)
def win(a,k):
    cs=csum(a); out=np.full_like(a,np.nan,dtype=float); out[:,k:]=cs[:,k+1:]-cs[:,1:cs.shape[1]-k]; return out
def corr_beta(k):
    sx=win(R,k); sy=win(np.tile(Y,(N,1)),k); sxx=win(R*R,k); syy=win(np.tile(Y*Y,(N,1)),k); sxy=win(R*Y[None,:],k)
    cov=k*sxy-sx*sy; vx=k*sxx-sx**2; vy=k*syy-sy**2
    return np.clip(cov/np.sqrt(np.maximum(vx*vy,1e-12)),-1,1), cov/np.maximum(vy,1e-12)
corr60,beta60=corr_beta(60); corr120,beta120=corr_beta(120)
breadth200=np.nanmean(C>sma200,axis=0); breadth50=np.nanmean(C>sma50,axis=0); breadth20=np.nanmean(C>sma20,axis=0)
ext50=np.clip((C-sma50)/np.maximum(atr14,1e-9),-10,10)/5.0
ext21=np.clip((C-ema21)/np.maximum(atr14,1e-9),-10,10)
spy_tr=np.maximum(spy_h-spy_l,np.abs(spy_h-np.roll(spy_c,1)))
spy_atrpct=rolls(spy_tr,14)/spy_c
score=(rets/np.maximum(atrpct,1e-4))>(spy_ret/np.maximum(spy_atrpct,1e-4))[None,:]
vars126=roll(score.astype(float),126)
vol63=np.sqrt(roll(rets**2,63))
liq=dv20>=20e6; liq50=(dv50>=20e6)&(RAW>=5)
# group index (median member return compounded) + 200-slope rank, weekly-ish daily
group_slope_rank={}  # name -> array pct rank among industries
grp_idx={}
for name,ix in ind_idx.items():
    if name=="?" or len(ix)<5: continue
    med=np.nanmedian(rets[ix],axis=0); grp_idx[name]=np.nancumsum(np.nan_to_num(med))
slopes={}
for name,g in grp_idx.items():
    idxv=100*np.exp(g-np.nanmax(g)); s200=rolls(idxv,200)
    slopes[name]=np.roll(s200,-0)/np.maximum(np.roll(s200,21),1e-9)-1
slope_mat=np.array([slopes[n] for n in slopes]); slope_names=list(slopes)
slope_rank_mat=pd.DataFrame(slope_mat.T).rank(pct=True).values.T
for i,n in enumerate(slope_names): group_slope_rank[n]=slope_rank_mat[i]
def gslope(j,t):
    a=group_slope_rank.get(ticker_ind.get(tickers[j])); return float(a[t]) if a is not None and np.isfinite(a[t]) else np.nan
log("base arrays",round(time.time()-t0,1),"groups",len(grp_idx))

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
        except Exception as e: log("yf fail",tk,repr(e)[:160])
except Exception as e: log("yfinance failed",repr(e)[:300])
def ex(tk): return extra.get(tk,(np.full(T,np.nan),np.full(T,np.nan)))[0]
def exv(tk): return extra.get(tk,(np.full(T,np.nan),np.full(T,np.nan)))[1]
qqq_c=ex("QQQ"); qqq_v=exv("QQQ")
if not np.isfinite(qqq_c).sum():
    _,qqq_c,_,_,_,_,qqq_v=load("/content/bars/bars10y/QQQ.json")
logQQQ=np.log(qqq_c)

# ---------- market panel: round3 291 + leader-canary family ----------
F={}; DEFS={}
def add(name,arr,definition): F[name]=np.asarray(arr,float); DEFS[name]=definition
def rsi(s,k=14):
    d=np.diff(s,prepend=np.nan); up=rolls(np.maximum(d,0),k); dn=rolls(np.maximum(-d,0),k)
    return 100-100/(1+up/np.maximum(dn,1e-12))
def vol_ratios(prefix,vol):
    for a in (1,2,3,5,10):
        for b in (10,20,50,100):
            if a<b: add(f"{prefix}_vol_{a}d_{b}d",rolls(vol,a)/np.maximum(rolls(vol,b),1),f"mean vol {a}d/{b}d")
    for k in (3,5,10,20):
        v=rolls(vol,k); add(f"{prefix}_volroc{k}",v/np.maximum(np.roll(v,k),1)-1,f"{k}d mean vol ROC {k}d")
for nm,px,vol in [("spy",spy_c,spy_v),("qqq",qqq_c,qqq_v),("tqqq",ex("TQQQ"),exv("TQQQ")),("iwm",ex("IWM"),exv("IWM"))]:
    lp=np.log(px)
    for kk in (5,10,21,50,63,126,252): add(f"{nm}_ret{kk}",lp-np.roll(lp,kk),f"log ret {kk}d")
    for kk in (20,50,200): add(f"{nm}_vs_sma{kk}",px/rolls(px,kk)-1,f"price/SMA{kk}-1")
    add(f"{nm}_rsi14",rsi(px,14),"RSI14"); add(f"{nm}_rsi5",rsi(px,5),"RSI5")
    add(f"{nm}_dd252",px/rolls(px,252,"max")-1,"dd 252 hi"); add(f"{nm}_above_lo252",px/rolls(px,252,"min")-1,"above 252 lo")
    vol_ratios(nm,vol)
vix=ex("^VIX"); vix3m=ex("^VIX3M")
for nm,s in [("vix",vix),("vix3m",vix3m)]:
    add(nm,s,"level"); add(f"{nm}_log",np.log(s),"log")
    for kk in (5,10,21,63): add(f"{nm}_chg{kk}",s-np.roll(s,kk),f"chg {kk}d")
    for kk in (20,50,200): add(f"{nm}_vs_sma{kk}",s/rolls(s,kk)-1,f"/SMA{kk}-1")
    add(f"{nm}_pct252",pd.Series(s).rolling(252,min_periods=100).rank(pct=True).values,"252 pct")
add("vix_vix3m_ratio",vix/np.maximum(vix3m,1e-9),"VIX/VIX3M")
add("vix_vix3m_spread",vix-vix3m,"VIX-VIX3M"); add("vix_term_slope",(vix3m-vix)/np.maximum(vix,1e-9),"(VIX3M-VIX)/VIX")
for nm,b in [("breadth20",breadth20),("breadth50",breadth50),("breadth200",breadth200)]:
    add(nm,b,"frac close>SMA")
    for kk in (5,10,21,63): add(f"{nm}_chg{kk}",b-np.roll(b,kk),f"chg {kk}d")
    add(f"{nm}_vs_sma50",b-rolls(b,50),"level-50d mean")
adv=np.nanmean(rets>0,axis=0); add("adv_frac",adv,"frac up")
for kk in (5,10,21): add(f"adv_frac_ma{kk}",rolls(adv,kk),f"{kk}d mean adv")
nh=np.nanmean(C>=hi52*0.999,axis=0); nl=np.nanmean(C<=lo52*1.001,axis=0)
add("newhigh_frac",nh,"frac at 252hi"); add("newlow_frac",nl,"frac at 252lo")
add("nh_nl_diff",nh-nl,"nh-nl"); add("nh_nl_ratio",nh/np.maximum(nl,1e-4),"nh/nl")
upvol=np.nansum(np.where(rets>0,VOL,0),axis=0); dnvol=np.nansum(np.where(rets<0,VOL,0),axis=0)
add("up_down_vol_ratio",upvol/np.maximum(dnvol,1),"up/down vol")
for kk in (5,10,21): add(f"up_down_vol_ma{kk}",rolls(upvol/np.maximum(dnvol,1),kk),f"{kk}d up/down")
med_ret=np.nanmedian(rets,axis=0); add("median_ret",med_ret,"median ret")
for kk in (5,21): add(f"median_ret{kk}",rolls(med_ret,kk)*kk,f"sum median {kk}d")
disp=np.nanstd(rets,axis=0); add("dispersion",disp,"xs sd ret"); add("dispersion_vs50",disp/rolls(disp,50)-1,"disp vs50")
med_atr=np.nanmedian(atrpct,axis=0); add("median_atrpct",med_atr,"median ATR%")
add("median_atrpct_vs50",med_atr/rolls(med_atr,50)-1,"med ATR vs50")
for a,b,nm in [("HYG","LQD","hyg_lqd"),("HYG","IEF","hyg_ief"),("TLT","IEF","tlt_ief"),("IWM","SPYx","iwm_spy"),("QQQ","SPYx","qqq_spy"),("GLD","UUP","gld_uup"),("TQQQ","QQQ","tqqq_qqq")]:
    pa=ex(a); pb=spy_c if b=="SPYx" else ex(b); lr=np.log(pa/pb)
    add(f"{nm}_logratio",lr,f"log({a}/{b})")
    for kk in (21,63,126): add(f"{nm}_ret{kk}",lr-np.roll(lr,kk),f"logratio chg {kk}d")
tnx=ex("^TNX"); irx=ex("^IRX"); add("tnx",tnx,"10y"); add("tnx_chg21",tnx-np.roll(tnx,21),"10y chg21")
add("curve_10y_3m",tnx-irx,"10y-3m")
for nm,tk in [("vix9d","^VIX9D"),("vvix","^VVIX"),("skew","^SKEW")]:
    v=ex(tk); add(nm,v,"level"); add(f"{nm}_pct252",pd.Series(v).rolling(252,min_periods=100).rank(pct=True).values,"252 pct")
add("vix9d_vix_ratio",ex("^VIX9D")/np.maximum(vix,1e-9),"VIX9D/VIX")
add("vvix_vix_ratio",ex("^VVIX")/np.maximum(vix,1e-9),"VVIX/VIX")
for a,b,nm in [("RSP","SPYx","rsp_spy"),("SMH","QQQ","smh_qqq"),("ARKK","QQQ","arkk_qqq"),("FFTY","SPYx","ffty_spy"),("KRE","SPYx","kre_spy"),("XLY","XLP","xly_xlp"),("XLK","XLU","xlk_xlu"),("XBI","SPYx","xbi_spy"),("CPER","GLD","cper_gld"),("BTC-USD","QQQ","btc_qqq")]:
    pa=ex(a); pb=spy_c if b=="SPYx" else ex(b); lr=np.log(pa/pb)
    for kk in (10,21,63): add(f"{nm}_ret{kk}",lr-np.roll(lr,kk),f"logratio chg {kk}d")
sma5=roll(C,5); sma10=roll(C,10)
for nm,b in [("breadth5",np.nanmean(C>sma5,axis=0)),("breadth10",np.nanmean(C>sma10,axis=0))]:
    add(nm,b,"frac close>SMA"); add(f"{nm}_chg5",b-np.roll(b,5),"chg5")
add("breadth_slope_20_200",breadth20-breadth200,"b20-b200")
advdec=np.nanmean(rets>0,axis=0)-np.nanmean(rets<0,axis=0)
mcc=pd.Series(advdec).ewm(span=19,adjust=False).mean().values-pd.Series(advdec).ewm(span=39,adjust=False).mean().values
add("mcclellan_osc",mcc,"EMA19-39 advdec"); add("mcclellan_sum",np.nancumsum(mcc),"cumsum mcc")
up4=np.nanmean(rets>=0.04,axis=0); dn4=np.nanmean(rets<=-0.04,axis=0)
add("stockbee_4pct_ratio",rolls(up4,5)/np.maximum(rolls(dn4,5),1e-4),"up4/dn4 5d")
add("stockbee_4pct_net",up4-dn4,"up4-dn4")
add("deep_washout_pct",np.nanmean(C<0.90*roll(C,40),axis=0),"frac <0.9 SMA40")
add("spy_qqq_vol_ratio",spy_v/np.maximum(qqq_v,1),"SPY/QQQ vol")
add("tqqq_qqq_vol_ratio",exv("TQQQ")/np.maximum(qqq_v,1),"TQQQ/QQQ vol")
add("sqqq_tqqq_vol_ratio",exv("SQQQ")/np.maximum(exv("TQQQ"),1),"SQQQ/TQQQ vol")
# leader-canary family (ours)
lead_mask=rs_rating>=90
can_frac90=np.nanmean(lead_mask,axis=0)
can_lead_above50=np.nansum(lead_mask&(C>sma50),axis=0)/np.maximum(np.nansum(lead_mask,axis=0),1)
can_lead_above21=np.nansum(lead_mask&(C>ema21),axis=0)/np.maximum(np.nansum(lead_mask,axis=0),1)
can_lead_nh=np.nansum(lead_mask&(C>=hi52*0.999),axis=0)/np.maximum(np.nansum(lead_mask,axis=0),1)
can_med_rs_top=np.nanmedian(np.where(rs_rating>=80,rs_rating,np.nan),axis=0)
can_early_frac=np.nanmean((rs_rating>=70)&(rs_rating<90),axis=0)
# new leaders: crossing 90 today frac
cross90=np.zeros(T); 
for t in range(1,T): cross90[t]=np.nanmean((rs_rating[:,t]>=90)&(rs_rating[:,t-1]<90))
# leader break frac: RS90max126 & close<=0.85 hi52
rmax126=pd.DataFrame(rs_rating.T).rolling(126,min_periods=20).max().values.T
can_break_frac=np.nanmean((rmax126>=90)&(C<=0.85*hi52),axis=0)
# group slope dispersion / share groups slope rank>0.6
can_grp_disp=np.nanstd(slope_mat,axis=0); can_grp_strong=np.nanmean(slope_rank_mat>0.6,axis=0)
for nm,v,dfn in [("can_frac_rs90",can_frac90,"frac universe RS>=90"),("can_leader_above50",can_lead_above50,"RS90 frac above SMA50"),
 ("can_leader_above21",can_lead_above21,"RS90 frac above EMA21"),("can_leader_newhigh",can_lead_nh,"RS90 frac at 252hi"),
 ("can_med_rs80plus",can_med_rs_top,"median RS among RS>=80"),("can_frac_rs70_89",can_early_frac,"frac RS70-89"),
 ("can_cross90_frac",cross90,"frac crossing RS90 today"),("can_leader_break_frac",can_break_frac,"frac ex-RS90 15% below hi"),
 ("can_group_slope_disp",can_grp_disp,"sd industry 200-slope"),("can_group_strong_frac",can_grp_strong,"frac industries slope rank>0.6")]:
    add(nm,v,dfn)
    for kk in (5,21): add(f"{nm}_chg{kk}",v-np.roll(v,kk),f"chg {kk}d")
# washout switch state (repo early-leaders-hold, ours port on radar panel)
wash_min126=rolls(breadth200,126,"min"); qqq_sma200=rolls(qqq_c,200)
add("washout_min_breadth200_126",wash_min126,"min breadth200 last126")
add("washout_switch",((wash_min126<=0.35)&(qqq_c>qqq_sma200)).astype(float),"washout switch on (repo rule, radar panel)")
add("qqq_dd252",qqq_c/rolls(qqq_c,252,"max")-1,"QQQ dd252")
mkt=pd.DataFrame({"date":[str(d.date()) for d in dates]})
for kk,v in F.items(): mkt[kk]=v
for h in (5,20,60,126,252):
    mkt[f"fwd_spy{h}"]=np.roll(np.log(spy_c),-h)-np.log(spy_c)
    mkt[f"fwd_qqq{h}"]=np.roll(np.log(qqq_c),-h)-np.log(qqq_c)
mkt.iloc[:-252].to_csv("/content/market_daily4.csv.gz",index=False,compression="gzip")
json.dump(DEFS,open("/content/feature_defs4.json","w"),indent=1)
log("market features",len(F))

# ---------- managed trade accounting (exact) ----------
def exit_scan(j,e,entry,stop,atr,mode,maxd=120):
    """mode: 50sma/21ema/60d/120d/chand3 (3ATR chandelier on closes, ratchet)"""
    peak=entry
    for d in range(e+1,min(e+maxd+1,T)):
        if np.isfinite(L[j,d]) and L[j,d]<=stop:
            return stop,d,"stop"
        if mode=="chand3":
            peak=max(peak,C[j,d]); ch=peak-3*atr
            if C[j,d]<ch: return C[j,d],d,"chand"
        elif mode=="50sma" and np.isfinite(sma50[j,d]) and C[j,d]<sma50[j,d]: return C[j,d],d,"50sma"
        elif mode=="21ema" and np.isfinite(ema21[j,d]) and C[j,d]<ema21[j,d]: return C[j,d],d,"21ema"
    d=min(e+maxd,T-1); return C[j,d],d,"time"
def managed(j,e,entry=None,stop=None):
    atr=atr14[j,e]
    if entry is None: entry=C[j,e]
    if stop is None: stop=L[j,e]-0.1*atr
    risk=entry-stop
    if not np.isfinite(risk) or risk<=0 or not np.isfinite(atr) or atr<=0: return None
    out=dict(entry_px=float(entry),stop_px=float(stop),risk_atr=float(risk/atr),atrpct_e=float(atrpct[j,e]))
    exits={}
    for name,mode,maxd in [("r_50sma","50sma",120),("r_21ema","21ema",120),("r_60d","60d",60),("r_chand3","chand3",120),("r_120d","120d",120)]:
        xp,xd,why=exit_scan(j,e,entry,stop,atr,mode,maxd); exits[name]=(xp,xd)
        out[name]=float((xp-entry-0.04*atr)/risk); out[name+"_days"]=int(xd-e); out[name+"_exit_date"]=str(dates[xd].date())
    for h in (5,10,20,60):
        seg=slice(e+1,min(e+h+1,T))
        out[f"mae{h}_atr"]=float((np.nanmin(L[j,seg])-entry)/atr); out[f"mfe{h}_atr"]=float((np.nanmax(H[j,seg])-entry)/atr)
    out["mae5_r"]=float((np.nanmin(L[j,e+1:e+6])-entry)/risk); out["mfe5_r"]=float((np.nanmax(H[j,e+1:e+6])-entry)/risk)
    out["green_d1"]=float(C[j,e+1]>entry) if e+1<T else np.nan
    out["squat3"]=float(np.nanmin(L[j,e+1:e+4])<L[j,e]); out["squat5"]=float(np.nanmin(L[j,e+1:e+6])<L[j,e])
    # ATR barrier races 20d (both-touch counts stop, harness choice)
    for up,dn in [(1,1),(2,1),(3,1),(2,1.5),(3,1.5)]:
        res=0
        for d in range(e+1,min(e+21,T)):
            if L[j,d]<=entry-dn*atr: res=-1; break
            if H[j,d]>=entry+up*atr: res=1; break
        out[f"race_{up}_{dn}"]=float(res)
    for mult in (1,2,5,10):
        hit=None
        for d in range(e+1,min(e+121,T)):
            if np.isfinite(L[j,d]) and L[j,d]<=stop: break
            if H[j,d]>=entry+mult*risk: hit=d-e; break
        out[f"days_to_{mult}r"]=float(hit) if hit is not None else np.nan
        out[f"hit_{mult}r"]=float(hit is not None)
    rev=np.nan
    if np.isfinite(out["days_to_1r"]):
        d0=e+int(out["days_to_1r"]); seg=L[j,d0+1:min(e+61,T)]
        rev=float(np.nanmin(seg)<=entry) if len(seg) and np.isfinite(seg).any() else np.nan
    out["revisit_entry_after_1r"]=rev
    # exact remaining-R at +2R/+5R first high touch (touch px = entry+mult*risk)
    for mult in (2,5):
        pre=f"mid{mult}"
        out[pre+"_touch_day"]=np.nan; out[pre+"_remain_50"]=np.nan; out[pre+"_remain_chand"]=np.nan
        out[pre+"_remain_21"]=np.nan; out[pre+"_add_r"]=np.nan; out[pre+"_giveback_50"]=np.nan
        if np.isfinite(out[f"days_to_{mult}r"]):
            d=e+int(out[f"days_to_{mult}r"]); touch=entry+mult*risk
            out[pre+"_touch_day"]=float(d-e)
            for nm,key in [("r_50sma","remain_50"),("r_chand3","remain_chand"),("r_21ema","remain_21")]:
                xp,xd=exits[nm]
                # if exit before/at touch day, remaining from touch is not realised; still record exact arithmetic, flag via days
                out[pre+"_"+key]=float((xp-touch)/risk)
            out[pre+"_giveback_50"]=float(mult-out[pre+"_remain_50"])
            out[pre+"_remain_close_50"]=float((exits["r_50sma"][0]-C[j,d])/risk)
            out[pre+"_open_r_touch_close"]=float((C[j,d]-entry)/risk)
            # add-on trade at touch-day close, own owner stop, 50sma exit, R in add-risk units
            am=managed_add(j,d)
            out[pre+"_add_r"]=am
    # day2/day3 price progress + cut/add accounting
    for dd in (2,3):
        pre=f"d{dd}"
        if e+dd<T:
            out[pre+"_prog_r"]=float((C[j,e+dd]-entry)/risk)
            out[pre+"_prog_atr"]=float((C[j,e+dd]-entry)/atr)
            out[pre+"_mae_r"]=float((np.nanmin(L[j,e+1:e+dd+1])-entry)/risk)
            out[pre+"_mfe_r"]=float((np.nanmax(H[j,e+1:e+dd+1])-entry)/risk)
            out[pre+"_greens"]=float(np.sum(np.diff(C[j,e:e+dd+1])>0))
            out[pre+"_squat"]=float(np.nanmin(L[j,e+1:e+dd+1])<L[j,e])
            out[pre+"_above_entry"]=float(C[j,e+dd]>entry)
            out[pre+"_stopped"]=float(np.nanmin(L[j,e+1:e+dd+1])<=stop)
            out[pre+"_cut_r"]=float((C[j,e+dd]-entry-0.04*atr)/risk)  # cut at d close (if not stopped)
            out[pre+"_hold_minus_cut"]=float(out["r_50sma"]-out[pre+"_cut_r"])
            out[pre+"_add_r"]=managed_add(j,e+dd)
    for h in (20,60,126,252):
        if e+h<T:
            out[f"fwd_excess{h}"]=float((logC[j,e+h]-logC[j,e])-(logSPY[e+h]-logSPY[e]))
            out[f"fwd_excess_qqq{h}"]=float((logC[j,e+h]-logC[j,e])-(logQQQ[e+h]-logQQQ[e]))
            indn=ticker_ind.get(tickers[j])
            out[f"fwd_excess_ind{h}"]=float((logC[j,e+h]-logC[j,e])-(ind_logrs[indn][e+h]-ind_logrs[indn][e])) if indn in ind_logrs else np.nan
            b=beta120[j,e]
            out[f"fwd_beta_adj{h}"]=float((logC[j,e+h]-logC[j,e])-b*(logSPY[e+h]-logSPY[e])) if np.isfinite(b) else np.nan
        else:
            out[f"fwd_excess{h}"]=np.nan; out[f"fwd_excess_qqq{h}"]=np.nan; out[f"fwd_excess_ind{h}"]=np.nan; out[f"fwd_beta_adj{h}"]=np.nan
    return out
def managed_add(j,e):
    """add-on at close e, owner stop, 50sma exit; R units of add risk. No recursion into day/mid fields."""
    atr=atr14[j,e]; entry=C[j,e]; stop=L[j,e]-0.1*atr; risk=entry-stop
    if not np.isfinite(risk) or risk<=0: return np.nan
    xp,xd,why=exit_scan(j,e,entry,stop,atr,"50sma",120)
    return float((xp-entry-0.04*atr)/risk)

# ---------- setups ----------
setups=[]  # dict setup,j,origin,entry,entry_px(optional),stop(optional),extra
def add_setup(setup,j,origin,entry,entry_px=None,stop=None,**extra):
    setups.append(dict(setup=setup,j=j,origin=origin,entry=entry,entry_px=entry_px,stop=stop,extra=extra))
# 1a leader breaks depths 10/15/20 repo-approx: qualifying high RS>=90 at 252 closing high,
# break within 126 of peak close since, one per depth per qualifying run; E5 U&R + E6 pdh entries
for depth in (0.10,0.15,0.20):
    for j in range(N):
        i=300; peak=None; peak_i=None; armed=False
        while i<T-70:
            if liq50[j,i] and np.isfinite(C[j,i]) and rs_rating[j,i]>=90 and C[j,i]>=hi52[j,i]*0.999:
                peak=C[j,i]; peak_i=i; armed=True; i+=1; continue
            if armed and peak is not None:
                if C[j,i]>peak: peak=C[j,i]; peak_i=i
                if i-peak_i>126: armed=False; peak=None; i+=1; continue
                if np.isfinite(C[j,i]) and C[j,i]<=(1-depth)*peak:
                    br=i; armed=False
                    greens=dict(g1=float(C[j,br]>1.10*sma200[j,br]),g2=float(np.exp(logC[j,br]-logC[j,br-126])-1>=0.30),
                                g3=float(VOL[j,br]<2*vol50[j,br]),g4=float(peer_rating[j,br]>=75))
                    greens["greens"]=sum(greens.values()); greens["depth"]=depth; greens["break_vol_ratio"]=float(VOL[j,br]/vol50[j,br])
                    # E5
                    for e in range(br+1,min(br+41,T-65)):
                        if np.isfinite(C[j,e]) and L[j,e]<L[j,e-1] and C[j,e]>L[j,e-1]:
                            add_setup(f"leader{int(depth*100)}_e5ur",j,br,e,**greens); break
                    # E6 pdh fill max(open, prior high), stop entry-day low-0.1ATR (repo: a little optimistic) + prior-low stop variant recorded via stop_px alt in extra
                    for e in range(br+1,min(br+41,T-65)):
                        if np.isfinite(H[j,e]) and H[j,e]>H[j,e-1]:
                            fill=max(O[j,e],H[j,e-1]) if np.isfinite(O[j,e]) else H[j,e-1]
                            add_setup(f"leader{int(depth*100)}_e6pdh",j,br,e,entry_px=float(fill),**greens); break
                    i=br+40; continue
            i+=1
    log(f"leader depth {depth}",sum(1 for s in setups if s["setup"].startswith(f"leader{int(depth*100)}")))
# 1b round3 setups with depth covariates (defs ours, as round3)
def scan(name,cond,cooldown,cap=9000):
    got=[]
    for j in range(N):
        i=560; last=-999
        while i<T-70:
            if i-last>cooldown and liq[j,i] and cond(j,i): got.append((name,j,i,i)); last=i
            i+=1
    if len(got)>cap:
        step=len(got)/cap; got=[got[int(x*step)] for x in range(cap)]
    for nm,j,o,e in got: add_setup(nm,j,o,e)
    log(name,len(got))
scan("ema21_ur",lambda j,i: rs_rating[j,i]>=80 and L[j,i]<ema21[j,i-1] and C[j,i]>ema21[j,i] and C[j,i-1]>ema21[j,i-1],20,cap=5000)
scan("breakout52",lambda j,i: rs_rating[j,i]>=80 and C[j,i]>hi52[j,i-1] and C[j,i-1]<=hi52[j,i-2],60,cap=5000)
scan("ma_tag21",lambda j,i: rs_rating[j,i]>=80 and abs(L[j,i]-ema21[j,i])<=0.25*atr14[j,i] and C[j,i]>ema21[j,i] and np.nanmean(C[j,i-20:i]>ema21[j,i-20:i])>=0.8,20,cap=5000)
scan("pdh_rs90",lambda j,i: rs_rating[j,i]>=90 and H[j,i]>H[j,i-1] and C[j,i-1]<=H[j,i-2] if i>=2 else False,20,cap=4000)
# 1c rested leg repo-approx label, entries uar/pdh/open next day
hi40=roll(C,40,"max"); lo40=roll(C,40,"min")
spike40=roll(np.maximum(rets,0),40,"max")/np.maximum(np.log(hi40/lo40),1e-9)
# top20 RS among liquid each day (approx gate)
top20=np.zeros((N,T),bool)
for t in range(560,T):
    v=np.where(liq[:,t],rs_rating[:,t],-np.inf); ix=np.argsort(-v)[:20]; top20[ix,t]=True
rested_labels=[]
for j in range(N):
    last=-999
    for i in range(560,T-130):
        if i-last<=40: continue
        if not top20[j,i]: continue
        if hi40[j,i]/max(lo40[j,i],1e-9)<1.9: continue
        # >=3 sessions since 10d high (close)
        if np.nanargmax(C[j,i-9:i+1])>6: continue
        if not (spike40[j,i]<0.6): continue
        rested_labels.append((j,i)); last=i
log("rested labels",len(rested_labels))
for j,i in rested_labels:
    e=i+1
    if e<T-65:
        add_setup("rested_open",j,i,e,entry_px=float(O[j,e]) if np.isfinite(O[j,e]) else None,stop=float(L[j,i]-0.1*atr14[j,i]))
        for ee in range(i+1,min(i+21,T-65)):
            if L[j,ee]<L[j,ee-1] and C[j,ee]>L[j,ee-1]:
                add_setup("rested_uar",j,i,ee); break
        for ee in range(i+1,min(i+21,T-65)):
            if H[j,ee]>H[j,ee-1]:
                fill=max(O[j,ee],H[j,ee-1]) if np.isfinite(O[j,ee]) else H[j,ee-1]
                add_setup("rested_pdh",j,i,ee,entry_px=float(fill),stop=float(L[j,ee-1]-0.1*atr14[j,ee])); break
# 1d early-leader 6 points repo-exact inputs; weekly scan, cooldown 20/ticker; entries pdh/close/urc
def early_points(j,i):
    pts=0; parts={}
    parts["p_rs70"]=float(rs_rating[j,i]>=70); parts["p_vol"]=float(vol63[j,i]>=0.0249)
    parts["p_offlow"]=float(C[j,i]>=1.609*lo52[j,i])
    rsline=C[j,i]/spy_c[i]; rsline_hi=np.nanmax(C[j,i-251:i+1]/spy_c[i-251:i+1])
    parts["p_rsline_far"]=float(rsline<=0.803*rsline_hi)
    parts["p_rs_rise"]=float(rs_rating[j,i]-np.nanmin(rs_rating[j,i-62:i+1])>=36)
    parts["p_peers"]=float(peers90[j,i]>=3)
    return sum(parts.values()),parts
early_rows=[]
for j in range(N):
    last=-999
    for i in range(560,T-260,5):
        if i-last<=20: continue
        if not liq50[j,i]: continue
        if not (40<=rs_rating[j,i]<=89): continue
        if np.nanmax(rs_rating[j,i-62:i+1])>=90: continue
        pts,parts=early_points(j,i)
        if pts>=3:
            early_rows.append((j,i,pts,parts)); 
            if pts>=4: last=i
log("early pool rows pts>=3",len(early_rows),"pts>=5",sum(1 for r in early_rows if r[2]>=5),"pts4",sum(1 for r in early_rows if r[2]==4))
# cap pts3 control sample stride
p3=[r for r in early_rows if r[2]==3]; p45=[r for r in early_rows if r[2]>=4]
if len(p3)>4000:
    step=len(p3)/4000; p3=[p3[int(x*step)] for x in range(4000)]
early_sel=p45+p3
for j,i,pts,parts in early_sel:
    exd=dict(points=float(pts),**parts)
    if pts>=5: add_setup(f"early{pts}_close",j,i,i,**exd)
    for ee in range(i+1,min(i+21,T-65)):
        if H[j,ee]>H[j,ee-1]:
            fill=max(O[j,ee],H[j,ee-1]) if np.isfinite(O[j,ee]) else H[j,ee-1]
            add_setup(f"early{pts}_pdh",j,i,ee,entry_px=float(fill),**exd); break
    if pts>=5:
        for ee in range(i+1,min(i+21,T-65)):
            if L[j,ee]<L[j,ee-1] and C[j,ee]>L[j,ee-1]:
                add_setup(f"early{pts}_urc",j,i,ee,**exd); break
# early pool emergence outcomes file (all pts>=3 weekly, no entry needed)
pool=[]
for j,i,pts,parts in early_rows:
    pool.append(dict(ticker=tickers[j],industry=ticker_ind.get(tickers[j]),origin=str(dates[i].date()),year=int(dates[i].year),
        points=pts,rs_rating=float(rs_rating[j,i]),peer_rs=float(peer_rating[j,i]),group_slope_rank=gslope(j,i),
        cross90_63=float(np.nanmax(rs_rating[j,i+1:i+64])>=90) if i+64<T else np.nan,
        days_to_90=float(next((d for d in range(1,253) if i+d<T and rs_rating[j,i+d]>=90),np.nan)),
        double_252=float(np.nanmax(C[j,i+1:i+253])>=2*C[j,i]) if i+253<T else np.nan,
        fwd_excess63=float((logC[j,i+63]-logC[j,i])-(logSPY[i+63]-logSPY[i])) if i+63<T else np.nan,
        fwd_excess126=float((logC[j,i+126]-logC[j,i])-(logSPY[i+126]-logSPY[i])) if i+126<T else np.nan,
        fwd_excess252=float((logC[j,i+252]-logC[j,i])-(logSPY[i+252]-logSPY[i])) if i+252<T else np.nan,
        rs_63=float(rs_rating[j,i+63]) if i+63<T else np.nan, **parts))
pd.DataFrame(pool).to_csv("/content/early_pool.csv.gz",index=False,compression="gzip")
log("early pool saved",len(pool))
# group emergence rows monthly
grp_rows=[]
monthly=[i for i in range(560,T-130) if dates[i]>=pd.Timestamp("2020-01-01") and (i-560)%21==0]
for name,g in grp_idx.items():
    for oi in monthly:
        grp_rows.append(dict(industry=name,origin=str(dates[oi].date()),year=int(dates[oi].year),
            slope_rank=float(group_slope_rank[name][oi]) if name in group_slope_rank else np.nan,
            trail63=float(g[oi]-g[oi-63]-(logSPY[oi]-logSPY[oi-63])),
            fwd_excess63=float(g[oi+63]-g[oi]-(logSPY[oi+63]-logSPY[oi])) if oi+63<T else np.nan,
            fwd_excess126=float(g[oi+126]-g[oi]-(logSPY[oi+126]-logSPY[oi])) if oi+126<T else np.nan))
pd.DataFrame(grp_rows).to_csv("/content/groups4.csv.gz",index=False,compression="gzip")
log("group rows",len(grp_rows))

rows=[]; jobs=[]
def add_job(kind,key,arr,horizon=20):
    arr=np.asarray(arr,float)
    if arr.shape[-1]<32 or not np.all(np.isfinite(arr)): return False
    jobs.append(dict(kind=kind,key=str(key),arr=arr,horizon=horizon,base=float(arr[0,-1] if arr.ndim==2 else arr[-1])))
    return True
ticker_to_j={tk:i for i,tk in enumerate(tickers)}
date_to_i={str(d.date()):i for i,d in enumerate(dates)}
for si,s in enumerate(setups):
    j=s["j"]; e=s["entry"]; o=s["origin"]
    m=managed(j,e,entry=s["entry_px"],stop=s["stop"])
    if m is None: continue
    peers=[x for x in ind_idx.get(ticker_ind.get(tickers[j]),[]) if x!=j]
    row=dict(sid=si,setup=s["setup"],ticker=tickers[j],industry=ticker_ind.get(tickers[j]),
        origin_date=str(dates[o].date()),entry_date=str(dates[e].date()),year=int(dates[e].year),
        rs_rating=float(rs_rating[j,e]),rs126=float(logRS[j,e]-logRS[j,e-126]),rs21=float(logRS[j,e]-logRS[j,e-21]),
        corr60=float(corr60[j,e]),beta60=float(beta60[j,e]),beta120=float(beta120[j,e]),
        peer_rs=float(peer_rating[j,e]),peers90=float(peers90[j,e]),
        ind_first=float(rs_rating[j,e]>=np.nanmax(rs_rating[peers+[j],e])) if peers else np.nan,
        breadth200=float(breadth200[e]),breadth50=float(breadth50[e]),
        off_high=float(C[j,e]/hi52[j,e]-1),off_low=float(C[j,e]/lo52[j,e]-1),
        ext21_atr=float(ext21[j,e]),ext50_atr=float((C[j,e]-sma50[j,e])/atr14[j,e]),
        above200_pct=float(C[j,e]/sma200[j,e]-1),ret126=float(np.exp(logC[j,e]-logC[j,e-126])-1),
        vol_ratio=float(VOL[j,e]/vol50[j,e]),vol63=float(vol63[j,e]),vars126=float(vars126[j,e]),
        group_slope_rank=gslope(j,e),washout_switch=float(F["washout_switch"][e]),
        bottom_ctx=float(breadth200[e]),vix=float(vix[e]) if np.isfinite(vix[e]) else np.nan)
    row.update(s["extra"]); row.update(m); rows.append(row)
log("setup rows",len(rows),pd.Series([r["setup"] for r in rows]).value_counts().to_dict())
pd.DataFrame(rows).to_csv("/content/setups4.csv.gz",index=False,compression="gzip")
row_by_sid={r["sid"]:r for r in rows}
# entry jobs: logrs256 all; logatr128 all; relvol128 leader/early/rested/pdh
for r in rows:
    j=ticker_to_j[r["ticker"]]; e=date_to_i[r["entry_date"]]
    if e>=520:
        sn=r["setup"]
        if sn.endswith("_e5ur") or sn in ("breakout52","ema21_ur","ma_tag21") or sn.startswith("rested") or (sn.startswith("early") and sn.endswith("_pdh")):
            if not (sn.startswith("early3") and r["sid"]%2):  # early3 half sample
                add_job("logrs256",r["sid"],logRS[j,e-255:e+1])
        if sn.startswith(("leader15","early5","early6","rested")):
            add_job("logatr128",r["sid"],logatr[j,e-127:e+1])
            add_job("relvol128",r["sid"],relvol[j,e-127:e+1])
            add_job("rating128",r["sid"],rs_rating[j,e-127:e+1]/100.0)
log("entry jobs",len(jobs))
# day2/3 jobs: leader15 e5 + early5/6 pdh + ema/breakout/ma sample stride
d23=[r for r in rows if r["setup"] in ("leader15_e5ur",) or r["setup"].startswith(("early5","early6"))]
for nm in ("ema21_ur","breakout52","ma_tag21"):
    sub=[r for r in rows if r["setup"]==nm]; d23+=sub[::9]
for r in d23:
    j=ticker_to_j[r["ticker"]]; e=date_to_i[r["entry_date"]]
    for dd in (2,3):
        if e+dd+65<T: add_job(f"logrs256_d{dd}",r["sid"],logRS[j,e+dd-255:e+dd+1])
log("after d23 jobs",len(jobs))
# mid-trade jobs at touch day (leader15, early pdh, breakout, rested)
mid=[r for r in rows if r["setup"] in ("leader15_e5ur",) or r["setup"].startswith(("early5","early6","rested"))]
for r in mid:
    j=ticker_to_j[r["ticker"]]; e=date_to_i[r["entry_date"]]
    for mult in (2,5):
        td=r.get(f"mid{mult}_touch_day")
        if td is not None and np.isfinite(td):
            d=e+int(td)
            add_job(f"mid{mult}r_logrs256",r["sid"],logRS[j,d-255:d+1])
            add_job(f"mid{mult}r_logatr128",r["sid"],logatr[j,d-127:d+1])
log("after mid jobs",len(jobs))
# channel pairs / green rows / leader-health (leader15 subset every 3rd, cap 1800)
def series_pack(j,oi):
    return dict(logrs=logRS[j,oi-127:oi+1],rating=rs_rating[j,oi-127:oi+1]/100,corr60=corr60[j,oi-127:oi+1],
        ext50=ext50[j,oi-127:oi+1],relvol=relvol[j,oi-127:oi+1],breadth200=breadth200[oi-127:oi+1],
        peer=peer_rating[j,oi-127:oi+1]/100,vars126=vars126[j,oi-127:oi+1],beta60=beta60[j,oi-127:oi+1],
        g_above200=C[j,oi-127:oi+1]/sma200[j,oi-127:oi+1]-1,
        g_ret126=np.array([np.exp(logC[j,t]-logC[j,t-126])-1 if t>=126 else np.nan for t in range(oi-127,oi+1)]),
        g_volratio=VOL[j,oi-127:oi+1]/np.maximum(vol50[j,oi-127:oi+1],1),
        health=( (C[j,oi-127:oi+1]>1.10*sma200[j,oi-127:oi+1]).astype(float)
                +np.array([float(np.exp(logC[j,t]-logC[j,t-126])-1>=0.30) if t>=126 else 0 for t in range(oi-127,oi+1)])
                +(VOL[j,oi-127:oi+1]<2*vol50[j,oi-127:oi+1]).astype(float)
                +(peer_rating[j,oi-127:oi+1]>=75).astype(float))/4.0)
lead15=[r for r in rows if r["setup"]=="leader15_e5ur"]
for r in lead15[::3][:1800]:
    j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]; P=series_pack(j,oi)
    combos=dict(pair_rating=["logrs","rating"],pair_corr=["logrs","corr60"],pair_ext=["logrs","ext50"],
        pair_peer=["logrs","peer"],pair_beta=["logrs","beta60"],pair_health=["logrs","health"],
        green_stack=["logrs","g_above200","g_ret126","g_volratio","peer"],
        full8=["logrs","rating","corr60","ext50","relvol","breadth200","peer","vars126"],
        health_only=["health"],logrs128=["logrs"])
    for nm,chans in combos.items():
        add_job(nm,r["sid"],np.stack([P[c] for c in chans]) if len(chans)>1 else P[chans[0]])
log("after channel jobs",len(jobs))
# early emergence jobs: pool pts>=4 sample + pts3 sample; rating horizon60, logrs, points-proxy (rating+peer+vol63 stack)
pool_df=pd.DataFrame(pool)
sel=pd.concat([pool_df[pool_df.points>=4].iloc[::2],pool_df[pool_df.points==3].iloc[::6]]) if len(pool_df) else pool_df
for _,r in sel.iterrows():
    j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["origin"]]; key=f"{r['origin']}|{r['ticker']}"
    add_job("early_rating256_h60",key,rs_rating[j,oi-255:oi+1]/100.0,horizon=60)
    add_job("early_logrs256",key,logRS[j,oi-255:oi+1])
    add_job("early_stack128",key,np.stack([logRS[j,oi-127:oi+1],rs_rating[j,oi-127:oi+1]/100,
        peer_rating[j,oi-127:oi+1]/100,vol63[j,oi-127:oi+1]*10]))
log("after early emergence jobs",len(jobs),"sel",len(sel))
# group emergence jobs monthly
for name,g in grp_idx.items():
    glr=g-logSPY
    for oi in monthly:
        key=f"{dates[oi].date()}|{name}"
        add_job("group_logrs256",key,glr[oi-255:oi+1])
        if name in group_slope_rank: add_job("group_slope128",key,group_slope_rank[name][oi-127:oi+1])
log("after group jobs",len(jobs))
# market family stacks + canary weekly
weekly=[i for i in range(560,T-65,5) if dates[i]>=pd.Timestamp("2020-01-01")]
fam={'bottom':[breadth200,breadth50,np.log(np.maximum(vix,1e-9)),F["newlow_frac"]],
         'top':[breadth200,F["spy_vs_sma200"],F["newhigh_frac"],np.log(np.maximum(vix,1e-9))],
         'canary':[can_frac90,can_lead_above50,can_lead_above21,can_break_frac],
         'volterm':[np.log(np.maximum(vix,1e-9)),vix/np.maximum(vix3m,1e-9),ex("^VIX9D")/np.maximum(vix,1e-9)],
         'credit':[np.log(ex("HYG")/ex("LQD")),np.log(ex("TLT")/ex("IEF")),np.log(ex("IWM")/spy_c)],
         'volume':[np.log(np.maximum(spy_v,1)/np.maximum(rolls(spy_v,50),1)),
                 np.log(np.maximum(exv("TQQQ"),1)/np.maximum(qqq_v,1)),F["up_down_vol_ratio"]]}
uni={'breadth200':breadth200,'breadth50':breadth50,'vix_log':np.log(np.maximum(vix,1e-9)),
         'vix_ratio':vix/np.maximum(vix3m,1e-9),'can_frac90':can_frac90,'can_lead_above50':can_lead_above50,
         'can_break':can_break_frac,'nh_nl':nh-nl,'median_atr':med_atr,'bottom_wash':F["washout_min_breadth200_126"]}
for oi in weekly:
    for nm,s in uni.items(): add_job(f"mkt_{nm}",str(dates[oi].date()),s[oi-255:oi+1])
    for nm,chans in fam.items():
        arr=np.stack([c[oi-127:oi+1] for c in chans])
        if np.all(np.isfinite(arr)): add_job(f"mkt_fam_{nm}",str(dates[oi].date()),arr)
log("after market jobs",len(jobs))
# surprise v2 monthly top150: logrs+logatr+relvol+rating
mo=[];last=None
for i in range(560,T-130):
    if dates[i]<pd.Timestamp("2020-01-01"): continue
    if last is None or i-last>=42: mo.append(i); last=i
surp=[]
for oi in mo:
    ok=np.isfinite(dv20[:,oi])&np.all(np.isfinite(logC[:,oi-255:oi+1]),axis=1)
    cand=np.where(ok)[0]; selx=cand[np.argsort(-dv20[cand,oi])[:150]]
    for j in selx:
        key=f"{dates[oi].date()}|{tickers[j]}"
        surp.append(dict(origin=str(dates[oi].date()),ticker=tickers[j],industry=ticker_ind.get(tickers[j]),
            actual_rs20=float(logRS[j,oi+20]-logRS[j,oi]),actual_atr20=float(logatr[j,oi+20]-logatr[j,oi]),
            fwd_excess_21_60=float((logC[j,oi+60]-logC[j,oi+20])-(logSPY[oi+60]-logSPY[oi+20])),
            fwd_excess_21_126=float((logC[j,oi+126]-logC[j,oi+20])-(logSPY[oi+126]-logSPY[oi+20])) if oi+126<T else np.nan,
            rs_rating=float(rs_rating[j,oi])))
        add_job("surprise_logrs256",key,logRS[j,oi-255:oi+1])
        add_job("surprise_logatr128",key,logatr[j,oi-127:oi+1])
        add_job("surprise_relvol128",key,relvol[j,oi-127:oi+1])
pd.DataFrame(surp).to_csv("/content/surprise4.csv.gz",index=False,compression="gzip")
log("surprise rows",len(surp),"jobs",len(jobs))
# tonight candidates: early pool latest weekly + recent setups + leader canary state
tonight=[]
last_i=T-1
cand=[j for j in range(N) if liq50[j,last_i] and np.isfinite(rs_rating[j,last_i]) and rs_rating[j,last_i]>=70]
cand=sorted(cand,key=lambda j:-rs_rating[j,last_i])[:300]
for j in cand:
    pts,parts=(early_points(j,last_i) if 40<=rs_rating[j,last_i]<=89 else (np.nan,{}))
    tonight.append(dict(ticker=tickers[j],industry=ticker_ind.get(tickers[j]),date=str(dates[last_i].date()),
        rs_rating=float(rs_rating[j,last_i]),points=pts,peer_rs=float(peer_rating[j,last_i]),
        group_slope_rank=gslope(j,last_i),off_high=float(C[j,last_i]/hi52[j,last_i]-1),
        atrpct=float(atrpct[j,last_i]),close=float(C[j,last_i])))
    add_job("tonight_logrs256",tickers[j],logRS[j,last_i-255:last_i+1])
    add_job("tonight_logatr128",tickers[j],logatr[j,last_i-127:last_i+1])
    add_job("tonight_rating256_h60",tickers[j],rs_rating[j,last_i-255:last_i+1]/100.0,horizon=60)
pd.DataFrame(tonight).to_csv("/content/tonight4.csv",index=False)
log("tonight",len(tonight),"total jobs",len(jobs))

# ---------- model ----------
from timesfm3 import TimesFM3Evaluator, ModelConfig
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=64,device="cuda"))
log("model loaded",round(time.time()-t0,1))
probe={}
try:
    probe["forecaster_attrs"]=[a for a in dir(fc) if not a.startswith("_")][:60]
    inner=getattr(fc,"model",None)
    probe["inner_type"]=type(inner).__name__ if inner is not None else None
    if inner is not None:
        probe["inner_children"]=[n for n,_ in inner.named_children()][:40]
        probe["param_count"]=int(sum(p.numel() for p in inner.parameters()))
        probe["param_shapes_top"]=[(n,list(p.shape)) for n,p in list(inner.named_parameters())[:15]]
    log("probe",json.dumps(probe)[:1200])
except Exception as e:
    probe["error"]=repr(e)[:500]; log("probe fail",probe["error"])
out_rows=[]
def emit(kind,key,q,base,horizon):
    # q: [horizon,9]
    def at(step,col): return float(q[min(step,horizon)-1,col]-base)
    out_rows.append(dict(kind=kind,key=key,horizon=horizon,fc5=at(5,4),fc10=at(10,4),fc20=at(20,4),
        fc60=at(60,4) if horizon>=60 else np.nan,
        q10_20=at(20,0),q90_20=at(20,8),width20=float(q[min(20,horizon)-1,8]-q[min(20,horizon)-1,0]),
        skew20=float((q[min(20,horizon)-1,8]-q[min(20,horizon)-1,4])-(q[min(20,horizon)-1,4]-q[min(20,horizon)-1,0])),
        q10_60=at(60,0) if horizon>=60 else np.nan,q90_60=at(60,8) if horizon>=60 else np.nan,
        width60=float(q[59,8]-q[59,0]) if horizon>=60 else np.nan,
        early_min_q50=float(np.min(q[:5,4]-base)),early_min_q10=float(np.min(q[:5,0]-base)),
        early_max_q50=float(np.max(q[:5,4]-base))))
def run_jobs(joblist,label):
    for horizon in sorted(set(j["horizon"] for j in joblist)):
        sub0=[j for j in joblist if j["horizon"]==horizon]
        for mv in (False,True):
            sub=[j for j in sub0 if (j["arr"].ndim==2)==mv]
            for ctx in sorted(set(j["arr"].shape[-1] for j in sub)):
                for nch in sorted(set(j["arr"].shape[0] if mv else 1 for j in sub if j["arr"].shape[-1]==ctx)):
                    s2=[j for j in sub if j["arr"].shape[-1]==ctx and (j["arr"].shape[0] if mv else 1)==nch]
                    if not s2: continue
                    tt=time.time()
                    outs=list(fc.predict_batch([j["arr"].astype(np.float32) for j in s2],horizon=horizon,
                                               return_quantiles=True,make_positive=False))
                    log(label,"h",horizon,"mv",mv,"ctx",ctx,"ch",nch,"n",len(s2),"s",round(time.time()-tt,1))
                    for job,o in zip(s2,outs):
                        q=np.asarray(o.quantiles,float)
                        if q.ndim==3: q=q[0]
                        emit(job["kind"],job["key"],q,job["base"],horizon)
run_jobs(jobs,"main")
pd.DataFrame(out_rows).to_csv("/content/forecasts4.csv.gz",index=False,compression="gzip")
log("main forecasts",len(out_rows),"elapsed",round(time.time()-t0,1))

# counterfactual scenario shapes x setups (past-future SPY covariate)
cf_log=[]
try:
    subsets=[]
    subsets+= [("leader",r) for r in lead15[::4][:1200]]
    subsets+= [("early",r) for r in rows if r["setup"].startswith(("early5","early6")) and r["setup"].endswith("_pdh")][::3][:800]
    subsets+= [("ema",r) for r in rows if r["setup"]=="ema21_ur"][::9][:600]
    subsets+= [("breakout",r) for r in rows if r["setup"]=="breakout52"][::9][:600]
    t20=np.arange(1,21)/20.0
    scen=dict(calm=np.zeros(20),up5=0.05*t20,down10=-0.10*t20,meltup10=0.10*t20,
              grind_down=-0.005*np.arange(1,21),
              v_recovery=np.where(np.arange(1,21)<=5,-0.08*np.arange(1,21)/5,-0.08+0.10*(np.arange(1,21)-5)/15),
              chop=0.02*np.sin(2*np.pi*np.arange(1,21)/10))
    for sname,drift in scen.items():
        ctxs=[];covs=[];keys=[]
        for grp,r in subsets:
            j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
            ctx=logRS[j,oi-127:oi+1]; fut=logSPY[oi]+drift
            cov=np.concatenate([logSPY[oi-127:oi+1],fut])[None,:]
            if np.all(np.isfinite(ctx)) and np.all(np.isfinite(cov)):
                ctxs.append(ctx.astype(np.float32));covs.append(cov.astype(np.float32));keys.append((grp,r["sid"]))
        outs=list(fc.predict_batch(contexts=ctxs,horizon=20,past_future_covariates=covs,
                                   return_quantiles=True,make_positive=False))
        for (grp,sid),o,ctx in zip(keys,outs,ctxs):
            q=np.asarray(o.quantiles,float)
            if q.ndim==3: q=q[0]
            emit(f"cf_{grp}_{sname}",str(sid),q,float(ctx[-1]),20)
        cf_log.append(f"{sname} n={len(keys)}"); log("cf",sname,len(keys))
except Exception as e:
    cf_log.append("failed "+repr(e)[:500]); log("cf failed",cf_log[-1])
pd.DataFrame(out_rows).to_csv("/content/forecasts4.csv.gz",index=False,compression="gzip")

# embeddings probe: hook last transformer-ish block during small predict, mean-pool
emb_log="not run"
try:
    import torch
    inner=fc.model
    mods=[(n,m) for n,m in inner.named_modules() if "block" in n.lower() or "layer" in n.lower() or "encoder" in n.lower()]
    probe["hook_candidates"]=[n for n,_ in mods][-20:]
    captured={}
    handles=[]
    def mk(name):
        def hook(mod,inp,out):
            x=out[0] if isinstance(out,(tuple,list)) else out
            if hasattr(x,"detach"): captured[name]=x.detach().float().cpu().numpy()
        return hook
    # hook last 3 candidate modules
    for n,m in mods[-3:]: handles.append(m.register_forward_hook(mk(n)))
    sub=lead15[::4][:1200]
    ctxs=[];sids=[]
    for r in sub:
        j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
        a=logRS[j,oi-255:oi+1]
        if np.all(np.isfinite(a)): ctxs.append(a.astype(np.float32)); sids.append(r["sid"])
    # predict in chunks, capture per chunk (hooks overwrite; collect each chunk)
    emb_chunks=[]; used_names=None
    for i in range(0,len(ctxs),128):
        captured.clear()
        _=list(fc.predict_batch(ctxs[i:i+128],horizon=20,return_quantiles=True,make_positive=False))
        if captured:
            used_names=list(captured.keys())
            arr=captured[used_names[-1]]
            # arr shapes vary: [B,T,D] or [B,D] etc -> mean over middle axes
            if arr.ndim==3: emb=arr.mean(axis=1)
            elif arr.ndim==2: emb=arr
            else: emb=arr.reshape(arr.shape[0],-1)
            emb_chunks.append(emb)
    for h in handles: h.remove()
    probe["emb_hook_used"]=used_names
    if emb_chunks:
        E=np.concatenate(emb_chunks,axis=0)[:len(sids)]
        probe["emb_shape"]=list(E.shape)
        # PCA 32 via SVD on centred
        Ec=E-E.mean(axis=0); U,Sv,Vt=np.linalg.svd(Ec,full_matrices=False)
        pcs=U[:,:32]*Sv[:32]
        edf=pd.DataFrame(pcs,columns=[f"pc{k}" for k in range(pcs.shape[1])]); edf["sid"]=sids[:len(edf)]
        edf.to_csv("/content/embeddings4.csv.gz",index=False,compression="gzip")
        probe["emb_var_explained32"]=float(np.sum(Sv[:32]**2)/np.sum(Sv**2))
        emb_log=f"ok shape {E.shape} var32 {probe['emb_var_explained32']:.3f}"
    else:
        emb_log="no captured activations"
    log("embeddings",emb_log)
except Exception as e:
    emb_log="failed "+repr(e)[:600]; log("embeddings failed",emb_log)
probe["emb_log"]=emb_log; probe["cf_log"]=cf_log
# LoRA feasibility facts (no training run: documented sketch in README)
try:
    import importlib.util
    probe["peft_available"]=importlib.util.find_spec("peft") is not None
    probe["torch_version"]=__import__("torch").__version__
except Exception as e: probe["lora_probe_error"]=repr(e)[:300]
json.dump(probe,open("/content/probe4.json","w"),indent=1,default=str)

# hourly subset + earnings covariate subset (guarded, cheap)
hourly_log="not run"; earn_log="not run"
try:
    import yfinance as yf
    recent=[r for r in rows if r["entry_date"]>="2024-06-01" and r["setup"] in ("leader15_e5ur",) or
            (r["entry_date"]>="2024-06-01" and r["setup"].startswith(("early5","early6")))]
    tks=sorted(set(r["ticker"] for r in recent))[:80]
    hdf=yf.download(tks,period="2y",interval="1h",auto_adjust=False,progress=False,group_by="ticker",threads=True)
    spyh=yf.download("SPY",period="2y",interval="1h",auto_adjust=False,progress=False)
    spy_s=pd.Series(np.asarray(spyh["Adj Close"].values).ravel(),index=pd.to_datetime(spyh.index))
    hjobs=[]; hrows=[]
    for r in recent[:900]:
        tk=r["ticker"]
        if tk not in tks: continue
        try:
            sub=hdf[tk]; s=pd.Series(np.asarray(sub["Adj Close"].values).ravel(),index=pd.to_datetime(sub.index)).dropna()
            common=s.index.intersection(spy_s.index)
            if len(common)<300: continue
            logrs_h=np.log(s.reindex(common).values)-np.log(spy_s.reindex(common).values)
            entry_ts=pd.Timestamp(r["entry_date"])+pd.Timedelta(hours=16)
            # position: last hourly bar <= entry date end (approx, tz naive compare on date)
            posx=np.searchsorted(common.values.astype("datetime64[ns]"),np.datetime64(entry_ts))
            if posx<256 or posx+40>=len(logrs_h): continue
            key=str(r["sid"])
            hjobs.append(dict(kind="hourly_logrs256",key=key,arr=logrs_h[posx-256:posx],horizon=40,base=float(logrs_h[posx-1])))
            hrows.append(dict(sid=r["sid"],ticker=tk,entry_date=r["entry_date"],setup=r["setup"],
                actual_rs_40h=float(logrs_h[posx+39]-logrs_h[posx-1]),r_50sma=r["r_50sma"]))
        except Exception: continue
    if hjobs:
        run_jobs(hjobs,"hourly")
        pd.DataFrame(hrows).to_csv("/content/hourly_rows4.csv",index=False)
        hourly_log=f"ok jobs {len(hjobs)} tickers {len(tks)}"
    else: hourly_log="no hourly jobs built"
    log("hourly",hourly_log)
except Exception as e:
    hourly_log="failed "+repr(e)[:500]; log("hourly failed",hourly_log)
try:
    import yfinance as yf
    sub=lead15[::7][:700]; tks=sorted(set(r["ticker"] for r in sub))[:120]
    earn_dates={}
    for tk in tks:
        try:
            ed=yf.Ticker(tk).get_earnings_dates(limit=40)
            if ed is not None and len(ed): earn_dates[tk]=sorted(pd.to_datetime(ed.index).tz_localize(None).normalize())
        except Exception: pass
    log("earnings tickers with dates",len(earn_dates))
    # covariate: days-to-next-earnings scaled, past (known schedule approx) + future known; vs calm covariate
    for scen in ("earn_cov","earn_flat"):
        ctxs=[];covs=[];keys=[]
        for r in sub:
            if r["ticker"] not in earn_dates: continue
            j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
            ctx=logRS[j,oi-127:oi+1]
            if not np.all(np.isfinite(ctx)): continue
            def dte(t):
                fut=[(d-dates[t]).days for d in earn_dates[r["ticker"]] if d>=dates[t]]
                return min(fut) if fut else 90
            past=np.array([min(dte(t),90)/90.0 for t in range(oi-127,oi+1)])
            if scen=="earn_cov":
                # future trading days approx calendar +1.4x
                fut=np.array([min(max(dte(oi)-int(round(k*1.4)),0),90)/90.0 for k in range(1,21)])
            else:
                fut=np.repeat(past[-1],20)
            cov=np.concatenate([past,fut])[None,:].astype(np.float32)
            ctxs.append(ctx.astype(np.float32));covs.append(cov);keys.append(r["sid"])
        if ctxs:
            outs=list(fc.predict_batch(contexts=ctxs,horizon=20,past_future_covariates=covs,
                                       return_quantiles=True,make_positive=False))
            for sid,o,ctx in zip(keys,outs,ctxs):
                q=np.asarray(o.quantiles,float)
                if q.ndim==3: q=q[0]
                emit(scen,str(sid),q,float(ctx[-1]),20)
            earn_log=f"ok {scen} n={len(keys)}"
        log("earnings",scen,len(ctxs))
except Exception as e:
    earn_log="failed "+repr(e)[:500]; log("earnings failed",earn_log)
# fundamentals rows subset: quarterly sales growth + share growth step series (lag 45d), early names
fund_log="not run"
try:
    import yfinance as yf
    early_tks=sorted(set(r["ticker"] for r in rows if r["setup"].startswith(("early5","early6"))))[:160]
    fund_series={}
    for tk in early_tks:
        try:
            t=yf.Ticker(tk); inc=t.quarterly_income_stmt; bs=t.quarterly_balance_sheet
            if inc is None or inc.empty: continue
            rev=None
            for lab in ("Total Revenue","Operating Revenue","Revenue"):
                if lab in inc.index: rev=inc.loc[lab].dropna().sort_index(); break
            if rev is None or len(rev)<6: continue
            growth=rev.pct_change(4)
            shares=None
            if bs is not None and not bs.empty:
                for lab in ("Ordinary Shares Number","Share Issued","Common Stock Equity"):
                    if lab in bs.index: shares=bs.loc[lab].dropna().sort_index(); break
            sg=shares.pct_change(4) if shares is not None and len(shares)>=6 else None
            fund_series[tk]=(growth,sg)
        except Exception: pass
    log("fund tickers",len(fund_series))
    def step_series(series,oi):
        # value known from quarter-end+45d; step daily
        out=np.full(128,np.nan)
        if series is None: return out
        idx=pd.to_datetime(series.index).tz_localize(None).normalize()+pd.Timedelta(days=45)
        vals=series.values.astype(float)
        for k,t in enumerate(range(oi-127,oi+1)):
            ok=idx<=dates[t]
            if ok.any(): out[k]=vals[np.where(ok)[0][-1]]
        return out
    fjobs=[]
    for r in [x for x in rows if x["setup"].startswith(("early5","early6")) and x["ticker"] in fund_series][::2][:700]:
        j=ticker_to_j[r["ticker"]]; oi=date_to_i[r["entry_date"]]
        g,sg=fund_series[r["ticker"]]
        gs=np.clip(step_series(g,oi),-1,3); ss=np.clip(step_series(sg,oi),-0.5,1) if sg is not None else np.zeros(128)
        arr=np.stack([logRS[j,oi-127:oi+1],np.nan_to_num(gs),np.nan_to_num(ss)])
        if np.all(np.isfinite(arr)):
            fjobs.append(dict(kind="fund_stack128",key=str(r["sid"]),arr=arr,horizon=20,base=float(arr[0,-1])))
            fjobs.append(dict(kind="fund_logrs128",key=str(r["sid"]),arr=logRS[j,oi-127:oi+1],horizon=20,base=float(logRS[j,oi])))
    if fjobs: run_jobs(fjobs,"fund"); fund_log=f"ok jobs {len(fjobs)} tickers {len(fund_series)}"
    else: fund_log="no fund jobs"
    log("fund",fund_log)
except Exception as e:
    fund_log="failed "+repr(e)[:500]; log("fund failed",fund_log)
pd.DataFrame(out_rows).to_csv("/content/forecasts4.csv.gz",index=False,compression="gzip")

# CPU timing: nightly batch proxy on VM CPU (275 candidates x 3 series, ctx256/128)
cpu_log={'vm_measured_prior_run':{'n32_ctx256_s':5.07,'n128_ctx256_s':21.53,'n275_ctx256_s':44.26}}
try:
    raise RuntimeError('skip vm cpu timing, measured prior run')
    import torch
    cpu_log["cpu_threads"]=torch.get_num_threads()
    fc_cpu=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=32,device="cpu"))
    sample=[logRS[j,T-256:T].astype(np.float32) for j in range(275) if np.all(np.isfinite(logRS[j,T-256:T]))]
    for n in (32,128,len(sample)):
        tt=time.time(); _=list(fc_cpu.predict_batch(sample[:n],horizon=20,return_quantiles=True,make_positive=False))
        cpu_log[f"cpu_ctx256_n{n}_s"]=round(time.time()-tt,2); log("cpu timing",n,cpu_log[f"cpu_ctx256_n{n}_s"])
    cpu_log["nightly_proxy_series"]=275*3
    cpu_log["nightly_proxy_est_s"]=round(cpu_log[f"cpu_ctx256_n{len(sample)}_s"]/len(sample)*275*3,1)
except Exception as e:
    cpu_log["error"]=repr(e)[:500]; log("cpu timing failed",cpu_log["error"])
meta=dict(n_setups=len(rows),setup_counts=pd.Series([r["setup"] for r in rows]).value_counts().to_dict(),
    n_jobs=len(jobs),n_forecasts=len(out_rows),n_market_features=len(F),n_surprise=len(surp),
    n_early_pool=len(pool),n_groups=len(grp_rows),cf_log=cf_log,emb_log=emb_log,hourly_log=hourly_log,
    earn_log=earn_log,fund_log=fund_log,cpu_log=cpu_log,elapsed_s=round(time.time()-t0,1),log=LOG,
    dates=[str(dates[0].date()),str(dates[-1].date())],universe=int(N))
json.dump(meta,open("/content/meta4.json","w"),indent=1)
log("DONE",meta["n_setups"],meta["n_jobs"],meta["n_forecasts"],"elapsed",meta["elapsed_s"])
