"""ur_open.py (step 7): U&R entries by how far the open sits above the prior low (in ATR): ten years bought at the close, then hourly fills, then luck.
"""
from walk import *
import pickle
# rank by RS among liquid names at the prior close (ties by 63-day return)
r63=C/np.concatenate([np.full((C.shape[0],63),np.nan),C[:,:-63]],1)
key=np.where(LIQ&np.isfinite(RS),RS+np.clip(np.nan_to_num(r63),0,50)/1000,np.nan)
for t in ("QQQ","SPY"): key[tix[t]]=np.nan
RK=pd.DataFrame(-key).rank(axis=0,method="first").to_numpy(); np.save(W/"RK.npy",RK)
print("top30 on last day:",[tick[i] for i in np.argsort(RK[:,-1])[:30]])
j,k=np.nonzero((L[:,1:]<L[:,:-1])&(np.fmax(RK[:,:-1],0)<=100)&np.isfinite(RK[:,:-1])); k=k+1
E=pd.DataFrame(dict(j=j,k=k,rk=RK[j,k-1])); E=E[E.k>=260]
j,k=E.j.to_numpy(),E.k.to_numpy(); a=A[j,k-1]
E["og"]=(O[j,k]-L[j,k-1])/a; E["cl_ok"]=C[j,k]>L[j,k-1]; E["dep"]=(L[j,k-1]-L[j,k])/a; E["ogc"]=(O[j,k]-C[j,k-1])/a
en=C[j,k]; s=L[j,k]-BUF*A[j,k]; E["w"]=(en-s)/A[j,k]
for x in ("s50","t60","s50a"):
    E["R_"+x],xi,w,f,g=sim(k,j,en,s,A[j,k],x); E["R1_"+x]=sim(k,j,en,en-A[j,k],A[j,k],x)[0]
E.to_pickle(W/"ur_daily.pkl")
bins=[-50,-1,-.5,-.25,0,.25,.5,.75,1,1.5,50]
for top in (20,30,100):
    rows=[]; Z=E[(E.rk<=top)&E.cl_ok]; b=pd.cut(Z.og,bins)
    for iv in b.cat.categories:
        z=Z[b==iv]; r=dict(top=top,og=str(iv)); r.update(st(z.R_s50,z.k)); r["t60"]=z.R_t60.mean(); r["R1a"]=z.R1_s50.mean(); r["w"]=z.w.median(); r["okshare"]=E[(E.rk<=top)][pd.cut(E[E.rk<=top].og,bins)==iv].cl_ok.mean(); rows.append(r)
    tab(rows)

RK=np.load(W/"RK.npy"); jj,kk=np.nonzero((L[:,1:]<L[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=100)); kk=kk+1; m=kk>=HD0; jj,kk=jj[m],kk[m]
a=A[jj,kk-1]; pl=L[jj,kk-1]; base=pd.DataFrame(dict(j=jj,k=kk,rk=RK[jj,kk-1],og=(O[jj,kk]-pl)/a,up=Q200[kk-1]))
Ts={}
for sk in (0,1,3,4): Ts[sk]=pd.concat([base,trades(kk,jj,pl,1,sk)],axis=1)
pickle.dump(Ts,open(W/"ur_h.pkl","wb"))
bins=[-50,-.5,-.25,0,.1,.25,.5,.75,1,50]
def show(T,lab,rows,bins=bins,xs=("s50","t60")):
    b=pd.cut(T.og,bins)
    for iv in b.cat.categories:
        u=T[(b==iv)&(T.ok==1)]; f=u[u.en.notna()]; 
        if len(f)<20: continue
        r=dict(list=lab,og=str(iv),n=len(f),fill=len(f)/len(u)*100,sd=f.sd.mean()*100,w=f.w.median())
        for x in xs: r[x]=f["R_"+x].mean()
        r["mvATR"]=(f.R_s50*(f.w+.04)).mean(); s=np.sort(f.R_s50.dropna()); r["x3"]=s[:-3].mean(); r["x33"]=s[3:-3].mean()
        yy=dates[f.k.to_numpy()]
        cut=np.datetime64("2025-06-15"); r["h1"]=f.R_s50[yy<cut].mean(); r["h2"]=f.R_s50[yy>=cut].mean(); r["10R"]=(f.R_s50>=10).mean()*100
        rows.append(r)
for sk in (0,3,4):
    rows=[]
    for top in (20,30,100): show(Ts[sk][Ts[sk].rk<=top],f"Top{top}",rows)
    print("stop:",SN[sk]); tab(rows)

Ts=pickle.load(open(W/"ur_h.pkl","rb")); rng=np.random.default_rng(2)
B=pd.read_pickle(W/"h_ur_0.pkl"); B["og"]=(O[B.j,B.k]-L[B.j,B.k-1])/A[B.j,B.k-1]; B2=pd.read_pickle(W/"h_ur_4.pkl"); B2["og"]=B.og
sets={}
for top in (20,30,100): 
    for sk in (0,4): sets[f"Top{top} {SN[sk]}"]=Ts[sk][Ts[sk].rk<=top]
for lab,m in (("break d1-20",B.d<=20),("break d21-120",B.d>=21),("comeback",(B.d>=21)&(B.op==1)&(B.rec>=.5))): sets[lab+" owner"]=B[m]; sets[lab+" 1 ATR"]=B2[m]
g=lambda og:np.where(og<=.25,0,np.where(og<=1,1,2)); rows=[]
for n,T in sets.items():
    f=T[T.en.notna()]; q=g(f.og); yy=yrs[f.k]; r=dict(set=n)
    for z,l in enumerate(("<=.25",".25-1",">1")): u=f[q==z]; r["n"+l]=len(u); r[l]=u.R_s50.mean(); r["t60"+l]=u.R_t60.mean(); r["sd"+l]=u.sd.mean()*100
    v=f.R_s50.to_numpy(); a=q==0; gap=np.nanmean(v[a])-np.nanmean(v[~a]); 
    # luck: whole weeks swap their grades (keeps same-day clusters)
    r["gap"]=gap; L_=[]
    k=f.k.to_numpy(); 
    for z in range(200): L_.append(np.nanmean(v[np.roll(a,rng.integers(50,len(a)-50))])-np.nanmean(v[~np.roll(a,0)])) if False else L_.append((lambda s:np.nanmean(v[s])-np.nanmean(v[~s]))(rng.permutation(a)))
    r["luck%"]=(np.array(L_)>=gap).mean()*100
    for y in (2024,2025,2026): m=yy==y; r[f"g{y}"]=np.nanmean(v[m&a])-np.nanmean(v[m&~a])
    rows.append(r)
tab(rows)
