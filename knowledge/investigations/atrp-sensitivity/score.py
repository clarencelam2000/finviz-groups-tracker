import sys,numpy as np,pandas as pd
S=sys.argv[1]; df=pd.read_pickle(f"{S}/events.pkl")
for h in (5,10): df[f"sp{h}"]=df[f"lr{h}"]-df.groupby("date")[f"lr{h}"].transform("mean")
dates=sorted(df.date.unique()); mid=dates[len(dates)//2]
rng=np.random.default_rng(0)
pp=lambda x:(np.exp(x)-1)*100
def score(mask,name,h=10,ctrl=False):
    d=df[df[f"lr{h}"].notna()]; m=mask.reindex(d.index).fillna(False).astype(bool)
    f=d[m]; sp=f"sp{h}"
    if len(f)<30: return {"rule":name,"n":len(f)}
    bydate=f.groupby("date")[sp].mean()
    out={"rule":name,"n":len(f),"prev%":100*m.mean(),"tkrs":f.ticker.nunique(),"dates":len(bydate),
         "evt":pp(f[sp].mean()),"tkr":pp(f.groupby("ticker")[sp].mean().mean()),"date":pp(bydate.mean()),
         "lag%dates":100*(bydate<0).mean(),
         "up":pp(f[f.regime=="up"].groupby("date")[sp].mean().mean()),
         "down":pp(f[f.regime=="down"].groupby("date")[sp].mean().mean()),
         "1stHalf":pp(f[f.date<mid].groupby("date")[sp].mean().mean()),
         "2ndHalf":pp(f[f.date>=mid].groupby("date")[sp].mean().mean()),
         "skipGain_bp":100*pp((d[~m].groupby("date")[sp].mean()).mean())}
    if ctrl:
        sims=[]
        for _ in range(200):
            rm=d.groupby("date")[sp].transform(lambda s: pd.Series(rng.permutation(m.loc[s.index].values),index=s.index))
            sims.append(pp(d[rm.astype(bool)].groupby("ticker")[sp].mean().mean()))
        out["rand_tkr_5-95"]=f"{np.percentile(sims,5):.2f}..{np.percentile(sims,95):.2f}"
    return out
def show(rows,title):
    t=pd.DataFrame(rows); print(f"\n### {title}"); print(t.to_string(index=False,float_format=lambda x:f"{x:.2f}"))
K="p14w50"; st=df[f"streak_{K}"]; ra=df[f"ratio_{K}"]
H=int(sys.argv[2]) if len(sys.argv)>2 else 10
print(f"HORIZON {H} sessions; spreads in pp vs same-day pick pool (log-space, shown as %)")
show([score(st>=s,f"streak>={s}",H,ctrl=(s in(21,)) ) for s in [1,5,10,15,20,21,25,30,40,60]],"A. Streak threshold (ATR14, avg50)")
show([score((st>=a)&(st<=b),f"streak {a}-{b}",H) for a,b in [(0,0),(1,5),(6,10),(11,15),(16,20),(21,30),(31,45),(46,999)]],"A2. Streak bands (non-cumulative)")
show([score(ra>=r,f"ratio>={r}",H,ctrl=(r==1.2)) for r in [1.0,1.1,1.15,1.2,1.3,1.4,1.5]],"B. Ratio threshold")
show([score((st>=s)&(ra>=r),f"streak>={s} & ratio>={r}",H) for s in [10,15,20,30] for r in [1.0,1.1,1.2]]+
     [score((st>=21)|(ra>=1.2),"streak>=21 OR ratio>=1.2",H)],"C. Streak x ratio combos")
pr=df.pre_ratio
show([score(pr>=q,f"pre_ratio>={q}",H) for q in [1.1,1.2,1.3,1.4,1.6]]+[score((st>=21)&(pr>=1.3),"streak>=21 & pre>=1.3",H)],"D. Ratio vs pre-run normal (base_pre)")
rows=[]
for P,W in [(14,50),(10,50),(20,50),(14,20),(14,100)]:
    k=f"p{P}w{W}"; s2=df[f"streak_{k}"]; r2=df[f"ratio_{k}"]
    scale=W/50
    for s in [10,21,30]:
        ss=max(1,round(s*scale)) if W!=50 else s
        rows.append(score(s2>=ss,f"ATR{P} avg{W} streak>={ss}",H))
    rows.append(score(r2>=1.2,f"ATR{P} avg{W} ratio>=1.2",H))
show(rows,"E. ATR period and average window")
show([score(df.streak_m105>=s,f"strict(>1.05x avg) streak>={s}",H) for s in [10,15,21,30]],"F. Streak counted with 5% margin")
gs=df.gap_start
show([score((st>=21)&(gs>=2),"streak>=21, began with >=2 ATR gap",H),score((st>=21)&(gs<2),"streak>=21, no big gap",H)],"G. Earnings-gap proxy")
q=df.groupby("date").atrp.rank(pct=True); r20=df.groupby("date").ret20.rank(pct=True)
show([score(q>=0.93,"SIMPLER: top 7% absolute ATRP that day",H),score(r20>=0.93,"SIMPLER: top 7% 20d return",H),score(r20<=0.07,"SIMPLER: bottom 7% 20d return",H),
      score((st>=21)&(q<0.7),"streak>=21 but NOT high abs ATRP",H)],"H. Does the streak beat simpler filters?")
