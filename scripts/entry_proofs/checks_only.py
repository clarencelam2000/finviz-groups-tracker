"""checks_only.py: the Top 30 U&R account that buys ONLY names with 5-6 of the 6 checks, instead of small size on the rest (first pass, ours).
Dose, caps, years, best trades out, and luck: the 5-6 label dealt at random inside each month, and slid to other dates. About a minute.
"""
from r_to_account import *
p=X.pts.to_numpy(); full=B.R.notna().to_numpy()
def only(m): return B[m&full].reindex(B.index)
def med(T,n=60,**k): d=versions(T,n=n,**k); return d
if __name__=="__main__":
    F=med(B,cap=.15); r=[]
    def add(n,T,**k): d=med(T,**{"cap":.15,**k}); r.append(dict(list=n,signals=int(T.R.notna().sum()),**d.median().to_dict(),mar_lo=d.MAR.quantile(.1),mar_hi=d.MAR.quantile(.9),ahead=(d.MAR.to_numpy()>F.MAR.to_numpy()).mean()*100))
    for t in (0,3,4,5,6): add(f"{t}+ checks only",only(p>=t))
    add("exactly 5",only(p==5)); add("4 or fewer",only(p<=4))
    for c in (.05,.10,.20,.25): add(f"5+ only, {int(c*100)}% cap",only(p>=5),cap=c)
    add("5+ only, 0.25% risk",only(p>=5),risk=.0025)
    for x in ("t60","ch3"):
        T=rows(k,j,en,own,at,x); T[~(p>=5)]=np.nan; add(f"5+ only, exit {x}",T)
    for lo in (.0005,.001,.002): d=med(B,cap=.15,risk=np.where(p>=5,.005,lo)); r.append(dict(list=f"5+ at 0.5%, rest at {lo*100:.2f}%",**d.median().to_dict(),ahead=(d.MAR.to_numpy()>F.MAR.to_numpy()).mean()*100))
    # best trades out: by account effect (capped position x move)
    e=np.minimum(.005/B.w,.15)*B.R*B.w; o=np.argsort(-np.where((p>=5)&full,e,-9))
    for n in (3,10,20): m=(p>=5).copy(); m[o[:n]]=False; add(f"5+ only, without its best {n} signals",only(m))
    tk=pd.Series(e[(p>=5)&full]).groupby(X.ticker[(p>=5)&full].to_numpy()).sum().sort_values(ascending=False).index[:5]; add("5+ only, without "+" ".join(tk),only((p>=5)&~X.ticker.isin(tk).to_numpy()))
    tab(r)
    T=only(p>=5); Y=T[T.R.notna()].assign(rk=.005); f=lambda c:Y[c].to_numpy(float)
    cu,*_=acct(Y.k.to_numpy(np.int64),Y.j.to_numpy(np.int64),f("entry"),f("stop"),f("atr"),Y.xi.to_numpy(np.int64),f("xpx"),(Y.why=="open").to_numpy(),f("rk"),C2,.15,1.,.05,D0,np.ones(len(Y),bool))
    y=yrs[D0:]; q=Cf[qj][D0:]; g=lambda c:pd.Series(c).groupby(y).last().pct_change().fillna(pd.Series(c).groupby(y).last()/c[0]-1)*100
    print("full list, year by year"); print(pd.DataFrame(dict(checks=g(cu),qqq=g(q))).round(0).T.to_string())
    # luck
    rng=np.random.default_rng(4); mon=dates.astype("datetime64[M]").astype(int)[k]; real=med(T,n=12,cap=.15).median(); mm=[];sl=[]
    for _ in range(150):
        m=(p>=5).copy()
        for v in np.unique(mon): i=np.flatnonzero(mon==v); m[i]=m[rng.permutation(i)]
        mm.append(med(only(m),n=3,cap=.15).median()); sl.append(med(only(np.roll(p>=5,rng.integers(250,len(X)-250))),n=3,cap=.15).median())
    for n,z in (("dealt inside the month",pd.DataFrame(mm)),("slid to other dates",pd.DataFrame(sl))): print("luck,",n,": CAGR median",round(z.CAGR.median(),1),"95th",round(z.CAGR.quantile(.95),1),"best",round(z.CAGR.max(),1),"| MAR median",round(z.MAR.median(),2),"best",round(z.MAR.max(),2),"| real",round(real.CAGR,1),round(real.MAR,2),"| share reaching it",(z.CAGR>=real.CAGR).mean()*100)
