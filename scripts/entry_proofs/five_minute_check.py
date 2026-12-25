"""five_minute_check.py (step 8): the same signals on hourly and on 5-minute bars (the repo's `bars` branch, from 2026-09-11).
Needs: git fetch --depth 1 origin bars (read from FETCH_HEAD, or set BARS_REF).
"""
from walk import *
import subprocess, gzip, os
if not (W/"five.npz").exists():
    R=str(REPO); ref=os.environ.get("BARS_REF","FETCH_HEAD"); fs=[x for x in subprocess.run(["git","-C",R,"ls-tree","--name-only",ref+":5m/2026"],capture_output=True,text=True).stdout.split()]
    di={str(d):i for i,d in enumerate(dates)}; d0=di["2026-09-11"]; B=np.full((len(tick),N-d0,78,4),np.nan,np.float32); NB=np.zeros((len(tick),N-d0),np.int8)
    import polars as pl
    for f in fs:
        d=pl.read_csv(gzip.decompress(subprocess.run(["git","-C",R,"show",ref+":5m/2026/"+f],capture_output=True).stdout),columns=["ticker","ts_et","open","high","low","close"])
        t=d["ticker"].to_list(); ts=d["ts_et"].to_list(); x=d.select(["open","high","low","close"]).cast(pl.Float64,strict=False).to_numpy()
        j=np.array([tix.get(a,-1) for a in t]); i=np.array([di.get(a[:10],-1) for a in ts]); m=np.array([(int(a[11:13])*60+int(a[14:16])-570)//5 for a in ts])
        ok=(j>=0)&(i>=d0)&(m>=0)&(m<78)&np.isfinite(x).all(1); B[j[ok],i[ok]-d0,m[ok]]=x[ok]
    NB=np.minimum(np.isfinite(B[...,0]).sum(2),120).astype(np.int8); np.savez(W/"five.npz",B=B,NB=NB,d0=d0)
q=np.load(W/"five.npz"); B5=q["B"].astype(float); N5=q["NB"]; D5=int(q["d0"])
RK=np.load(W/"RK.npy"); rows=[]
for kind,nm in ((0,"PDH break"),(1,"U&R")):
    c=(H[:,1:]>H[:,:-1]) if kind==0 else (L[:,1:]<L[:,:-1]); j,k=np.nonzero(c&(np.nan_to_num(RK[:,:-1],nan=9e9)<=300)); k=k+1; m=k>=D5; j,k=j[m].astype(np.int64),k[m].astype(np.int64)
    lv=H[j,k-1] if kind==0 else L[j,k-1]; a=A[j,k-1]; pl_=L[j,k-1]
    for sk in ((0,1,2,3,4) if kind==0 else (0,1,3,4)):
        h=walk(k,j,lv,a,pl_,kind,sk,HB,HN,HD0,C); f=walk(k,j,lv,a,pl_,kind,sk,B5,N5,D5,C,0.02,60); ok=(h[3]==1)&(f[3]==1)
        fh,ff=np.isfinite(h[0]),np.isfinite(f[0]); b=ok&fh&ff
        def rr(w,k=k,j=j,a=a): R=sim(k,j,w[0],w[1],a,"s50")[0]; return np.where(w[2]==1,-1.,R)
        rh,r5=rr(h),rr(f)
        rows.append(dict(entry=nm,stop=SN[sk],n=int(b.sum()),fill_h=fh[ok].mean()*100,fill_5=ff[ok].mean()*100,w_h=np.nanmedian(((h[0]-h[1])/a)[b]),w_5=np.nanmedian(((f[0]-f[1])/a)[b]),sd_h=h[2][b].mean()*100,sd_5=f[2][b].mean()*100,R_h=np.nanmean(rh[b]),R_5=np.nanmean(r5[b]),R_h_all=np.nanmean(rh[ok&fh]),R_5_all=np.nanmean(r5[ok&ff]),same_fill=np.mean(np.abs(h[0][b]/f[0][b]-1)<.002)*100))
tab(rows)

q=np.load(W/"five.npz"); B5=q["B"].astype(float); N5=q["NB"]; D5=int(q["d0"]); RK=np.load(W/"RK.npy")
j,k=np.nonzero((L[:,1:]<L[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=300)); k=k+1; m=k>=D5; j,k=j[m].astype(np.int64),k[m].astype(np.int64); a=A[j,k-1]; pl_=L[j,k-1]; og=(O[j,k]-pl_)/a; rk=RK[j,k-1]
for sk in (0,4):
  for lab,(BB,NN,DD,mb) in dict(hourly=(HB,HN,HD0,4),five=(B5,N5,D5,60)).items():
    w=walk(k,j,pl_,a,pl_,1,sk,BB,NN,DD,C,0.02,mb); R=np.where(w[2]==1,-1.,sim(k,j,w[0],w[1],a,"s50")[0]); d=pd.DataFrame(dict(og=og,rk=rk,R=R,sd=w[2],ok=w[3],f=np.isfinite(w[0]),wd=(w[0]-w[1])/a)); d=d[d.ok==1]
    print(SN[sk],lab,"by open:"); print(d.groupby(pd.cut(d.og,[-9,-.25,0,.25,.5,1,9]),observed=True).apply(lambda u:pd.Series(dict(n=len(u),fill=u.f.mean()*100,sd=u.sd[u.f].mean()*100,w=u.wd.median(),R=u.R[u.f].mean()))).round(2).T.to_string())
    if sk==0: print("by width:"); e=d[d.f]; print(e.groupby(pd.cut(e.wd,[0,.15,.25,.35,.5,.75,9]),observed=True).agg(n=("R","size"),sd=("sd","mean"),R=("R","mean")).round(2).T.to_string())
