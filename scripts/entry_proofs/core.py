"""core.py: shared arrays, the trade simulator, the stats row and the table printer.
Fill rules: 'close' = bought at the trigger day's close, stop known then. 'level' = bought intraday at a price known the night
before. Slippage 0.02 ATR a side. sim(): the stop is checked first each session, a gap through it fills at the open.
Exits XN: s50 = first close under the 50-day; s50a = the same, armed only once the stock has closed above its 50-day since
the entry; t60 = 60 sessions; ch3 = 3 ATR under the highest close; t60s50 = s50 from session 60 on.
"""
import numpy as np, pandas as pd
from numba import njit
from paths import W, LG, REPO  # noqa: F401
SLIP=0.02; BUF=0.1
_b=np.load(W/"base.npz")
dates=_b["dates"]; tick=_b["tick"].astype(str); tix={t:i for i,t in enumerate(tick)}
def A_(k): return np.ascontiguousarray(_b[k].T)
O,H,L,C,V,A,E9,E21,S50,S200,S20,DV,RS=(A_(k) for k in ("O","H","L","C","V","A","e9","e21","s50","s200","s20","DV50","RS"))
LIQ=A_("liq"); HI=A_("hi252")
yrs=dates.astype("datetime64[Y]").astype(int)+1970
qj=tix["QQQ"]; Q200=C[qj]>S200[qj]
N=len(dates)
# exits: 0 s50 close under; 1 s50 armed (only after a close above it since entry, entry-day close counts); 2 e21; 3 t60;
# 4 3-ATR chandelier on closes; 5 t60 then s50; 6 t20; 7 t120
XN=["s50","s50a","e21","t60","ch3","t60s50","t20","t120"]
@njit(cache=True)
def sim1(i,en,st,a0,o,h,l,c,a,e21,s50,x,first):
    """enter on bar i; stop checked from bar `first` on. returns R, exit bar, why(0 stop 1 rule 2 time 3 open), mfeATR, maeATR"""
    if not(np.isfinite(en) and np.isfinite(st) and np.isfinite(a0)) or a0<=0 or st>=en: return np.nan,-1,9,np.nan,np.nan
    cost=2*SLIP*a0; risk=en-st+cost; n=len(c); hc=c[i] if np.isfinite(c[i]) else en
    armed=c[i]>s50[i]; mfe=0.; mae=0.
    tl=60 if x==3 else (20 if x==6 else (120 if x==7 else 100000))
    last=i
    for k in range(first,min(n,i+251)):
        if not np.isfinite(c[k]): continue
        last=k
        if l[k]<=st:
            px=min(st,o[k]) if k>i else st
            return (px-en-cost)/risk,k,0,mfe,min(mae,(px-en)/a0)
        mfe=max(mfe,(h[k]-en)/a0); mae=min(mae,(l[k]-en)/a0)
        if k==i: continue
        hc=max(hc,c[k])
        s=s50[k]
        if x==0 and np.isfinite(s) and c[k]<s: return (c[k]-en-cost)/risk,k,1,mfe,mae
        if x==1:
            if armed and c[k]<s: return (c[k]-en-cost)/risk,k,1,mfe,mae
            if c[k]>s: armed=True
        if x==2 and c[k]<e21[k]: return (c[k]-en-cost)/risk,k,1,mfe,mae
        if x==4 and c[k]<hc-3*a[k]: return (c[k]-en-cost)/risk,k,1,mfe,mae
        if x==5 and k-i>=60 and c[k]<s: return (c[k]-en-cost)/risk,k,1,mfe,mae
        if k-i>=tl: return (c[k]-en-cost)/risk,k,2,mfe,mae
    return (c[last]-en-cost)/risk,last,(3 if last>=n-1 else 2),mfe,mae
@njit(cache=True,parallel=False)
def sims(I,J,EN,ST,A0,O,H,L,C,A,E21,S50,x,off):
    m=len(I); R=np.full(m,np.nan); X=np.full(m,-1); W=np.full(m,9); F=np.full(m,np.nan); G=np.full(m,np.nan)
    for q in range(m):
        j=J[q]; i=I[q]
        R[q],X[q],W[q],F[q],G[q]=sim1(i,EN[q],ST[q],A0[q],O[j],H[j],L[j],C[j],A[j],E21[j],S50[j],x,i+off)
    return R,X,W,F,G
def sim(I,J,EN,ST,A0,x="s50",off=1):
    I=np.asarray(I,np.int64);J=np.asarray(J,np.int64)
    return sims(I,J,np.asarray(EN,float),np.asarray(ST,float),np.asarray(A0,float),O,H,L,C,A,E21,S50,XN.index(x) if isinstance(x,str) else x,off)
def st(R,I=None,k=3):
    R=np.asarray(R,float); ok=np.isfinite(R); r=R[ok]
    if len(r)==0: return dict(n=0)
    w=r[r>0]; lo=r[r<=0]; s=np.sort(r)
    d=dict(n=len(r),R=r.mean(),med=np.median(r),win=(r>0).mean()*100,avgW=w.mean() if len(w) else np.nan,avgL=lo.mean() if len(lo) else np.nan,r10=(r>=10).mean()*100,
      x3=s[:-k].mean() if len(s)>2*k else np.nan, x33=s[k:-k].mean() if len(s)>2*k else np.nan)
    if I is not None:
        y=yrs[np.asarray(I)[ok]]; a=r[y<=2021]; b=r[y>=2022]
        d["h1"]=a.mean() if len(a)>=30 else np.nan; d["h2"]=b.mean() if len(b)>=30 else np.nan
        g=pd.Series(r).groupby(y).agg(["mean","size"]); g=g[g["size"]>=10]
        d["yrs"]=f"{int((g['mean']>0).sum())}/{len(g)}"
        q=Q200[np.asarray(I)[ok]-1]; d["up"]=r[q].mean() if q.sum()>=30 else np.nan; d["dn"]=r[~q].mean() if (~q).sum()>=30 else np.nan
    return d
def tab(rows,rd=2):
    df=pd.DataFrame(rows); pd.set_option("display.width",260); pd.set_option("display.max_columns",60); pd.set_option("display.max_rows",400)
    print(df.round(rd).to_string(index=False)); return df
