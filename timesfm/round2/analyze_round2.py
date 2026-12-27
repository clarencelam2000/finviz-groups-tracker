"""Round-2 analysis: dose curves/shapes vs plain baselines, eras/years. No cutoffs-as-requirements:
quintiles/deciles are lenses to see shape, not thresholds to adopt."""
import json, numpy as np, pandas as pd
P="/home/hatch/workspace/finance/timesfm-pilot/round2/"
ev=pd.read_csv(P+"events.csv.gz"); mo=pd.read_csv(P+"monthly2.csv.gz"); gr=pd.read_csv(P+"groups.csv")
out={}
def qbin(s,n=5):
    return pd.Series(np.minimum(n-1,((s.rank(method="first")-1)*n//max(s.notna().sum(),1)).astype(int)),index=s.index)
def dose(d,feat,target,n=5,group=None):
    d=d.dropna(subset=[feat,target]).copy()
    if group: d["q"]=d.groupby(group)[feat].transform(lambda s:qbin(s,n))
    else: d["q"]=qbin(d[feat],n)
    g=d.groupby("q")[target].agg(["mean","median","count",lambda s:(s>0).mean()])
    g.columns=["mean","median","n","win"]; return g.round(4)
def show(title,d,feat,target,n=5,group=None,scale=1):
    g=dose(d,feat,target,n,group); print(f"\n{title} [{feat} -> {target}] plain mean {d[target].mean()*scale:.3f} n={d[target].notna().sum()}")
    gg=g.copy(); gg[["mean","median"]]*=scale; print(gg.to_string())
    out[title]=gg.to_dict("index"); return g
# ---------- EVENTS: managed R ----------
ev["era"]=np.where(ev.year<=2022,"2020-22","2023-26")
print("EVENTS",len(ev),"years",ev.year.min(),ev.year.max())
for r in ["r_50sma","r_21ema","r_60d","r_20d"]:
    print(r,"plain mean R",round(ev[r].mean(),3),"median",round(ev[r].median(),3),
          "win",round((ev[r]>0).mean(),3),"5R+ share",round((ev[r]>=5).mean(),3),
          "by era",ev.groupby("era")[r].mean().round(3).to_dict())
    out[f"plain_{r}"]=dict(mean=round(ev[r].mean(),3),win=round(float((ev[r]>0).mean()),3),
                           share5r=round(float((ev[r]>=5).mean()),3),
                           era=ev.groupby("era")[r].mean().round(3).to_dict(),
                           year=ev.groupby("year")[r].mean().round(3).to_dict())
# green flags count (definitions from leader-greens; explored as dose, components continuous too)
ev["greens"]=((ev.g1_above200>0.10).astype(int)+(ev.g2_ret126>=0.30).astype(int)
              +(ev.g3_vol_ratio<2).astype(int)+(ev.g4_peer_rs>=75).astype(int))
print("\ngreens dose r_50sma"); print(ev.groupby("greens").r_50sma.agg(["mean","count",lambda s:(s>0).mean()]).round(3))
out["greens_dose"]=ev.groupby("greens").r_50sma.mean().round(3).to_dict()
ev_feats=[c for c in ev.columns if c.startswith("ev_") and c.endswith(("_fc20","_fc10","_fc5","_q10_20","_early_min_q50"))]
for f in ev_feats:
    show("event_"+f,ev,f,"r_50sma")
# derived shape features at entry
for src in ["ev_logrs256_entry","ev_logrs64_entry","ev_mv4_128_entry"]:
    if f"{src}_q90_20" in ev:
        ev[src+"_skew"]=(ev[f"{src}_q90_20"]-ev[f"{src}_fc20"])/np.maximum(ev[f"{src}_fc20"]-ev[f"{src}_q10_20"],1e-6)
        ev[src+"_width"]=ev[f"{src}_q90_20"]-ev[f"{src}_q10_20"]
        show("event_"+src+"_skew",ev,src+"_skew","r_50sma")
        show("event_"+src+"_width",ev,src+"_width","r_50sma")
# headline feature deep dive: entry logrs256 fc20 — eras, years, greens stack, exits, sizing
f="ev_logrs256_entry_fc20"
d=ev.dropna(subset=[f]).copy(); d["q"]=qbin(d[f])
for era,sub in d.groupby("era"):
    print("era",era,"plain R",round(sub.r_50sma.mean(),3),"quintile R",
          sub.groupby("q").r_50sma.mean().round(3).tolist())
    out[f"headline_era_{era}"]=sub.groupby("q").r_50sma.mean().round(3).tolist()
yr=d.groupby("year").apply(lambda s:pd.Series(dict(plain=s.r_50sma.mean(),
    q1=s[s.q==0].r_50sma.mean(),q5=s[s.q==4].r_50sma.mean(),n=len(s))))
print(yr.round(3)); out["headline_by_year"]=yr.round(3).to_dict("index")
for r in ["r_21ema","r_60d","r_20d","fwd_excess60"]:
    print(r,"quintile means",d.groupby("q")[r].mean().round(3).tolist(),"plain",round(d[r].mean(),3))
    out[f"headline_{r}"]=d.groupby("q")[r].mean().round(3).tolist()
print("greens x TF quintile (r_50sma mean / n)")
print(d.groupby(["greens","q"]).r_50sma.agg(["mean","count"]).round(3).to_string())
out["greens_x_tf"]=d.groupby(["greens","q"]).r_50sma.mean().round(3).to_dict()
# sizing tiers in R units (shape read, not a rule): down-weight bottom, up-weight top
for lab,w in [("flat",np.ones(len(d))),("down_q1_half",d.q.map({0:.5,1:1,2:1,3:1,4:1}).values),
              ("tiered_05_1_15",d.q.map({0:.5,1:1,2:1,3:1,4:1.5}).values)]:
    print("sizing",lab,"R per unit risk",round(float((w*d.r_50sma).sum()/w.sum()),3))
    out[f"sizing_{lab}"]=round(float((w*d.r_50sma).sum()/w.sum()),3)
# plain-feature baselines beside TF (rs21 pullback, greens, risk width)
for f2 in ["rs21","rs126","greens","risk_atr","g4_peer_rs"]:
    show("event_plain_"+f2,ev,f2,"r_50sma")
# ---------- MONTHLY new inputs ----------
print("\nMONTHLY rows",len(mo),"origins",mo.origin.nunique())
mo_feats=[c for c in mo.columns if c.startswith("mo_") and c.endswith(("_fc20","_fc60","_q10_20"))]
for f in mo_feats:
    tgt="fwd_excess60" if f.endswith("_fc60") else "fwd_excess20"
    show("monthly_"+f,mo,f,tgt,group="origin",scale=100)
# ATR-series forecast vs realised ATR change (range regime, not beating ATR)
show("monthly_atr_fc_vs_fwd_atr_ratio",mo,"mo_logatr128_fc20","fwd_atr_ratio20",group="origin")
print("corr logatr fc20 vs log fwd atr ratio",
      round(mo.mo_logatr128_fc20.corr(np.log(mo.fwd_atr_ratio20),method="spearman"),3))
out["atr_fc_corr"]=round(float(mo.mo_logatr128_fc20.corr(np.log(mo.fwd_atr_ratio20),method="spearman")),3)
show("monthly_relvol_fc_vs_fwd_relvol",mo,"mo_relvol128_fc20","fwd_relvol20",group="origin")
print("corr relvol fc vs fwd relvol",round(mo.mo_relvol128_fc20.corr(mo.fwd_relvol20,method="spearman"),3))
out["relvol_fc_corr"]=round(float(mo.mo_relvol128_fc20.corr(mo.fwd_relvol20,method="spearman")),3)
# context comparison ICs
for f in ["mo_logrs64_fc20","mo_logrs512_fc20","mo_mv4_128_fc20"]:
    ics=[g[f].corr(g.fwd_excess20,method="spearman") for _,g in mo.dropna(subset=[f]).groupby("origin") if len(g)>30]
    print(f,"mean IC",round(np.mean(ics),4),"origins",len(ics)); out[f"ic_{f}"]=round(float(np.mean(ics)),4)
ics=[g.mo_logrs256_h60_fc60.corr(g.fwd_excess60,method="spearman") for _,g in mo.dropna(subset=["mo_logrs256_h60_fc60"]).groupby("origin") if len(g)>30]
print("mo h60 IC",round(np.mean(ics),4)); out["ic_h60"]=round(float(np.mean(ics)),4)
# ---------- GROUPS ----------
print("\nGROUPS rows",len(gr),"industries",gr.industry.nunique(),"origins",gr.origin.nunique())
for f in ["grp_logrs256_fc20","trail_rs63","trail_rs126"]:
    show("group_"+f,gr,f,"fwd_rs20",group="origin",scale=100)
    ics=[g[f].corr(g.fwd_rs20,method="spearman") for _,g in gr.dropna(subset=[f]).groupby("origin") if len(g)>30]
    print(f,"group IC",round(np.mean(ics),4)); out[f"group_ic_{f}"]=round(float(np.mean(ics)),4)
json.dump(out,open(P+"summary2.json","w"),indent=1,default=str)
print("\nwrote summary2.json")
