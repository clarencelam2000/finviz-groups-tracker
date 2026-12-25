"""after_break_account.py: would the "half won back" list have made money in an account, against flat baselines and QQQ?
Every trade: next session's break of tonight's high, stop 1 ATR under the fill (known before the order), a day that touches both
counts as stopped, 50-day exit once the stock has closed above its 50-day since the entry. 0.5% risk (the owner's cap), 25% position cap, 100% gross, 5% open risk, one position a ticker. When more
signals come than fit, the pick is random: 60 random orders, medians shown."""
from account import *
def lst(z,x="s50a"):
    k,j=z.k.to_numpy(np.int64),z.j.to_numpy(np.int64); a=A[j,k-1]; en=np.maximum(O[j,k],H[j,k-1]); s=en-a
    R,xi,w,_,_=sim(k,j,en,s,a,x); hit=L[j,k]<=s; R=np.where(hit,-1.,R); xi=np.where(hit,k,xi); w=np.where(hit,0,w)
    ri=en-s+.04*a; xp=np.where(hit,s,R*ri+en+.04*a)
    return pd.DataFrame(dict(k=k,j=j,entry=en,stop=s,atr=a,xi=xi,xpx=xp,why=np.where(w==3,"open","x"),R=R)).dropna(subset=["R"])
X=pd.read_pickle(W/"pdh1atr.pkl"); X=X[X.op==1]
RK=np.load(W/"RK.npy"); J,K=np.nonzero((H[:,1:]>H[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=30)); K=K+1; m=K>=300
S={"half won back, RS 70+":X[(X.rec>=.5)&(X.rs>=70)],"under half won back":X[X.rec<.5],"under half won back, RS 70+":X[(X.rec<.5)&(X.rs>=70)],"any open break, day 21+":X,"Top 30 by RS":pd.DataFrame(dict(k=K[m],j=J[m]))}
if __name__=="__main__":
    rows=[]
    for risk in (.005,.0025):
        for n,z in S.items():
            T=lst(z); rng=np.random.default_rng(1); q=[]
            for _ in range(60):
                o=np.lexsort((rng.random(len(T)),T.k.to_numpy())); q.append(go(T.iloc[o],risk))
            d=pd.DataFrame(q); rows.append(dict(list=n,risk=risk*100,CAGR=d.CAGR.median(),lo=d.CAGR.quantile(.1),hi=d.CAGR.quantile(.9),DD=d.DD.median(),MAR=d.MAR.median(),C1=d.C1.median(),C2=d.C2.median(),trades=d.taken.median(),expo=d.expo.median()))
    # other exits on the same list, and the average R of the trades that actually fit in the book
    for x in ("s50a","t60","ch3","e21"):
        T=lst(S["half won back, RS 70+"],x); rng=np.random.default_rng(1); q=[]; tk=[]
        for _ in range(40):
            o=np.lexsort((rng.random(len(T)),T.k.to_numpy())); Y=T.iloc[o]; f=lambda c,Y=Y:Y[c].to_numpy(float)
            cu,_,pnl,_=acct(Y.k.to_numpy(np.int64),Y.j.to_numpy(np.int64),f("entry"),f("stop"),f("atr"),Y.xi.to_numpy(np.int64),f("xpx"),(Y.why=="open").to_numpy(),np.full(len(Y),.005),Cf,.25,1.,.05,D0,np.ones(len(Y),bool)); q.append(cs(cu)); tk.append(Y.R.to_numpy()[np.isfinite(pnl)].mean())
        rows.append(dict(list="half back, exit "+x+f" (taken trades {np.mean(tk):+.2f}R)",risk=.5,CAGR=np.median([v[0] for v in q]),DD=np.median([v[1] for v in q]),MAR=np.median([v[2] for v in q])))
    q=Cf[qj][D0:]; c,dd,mm=cs(q); c1=cs(q[:S22])[0]; c2=cs(q[S22:])[0]; rows.append(dict(list="QQQ held",CAGR=c,DD=dd,MAR=mm,C1=c1,C2=c2,expo=100))
    tab(rows)
    z=S["half won back, RS 70+"]; f=lst(z.sort_values("d").drop_duplicates("e")); print("first entry per break",{a:(round(float(b),2) if not isinstance(b,str) else b) for a,b in st(f.R,f.k).items()})
    for h,(a,b) in {"2018-21":(2018,2021),"2022-26":(2022,2026)}.items(): u=z[(yrs[z.k]>=a)&(yrs[z.k]<=b)]; print(h,"names listed per session (median)",u.groupby("k").size().median(),"breaks that get there",u.e.nunique())
