import sys,numpy as np,pandas as pd
exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__),"score.py")).read().split("K=\"p14w50\"")[0])
K="p14w50"; st=df[f"streak_{K}"]; ra=df[f"ratio_{K}"]; H=int(sys.argv[2])
q=df.groupby("date").atrp.rank(pct=True); r20=df.groupby("date").ret20.rank(pct=True)
A=st>=21; X=r20>=0.93; V=q>=0.93
print("overlap: P(top7pct 20d ret | streak>=21)=%.2f  P(top7pct absATRP | streak>=21)=%.2f"%(X[A].mean(),V[A].mean()))
print("median 20d-return pctile: streak>=21 %.2f, pool 0.5"%r20[A].median())
show([score(A&~X&~V,"streak>=21, not extended, not top-vol",H),score(A&(X|V),"streak>=21 AND (extended or top-vol)",H),
      score((X|V)&~A,"extended or top-vol, no streak",H),score(X|V,"extended OR top-vol (simple)",H),
      score(r20>=0.90,"top 10% 20d return",H),score(r20>=0.80,"top 20% 20d return",H),
      score(A&(r20<0.5),"streak>=21 & 20d ret below median",H)],f"I. Is the streak just 'extended'? (h={H})")
# random-flag control on date-collapsed metric for 5% prevalence
rng=np.random.default_rng(1); d=df[df[f"lr{H}"].notna()]; sims=[]
for _ in range(300):
    m=rng.random(len(d))<0.046; sims.append(pp(d[m].groupby("date")[f"sp{H}"].mean().mean()))
print("random 4.6%%-prevalence flag, date-collapsed spread 5..95%%: %.2f..%.2f"%tuple(np.percentile(sims,[5,95])))
