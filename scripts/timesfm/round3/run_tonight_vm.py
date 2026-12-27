"""Tonight's-list prototype job ON VM: candidates at last bar date, TF reads.
Reuses /content/bars. Output /content/tonight2.csv"""
import os,glob,json,time
import numpy as np,pandas as pd
t0=time.time()
ind=json.load(open("/content/industry_members.json"))["industries"]
ticker_ind={}
for n,ms in ind.items():
    for m in ms: ticker_ind.setdefault(m,n)
def load(f):
    d=json.load(open(f))["chart"]["result"][0];q=d["indicators"]["quote"][0]
    close=np.array(q["close"],float)
    adj=np.array(d["indicators"]["adjclose"][0]["adjclose"],float) if "adjclose" in d["indicators"] else close.copy()
    ratio=np.where(np.isfinite(close)&(close!=0),adj/close,np.nan)
    return np.array(d["timestamp"],np.int64),adj,np.array(q["high"],float)*ratio,np.array(q["low"],float)*ratio,close,np.array(q["volume"],float)
spy_ts,spy_c,_,_,_,_=load("/content/bars/bars10y/SPY.json")
dates=pd.to_datetime(spy_ts,unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos={int(t):i for i,t in enumerate(spy_ts)};T=len(spy_ts);oi=T-1
tickers=[];C=[];H=[];L=[];DV=[];VOL=[]
for f in sorted(glob.glob("/content/bars/bars10y/*.json")):
    tk=os.path.basename(f)[:-5]
    if tk in("SPY","QQQ"):continue
    try:ts,adj,hi,lo,raw,vol=load(f)
    except Exception:continue
    idx=np.array([pos.get(int(t),-1) for t in ts]);m=idx>=0
    if m.sum()<600:continue
    def arr(v, idx=idx, m=m):
        a=np.full(T,np.nan);a[idx[m]]=v[m];return a
    tickers.append(tk);C.append(arr(adj));H.append(arr(hi));L.append(arr(lo));DV.append(arr(raw*vol));VOL.append(arr(vol))
C=np.array(C);H=np.array(H);L=np.array(L);DV=np.array(DV);VOL=np.array(VOL);N=len(tickers)
logC=np.log(C);logRS=logC-np.log(spy_c)[None,:]
def roll(a,k,fn="mean"):return getattr(pd.DataFrame(a.T).rolling(k,min_periods=min(k,max(5,k//2))),fn)().values.T
dv20=roll(DV,20);vol50=roll(VOL,50);relvol=np.log(np.maximum(VOL,1)/np.maximum(vol50,1))
tr=np.maximum(H-L,np.maximum(np.abs(H-np.roll(C,1,axis=1)),np.abs(L-np.roll(C,1,axis=1))))
atr14=roll(tr,14);atrpct=atr14/C;logatr=np.log(np.maximum(atrpct,1e-5))
sma50=roll(C,50);sma200=roll(C,200);ema21=pd.DataFrame(C.T).ewm(span=21,adjust=False).mean().values.T
hi52=pd.DataFrame(C.T).rolling(252,min_periods=200).max().values.T
def mom(a,k):
    o=np.full_like(a,np.nan);o[:,k:]=a[:,k:]-a[:,:-k];return o
rs_score=(2*mom(logC,63)+mom(logC,126)+mom(logC,189)+mom(logC,252))/5
rating=pd.Series(rs_score[:,oi]).rank(pct=True).values*99
rows=[];jobs=[]
for j in range(N):
    if not(dv20[j,oi]>=20e6 and rating[j]>=80 and np.all(np.isfinite(logC[j,oi-255:oi+1]))):continue
    tags=[]
    if C[j,oi]<=0.85*hi52[j,oi] and L[j,oi]<L[j,oi-1] and C[j,oi]>L[j,oi-1]:tags.append("leader_break_ur_today")
    if L[j,oi]<ema21[j,oi-1] and C[j,oi]>ema21[j,oi]:tags.append("ema21_ur_today")
    if C[j,oi]>hi52[j,oi-1]:tags.append("breakout52_today")
    if abs(L[j,oi]-ema21[j,oi])<=0.25*atr14[j,oi] and C[j,oi]>ema21[j,oi]:tags.append("ma_tag21_today")
    if 80<=rating[j]<=97 and C[j,oi]>sma50[j,oi]:tags.append("early_leader_pool")
    if not tags:continue
    rows.append(dict(ticker=tickers[j],industry=ticker_ind.get(tickers[j]),date=str(dates[oi].date()),
        tags=";".join(tags),rs_rating=float(rating[j]),close=float(C[j,oi]),atrpct=float(atrpct[j,oi]),
        stop_ref=float(L[j,oi]-0.1*atr14[j,oi]),breadth200=float(np.nanmean(C[:,oi]>sma200[:,oi]))))
    jobs.append((len(rows)-1,"logrs256",logRS[j,oi-255:oi+1]))
    jobs.append((len(rows)-1,"logatr128",logatr[j,oi-127:oi+1]))
    jobs.append((len(rows)-1,"relvol128",relvol[j,oi-127:oi+1]))
print("candidates",len(rows),flush=True)
from timesfm3 import TimesFM3Evaluator,ModelConfig
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=64,device="cuda"))
for ctx in (128,256):
    sub=[j for j in jobs if j[2].shape[-1]==ctx]
    outs=list(fc.predict_batch([j[2].astype(np.float32) for j in sub],horizon=20,return_quantiles=True,make_positive=False))
    for (ri,kind,arr),o in zip(sub,outs):
        q=np.asarray(o.quantiles,float);base=float(arr[-1])
        rows[ri][f"{kind}_fc20"]=float(q[19,4]-base);rows[ri][f"{kind}_q10_20"]=float(q[19,0]-base)
        rows[ri][f"{kind}_width20"]=float(q[19,8]-q[19,0])
pd.DataFrame(rows).sort_values("rs_rating",ascending=False).to_csv("/content/tonight2.csv",index=False)
print("DONE tonight",len(rows),"elapsed",round(time.time()-t0,1),flush=True)
