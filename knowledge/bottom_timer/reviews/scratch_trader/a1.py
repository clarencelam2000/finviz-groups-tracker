import sys; sys.path.insert(0,'/mnt/project-files/bottom-timer/code')
import os; os.chdir('/mnt/project-files/bottom-timer/code')
import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
d=pd.read_pickle('../data/yahoo_adj.pkl')
O=d['Open']['^GSPC'].reindex(idx).values; Hh=d['High']['^GSPC'].reindex(idx).fillna(C['^GSPC']).values
pc=np.r_[np.nan,spx[:-1]]
tr=np.nanmax(np.vstack([Hh-low,abs(Hh-pc),abs(low-pc)]),0); atr=pd.Series(tr).rolling(14).mean().values
def ens(fn,frac): return ensemble(json.load(open(fn))[:10],frac=frac)[0]
def dip(th,cd=20):
    dd=f["dd252"].values; c=dd<=-th; out=[];last=-10**9
    for t in np.flatnonzero(c):
        if t-last>=cd and not c[t-1]: out.append(t); last=t
    return np.array(out,int)
S={"main":ens("../results/tune_major_s6.json",0.3),"dip5":dip(.05),"dip10":dip(.10),"his_omega":OM}
S.update(baselines())
iwm=C['IWM'].reindex(idx).values if 'IWM' in C else None
for k,s in S.items():
    s=s[TEST[s]]; s=s[s<n-21]
    rows=[]
    for t in s:
        e=spx[t]; eo=O[t+1]
        sw=low[t-4:t+1].min(); stop=sw-0.1*atr[t]; risk=(e-stop)/e
        tstop=low[t]-0.1*atr[t]; trisk=(e-tstop)/e
        fut=low[t+1:t+21]; hit=np.flatnonzero(fut<=stop); thit=np.flatnonzero(fut<=tstop)
        r20=spx[t+20]/e-1
        Rsw = -1 if len(hit) else r20/risk
        Rt = -1 if len(thit) else r20/trisk
        rows.append(dict(gap=eo/e-1,risk_atr=(e-stop)/atr[t],risk=risk,trisk=trisk,Rsw=Rsw,stopped_sw=len(hit)>0,Rt=Rt,stopped_t=len(thit)>0,
                         from5low=e/sw-1, from20low=e/low[t-19:t+1].min()-1, atr_pct=atr[t]/e))
    r=pd.DataFrame(rows)
    print(f"\n{k} n={len(r)} gap_mean={r.gap.mean():.4f} gap_med={r.gap.median():.4f} ATR%={r.atr_pct.median():.3f}")
    print(f"  swing-low stop: risk med {r.risk.median():.3f} ({r.risk_atr.median():.1f} ATR); stopped20 {r.stopped_sw.mean():.2f}; R20 mean {r.Rsw.mean():.2f} med {r.Rsw.median():.2f}")
    print(f"  signal-day-low stop: risk med {r.trisk.median():.3f}; stopped20 {r.stopped_t.mean():.2f}; R20 mean {r.Rt.mean():.2f} med {r.Rt.median():.2f}")
    print(f"  bounce already taken: from 5d low med {r.from5low.median():.3f}, from 20d low med {r.from20low.median():.3f}")
