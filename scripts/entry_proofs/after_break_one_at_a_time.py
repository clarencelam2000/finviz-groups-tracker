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
G={"won back <25%":X[X.rec<.25],"25-50%":X[(X.rec>=.25)&(X.rec<.5)],"50-75%":X[(X.rec>=.5)&(X.rec<.75)],"75%+":X[X.rec>=.75],"half+, RS 70+":X[(X.rec>=.5)&(X.rs>=70)],"half+, RS under 70":X[(X.rec>=.5)&(X.rs<70)],"under half":X[X.rec<.5],"Top 30 by RS":pd.DataFrame(dict(k=K[m],j=J[m]))}
if __name__=="__main__":
    rows=[]; keep={}
    for x in ("s50a","t60","ch3"):
        for g,z in G.items(): u=one(z,x); keep[g,x]=u; rows.append(dict(grp=g,ex=x,**st(u.R,u.k),hold=u.hold.median()))
    tab(rows); pd.to_pickle(keep,W/"oneat.pkl")
    # yearly, and luck: whole breaks swap their won-back history (as after_break_daily.py), one position at a time re-picked every time
    for x in ("s50a","t60"):
        a,b=keep["half+, RS 70+",x],keep["under half",x]; ya,yb=a.groupby(yrs[a.k]).R.mean(),b.groupby(yrs[b.k]).R.mean(); print(x,pd.DataFrame(dict(half=ya,under=yb)).round(2).T.to_string())
    o=X.copy(); o["cb"]=o.rec>=.5; ev=o.pivot_table(index="e",columns="d",values="cb",aggfunc="first").reindex(columns=range(21,121)).ffill(axis=1).bfill(axis=1).fillna(0).astype(float).to_numpy()
    ei=pd.Series(range(len(ev)),index=np.sort(o.e.unique()))[o.e].to_numpy(); di=o.d.to_numpy()-21; rng=np.random.default_rng(5)
    for x in ("s50a","t60"):
        real=one(o[o.cb],x).R.mean()-one(o[~o.cb],x).R.mean(); g=[]
        for q in range(100): c=ev[rng.permutation(len(ev))[ei],di]>0; g.append(one(o[c],x).R.mean()-one(o[~c],x).R.mean())
        print(x,"gap half vs under, all RS",round(real,3),"luck gets there",(np.array(g)>=real).mean()*100,"%, 95th",round(np.percentile(g,95),3))
