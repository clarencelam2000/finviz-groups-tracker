"""BOTTOM-CONFIRM round 2 review (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# ruff: noqa: F821, E401, E702
# Fair null for the XLF lead (from the round-2 review): the real XLF/SPY ratio shifted by a random year or more keeps the sign persistent within a low.
import sys; sys.path.insert(0,"code")
import pandas as pd,numpy as np,warnings; warnings.filterwarnings("ignore")
src=open("code/eval2.py").read().split("spx=D[D.mkt")[0].replace('D=D[(D.low_date<"2023-01-01")&D.held20.notna()]','D=D[D.held20.notna()]')
exec(src)
A=pd.read_pickle("data/yahoo_adj.pkl"); E=pd.read_pickle("raw/extra_yahoo.pkl")
def S(f,s):
    for X in (E,A):
        if (f,s) in X.columns:
            x=X[(f,s)].dropna()
            if len(x): return x
r=np.log(S("Close","XLF")/S("Close","SPY")).dropna()
# reproduce sign
rt=r.reindex(D.date).values; rl=r.reindex(D.low_date).values
rep=np.where(np.isnan(rt)|np.isnan(rl),np.nan,(rt>rl).astype(float))
m=D.G_xlf_sl.notna()&~np.isnan(rep); print("reproduce agree",(D.G_xlf_sl[m].values==rep[m.values]).mean(), m.sum())
spx=D[D.mkt=="^GSPC"]; usd=D[D.mkt.isin(US)]
sets={"find":spx[spx.low_date<"2009-01-01"],"check":spx[(spx.low_date>="2009-01-01")&(spx.low_date<"2023-01-01")],"lockUS":usd[usd.low_date>="2023-01-01"]}
real={k:one(v,"G_xlf_sl",boot=50) for k,v in sets.items()}; print({k:(v["n"],v["dR"]) for k,v in real.items()})
# calendar-shift null: recompute sign with ratio shifted by k trading days (|k|>=250)
vals=r.values; idx=r.index; pos=pd.Series(np.arange(len(idx)),index=idx)
rng=np.random.default_rng(7); res=[]
for it in range(300):
    k=int(rng.integers(250,len(idx)-250))*(1 if rng.random()<.5 else -1)
    sh=np.roll(vals,k); rs=pd.Series(sh,index=idx)
    out={}
    for nm,d in sets.items():
        d=d.copy(); a=rs.reindex(d.date).values; b=rs.reindex(d.low_date).values
        d["Z"]=np.where(np.isnan(a)|np.isnan(b),np.nan,(a>b).astype(float)); o=one(d,"Z",boot=10) or {}
        out[nm]=o.get("dR"); out[nm+"_n"]=o.get("n")
    res.append(out)
N=pd.DataFrame(res); print(N.describe().round(3).to_string())
print("P(find>=%.2f & check>=%.2f)"%(real["find"]["dR"],real["check"]["dR"]),((N.find>=real["find"]["dR"])&(N.check>=real["check"]["dR"])).mean())
print("shift p95",N.find.quantile(.95).round(3),N.check.quantile(.95).round(3),"lockUS p95",N.lockUS.quantile(.95).round(3),"P(lock>=real)",(N.lockUS>=real["lockUS"]["dR"]).mean())
print("P(both>=0.49)",((N.find>=0.49)&(N.check>=0.49)).mean())
N.to_csv("results/signs2_shiftnull.csv",index=False)
