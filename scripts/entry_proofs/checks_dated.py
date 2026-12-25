"""checks_dated.py: the 6 checks on companies as they were (first pass, ours): the Lab's own builder (scripts/lab_trades.py) run on the dated
$1B+ panel of scripts/early_leaders_hold/build_wide_panel.py (names delisted before 2025 are missing) instead of today's radar names, then the same account. RS is ranked among that
day's $1B+ names. A name that stopped trading is held flat at its last price. Names with no industry on file can't fail the crowding check.
Usage: checks_dated.py [first year of the slice, default 2016] [today = cut the panel to today's radar names, as a pipeline check]. WP = folder with wide_*.npz (default the channel folder). About a minute.
"""
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/"early_leaders_hold")]
import lab_trades as lt, analyze_picks_sources as aps
from signals import rs_rank
sys.path[:0]=[str(Path(__file__).resolve().parent)]
from account import acct, cs
from paths import LG
WP=Path(os.environ.get("WP","/mnt/project-files/early-leaders/panel")); Y0=int(sys.argv[1]) if len(sys.argv)>1 else 2016
def npz(k):
    z=np.load(WP/f"wide_{k}.npz"); return z[z.files[0]]
def table():
    m=pd.read_pickle(WP/"wide_meta.pkl"); D=pd.DatetimeIndex(m["dates"]); a=int(D.searchsorted(f"{Y0}-06-01")); dt=D[a:]; nm=np.array(m["names"])
    P={k:npz(k)[a:].astype(np.float32) for k in "OHLCV"}; mc=npz("SHR")[a:]*P["C"]; raw=npz("RAW")[a:]
    C=pd.DataFrame(P["C"]); live=np.isfinite(P["C"]); CF=C.ffill().to_numpy(np.float32); dv=(C*P["V"]).rolling(20,min_periods=20).mean().to_numpy()
    uni=np.where(np.isfinite(mc),mc>=1e9,dv>=20e6)&live&(raw>=5)&~np.isin(nm,["SPY","QQQ","IWM"])
    if "today" in sys.argv:                    # pipeline check: the same data cut to today's radar names
        t={x.replace(".","-") for v in json.load(open(LG+"/panel/industry_members.json"))["industries"].values() for x in v}; uni=live&np.isin(np.char.replace(nm.astype(str),".","-"),list(t))
    RS=rs_rank(CF,uni); RS=np.where(uni,RS,np.nan); q=[int(np.flatnonzero(nm==x)[0]) for x in ("SPY","QQQ")]
    keep=np.flatnonzero((np.nan_to_num(RS)>=88).any(0)&(np.nan_to_num(dv)>=15e6).any(0)); print("sessions",len(dt),"names ever RS 88+",len(keep),"no industry",sum(not isinstance(m["industry"][i],str) for i in keep))
    F={}
    for k,n in zip("OHLCV",("open","high","low","close","volume")):
        x=pd.DataFrame(P[k][:,keep],index=dt,columns=nm[keep]).astype(float); F[n]=x.fillna(0) if k=="V" else x.where(x.notna(),pd.DataFrame(CF[:,keep],index=dt,columns=nm[keep]).astype(float))
    ind={}
    for i in keep: ind.setdefault(m["industry"][i] if isinstance(m["industry"][i],str) and m["industry"][i] else "none on file",[]).append(nm[i])
    ind={g if len(v)>=5 else "small "+g:v for g,v in ind.items()}; small=[s for g,v in ind.items() if g.startswith("small ") for s in v]; ind={g:v for g,v in ind.items() if not g.startswith("small ")}; ind.setdefault("none on file",[]).extend(small)
    b=lambda i:pd.DataFrame({n:P[k][:,i].astype(float) for k,n in zip("OHLCV",("open","high","low","close","volume"))},index=dt)
    R=pd.DataFrame(RS[:,keep],index=dt,columns=nm[keep]).astype(float); tt=lt.trend_template; f=lambda C,rs=None:tt(C,R.reindex(columns=C.columns)); lt.trend_template=aps.trend_template=f
    idf=lt.yahoo_symbol; lt.yahoo_symbol=lambda s:s
    lt.build(ind,F,b(q[0]),b(q[1]).ffill()); lt.trend_template=aps.trend_template=tt; lt.yahoo_symbol=idf
    lt.G["f"]["clus"]=np.where((lt.G["ind"]=="none on file")[None,:],0,lt.G["f"]["clus"]); T=lt.trade_table(4); T=T[(T.rk1<=30)&T.r.notna()].reset_index(drop=True)
    G=lt.G; ci=pd.Series(range(len(G["cols"])),index=G["cols"]); j=ci[T.sym].to_numpy(); k=T.j.to_numpy(np.int64); en,sp,at=G["F"]["close"][k,j],G["F"]["low"][k,j],G["A"][k-1,j]
    T["cj"]=j; T["entry"]=en; T["stop"]=sp; T["atr"]=at; T["xi"]=k+T.hold.to_numpy(np.int64); T["xpx"]=T.r*(en+.02*at-sp)+en+.04*at; T["w"]=(en-sp)/en
    return T,np.ascontiguousarray(pd.DataFrame(G["F"]["close"]).ffill().to_numpy().T),dt,P["C"][:,q[1]].astype(float)
def acc(T,C,dt,risk,cap,d0,n=60):
    rng=np.random.default_rng(7); O=[]
    for _ in range(n):
        o=np.lexsort((rng.random(len(T)),T.j.to_numpy())); o=o[rng.random(len(T))[o]<.8]; Y=T.iloc[o]; f=lambda c,Y=Y:Y[c].to_numpy(float); r=np.broadcast_to(risk,len(T))[o].astype(float).copy()
        cu,ex,p,tk=acct(Y.j.to_numpy(np.int64),Y.cj.to_numpy(np.int64),f("entry"),f("stop"),f("atr"),Y.xi.to_numpy(np.int64),f("xpx"),(Y.why==3).to_numpy(),r,C,cap,1.,.05,d0,np.ones(len(Y),bool)); s=int(dt.searchsorted("2022-01-01"))-d0
        O.append(dict(zip(("CAGR","DD","MAR"),cs(cu)),upto21=cs(cu[:s])[0],from22=cs(cu[s:])[0],trades=tk,expo=ex.mean()*100))
    return pd.DataFrame(O)
if __name__=="__main__":
    T,C,dt,Q=table(); T["year"]=dt.year.to_numpy()[T.j]; hi=T.pts>=5; d0=int(dt.searchsorted(f"{max(Y0+2,2003)}-01-02")); T=T[T.j>=d0]; hi=T.pts>=5
    print("trades",len(T),"all",round(T.r.mean(),2),"| 5-6 checks",int(hi.sum()),round(T.r[hi].mean(),2),"| 4 or fewer",round(T.r[~hi].mean(),2),"| by count",T.groupby("pts").r.agg(["size","mean"]).round(2).T.to_dict())
    for n,m in (("2003-17",T.year<=2017),("2018-26",T.year>=2018)): z=T[m]; print(n,"5-6:",int((z.pts>=5).sum()),round(z.r[z.pts>=5].mean(),2),"| 4 or fewer:",int((z.pts<5).sum()),round(z.r[z.pts<5].mean(),2),"| 6 of 6:",int((z.pts==6).sum()),round(z.r[z.pts==6].mean(),2)) if len(z) else None
    s=np.sort(T.r[hi]); print("5-6 without its best 3 / 10:",round(s[:-3].mean(),2),round(s[:-10].mean(),2),"win",round((s>0).mean()*100,1)); print(T.assign(hi=hi).groupby(["year","hi"]).r.agg(["size","mean"]).unstack().round(2).to_string())
    r=[]; F=acc(T,C,dt,.005,.15,d0)
    for n,z,rk,cp in (("every signal",T,.005,.15),("0.5% on 5-6, 0.1% on the rest",T,np.where(hi,.005,.001),.15),("5-6 only",T[hi],.005,.15),("5-6 only, 10% cap",T[hi],.005,.10),("5-6 only, 5% cap",T[hi],.005,.05),("4 or fewer only",T[~hi],.005,.15)):
        d=acc(z,C,dt,rk,cp,d0); r.append(dict(list=n,**d.median().round(2).to_dict(),lo=d.CAGR.quantile(.1).round(1),hi=d.CAGR.quantile(.9).round(1)))
    print(pd.DataFrame(r).to_string(index=False)); q=Q[d0:]; print("QQQ (price)",[round(float(v),2) for v in cs(q)]); z=T[hi].sort_values("r"); print(z.tail(8)[["sym","year","r"]].to_string())
