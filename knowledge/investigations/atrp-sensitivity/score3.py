import sys,numpy as np,pandas as pd
exec(open(__import__("os").path.join(__import__("os").path.dirname(__file__),"score.py")).read().split("K=\"p14w50\"")[0])
H=int(sys.argv[2])
sys.path.insert(0,"scripts"); import picks_store
p=picks_store.load_history_df("data/picks/history",usecols=["date","ticker","atr_ext_50"])
p["atr_ext_50"]=pd.to_numeric(p.atr_ext_50,errors="coerce"); p=p.groupby(["date","ticker"]).atr_ext_50.first().reset_index()
df2=df.merge(p,on=["date","ticker"],how="left"); df.loc[:,"ext"]=df2.atr_ext_50.values
print("ext coverage %.0f%%"%(100*df.ext.notna().mean()))
st=df.streak_p14w50; r20=df.groupby("date").ret20.rank(pct=True); e=df.ext
print("streak>=21 median ext %.2f, pool median %.2f"%(e[st>=21].median(),e.median()))
show([score(e>=x,f"atr_ext_50>={x}",H) for x in [2.5,3,4,5,6]]+
     [score((st>=21)&(e<2.5),"streak>=21 & ext<2.5",H),score((st>=21)&(e>=2.5),"streak>=21 & ext>=2.5",H),
      score((r20>=0.8)&(e<2.5),"top20% 20d ret & ext<2.5 (Focus misses)",H),score((r20>=0.8)&(e>=2.5),"top20% 20d ret & ext>=2.5",H)],f"J. Existing Focus extension read (h={H})")
