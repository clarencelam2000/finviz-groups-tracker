"""walk.py: intraday fills on hourly (or 5-minute) bars. kind 0 = buy as price trades up through the level; 1 = undercut, then the trade back up
through it. Stops SN. A session whose last bar is more than 2% off the daily close is dropped (split or bad scale).
"""
from core import *
_h=np.load(W/"hourly.npz"); HB=_h["B"].astype(np.float64); HN=_h["NB"]; HD0=int(_h["d0"])
@njit(cache=True)
def walk(K,J,LV,A0,PL,kind,stopk,HB,HN,d0,C,SCALE=0.02,MINB=4):
    """stopk 0 owner: 0.1 ATR under the low so far (fill bar included); 1 same but only bars before the fill (+ fill bar's open), fill-bar low through it = stopped;
    2 prior day's low; 3 0.5 ATR; 4 1 ATR (2-4: fill-bar low through it = stopped, the harsher reading). returns fill, stop, same-day stop, usable, bar"""
    m=len(K); nb=HB.shape[2]; en=np.full(m,np.nan); st=np.full(m,np.nan); sd=np.zeros(m,np.int64); ok=np.zeros(m,np.int64); fb=np.full(m,-1)
    for q in range(m):
        i=K[q]-d0; j=J[q]
        if i<0 or HN[j,i]<MINB: continue
        b=HB[j,i]; lastc=np.nan
        for z in range(nb):
            if np.isfinite(b[z,3]): lastc=b[z,3]
        if abs(lastc/C[j,K[q]]-1)>SCALE: continue
        ok[q]=1; lv=LV[q]; a=A0[q]; lo=1e18; und=False; f=-1; px=lv; lob=1e18
        for z in range(nb):
            if not np.isfinite(b[z,0]): continue
            o,h,l,c=b[z,0],b[z,1],b[z,2],b[z,3]
            if kind==0:
                if h>=lv: f=z; px=max(o,lv); lob=min(lo,o); lo=min(lo,l); break
                lo=min(lo,l)
            else:
                if not und:
                    if l<lv:
                        und=True; lo=min(lo,l)
                        if c>lv: f=z; lob=lo; px=lv; break
                        continue
                    continue
                if h>=lv:
                    if o<lv: lob=min(lo,o); lo=min(lo,l); px=lv
                    else: lob=lo; px=o
                    f=z; break
                lo=min(lo,l)
        if f<0: continue
        fb[q]=f; en[q]=px; fl=b[f,2]
        if stopk==0: s=lo-.1*a; same=False
        elif stopk==1: s=lob-.1*a; same=fl<=s
        elif stopk==2: s=PL[q]; same=fl<=s
        elif stopk==3: s=px-.5*a; same=fl<=s
        else: s=px-a; same=fl<=s
        if kind==1 and stopk>=3: same=False if f>=0 and b[f,3]>=lv and fl<lv and lob==lo else same
        for z in range(f+1,nb):
            if np.isfinite(b[z,2]) and b[z,2]<=s: same=True
        st[q]=s; sd[q]=1 if same else 0
    return en,st,sd,ok,fb
def trades(K,J,LV,kind,stopk,exits=("s50","s50a","t60")):
    K=np.asarray(K,np.int64);J=np.asarray(J,np.int64); a=A[J,K-1]; pl=L[J,K-1]
    en,s,sd,ok,fb=walk(K,J,np.asarray(LV,float),a,pl,kind,stopk,HB,HN,HD0,C)
    out=dict(ok=ok,en=en,stp=s,sd=sd,w=(en-s)/a,fb=fb)
    for x in exits:
        R,xi,w,f,g=sim(K,J,en,s,a,x); out["R_"+x]=np.where(sd==1,np.where(np.isfinite(en),-1.0,np.nan),R); out["h_"+x]=np.where(sd==1,0,xi-K)
    return pd.DataFrame(out)
SN=["owner","owner strict","prior low","0.5 ATR","1 ATR"]
