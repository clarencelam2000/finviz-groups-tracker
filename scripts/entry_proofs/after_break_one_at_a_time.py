"""after_break_one_at_a_time.py: the same groups counted the way a trader holds them: one position a name at a time (a new entry only
after the last one closed). The every-signal averages repeat a long winner once for each day it triggered; these don't.
Writes W/oneat.pkl (all groups, both exits)."""
from core import *
X=pd.read_pickle(W/"pdh1atr.pkl"); X=X[X.op==1]
RK=np.load(W/"RK.npy"); J,K=np.nonzero((H[:,1:]>H[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=30)); K=K+1; m=K>=300
def one(z,x,pick=None):
    z=z.sort_values(["j","k"]); k,j=z.k.to_numpy(np.int64),z.j.to_numpy(np.int64); a=A[j,k-1]; en=np.maximum(O[j,k],H[j,k-1]); s=en-a
    R,xi,_,_,_=sim(k,j,en,s,a,x); hit=L[j,k]<=s; R=np.where(hit,-1.,R); xi=np.where(hit,k,xi); keep=np.zeros(len(k),bool); lj=-1; lx=-1
    for q in range(len(k)):
        if j[q]!=lj: lj=j[q]; lx=-1
        if k[q]>lx and np.isfinite(R[q]): keep[q]=True; lx=xi[q]
    z=z[keep].copy(); z["R"]=R[keep]; z["hold"]=(xi-k)[keep]; return z
G={"won back <25%":X[X.rec<.25],"25-50%":X[(X.rec>=.25)&(X.rec<.5)],"50-75%":X[(X.rec>=.5)&(X.rec<.75)],"75%+":X[X.rec>=.75],"half+, RS 70+":X[(X.rec>=.5)&(X.rs>=70)],"under half, RS under 70":X[(X.rec<.5)&(X.rs<70)],"under half, RS 70+":X[(X.rec<.5)&(X.rs>=70)],"half+, RS under 70":X[(X.rec>=.5)&(X.rs<70)],"under half":X[X.rec<.5],"Top 30 by RS":pd.DataFrame(dict(k=K[m],j=J[m]))}
if __name__=="__main__":
    rows=[]; keep={}
    for x in ("s50a","t60","ch3"):
        for g,z in G.items(): u=one(z,x); keep[g,x]=u; rows.append(dict(grp=g,ex=x,**st(u.R,u.k),hold=u.hold.median()))
    tab(rows); pd.to_pickle(keep,W/"oneat.pkl")
    # like for like: share won back inside RS 70+, and RS inside half or more
    r7=X[X.rs>=70]; hb=X[X.rec>=.5]; rows=[]
    for g,z in [(f"RS 70+, back {a:.2f}-{b:.2f}",r7[(r7.rec>=a)&(r7.rec<b)]) for a,b in ((-9,.25),(.25,.5),(.5,.75),(.75,9))]+[(f"half+, RS {a}-{b}",hb[(hb.rs>=a)&(hb.rs<b)]) for a,b in ((0,50),(50,70),(70,80),(80,90),(90,100))]:
        u=one(z,"s50a"); rows.append(dict(grp=g,**st(u.R,u.k),r60=one(z,"t60").R.mean()))
    print("inside RS 70+ / inside half or more"); tab(rows)
    # how the half+, RS 70+ trades end, and how long they last
    u=keep["half+, RS 70+","s50a"]; w=u.R>0; print("hold, sessions: winners median",u.hold[w].median(),"losers",u.hold[~w].median(),"| stopped at -1R or worse",round((u.R<=-.99).mean(),3),"| sold under the 50-day at a smaller loss",round(((u.R>-.99)&~w).mean(),3),"| winners",round(w.mean(),3),"| winners capped at 10R",round(np.minimum(u.R,10).mean(),2),"under half, RS 70+, capped",round(np.minimum(keep["under half, RS 70+","s50a"].R,10).mean(),2))
    # gap with an interval: whole months redrawn 2,000 times
    mon=(dates.astype("datetime64[M]").astype(int)); rg=np.random.default_rng(3)
    for lab,a,b in (("half+ RS 70+ vs under half RS 70+",u,keep["under half, RS 70+","s50a"]),("half+ RS 70+ vs under half, any RS",u,keep["under half","s50a"])):
        ms=np.unique(mon[np.r_[a.k,b.k]]); A1=a.groupby(mon[a.k]).R.agg(["sum","size"]).reindex(ms).fillna(0).to_numpy(); B1=b.groupby(mon[b.k]).R.agg(["sum","size"]).reindex(ms).fillna(0).to_numpy(); g=[]
        for _ in range(2000): i=rg.integers(0,len(ms),len(ms)); x,y=A1[i].sum(0),B1[i].sum(0); g.append(x[0]/x[1]-y[0]/y[1])
        print(lab,"gap",round(a.R.mean()-b.R.mean(),2),"90% interval",np.percentile(g,[5,95]).round(2))
    # same night, RS 70+ only: half back minus under half
    c=r7.assign(cb=r7.rec>=.5).groupby(["k","cb"]).P_s50a.mean().unstack().dropna(); d=c[True]-c[False]; print("same night, RS 70+: nights",len(d),"mean gap",round(d.mean(),2),"nights ahead",round((d>0).mean(),2),"t",round(d.mean()/d.std()*len(d)**.5,1))
    # yearly, and luck: whole breaks swap their won-back history (as after_break_daily.py), one position at a time re-picked every time
    for x in ("s50a","t60"):
        a,b=keep["half+, RS 70+",x],keep["under half",x]; c=keep["under half, RS 70+",x]; print(x,pd.DataFrame(dict(half=a.groupby(yrs[a.k]).R.mean(),under=b.groupby(yrs[b.k]).R.mean(),under_rs70=c.groupby(yrs[c.k]).R.mean())).round(2).T.to_string())
    o=X.copy(); o["cb"]=o.rec>=.5; ev=o.pivot_table(index="e",columns="d",values="cb",aggfunc="first").reindex(columns=range(21,121)).ffill(axis=1).bfill(axis=1).fillna(0).astype(float).to_numpy()
    ei=pd.Series(range(len(ev)),index=np.sort(o.e.unique()))[o.e].to_numpy(); di=o.d.to_numpy()-21; rng=np.random.default_rng(5)
    qt=pd.factorize(o.groupby("e").k.first().sort_index().map(lambda k:str(dates[k].astype("datetime64[M]").astype(int)//3)))[0]
    def perm(within):   # breaks swap histories with any break, or only with breaks of the same quarter
        if not within: return rng.permutation(len(ev))
        p=np.arange(len(ev))
        for q in np.unique(qt): i=np.flatnonzero(qt==q); p[i]=rng.permutation(i)
        return p
    for x,within in (("s50a",False),("s50a",True),("t60",True)):
        real=one(o[o.cb],x).R.mean()-one(o[~o.cb],x).R.mean(); g=[]
        for q in range(60): c=ev[perm(within)[ei],di]>0; g.append(one(o[c],x).R.mean()-one(o[~c],x).R.mean())
        print(x,"swaps inside the quarter" if within else "swaps across all years","gap half vs under, all RS",round(real,3),"luck gets there",(np.array(g)>=real).mean()*100,"%, mean",round(np.mean(g),3),"95th",round(np.percentile(g,95),3))
