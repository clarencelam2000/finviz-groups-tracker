"""fetch_hourly.py (step 2, needs the network): Yahoo 60-minute bars (about 730 sessions back, so the start moves with the run
date) for every liquid panel name with RS 80+ on any session since 2023-10 -> W/h60/<ticker>.npz. About 8 minutes, paced.
"""
import time, threading, numpy as np, requests
from concurrent.futures import ThreadPoolExecutor
from paths import W
OUT=W/"h60"; OUT.mkdir(exist_ok=True)
b=np.load(W/"base.npz"); d=b["dates"]; m=d>=np.datetime64("2023-10-01")
ok=((b["RS"][m]>=80)&b["liq"][m]).any(0); T=[str(x) for x in b["tick"][ok]]+["SPY","QQQ"]
T=sorted(set(T)); print(len(T),flush=True)
lock=threading.Lock(); last=[0.]
S=requests.Session(); S.headers["User-Agent"]="Mozilla/5.0"
def one(t):
    f=OUT/f"{t}.npz"
    if f.exists(): return 1
    for rng in ("730d","max"):
        for a in range(4):
            with lock:
                w=last[0]+0.22-time.time()
                if w>0: time.sleep(w)
                last[0]=time.time()
            try: r=S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}",params=dict(range=rng,interval="60m",includePrePost="false",events="split"),timeout=30)
            except Exception: time.sleep(3); continue
            if r.status_code==429: time.sleep(20*(a+1)); continue
            if r.status_code!=200: break
            try:
                x=r.json()["chart"]["result"][0]; q=x["indicators"]["quote"][0]; ts=np.array(x["timestamp"],np.int64)
                A=np.array([[np.nan if v is None else v for v in q[k]] for k in ("open","high","low","close","volume")],float).T
                np.savez_compressed(f,ts=ts,x=A,off=x["meta"].get("gmtoffset",0)); return 1
            except Exception: break
    print("fail",t,flush=True); return 0
with ThreadPoolExecutor(3) as ex: r=list(ex.map(one,T))
print("ok",sum(r),"of",len(T))
