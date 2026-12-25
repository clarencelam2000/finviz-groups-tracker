"""after_break_daily.py (step 5): the share-won-back checks on ten years of daily bars.
Entry: next session's break of the prior day's high, stop 1 ATR under the fill, and a day that touches both counts as stopped.
"""
from core import *
X=pd.read_pickle(W/"trig15.pkl"); X=X[X.d>=21].reset_index(drop=True)
z=X[X.nm=="pdh"].copy(); k,j=z.k.to_numpy(),z.j.to_numpy(); a=A[j,k-1]; en=np.maximum(O[j,k],H[j,k-1]); s=en-a
for x in ("s50","s50a","t60"):
    R,xi,w,f,g=sim(k,j,en,s,a,x); hit=L[j,k]<=s; z["P_"+x]=np.where(hit,-1.,R); z["ph_"+x]=np.where(hit,0,xi-k)
z.to_pickle(W/"pdh1atr.pkl")
z["cb"]=(z.op==1)&(z.rec>=.5); z["grp"]=np.where(z.op==0,"new high made",np.where(z.rec>=.5,np.where(z.rs>=70,"comeback RS70+","comeback RS<70"),np.where(z.rs>=50,"<half back, RS50+","<half back, RS<50")))
rows=[]
for g,u in z.groupby("grp"):
    for x in ("s50a","t60"): r=dict(grp=g,ex=x,**st(u["P_"+x],u.k)); r["names"]=u.j.nunique(); r["breaks"]=u.e.nunique(); rows.append(r)
print("PDH break, 1 ATR stop, harsh same-day"); tab(rows)
o=z[z.op==1].copy(); o["yr"]=yrs[o.k]
print(o.groupby(["yr","cb"]).P_s50a.agg(["mean","size"]).unstack().round(2).to_string()); print(o.groupby(["yr","cb"]).P_t60.mean().unstack().round(2).to_string())
# dose of share won back
b=pd.cut(o.rec,[-9,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.01]); print(o.groupby(b,observed=True).agg(n=("P_t60","size"),s50a=("P_s50a","mean"),t60=("P_t60","mean"),win=("P_t60",lambda v:(v>0).mean())).round(2).T.to_string())
for h,m in (("2018-21",o.yr<=2021),("2022-26",o.yr>=2022)): print(h,o[m].groupby(pd.cut(o[m].rec,[-9,.25,.5,.75,1.01]),observed=True)[["P_s50a","P_t60"]].mean().round(2).T.to_string())
# same-day comparison and drop-by-name
for x in ("P_s50a","P_t60"):
    dm=o.groupby("k")[x].transform("mean"); 
    q=o.assign(v=o[x]-dm); c=o.groupby(["k","cb"])[x].mean().unstack().dropna(); print(x,"same-day gap (days with both)",len(c),(c[True]-c[False]).mean().round(3), "share of days ahead",((c[True]-c[False])>0).mean().round(3))
    n=o[o.cb].groupby("j")[x].sum().sort_values(); tot=o[o.cb][x].sum(); N=o.cb.sum()
    top=n.index[-3:]; bot=n.index[:3]; u=o[o.cb]
    print("  comeback",u[x].mean().round(3),"w/o best 3 names",u[~u.j.isin(top)][x].mean().round(3),"w/o best & worst 3",u[~u.j.isin(list(top)+list(bot))][x].mean().round(3),[tick[i] for i in top], " rest w/o its best 3:", o[~o.cb&~o.j.isin(o[~o.cb].groupby('j')[x].sum().sort_values().index[-3:])][x].mean().round(3))
# luck: whole breaks swap their "won back" history with another break (same session count), 300 times
rng=np.random.default_rng(5); ev=o.pivot_table(index="e",columns="d",values="cb",aggfunc="first").reindex(columns=range(21,121)); M=ev.to_numpy(object); M=np.where(pd.isna(M),np.nan,M).astype(float); M=pd.DataFrame(M).ffill(axis=1).bfill(axis=1).fillna(0).to_numpy()
ei=pd.Series(range(len(ev)),index=ev.index)[o.e].to_numpy(); di=o.d.to_numpy()-21
for x in ("P_s50a","P_t60"):
    v=o[x].to_numpy(); ok=np.isfinite(v); real=v[o.cb.to_numpy()&ok].mean()-v[~o.cb.to_numpy()&ok].mean(); g=[]
    for q in range(300):
        c=M[rng.permutation(len(M))[ei],di]>0; g.append(v[c&ok].mean()-v[~c&ok].mean())
    print(x,"gap",round(real,3),"luck gets there",(np.array(g)>=real).mean()*100,"% ; 95th",round(np.percentile(g,95),3))

# ---- against the app's health score, the Top 30 / Top 100 baseline, and the odds of a new high ----
import json
z=pd.read_pickle(W/"pdh1atr.pkl"); z=z[z.op==1].copy(); k,j=z.k.to_numpy()-1,z.j.to_numpy()
ind=json.load(open(LG+"/panel/industry_members.json"))["industries"]; t2={}
for g,m in ind.items():
    for t in m: t2.setdefault(t,g)
grp={}
for i,t in enumerate(tick): 
    if t in t2: grp.setdefault(t2[t],[]).append(i)
PM=np.full(RS.shape,np.nan,np.float32)
import warnings; warnings.simplefilter("ignore")
for g,m in grp.items():
    if len(m)<4: continue
    for i in m:
        o=[q for q in m if q!=i]; v=RS[o]; cnt=np.isfinite(v).sum(0); md=np.nanmedian(v,0); PM[i]=np.where(cnt>=3,md,np.nan)
np.save(W/"peermed.npy",PM)
d2=C[j,k]/S200[j,k]-1; pm=np.nan_to_num(PM[j,k]); 
z["lh"]=(d2>=.10).astype(int)+(pm>=75)+(C[j,k]>S50[j,k])-(d2<0).astype(int)-(RS[j,k]<80).astype(int)
z["cb"]=z.rec>=.5
for x in ("P_s50a","P_t60"): print(x); print(z.groupby([z.lh,"cb"])[x].agg(["mean","size"]).unstack().round(2).to_string())
for h,m in (("h1",yrs[z.k]<=2021),("h2",yrs[z.k]>=2022)): print(h); print(z[m].groupby([z[m].lh,"cb"]).P_t60.mean().unstack().round(2).T.to_string())
# baseline: the Top 30 / Top 100 by RS, same entry, every session
RK=np.load(W/"RK.npy"); 
for top in (30,100):
    J,K=np.nonzero((H[:,1:]>H[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=top)); K=K+1; m=K>=300; J,K=J[m],K[m]; a=A[J,K-1]; en=np.maximum(O[J,K],H[J,K-1]); s=en-a; hit=L[J,K]<=s
    for x in ("s50a","t60"): R=np.where(hit,-1.,sim(K,J,en,s,a,x)[0]); print("Top",top,x,{a:(round(float(b),2) if not isinstance(b,str) else b) for a,b in st(R,K).items()})
# path: new high within 60/120 sessions, by state at day 21/40/60 after the break
ev=pd.read_pickle(W/"ev15.pkl"); X=pd.read_pickle(W/"trig15.pkl"); X=X[(X.nm=="any")&(X.op==1)]
for d in (21,40,60,90):
    u=X[X.d==d]; r=[]
    for h in (60,120):
        f=np.array([np.nanmax(C[jj,kk:kk+h+1])>p if kk+h<N else np.nan for jj,kk,p in zip(u.j,u.k,ev.pk.to_numpy()[u.e])],float); 
        for n,m in (("half+ back",u.rec>=.5),("under half",u.rec<.5)): r.append((h,n,round(np.nanmean(f[m])*100,1),int(m.sum())))
    print("day",d,r)

# ---- does the waiting time matter once the share is known? ----
X=pd.read_pickle(W/"trig15.pkl"); z=X[(X.nm=="pdh")&(X.op==1)].copy(); k,j=z.k.to_numpy(),z.j.to_numpy(); a=A[j,k-1]; en=np.maximum(O[j,k],H[j,k-1]); s=en-a; hit=L[j,k]<=s
for x in ("s50a","t60"): z["P_"+x]=np.where(hit,-1.,sim(k,j,en,s,a,x)[0])
rows=[]
for d0,d1 in ((1,5),(6,10),(11,20),(21,40),(41,80),(81,120)):
    for lo,hi in ((-9,.25),(.25,.5),(.5,.75),(.75,1.1)):
        u=z[(z.d>=d0)&(z.d<=d1)&(z.rec>=lo)&(z.rec<hi)]; rows.append(dict(d=f"{d0}-{d1}",rec=f"{lo}-{hi}",n=len(u),brk=u.e.nunique(),s50a=u.P_s50a.mean(),t60=u.P_t60.mean(),h1=u.P_t60[yrs[u.k]<=2021].mean(),h2=u.P_t60[yrs[u.k]>=2022].mean()))
tab(rows)

# ---- by year and QQQ vs its 200-day ----
z=pd.read_pickle(W/"pdh1atr.pkl"); z=z[z.op==1].copy(); z["up"]=Q200[z.k-1]; z["cb"]=z.rec>=.5; z["yr"]=yrs[z.k]
z["key"]=np.where(z.cb,"CB","UH")+np.where(z.up,"_up","_dn")
print(pd.concat([z.pivot_table(index="yr",columns="key",values="P_t60",aggfunc=f).round(2) for f in ("mean","size")],axis=1).to_string())
seg=np.zeros(N,int); seg[np.flatnonzero(np.diff(Q200.astype(int)))+1]=1; z["seg"]=np.cumsum(seg)[z.k-1]
q=z.groupby(["key","seg"]).agg(R=("P_t60","mean"),n=("P_t60","size"),d0=("k",lambda v:dates[v.min()]),d1=("k",lambda v:dates[v.max()])); print(q[q.n>=300].round(2).to_string())
# second list for the sizing facts: comeback PDH trades sized by recent-entry hit rate
