"""after_break_triggers.py (step 4): every trigger day of every entry within 120 sessions of the 4,989 leader breaks -> W/trig15.pkl.
rec = the share of the drop won back at the PRIOR close: (close - lowest low since the break) / (old peak - that low).
op = 1 while no close above the old peak has come since the break. d = sessions since the break.
The higher-low pivot uses bars through the prior session only (the first pass's version read the entry day's own low).
"""
from core import *
import pq
ev=pq.read(LG+"/opt1/events_15.parquet",columns=["t","j","pk","pk_i","q_i","date","ticker","d_s200_pct","ret126","vol_ratio","g_peer_med_rs"])
assert (pd.to_datetime(dates[ev.t.to_numpy()])==pd.to_datetime(ev.date)).all() and (tick[ev.j.to_numpy()]==ev.ticker.to_numpy()).all()
ev["green"]=((ev.d_s200_pct>10).astype(int)+(ev.ret126>=30).astype(int)+(ev.vol_ratio<2).astype(int)+(ev.g_peer_med_rs>=75).astype(int))
ev.to_pickle(W/"ev15.pkl")
T,J,PK=ev.t.to_numpy(np.int64),ev.j.to_numpy(np.int64),ev.pk.to_numpy(float)
NM=["ur","pdh","hlpdh","half","s50","e21","x921","any"]
@njit(cache=True)
def trig(T,J,PK,H,L,C,E9,E21,S50,hi):
    """every trigger day of every kind within hi sessions after each break, with 'still open' = no close above the old peak yet"""
    out=[]
    for e in range(len(T)):
        t=T[e]; j=J[e]; h=H[j]; l=L[j]; c=C[j]; e9=E9[j]; e21=E21[j]; s50=S50[j]; pk=PK[e]; n=len(c); minlo=l[t]; armed=False; op=True
        for k in range(t+1,min(n,t+hi+1)):
            if not np.isfinite(c[k]): continue
            if op and c[k-1]>pk and k-1>t: op=False
            if l[k-1]<minlo: minlo=l[k-1]
            if k-4>t and l[k-2]<l[k-3] and l[k-2]<l[k-4] and l[k-2]<l[k-1] and l[k-2]<l[k]: pass
            # higher low confirmed by the PRIOR bar only (fixed: first pass peeked at today's low): pivot at k-3, two higher lows each side through k-1
            if k-5>t and l[k-3]<l[k-4] and l[k-3]<l[k-5] and l[k-3]<l[k-2] and l[k-3]<l[k-1]:
                pm=l[t]
                for q in range(t,k-3):
                    if l[q]<pm: pm=l[q]
                if l[k-3]>pm: armed=True
            d=k-t; mid=(pk+minlo)/2
            if l[k]<l[k-1] and c[k]>l[k-1]: out.append((e,k,d,0,1 if op else 0))
            if h[k]>h[k-1]:
                out.append((e,k,d,1,1 if op else 0))
                if armed: out.append((e,k,d,2,1 if op else 0))
            if c[k]>=mid and c[k-1]<mid: out.append((e,k,d,3,1 if op else 0))
            if c[k]>s50[k] and c[k-1]<=s50[k-1]: out.append((e,k,d,4,1 if op else 0))
            if c[k]>e21[k] and c[k-1]<=e21[k-1]: out.append((e,k,d,5,1 if op else 0))
            if e9[k]>e21[k] and e9[k-1]<=e21[k-1]: out.append((e,k,d,6,1 if op else 0))
            out.append((e,k,d,7,1 if op else 0))
    return out
X=np.array(trig(T,J,PK,H,L,C,E9,E21,S50,120),np.int64)
X=pd.DataFrame(X,columns=["e","k","d","x","op"]); X["j"]=J[X.e]; X["nm"]=np.array(NM)[X.x]; X["green"]=ev.green.to_numpy()[X.e]
X=X[LIQ[X.j,X.k-1]].reset_index(drop=True)
j,k=X.j.to_numpy(),X.k.to_numpy()
X["ab50"]=C[j,k]>S50[j,k]; X["ab50p"]=C[j,k-1]>S50[j,k-1]
# close fill
en=C[j,k]; stp=L[j,k]-BUF*A[j,k]; X["w"]=(en-stp)/A[j,k]
for x in ("s50","s50a","t60","e21","ch3","t60s50"):
    R,xi,w,f,g=sim(k,j,en,stp,A[j,k],x); X["R_"+x]=R; X["hold_"+x]=xi-k
    if x=="t60": X["mfe"],X["mae"]=f,g
for wd in (1.0,):
    R,xi,w,f,g=sim(k,j,en,en-wd*A[j,k],A[j,k],"s50a"); X["R1a_s50a"]=R
    R,xi,w,f,g=sim(k,j,en,en-wd*A[j,k],A[j,k],"t60"); X["R1a_t60"]=R


# running low since break & recovery share at the PRIOR close
@njit
def rmin(T,J,E_,K,L,C,PK):
    out=np.empty(len(E_)); 
    for q in range(len(E_)):
        e=E_[q];j=J[e];m=L[j,T[e]]
        for z in range(T[e],K[q]):
            if L[j,z]<m: m=L[j,z]
        out[q]=(C[j,K[q]-1]-m)/(PK[e]-m) if PK[e]>m else 1.
    return out
T,J,PK=ev.t.to_numpy(np.int64),ev.j.to_numpy(np.int64),ev.pk.to_numpy(float)
X["rec"]=rmin(T,J,X.e.to_numpy(np.int64),X.k.to_numpy(np.int64),L,C,PK)
X["dpk"]=C[X.j,X.k-1]/PK[X.e]*100-100
X["rs"]=RS[X.j,X.k-1]; X["ext50"]=(C[X.j,X.k-1]-S50[X.j,X.k-1])/A[X.j,X.k-1]
X.to_pickle(W/"trig15.pkl")
print(X.groupby(["nm"]).size())
