"""Round-3 local analysis. Dose curves/shapes, plain baselines, eras/years, shuffles.
No cutoffs-as-requirements. Quintiles are lenses. Outputs summary3.json + analysis-output.txt"""
import json, numpy as np, pandas as pd
rng=np.random.default_rng(7)
R="/home/hatch/workspace/finance/timesfm-pilot/round3"
s=pd.read_csv(f"{R}/setups.csv.gz"); f=pd.read_csv(f"{R}/forecasts.csv.gz")
m=pd.read_csv(f"{R}/market_daily.csv.gz"); sur=pd.read_csv(f"{R}/surprise.csv.gz")
out={}
def dose(df,x,y,q=5):
    d=df[[x,y]].dropna()
    if len(d)<100 or d[x].nunique()<q: return None
    try: bins=pd.qcut(d[x],q,labels=False,duplicates="drop")
    except Exception: return None
    g=d.groupby(bins)[y].agg(["mean","size",lambda v:(v>=5).mean() if y=="r_50sma" else np.nan])
    # shuffle share: permute x, spread top-bottom >= observed abs
    obs=g["mean"].iloc[-1]-g["mean"].iloc[0]; cnt=0; B=200
    xv=d[x].values; yv=d[y].values
    for _ in range(B):
        b=pd.qcut(rng.permutation(xv),q,labels=False,duplicates="drop")
        mm=pd.Series(yv).groupby(b).mean()
        if abs(mm.iloc[-1]-mm.iloc[0])>=abs(obs): cnt+=1
    mono=int(np.all(np.diff(g["mean"].values)>=0) or np.all(np.diff(g["mean"].values)<=0))
    return dict(n=int(len(d)),dose=[round(float(v),3) for v in g["mean"]],
                ns=[int(v) for v in g["size"]],tail5=[round(float(v),3) if np.isfinite(v) else None for v in g.iloc[:,2]],
                spread=round(float(obs),3),shuffle_share=round(cnt/B,3),monotonic=bool(mono))
def years_sign(df,x,y):
    signs=[]
    for yr,d in df.groupby("year"):
        dd=dose(d,x,y) if len(d)>=250 else None
        if dd: signs.append((int(yr),dd["spread"]))
    return signs
# pivot forecasts onto setups
piv={}
for kind,g in f.groupby("kind"):
    gg=g.copy(); gg["sid"]=pd.to_numeric(gg["key"],errors="coerce")
    gg=gg.dropna(subset=["sid"]).set_index("sid")
    for c in ["fc5","fc10","fc20","q10_20","q90_20","width20","skew20","early_min_q50","early_min_q10","early_max_q50"]:
        piv[f"{kind}_{c}"]=gg[c]
P=pd.DataFrame(piv); s=s.join(P,on="sid")
s.to_csv(f"{R}/setups_with_forecasts.csv.gz",index=False,compression="gzip")
out["setup_plain"]={k:dict(n=int(len(g)),r=round(float(g.r_50sma.mean()),3),
    win=round(float((g.r_50sma>0).mean()),3),tail5=round(float((g.r_50sma>=5).mean()),3),
    tail10=round(float((g.r_50sma>=10).mean()),3)) for k,g in s.groupby("setup")}
reads=["logrs256_fc20","logrs256_q10_20","logrs256_width20","logrs256_skew20","logrs256_early_min_q50",
       "logatr128_fc20","logatr128_width20","relvol128_fc20","relvol128_width20"]
out["setup_reads"]={}
for setup,g in s.groupby("setup"):
    out["setup_reads"][setup]={r:dose(g,r,"r_50sma") for r in reads if r in g}
# width vs vol separation (leader + all)
for label,g in [("leader",s[s.setup=="leader_break_ur"]),("all",s)]:
    gg=g.copy(); gg["width_over_atr"]=gg["logrs256_width20"]/np.maximum(gg["atrpct_e"],1e-4)
    gg["atr_bucket"]=pd.qcut(gg["atrpct_e"],4,labels=False,duplicates="drop")
    out[f"width_vol_{label}"]=dict(width=dose(gg,"logrs256_width20","r_50sma"),
        width_over_atr=dose(gg,"width_over_atr","r_50sma"),atrpct=dose(gg,"atrpct_e","r_50sma"),
        corr_width_atr=round(float(gg[["logrs256_width20","atrpct_e"]].corr().iloc[0,1]),3),
        within_atr_buckets={int(b):dose(x,"logrs256_width20","r_50sma") for b,x in gg.groupby("atr_bucket")})
# early path / loser anatomy
lead=s[s.setup=="leader_break_ur"].copy()
out["early_path"]={}
for col in ["mae5_r","mfe5_r","green_d1","squat3","squat5","days_to_1r","revisit_entry_after_1r"]:
    out["early_path"][col]=dict(
        tail5=round(float(lead.loc[lead.r_50sma>=5,col].mean()),3),
        losers=round(float(lead.loc[lead.r_50sma<=-0.9,col].mean()),3),
        all=round(float(lead[col].mean()),3))
for col in ["logrs256_early_min_q50","logrs256_early_min_q10","logrs256_fc5","logrs256_d2_fc20","logrs256_d3_fc20"]:
    if col in lead: out["early_path"][f"dose_{col}"]=dose(lead,col,"r_50sma")
out["loser_anatomy"]={c:dict(losers=round(float(lead.loc[lead.r_50sma<=-0.9,c].mean()),3),
    tail5=round(float(lead.loc[lead.r_50sma>=5,c].mean()),3)) for c in
    ["rs_rating","corr60","peer_rs","breadth200","atrpct_e","risk_atr","vars126","logrs256_fc20","logrs256_width20"] if c in lead}
# mid-trade
out["midtrade"]={}
for mult in (2,5):
    col=f"mid{mult}r_logrs256_fc20"
    if col in lead:
        gg=lead.dropna(subset=[col]).copy(); gg["remain"]=gg.r_50sma-mult
        out["midtrade"][f"plus{mult}r"]=dict(n=int(len(gg)),remain_mean=round(float(gg.remain.mean()),3),
            fc_dose=dose(gg,col,"remain"),width_dose=dose(gg,f"mid{mult}r_logrs256_width20","remain"),
            atr_fc_dose=dose(gg,f"mid{mult}r_logatr128_fc20","remain"))
# market features: dose vs fwd spy20/60 and leader R joined by entry date
feat_cols=[c for c in m.columns if c not in ("date",) and not c.startswith("fwd_")]
res=[]
for c in feat_cols:
    d=dose(m.rename(columns={c:"x"}),"x","fwd_spy20")
    if d: res.append((c,d["spread"],d["dose"],d["monotonic"],d["shuffle_share"]))
res_sorted=sorted(res,key=lambda z:-abs(z[1]))
out["market_features_top_spy20"]=[dict(feature=c,spread=sp,dose=do,monotonic=mo,shuffle=sh) for c,sp,do,mo,sh in res_sorted[:30]]
out["market_features_count"]=len(feat_cols)
# leader entries joined to market features (nearest prior date = entry date row if present)
mm=m.set_index("date")
lead2=lead.copy()
for c in [r[0] for r in res_sorted[:15]]+["vix","vix_vix3m_ratio","breadth200","breadth50","qqq_vol_3d_20d","tqqq_vol_3d_20d"]:
    if c in mm: lead2[c]=lead2.entry_date.map(mm[c])
out["market_gate_leader"]={c:dose(lead2,c,"r_50sma") for c in lead2.columns if c in mm.columns and c not in ("fwd_spy20",)}
# bottom/top composites: rank-average oriented features (ours, documented in README)
def rank01(series,invert=False):
    r=series.rank(pct=True); return 1-r if invert else r
bottom_parts=[("vix",False),("vix_vix3m_ratio",False),("breadth200",True),("breadth50",True),
              ("spy_dd252",True),("newlow_frac",False),("stockbee_4pct_net",True),("mcclellan_osc",True)]
top_parts=[("breadth200",False),("spy_vs_sma200",False),("spy_rsi14",False),("newhigh_frac",False),
           ("vix",True),("qqq_ext_sma50" if "qqq_ext_sma50" in m else "qqq_vs_sma50",False),("dispersion",True)]
for nm,parts in [("bottom_score",bottom_parts),("top_score",top_parts)]:
    cols=[rank01(m[c],inv) for c,inv in parts if c in m]
    m[nm]=pd.concat(cols,axis=1).mean(axis=1)
    out[nm]=dict(spy20=dose(m,nm,"fwd_spy20"),spy60=dose(m,nm,"fwd_spy60"),qqq60=dose(m,nm,"fwd_qqq60"))
    lead2[nm]=lead2.entry_date.map(m.set_index("date")[nm])
    out[nm]["leader_r"]=dose(lead2,nm,"r_50sma")
# market TF forecasts
mf=f[f.kind.str.startswith("mkt_")].copy()
out["market_tf"]={}
midx=m.set_index("date")
for kind,g in mf.groupby("kind"):
    gg=g.copy(); gg["fwd_spy20"]=gg.key.map(midx["fwd_spy20"]); gg["fwd_spy60"]=gg.key.map(midx["fwd_spy60"])
    out["market_tf"][kind]=dict(fc20_vs_spy20=dose(gg,"fc20","fwd_spy20"),width_vs_spy20=dose(gg,"width20","fwd_spy20"))
# surprise scanner
sg=f[f.kind=="surprise_logrs256"].copy()
sur2=sur.merge(sg,left_on=["origin","ticker"],right_on=[sg.key.str.split("|").str[0],sg.key.str.split("|").str[1]],how="inner",suffixes=("","_f"))
if len(sur2):
    sur2["surprise"]=sur2.actual_rs20-sur2.fc20
    sur2["outside"]=((sur2.actual_rs20<sur2.q10_20)|(sur2.actual_rs20>sur2.q90_20)).astype(float)
    out["surprise"]=dict(n=int(len(sur2)),surprise_dose=dose(sur2,"surprise","fwd_excess_21_60"),
                         outside_mean_fwd=round(float(sur2.groupby("outside").fwd_excess_21_60.mean().to_dict().get(1.0,np.nan)),4),
                         inside_mean_fwd=round(float(sur2.groupby("outside").fwd_excess_21_60.mean().to_dict().get(0.0,np.nan)),4))
# LOCO + counterfactual
out["loco"]={}
for kind in sorted(set(f.kind)):
    if kind.startswith("loco_"):
        col=f"{kind}_fc20"
        if col in lead: out["loco"][kind]=dose(lead,col,"r_50sma")
cf={}
for scen in ("calm","up","down"):
    col=f"counterfactual_spy_{scen}_fc20"
    if col in lead: cf[scen]=dict(mean_fc=round(float(lead[col].mean()),4),dose=dose(lead,col,"r_50sma"))
if "counterfactual_spy_up_fc20" in lead and "counterfactual_spy_down_fc20" in lead:
    lead["cf_elasticity"]=lead["counterfactual_spy_up_fc20"]-lead["counterfactual_spy_down_fc20"]
    cf["elasticity_dose"]=dose(lead,"cf_elasticity","r_50sma")
out["counterfactual"]=cf
# group top-down join round2 groups
try:
    grp=pd.read_csv("/home/hatch/workspace/finance/timesfm-pilot/round2/groups.csv")
    grp=grp.sort_values("origin")
    lead3=lead.sort_values("entry_date").copy()
    merged=pd.merge_asof(lead3,grp[["industry","origin","grp_logrs256_fc20","trail_rs63"]],
                         left_on="entry_date",right_on="origin",by="industry",direction="backward")
    out["group_topdown"]=dict(grp_fc=dose(merged,"grp_logrs256_fc20","r_50sma"),
                              trail=dose(merged,"trail_rs63","r_50sma"))
except Exception as e: out["group_topdown"]=str(e)
# sizing tiers account sim (leader entries, chronological, caps: 25% position, max 20 concurrent, risk tiers)
def account(df,risk_series,label):
    eq=100000.0; peak=eq; maxdd=0; open_pos=[]; taken=0; tail_taken=0; tail_full=0
    d=df.sort_values("entry_date").copy(); d["risk"]=risk_series
    # event-driven by entry date, exits approximated by r_50sma_days calendar approx *1.4
    trades=[]
    for _,r in d.iterrows():
        trades.append((r.entry_date,r.r_50sma_days,r.r_50sma,r.risk))
    # simple sequential compounding with concurrency cap by exit date approx
    import datetime as dt
    open_until=[]
    for date,days,rr,risk in trades:
        d0=dt.date.fromisoformat(date); open_until=[x for x in open_until if x>d0]
        if len(open_until)>=20: continue
        open_until.append(d0+dt.timedelta(days=int(days*1.4)+1)); taken+=1
        if rr>=5: tail_taken+=1; tail_full+= (risk>=0.0049)
        eq*= (1+risk*rr); peak=max(peak,eq); maxdd=min(maxdd,eq/peak-1)
    yrs=max((pd.to_datetime(d.entry_date.max())-pd.to_datetime(d.entry_date.min())).days/365.25,1)
    cagr=(eq/100000)**(1/yrs)-1
    return dict(label=label,taken=taken,final=round(eq),cagr=round(float(cagr),3),maxdd=round(float(maxdd),3),
                mar=round(float(cagr/abs(maxdd)),2) if maxdd else None,tail5_taken=int(tail_taken),tail5_fullsize=int(tail_full))
lead_s=lead.dropna(subset=["logrs256_q10_20","logrs256_width20"]).copy()
out["sizing"]={}
out["sizing"]["flat025"]=account(lead_s,pd.Series(0.0025,index=lead_s.index),"flat0.25")
out["sizing"]["flat05"]=account(lead_s,pd.Series(0.005,index=lead_s.index),"flat0.5")
for nm,col,invert in [("pessimism_q10","logrs256_q10_20",True),("width","logrs256_width20",False)]:
    rank=lead_s[col].rank(pct=True); dose_rank=1-rank if invert else rank
    for steep in (0.5,1.0):
        risk=0.001+0.004*(dose_rank** (1/steep) if steep else dose_rank)
        out["sizing"][f"{nm}_steep{steep}"]=account(lead_s,risk.clip(0.001,0.005),f"{nm}{steep}")
json.dump(out,open(f"{R}/summary3.json","w"),indent=1,default=str)
print(json.dumps(out,indent=1,default=str)[:12000])
