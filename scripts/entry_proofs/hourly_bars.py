"""hourly_bars.py (step 3): W/h60 -> W/hourly.npz, [name][session][7 bars][O H L C], regular session only.
"""
from core import *
import os
from datetime import datetime
from zoneinfo import ZoneInfo
F=str(W/"h60")+"/"
def build():
    di={d:i for i,d in enumerate(dates)}
    d0=np.searchsorted(dates,np.datetime64("2023-12-01")); M=len(tick)
    B=np.full((M,N-d0,7,4),np.nan,np.float32); NB=np.zeros((M,N-d0),np.int8)
    z=ZoneInfo("America/New_York"); cache={}
    for f in os.listdir(F):
        t=f[:-4]
        if t not in tix: continue
        j=tix[t]; q=np.load(F+f); ts,x=q["ts"],q["x"]
        ok=np.isfinite(x[:,:4]).all(1); ts,x=ts[ok],x[ok]
        for s,row in zip(ts.tolist(),x[:,:4]):
            k=cache.get(s)
            if k is None:
                u=datetime.fromtimestamp(s,z); i=di.get(np.datetime64(u.date())); m=u.hour*60+u.minute
                k=(i,(m-570)//60 if 570<=m<960 else -1); cache[s]=k
            i,b=k
            if i is None or b<0 or b>6 or i<d0: continue
            B[j,i-d0,b]=row; NB[j,i-d0]+=1
    np.savez(W/"hourly.npz",B=B,NB=NB,d0=d0); print(B.shape,(NB>=6).sum())
if __name__=="__main__": build()
