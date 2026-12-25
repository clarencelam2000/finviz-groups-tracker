# Entries after a leader's 15% break, over wider windows (ours, 2026-12-25). Owner stop 0.1 ATR under entry-day low.
import sys, numpy as np, pandas as pd
sys.path.insert(0,"/mnt/project-files/leader-greens/code"); sys.path.insert(0,"/mnt/project-files/leader-greens/next/chart")
import lg_core as g, fastsim as fs
from numba import njit
P="/mnt/project-files/leader-greens/"
D=g.load()
C,H,L,O=D["C"],D["H"],D["L"],D["O"]
A,_=g.atr(H,L,C)
e9,e21,s50=g.ema(C,9),g.ema(C,21),g.sma(C,50)
T_=lambda x: np.ascontiguousarray(np.asarray(x,float).T)
Ht,Lt,Ct,Ot,At,E9t,E21t,S50t=map(T_,(H,L,C,O,A,e9,e21,s50))
ev=pd.read_parquet(P+"opt1/events_15.parquet")
assert str(C.index[ev.t.iloc[0]].date())==str(pd.Timestamp(ev.date.iloc[0]).date()), (C.index[ev.t.iloc[0]], ev.date.iloc[0])
ev["green"]=((ev.d_s200_pct>10).astype(int)+(ev.ret126>=30).astype(int)+(ev.vol_ratio<2).astype(int)+(ev.g_peer_med_rs>=75).astype(int))
print(ev.green.value_counts().sort_index().to_dict())
NAMES=["urc","pdh","e21","s50","x921","half","hlpdh"]
@njit(cache=True)
def find(T,J,PK,Ht,Lt,Ct,Ot,E9t,E21t,S50t,lo,hi):
    ne=len(T); K=np.full((ne,7),-1,np.int64); PX=np.full((ne,7),np.nan)
    for e in range(ne):
        t=T[e]; j=J[e]; H=Ht[j]; L=Lt[j]; C=Ct[j]; O=Ot[j]; E9=E9t[j]; E21=E21t[j]; S50=S50t[j]; pk=PK[e]
        n=len(C); minlo=L[t]; armed=False
        for k in range(t+1,min(n,t+hi+1)):
            if L[k-1]<minlo: minlo=L[k-1]
            # higher-low pivot: bar k-2 low below its two neighbours each side and above the pullback low before it
            if k-4>t and L[k-2]<L[k-3] and L[k-2]<L[k-4] and L[k-2]<L[k-1] and L[k-2]<L[k]:
                prevmin=L[t]
                for q in range(t,k-2):
                    if L[q]<prevmin: prevmin=L[q]
                if L[k-2]>prevmin: armed=True
            if k-t<lo: continue
            if K[e,0]<0 and L[k]<L[k-1] and C[k]>L[k-1]: K[e,0]=k; PX[e,0]=C[k]
            if K[e,1]<0 and H[k]>H[k-1]: K[e,1]=k; PX[e,1]=max(O[k],H[k-1])
            if K[e,2]<0 and C[k]>E21[k] and C[k-1]<=E21[k-1]: K[e,2]=k; PX[e,2]=C[k]
            if K[e,3]<0 and C[k]>S50[k] and C[k-1]<=S50[k-1]: K[e,3]=k; PX[e,3]=C[k]
            if K[e,4]<0 and E9[k]>E21[k] and E9[k-1]<=E21[k-1]: K[e,4]=k; PX[e,4]=C[k]
            if K[e,5]<0 and C[k]>=(pk+minlo)/2 and C[k-1]<(pk+minlo)/2: K[e,5]=k; PX[e,5]=C[k]
            if K[e,6]<0 and armed and H[k]>H[k-1]: K[e,6]=k; PX[e,6]=max(O[k],H[k-1])
    return K,PX
T=ev.t.to_numpy(np.int64); J=ev.j.to_numpy(np.int64); PK=ev.pk.to_numpy(float)
cols=fs.col_names(); ci={c:i for i,c in enumerate(cols)}
rows=[]
for lo,hi,lab in ((1,20,"days 1-20"),(21,120,"days 21-120 only"),(1,120,"days 1-120")):
    K,PX=find(T,J,PK,Ht,Lt,Ct,Ot,E9t,E21t,S50t,lo,hi)
    for x,nm in enumerate(NAMES):
        ok=K[:,x]>=0
        M=fs.menu(K[ok,x],J[ok],PX[ok,x],Ht,Lt,Ct,Ot,At,E21t,S50t,g.MAX_HOLD)
        sub=ev[ok].copy(); sub["bar"]=K[ok,x]
        sub["R"]=M[:,ci["R_st_01atr_daylow_x_s50"]]; sub["Rpl"]=M[:,ci["R_st_prior_low_x_s50"]]; sub["R1a"]=M[:,ci["R_st_1atr_x_s50"]]; sub["Rt60"]=M[:,ci["R_st_01atr_daylow_x_t60"]]
        sub["above50"]=PX[ok,x]>S50t[J[ok],K[ok,x]]
        sub["yr"]=pd.to_datetime(sub.date).dt.year
        for grp,s in (("all",sub),("3+ green",sub[sub.green>=3]),("0-2 green",sub[sub.green<=2])):
            r=s.R.dropna()
            if len(r)<30: continue
            h1=s[s.yr<=2021].R.mean(); h2=s[s.yr>=2022].R.mean()
            rows.append(dict(window=lab,entry=nm,group=grp,n=len(r),R=r.mean(),Rmed=r.median(),win=(r>0).mean(),r10=(r>=10).mean(),
                R_prior_low=s.Rpl.mean(),R_1atr=s.R1a.mean(),R_t60=s.Rt60.mean(),h1=h1,h2=h2,
                R_above50=s[s.above50].R.mean(),n_above50=int(s.above50.sum()),R_below50=s[~s.above50].R.mean()))
out=pd.DataFrame(rows)
pd.set_option("display.width",250); pd.set_option("display.max_rows",200)
print(out.round(2).to_string())
out.to_csv("/tmp/cmt/entries_after_break.csv",index=False)
