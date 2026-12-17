import sys, math
import numpy as np, pandas as pd
exec(open('engine10y.py').read().split('def engine(')[0])
import analyze_r_expectancy as are
from analyze_radar_stages import SLIPPAGE_ATR, MAX_HOLD, setup_triggers
T = pd.read_pickle(OUT/'trades_engine.pkl')
sub = T[T['live_rs_top20'] | (np.random.default_rng(1).random(len(T)) < 0.03)].copy()
def eng(j, fill, stop0, o,h,l,c,s20,s50,a,pdh, be=1.0, two=True, trims=True, sev=True, trail20=True):
    n=len(c); risk=fill-stop0
    if pdh and l[j]<=stop0: return stop0,0,0.0
    cur=floor=stop0; basis="20ma"; caution=0; top=0; qty=1.0; proceeds=0.0; end=min(n-1,j+MAX_HOLD)
    for k in range(j+1,end+1):
        if l[k]<=cur: return (o[k] if o[k]<cur else cur), 1-qty, proceeds
        if s50[k]==s50[k] and c[k]<s50[k]: return c[k],1-qty,proceeds
        if sev and a[k]==a[k] and a[k]>0 and (c[k-1]-c[k])/a[k]>=3: return c[k],1-qty,proceeds
        if two and s20[k]==s20[k]:
            if c[k]<s20[k]:
                caution+=1
                if caution>=2: return c[k],1-qty,proceeds
            else: caution=0
        if be and (h[k]-fill)/risk>=be: floor=max(floor,fill)
        if trail20:
            want="50ma" if (s50[k]==s50[k] and s50[k]>fill) else "20ma"
            trail=s50[k] if want=="50ma" else s20[k]
        else:
            want="50ma"; trail=s50[k] if (s50[k]==s50[k] and s50[k]>fill) else float('nan')
        if trail==trail:
            if want!=basis: cur,basis=max(floor,trail),want
            else: cur=max(cur,trail,floor)
        else: cur=max(cur,floor)
        if trims and s50[k]==s50[k] and a[k]==a[k] and a[k]>0:
            ext=(c[k]-s50[k])/a[k]
            for m in range(7,int(math.floor(ext))+1):
                if m>top: piece=qty*0.1; qty-=piece; proceeds+=piece*c[k]; top=m
    return c[end],1-qty,proceeds
VAR={"engine":{}, "no_breakeven":{"be":0}, "breakeven_2R":{"be":2.0}, "no_two_closes_20":{"two":False},
     "no_trims":{"trims":False}, "no_severe":{"sev":False}, "no_20sma_trail":{"trail20":False},
     "no_two_no_20trail":{"two":False,"trail20":False}, "only_50_close+be1":{"two":False,"trail20":False,"trims":False,"sev":False}}
res={k:[] for k in VAR}
for sym, g in sub.groupby('sym'):
    o,h,l,c=(F[k][sym].to_numpy() for k in ("open","high","low","close"))
    s20,s50,a=S20[sym].to_numpy(),S50[sym].to_numpy(),A[sym].to_numpy()
    trig=setup_triggers(o,h,l,c,E10[sym].to_numpy(),E21[sym].to_numpy(),s50)
    look={st:dict(zip(i,zip(e,s))) for st,(i,e,s) in trig.items()}
    for ridx,j,st in zip(g.index,g.j,g.setup):
        en,sp=look[st][j]; slip=SLIPPAGE_ATR*a[j-1]; risk=en+slip-sp
        for k,kw in VAR.items():
            px,sold,pr=eng(j,en,sp,o,h,l,c,s20,s50,a,st=="pdh",**kw)
            res[k].append((ridx,(pr+(1-sold)*px-slip-(en+slip))/risk))
for k in VAR:
    s=pd.Series(dict(res[k])); sub[k]=s
for grp,m in (("top20",sub.live_rs_top20),("base_3pct_sample",sub.base&~sub.live_rs_top20)):
    print("==",grp,int(m.sum()))
    for k in list(VAR)+["r_sma50","r_ema21"]:
        r=sub.loc[m,k].dropna(); w=r[r>0]; l=r[r<=0]
        print(f"{k:22s} exp {r.mean():+.3f} win {100*(r>0).mean():4.1f}% avgW {w.mean():5.2f} avgL {l.mean():5.2f} 10R+ {100*(r>=10).mean():4.2f}%")
