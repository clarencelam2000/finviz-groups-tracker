"""early_flag_weeks.py: do the early-leader flags only say the market is good? (owner's doc comment, 2026-12-25; first pass, ours)
Walk-forward 5-6 point flags of leader-edges (edge1_scores.parquet, weekly 2020-26, today's names): how the share flagged moves with QQQ, and
the next prior-day-high break on flagged and unflagged names in weeks with few, some and many flags and on the same dates. Under a minute.
"""
import os, sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]; sys.path[:0]=[str(R/"leader_greens"/"edges"),str(R/"leader_greens")]
import numpy as np, pandas as pd, common as c, lg_core as g
LG=os.environ.get("LG_ROOT","/mnt/project-files/leader-greens").rstrip("/"); g.PANEL=Path(LG)/"panel"
s=pd.read_parquet(LG+"/next/edges/edge1_scores.parquet")
D=c.load_D(); s["date"]=pd.to_datetime(s.date); s=s[s.PTS.notna()].reset_index(drop=True)
E=c.entries_R(D,s.t.to_numpy(),s.j.to_numpy(),cols=[c.MAIN,"R_st_prior_low_x_s50"])
s=s.join(E); s["f"]=s.PTS>=5
q=D["C"]["QQQ"]
q63=(q/q.shift(63)-1)*100; q200=q>q.rolling(200).mean(); br=((D["C"]>D["s50"])&D["liq"].astype(bool)).sum(1).astype(float)/D["liq"].sum(1).astype(float).replace(0,np.nan)*100
dt=s.groupby("date").agg(n=("f","sum"),share=("f","mean")); dt["q63"]=q63.reindex(dt.index); dt["up"]=q200.reindex(dt.index); dt["br"]=br.reindex(dt.index); f63=(q.shift(-63)/q-1)*100; dt["fwd"]=f63.reindex(dt.index)
print("rank corr of flagged share with QQQ 63d",dt.share.corr(dt.q63,method="spearman").round(2),"breadth",dt.share.corr(dt.br,method="spearman").round(2),"next 63d QQQ",dt.share.corr(dt.fwd,method="spearman").round(2)); print(dt.groupby("up")[["n","share"]].median())
s["T"]=s.date.map(pd.qcut(dt.share.rank(method="first"),3,labels=["few","some","many"]))
for r in ("pdh_"+c.MAIN,"pdh_R_st_prior_low_x_s50"):
    z=s[s[r].notna()].drop_duplicates(["j","pdh_bar","f"]); print(r); print(z.groupby(["T","f"],observed=True)[r].agg(["mean","size"]).unstack().round(2)); z=z.assign(up=z.date.map(dt.up)); print(z.groupby(["up","f"])[r].agg(["mean","size"]).unstack().round(2))
    G=z.groupby(["date","f"])[r].mean().unstack().dropna(); d=G[True]-G[False]; n=z[z.f].groupby("date").size().reindex(d.index); print("same date: flagged",round(z[r][z.f].mean(),2),"rest",round(z[r][~z.f].mean(),2),"gap weighted by flags",round(np.average(d,weights=n),2),"dates ahead",round((d>0).mean()*100),"%, n dates",len(d))
# trailing cut a live app could make (this week against the 52 weeks before), without 2020, and matched on RS as well as date
rk=dt.share.rolling(53,min_periods=27).rank(pct=True); s["TT"]=s.date.map(pd.cut(rk,[0,1/3,2/3,1],labels=["few","some","many"])); s["rb"]=pd.cut(s.rs,[39,50,60,70,80,90])
r="pdh_"+c.MAIN; z=s[s[r].notna()].drop_duplicates(["j","pdh_bar","f"]); y=z.date.dt.year
for lab,m in (("trailing cut",y>0),("trailing cut, without 2020",y!=2020)): print(lab); print(z[m].groupby(["TT","f"],observed=True)[r].agg(["mean","size"]).unstack().round(2))
print("whole-sample cut, without 2020"); print(z[y!=2020].groupby(["T","f"],observed=True)[r].agg(["mean","size"]).unstack().round(2)); print("flags in many-flag weeks by year",z[z.f&(z["T"]=="many")].groupby(y).size().to_dict())
for lab,m in (("same date and RS band",y>0),("the same, without 2020",y!=2020)):
    G=z[m].groupby(["date","rb","f"],observed=True)[r].agg(["mean","size"]).unstack().dropna(); d=G["mean"][True]-G["mean"][False]; print(lab,"gap weighted by flags",round(np.average(d,weights=G["size"][True]),2),"cells ahead",round((d>0).mean()*100),"%, n",len(d))
