"""sizing_second_list.py: the same rules on a second list, the leader comebacks.
"""
from core import *
for lab,f in (("lab30","lab30f.pkl"),):
    X=pd.read_pickle(W/f); 
    for y,g in X.groupby("year"): 
        hot=g.d5_win>=.2; print(y,"hot",round(g.R[hot].mean(),2),int(hot.sum()),"cold",round(g.R[~hot&g.d5_win.notna()].mean(),2),int((~hot&g.d5_win.notna()).sum()))
z=pd.read_pickle(W/"trig15.pkl"); z=z[(z.op==1)&(z.d>=21)&(z.rec>=.5)&(z.nm=="pdh")].sort_values("k"); k,j=z.k.to_numpy(),z.j.to_numpy(); a=A[j,k]; en=C[j,k]; s=np.minimum(L[j,k]-.1*a,en-.01*a)
R,xi,_,_,_=sim(k,j,en,s,a,"s50a"); ri=en-s+.04*a; w=np.full(len(z),np.nan)
for q in range(len(z)):
    i=np.arange(np.searchsorted(k,k[q]-5),np.searchsorted(k,k[q])); 
    if len(i)>=3: p=k[q]-1; m=np.where(xi[i]<=p,R[i],(C[j[i],p]-en[i]-.04*a[i])/ri[i]); w[q]=(m>0).mean()
b=pd.cut(w,[-1,.1,.2,.3,.4,.5,1]); print(pd.DataFrame(dict(b=b,R=R,h=yrs[k]<=2021)).groupby(["h","b"],observed=True).R.agg(["mean","size"]).unstack(0).round(2).to_string())

from account import *
z=pd.read_pickle(W/"trig15.pkl"); z=z[(z.op==1)&(z.d>=21)&(z.rec>=.5)&(z.nm=="ur")&(z.rs>=70)].sort_values("k").reset_index(drop=True); k,j=z.k.to_numpy(np.int64),z.j.to_numpy(np.int64); a=A[j,k]; en=C[j,k]; s=L[j,k]-.1*a
R,xi,w,_,_=sim(k,j,en,s,a,"s50"); ri=en-s+.04*a
X=pd.DataFrame(dict(k=k,j=j,entry=en,stop=s,atr=a,xi=xi,xpx=R*ri+en+.04*a-0*a,why=np.where(w==3,"open","x"),R=R)); X["xpx"]=X.xpx-.0*a
h=np.full(len(X),np.nan)
for q in range(len(X)):
    i=np.arange(np.searchsorted(k,k[q]-5),np.searchsorted(k,k[q]))
    if len(i)>=3: p=k[q]-1; h[q]=(np.where(xi[i]<=p,R[i],(C[j[i],p]-en[i]-.04*a[i])/ri[i])>0).mean()
X["h"]=h; import pq; mk=pq.read(LG+"/next/sizing/market_daily.parquet"); X["br"]=mk.lead_above50.to_numpy()[X.k-1]
print(len(X),X.R.mean(),X.groupby(pd.cut(X.h,[-1,.1,.2,.3,.5,1])).R.agg(["mean","size"]).round(2).T.to_string())
rng=np.random.default_rng(3); P=[(o,(rng.random(len(X))<.8)) for o in [np.lexsort((rng.random(len(X)),X.k.to_numpy())) for _ in range(80)]]
def ev(r): return pd.DataFrame([go(X.iloc[o],r[o],use=u) for o,u in P])
F=ev(np.full(len(X),.005)); rows=[]
for n,r in (("flat .5",np.full(len(X),.005)),("flat .3",np.full(len(X),.003)),("h>=.1",np.where(X.h>=.1,.005,.002)),("h>=.2",np.where(X.h>=.2,.005,.002)),("h>=.3",np.where(X.h>=.3,.005,.002)),("h<.2",np.where(X.h>=.2,.002,.005)),("breadth65",np.where(X.br>=65,.005,.002))):
    d=ev(r); rows.append(dict(rule=n,CAGR=d.CAGR.median(),DD=d.DD.median(),MAR=d.MAR.median(),M1=d.M1.median(),M2=d.M2.median(),beat=(d.MAR>F.MAR).mean()*100,b1=(d.M1>F.M1).mean()*100,b2=(d.M2>F.M2).mean()*100))
tab(rows)
