"""sizing_lib.py: random 80% versions of the list, each rule against flat on the same versions.
"""
from account import *
X=pd.read_pickle(W/"lab30f.pkl").sort_values(["k","rk1"]).reset_index(drop=True)
def trail_med(v,n=250): return pd.Series(np.asarray(v,float)).rolling(n,min_periods=100).median().shift(1).to_numpy()
def cond(v,thr=None):
    v=np.asarray(v,float); thr=trail_med(v) if thr is None else np.full(len(v),float(thr)); return np.where(np.isfinite(v)&np.isfinite(thr),(v>=thr).astype(float),np.nan)
def paths(n,seed=7,sub=.8):
    rng=np.random.default_rng(seed); P=[]
    for z in range(n):
        keep=rng.random(len(X))<sub; o=np.lexsort((rng.random(len(X)),X.k.to_numpy())); P.append((X.iloc[o],o,keep[o]))
    return P
def ev(r,P,**k): return pd.DataFrame([go(xo,np.asarray(r)[o],use=kp,**k) for xo,o,kp in P])
def summ(nm,d,F,av):
    return dict(rule=nm,avgr=av*100,CAGR=d.CAGR.median(),DD=d.DD.median(),MAR=d.MAR.median(),M1=d.M1.median(),M2=d.M2.median(),C1=d.C1.median(),C2=d.C2.median(),beat=(d.MAR>F.MAR).mean()*100,b1=(d.M1>F.M1).mean()*100,b2=(d.M2>F.M2).mean()*100,bC=(d.CAGR>F.CAGR).mean()*100)
def tier(n,vals): return np.asarray(vals)[np.asarray(n,int)]
z0=lambda c:np.nan_to_num(c,nan=0.5)
