"""Round4 local analysis. Dose lenses, plain baselines, harness families.
No cutoffs-as-requirements. Outputs summary4.json, analysis-output.txt, dose_curves.png,
tonight_card4.csv, results_tables.csv"""
import json, numpy as np, pandas as pd
rng=np.random.default_rng(7)
R="/home/hatch/workspace/finance/timesfm-pilot/round4"
s=pd.read_csv(f"{R}/setups4.csv.gz",low_memory=False)
f=pd.read_csv(f"{R}/forecasts4.csv.gz",low_memory=False)
m=pd.read_csv(f"{R}/market_daily4.csv.gz",low_memory=False)
out={}
def dose(df,x,y,q=5,shuffle=True):
    if x not in df or y not in df: return None
    d=df[[x,y]].dropna()
    if len(d)<120 or d[x].nunique()<q: return None
    try: bins=pd.qcut(d[x],q,labels=False,duplicates="drop")
    except Exception: return None
    if bins.nunique()<3: return None
    g=d.groupby(bins)[y].mean(); ns=d.groupby(bins)[y].size()
    tail=d.groupby(bins)[y].apply(lambda v:(v>=5).mean()) if y.startswith("r_") else pd.Series([np.nan]*len(g))
    obs=g.iloc[-1]-g.iloc[0]; cnt=0; B=150
    if shuffle:
        xv=d[x].values; yv=d[y].values
        for _ in range(B):
            b=pd.qcut(rng.permutation(xv),q,labels=False,duplicates="drop")
            mm=pd.Series(yv).groupby(b).mean()
            if abs(mm.iloc[-1]-mm.iloc[0])>=abs(obs): cnt+=1
    mono=bool(np.all(np.diff(g.values)>=0) or np.all(np.diff(g.values)<=0))
    return dict(n=int(len(d)),dose=[round(float(v),3) for v in g],ns=[int(v) for v in ns],
        tail5=[round(float(v),3) if np.isfinite(v) else None for v in tail],
        spread=round(float(obs),3),shuffle_share=round(cnt/B,3) if shuffle else None,monotonic=mono)
def dist(g,y="r_50sma"):
    v=g[y].dropna()
    if len(v)==0: return None
    return dict(n=int(len(v)),mean=round(float(v.mean()),3),median=round(float(v.median()),3),
        win=round(float((v>0).mean()),3),tail5=round(float((v>=5).mean()),3),tail10=round(float((v>=10).mean()),3),
        avg_win=round(float(v[v>0].mean()),3) if (v>0).any() else None,
        avg_loss=round(float(v[v<=0].mean()),3) if (v<=0).any() else None,
        p10=round(float(v.quantile(.1)),3),p90=round(float(v.quantile(.9)),3),max=round(float(v.max()),2),
        halves=[round(float(g[g.year<=2021][y].mean()),3) if (g.year<=2021).sum()>30 else None,
                round(float(g[g.year>=2022][y].mean()),3) if (g.year>=2022).sum()>30 else None],
        years_pos=int(sum(1 for _,x in g.groupby("year") if len(x)>=20 and x[y].mean()>0)),
        years_n=int(sum(1 for _,x in g.groupby("year") if len(x)>=20)))
# pivot sid forecasts
piv={}
for kind,g in f.groupby("kind"):
    gg=g.copy(); gg["sid"]=pd.to_numeric(gg["key"],errors="coerce"); gg=gg.dropna(subset=["sid"]).set_index("sid")
    gg=gg[~gg.index.duplicated(keep="first")]
    for c in ["fc5","fc10","fc20","fc60","q10_20","q90_20","width20","skew20","early_min_q50","early_min_q10","early_max_q50"]:
        if c in gg: piv[f"{kind}_{c}"]=gg[c]
P=pd.DataFrame(piv); s=s.join(P,on="sid")
s.to_csv(f"{R}/setups_with_forecasts4.csv.gz",index=False,compression="gzip")
out["setup_plain"]={k:dist(g) for k,g in s.groupby("setup")}
out["setup_exits"]={k:{e:round(float(g[e].mean()),3) for e in ["r_50sma","r_21ema","r_60d","r_chand3","r_120d"] if e in g}
                    for k,g in s.groupby("setup")}
reads=["logrs256_fc20","logrs256_q10_20","logrs256_width20","logrs256_skew20","logrs256_early_min_q50",
       "logatr128_fc20","logatr128_width20","relvol128_fc20","rating128_fc20"]
out["setup_reads"]={setup:{r:dose(g,r,"r_50sma") for r in reads if r in g} for setup,g in s.groupby("setup")}
# harness path/races/excess per setup
out["harness"]={}
for setup,g in s.groupby("setup"):
    out["harness"][setup]=dict(
        mfe20_atr=round(float(g.mfe20_atr.mean()),3),mae20_atr=round(float(g.mae20_atr.mean()),3),
        e_ratio20=round(float(g.mfe20_atr.mean()/max(abs(g.mae20_atr.mean()),1e-9)),3),
        squat3=round(float(g.squat3.mean()),3),green_d1=round(float(g.green_d1.mean()),3),
        race_2_1_win=round(float((g["race_2_1"]==1).mean()),3),race_2_1_lose=round(float((g["race_2_1"]==-1).mean()),3),
        race_3_15_win=round(float((g["race_3_1.5"]==1).mean()),3) if "race_3_1.5" in g else None,
        fwd_excess20=round(float(g.fwd_excess20.mean()),4),fwd_excess_qqq20=round(float(g.fwd_excess_qqq20.mean()),4),
        fwd_excess_ind20=round(float(g.fwd_excess_ind20.mean()),4),fwd_beta_adj20=round(float(g.fwd_beta_adj20.mean()),4),
        signals_per_month=round(float(len(g)/max(g.entry_date.str[:7].nunique(),1)),1),
        top_industry_share=round(float(g.groupby(["entry_date","industry"]).size().groupby(level=0).max().mean()/max(g.groupby("entry_date").size().mean(),1)),3) if len(g)>200 else None)
# sign by depth: off_high, ext21, risk_atr, rs21 terciles within leader15 + pooled setups
lead=s[s.setup=="leader15_e5ur"].copy()
out["sign_by_depth"]={}
for var in ["off_high","ext21_atr","risk_atr","rs21","above200_pct","atrpct_e","beta60","corr60"]:
    if var not in lead: continue
    lead["terc"]=pd.qcut(lead[var],3,labels=False,duplicates="drop")
    out["sign_by_depth"][var]=dict(plain={int(t):round(float(g.r_50sma.mean()),3) for t,g in lead.groupby("terc")},
        q10={int(t):dose(g,"logrs256_q10_20","r_50sma") for t,g in lead.groupby("terc")},
        fc={int(t):dose(g,"logrs256_fc20","r_50sma") for t,g in lead.groupby("terc")})
# greens x TF + heavy vol
if "greens" in lead:
    out["greens_x_tf"]={}
    for gv,g in lead.groupby("greens"):
        out["greens_x_tf"][str(gv)]=dict(plain=dist(g),q10=dose(g,"logrs256_q10_20","r_50sma"),
            fc=dose(g,"logrs256_fc20","r_50sma"),width=dose(g,"logrs256_width20","r_50sma"))
    out["heavy_vol_break"]=dict(heavy=dist(lead[lead.break_vol_ratio>=2]),light=dist(lead[lead.break_vol_ratio<2]),
        vol_dose=dose(lead,"break_vol_ratio","r_50sma"))
# day2/3 vs controls: residualise TF on progress vector; within progress buckets; add/cut
out["day23"]={}
for dd in (2,3):
    col=f"logrs256_d{dd}_fc20"; qcol=f"logrs256_d{dd}_q10_20"
    if col not in lead: continue
    g=lead.dropna(subset=[col,f"d{dd}_prog_r"]).copy()
    g=g[g[f"d{dd}_stopped"]==0] if f"d{dd}_stopped" in g else g
    # remaining from d close in original R: hold_minus_cut + ... use r_50sma and hold_minus_cut
    Xcols=[f"d{dd}_prog_r",f"d{dd}_mae_r",f"d{dd}_mfe_r",f"d{dd}_greens",f"d{dd}_squat"]
    gg=g.dropna(subset=Xcols+[col,qcol])
    res={}
    for target in [col,qcol]:
        X=np.column_stack([np.ones(len(gg))]+[gg[c].values for c in Xcols])
        coef,*_=np.linalg.lstsq(X,gg[target].values,rcond=None)
        gg[target+"_resid"]=gg[target].values-X@coef
        res[target+"_resid_dose_r"]=dose(gg,target+"_resid","r_50sma")
        res[target+"_resid_dose_holdcut"]=dose(gg,target+"_resid",f"d{dd}_hold_minus_cut")
    g["prog_bucket"]=pd.cut(g[f"d{dd}_prog_r"],[-9,-0.2,0.4,1.5,99],labels=False)
    res["within_prog_buckets"]={int(b):dict(n=int(len(x)),plain_r=round(float(x.r_50sma.mean()),3),
        hold_minus_cut=round(float(x[f"d{dd}_hold_minus_cut"].mean()),3),
        tf_dose=dose(x,col,"r_50sma"),q10_dose=dose(x,qcol,"r_50sma")) for b,x in g.groupby("prog_bucket")}
    res["plain_prog_dose"]=dose(g,f"d{dd}_prog_r","r_50sma")
    res["tf_dose"]=dose(g,col,"r_50sma"); res["q10_dose"]=dose(g,qcol,"r_50sma")
    res["add_r_dose"]=dose(g,col,f"d{dd}_add_r"); res["cut_vs_hold_mean"]=round(float(g[f"d{dd}_hold_minus_cut"].mean()),3)
    # innovation
    g["innov"]=g[col]-g["logrs256_fc20"]
    res["innovation_dose"]=dose(g,"innov","r_50sma")
    out["day23"][f"day{dd}"]=res
# mid-trade exact
out["midtrade"]={}
for mult in (2,5):
    for setup,g0 in [("leader15",lead),("early_pdh",s[s.setup.str.startswith(("early5","early6"))&s.setup.str.endswith("_pdh")]),
                     ("breakout",s[s.setup=="breakout52"]),("rested",s[s.setup.str.startswith("rested")])]:
        col=f"mid{mult}r_logrs256_width20"
        if col not in g0: continue
        g=g0.dropna(subset=[col,f"mid{mult}_remain_50"])
        if len(g)<120: continue
        out["midtrade"][f"{setup}_plus{mult}"]=dict(n=int(len(g)),
            remain50_mean=round(float(g[f"mid{mult}_remain_50"].mean()),3),
            remain_close50_mean=round(float(g[f"mid{mult}_remain_close_50"].mean()),3) if f"mid{mult}_remain_close_50" in g else None,
            remain_chand_mean=round(float(g[f"mid{mult}_remain_chand"].mean()),3),
            giveback_mean=round(float(g[f"mid{mult}_giveback_50"].mean()),3),
            width_dose_remain=dose(g,col,f"mid{mult}_remain_50"),
            fc_dose_remain=dose(g,f"mid{mult}r_logrs256_fc20",f"mid{mult}_remain_50"),
            atr_fc_dose=dose(g,f"mid{mult}r_logatr128_fc20",f"mid{mult}_remain_50"),
            atr_width_dose=dose(g,f"mid{mult}r_logatr128_width20",f"mid{mult}_remain_50"),
            add_r_dose=dose(g,col,f"mid{mult}_add_r"))
# width/beta/leverage separation
s["upper_wing"]=s.logrs256_q90_20-s.logrs256_fc20; s["lower_wing"]=s.logrs256_fc20-s.logrs256_q10_20
out["width_separation"]={}
for setup,g in s.groupby("setup"):
    gg=g.dropna(subset=["logrs256_width20","atrpct_e","beta60","corr60","r_50sma"]).copy()
    if len(gg)<300: continue
    X=np.column_stack([np.ones(len(gg)),np.log(np.maximum(gg.atrpct_e,1e-4)),gg.beta60,gg.corr60,gg.vol63])
    for target in ["logrs256_width20","upper_wing","lower_wing"]:
        coef,*_=np.linalg.lstsq(X,gg[target].values,rcond=None)
        gg[target+"_resid"]=gg[target].values-X@coef
    gg["beta_bucket"]=pd.qcut(gg.beta60,3,labels=False,duplicates="drop")
    gg["atr_bucket"]=pd.qcut(gg.atrpct_e,3,labels=False,duplicates="drop")
    out["width_separation"][setup]=dict(
        corr_width_atr=round(float(gg[["logrs256_width20","atrpct_e"]].corr().iloc[0,1]),3),
        corr_width_beta=round(float(gg[["logrs256_width20","beta60"]].corr().iloc[0,1]),3),
        width=dose(gg,"logrs256_width20","r_50sma"),width_resid=dose(gg,"logrs256_width20_resid","r_50sma"),
        upper_resid=dose(gg,"upper_wing_resid","r_50sma"),lower_resid=dose(gg,"lower_wing_resid","r_50sma"),
        width_resid_beta_adj=dose(gg,"logrs256_width20_resid","fwd_beta_adj20"),
        width_resid_race=dose(gg,"logrs256_width20_resid","race_2_1"),
        within_beta={int(b):dose(x,"logrs256_width20","r_50sma") for b,x in gg.groupby("beta_bucket")},
        within_atr={int(b):dose(x,"logrs256_width20","r_50sma") for b,x in gg.groupby("atr_bucket")},
        beta_plain=dose(gg,"beta60","r_50sma"),atr_plain=dose(gg,"atrpct_e","r_50sma"))
# counterfactual shapes
out["counterfactual"]={}
for grp in ["leader","early","ema","breakout"]:
    base=f"cf_{grp}_calm_fc20"
    if base not in s: continue
    g=s.dropna(subset=[base]).copy()
    if len(g)<100: continue
    for scen in ["up5","down10","meltup10","grind_down","v_recovery","chop"]:
        c=f"cf_{grp}_{scen}_fc20"
        if c in g: g[f"elast_{scen}"]=g[c]-g[base]
    if "cf_"+grp+"_up5_fc20" in g and "cf_"+grp+"_down10_fc20" in g:
        g["elasticity"]=g[f"cf_{grp}_up5_fc20"]-g[f"cf_{grp}_down10_fc20"]
    if f"cf_{grp}_v_recovery_fc20" in g and f"cf_{grp}_grind_down_fc20" in g:
        g["v_torque"]=g[f"cf_{grp}_v_recovery_fc20"]-g[f"cf_{grp}_grind_down_fc20"]
    g["chop_drift"]=g.get(f"cf_{grp}_chop_fc20",g[base])
    entry=dict(n=int(len(g)),plain_r=round(float(g.r_50sma.mean()),3))
    for c in [x for x in g.columns if x.startswith("elast_")]+["elasticity","v_torque","chop_drift"]:
        if c in g: entry[c]=dose(g,c,"r_50sma")
    if grp=="leader" and "greens" in g and "elasticity" in g:
        entry["elasticity_x_greens"]={str(k):dose(x,"elasticity","r_50sma") for k,x in g.groupby("greens") if len(x)>=200}
    out["counterfactual"][grp]=entry
# channel pairs
out["channels"]={}
for kind in ["pair_rating","pair_corr","pair_ext","pair_peer","pair_beta","pair_health","green_stack","full8","health_only","logrs128"]:
    col=f"{kind}_fc20"
    if col in lead: out["channels"][kind]=dict(fc=dose(lead,col,"r_50sma"),q10=dose(lead,f"{kind}_q10_20","r_50sma"),
                                               width=dose(lead,f"{kind}_width20","r_50sma"))
out["channels"]["univariate_logrs256"]=dict(fc=dose(lead,"logrs256_fc20","r_50sma"),q10=dose(lead,"logrs256_q10_20","r_50sma"))
# market families + bottom/top + canary through setups & early basket
def rank01(series,invert=False):
    r=series.rank(pct=True); return 1-r if invert else r
bottom=[("vix",False),("vix_vix3m_ratio",False),("breadth200",True),("breadth50",True),("spy_dd252",True),("newlow_frac",False),("stockbee_4pct_net",True),("mcclellan_osc",True)]
top=[("breadth200",False),("spy_vs_sma200",False),("spy_rsi14",False),("newhigh_frac",False),("vix",True),("qqq_vs_sma50",False),("dispersion",True)]
canary=[("can_frac_rs90",False),("can_leader_above50",False),("can_leader_above21",False),("can_leader_break_frac",True),("can_cross90_frac",False)]
for nm,parts in [("bottom_score",bottom),("top_score",top),("canary_score",canary)]:
    m[nm]=pd.concat([rank01(m[c],inv) for c,inv in parts if c in m],axis=1).mean(axis=1)
    out[nm]=dict(spy20=dose(m,nm,"fwd_spy20"),spy60=dose(m,nm,"fwd_spy60"),qqq60=dose(m,nm,"fwd_qqq60"),spy252=dose(m,nm,"fwd_spy252"))
midx=m.set_index("date")
for c in ["bottom_score","top_score","canary_score","vix","washout_switch","can_frac_rs90","can_leader_above50"]:
    if c in midx: s[c+"_m"]=s.entry_date.map(midx[c])
out["market_through"]={}
for setup,g in s.groupby("setup"):
    out["market_through"][setup]={c:dose(g,c+"_m","r_50sma") for c in ["bottom_score","top_score","canary_score","vix"]}
early_basket=s[s.setup.str.startswith(("early5","early6"))&s.setup.str.endswith("_pdh")]
out["washout_early"]=dict(on=dist(early_basket[early_basket.washout_switch_m==1]) if "washout_switch_m" in early_basket else None,
                          off=dist(early_basket[early_basket.washout_switch_m==0]) if "washout_switch_m" in early_basket else None)
# market TF family forecasts vs fwd
mf=f[f.kind.str.startswith("mkt_")].copy(); out["market_tf"]={}
for kind,g in mf.groupby("kind"):
    gg=g.copy(); gg["fwd_spy20"]=gg.key.map(midx.fwd_spy20); gg["fwd_spy60"]=gg.key.map(midx.fwd_spy60)
    out["market_tf"][kind]=dict(fc20=dose(gg,"fc20","fwd_spy20"),width=dose(gg,"width20","fwd_spy20"),
                                fc20_60=dose(gg,"fc20","fwd_spy60"))
# feature scan top (market_daily4) vs fwd_spy60 + leader R (subset, no shuffle for speed on all)
feat_cols=[c for c in m.columns if c not in ("date","bottom_score","top_score","canary_score") and not c.startswith("fwd_")]
res=[]
for c in feat_cols:
    d=dose(m,c,"fwd_spy60",shuffle=False)
    if d: res.append((c,d["spread"],d["dose"],d["monotonic"]))
out["market_feature_count"]=len(feat_cols)
out["market_features_top_spy60"]=[dict(feature=c,spread=sp,dose=do,monotonic=mo) for c,sp,do,mo in sorted(res,key=lambda z:-abs(z[1]))[:25]]
# early emergence
try:
    pool=pd.read_csv(f"{R}/early_pool.csv.gz",low_memory=False)
    ef=f[f.kind.str.startswith("early_")].copy()
    for kind,g in ef.groupby("kind"):
        gg=g.copy(); gg["origin"]=gg.key.str.split("|").str[0]; gg["ticker"]=gg.key.str.split("|").str[1]
        pool=pool.merge(gg[["origin","ticker","fc20","fc60","q10_20","width20"]].rename(
            columns={"fc20":kind+"_fc20","fc60":kind+"_fc60","q10_20":kind+"_q10","width20":kind+"_width"}),
            on=["origin","ticker"],how="left")
    out["early_pool_plain"]={}
    for pts,g in pool.groupby("points"):
        out["early_pool_plain"][str(pts)]=dict(n=int(len(g)),cross90_63=round(float(g.cross90_63.mean()),3),
            double252=round(float(g.double_252.mean()),3),fwd63=round(float(g.fwd_excess63.mean()),4),
            fwd252=round(float(g.fwd_excess252.mean()),4),days_to_90_med=float(g.days_to_90.median()) if g.days_to_90.notna().any() else None)
    out["early_emergence_tf"]={}
    for pts,g in pool.groupby("points"):
        if len(g)<300: continue
        out["early_emergence_tf"][str(pts)]={}
        for c in [x for x in pool.columns if x.startswith("early_") and ("fc" in x or "width" in x)]:
            out["early_emergence_tf"][str(pts)][c]=dict(cross90=dose(g,c,"cross90_63"),
                double=dose(g,c,"double_252"),fwd252=dose(g,c,"fwd_excess252"))
    # rating forecast implied crossing: rating + fc60*100 >=90 share vs actual
    if "early_rating256_h60_fc60" in pool:
        pool["implied_rs60"]=pool.rs_rating+pool.early_rating256_h60_fc60*100
        out["early_implied_cross"]=dict(dose_cross=dose(pool,"implied_rs60","cross90_63"),
            dose_double=dose(pool,"implied_rs60","double_252"),
            plain_rs_cross=dose(pool,"rs_rating","cross90_63"))
    pool.to_csv(f"{R}/early_pool_with_forecasts.csv.gz",index=False,compression="gzip")
except Exception as e:
    out["early_emergence_error"]=repr(e)[:400]
# group emergence
try:
    grp=pd.read_csv(f"{R}/groups4.csv.gz",low_memory=False)
    gf=f[f.kind.str.startswith("group_")].copy()
    for kind,g in gf.groupby("kind"):
        gg=g.copy(); gg["origin"]=gg.key.str.split("|").str[0]; gg["industry"]=gg.key.str.split("|",n=1).str[1]
        grp=grp.merge(gg[["origin","industry","fc20","width20"]].rename(columns={"fc20":kind+"_fc20","width20":kind+"_width"}),
                      on=["origin","industry"],how="left")
    out["group_emergence"]={c:dict(fwd63=dose(grp,c,"fwd_excess63"),fwd126=dose(grp,c,"fwd_excess126"))
        for c in ["group_logrs256_fc20","group_logrs256_width","group_slope128_fc20","slope_rank","trail63"] if c in grp}
    grp.to_csv(f"{R}/groups_with_forecasts.csv.gz",index=False,compression="gzip")
except Exception as e:
    out["group_error"]=repr(e)[:400]
# surprise v2
try:
    sur=pd.read_csv(f"{R}/surprise4.csv.gz",low_memory=False)
    for kind in ["surprise_logrs256","surprise_logatr128","surprise_relvol128"]:
        g=f[f.kind==kind].copy(); g["origin"]=g.key.str.split("|").str[0]; g["ticker"]=g.key.str.split("|").str[1]
        sur=sur.merge(g[["origin","ticker","fc20","q10_20","q90_20","width20"]].rename(
            columns={"fc20":kind+"_fc20","q10_20":kind+"_q10","q90_20":kind+"_q90","width20":kind+"_width"}),
            on=["origin","ticker"],how="left")
    sur["surprise"]=sur.actual_rs20-sur.surprise_logrs256_fc20
    sur["breach_norm"]=np.where(sur.actual_rs20>sur.surprise_logrs256_q90,
        (sur.actual_rs20-sur.surprise_logrs256_q90)/np.maximum(sur.surprise_logrs256_width,1e-6),
        np.where(sur.actual_rs20<sur.surprise_logrs256_q10,
        (sur.actual_rs20-sur.surprise_logrs256_q10)/np.maximum(sur.surprise_logrs256_width,1e-6),0))
    out["surprise"]=dict(n=int(len(sur)),surprise_dose=dose(sur,"surprise","fwd_excess_21_60"),
        breach_dose=dose(sur,"breach_norm","fwd_excess_21_60"),
        atr_surprise_dose=dose(sur.assign(x=sur.actual_atr20-sur.surprise_logatr128_fc20),"x","fwd_excess_21_60") if "surprise_logatr128_fc20" in sur else None,
        up_fwd=round(float(sur.loc[sur.breach_norm>0,"fwd_excess_21_60"].mean()),4),
        down_fwd=round(float(sur.loc[sur.breach_norm<0,"fwd_excess_21_60"].mean()),4),
        inside_fwd=round(float(sur.loc[sur.breach_norm==0,"fwd_excess_21_60"].mean()),4),
        up_n=int((sur.breach_norm>0).sum()),down_n=int((sur.breach_norm<0).sum()))
    sur.to_csv(f"{R}/surprise_with_forecasts.csv.gz",index=False,compression="gzip")
except Exception as e:
    out["surprise_error"]=repr(e)[:400]
# embeddings: PC doses + chart twins (nearest in PC space, walk-forward-ish: twins strictly earlier entry)
try:
    emb=pd.read_csv(f"{R}/embeddings4.csv.gz")
    le=lead.merge(emb,on="sid",how="inner")
    pcs=[c for c in emb.columns if c.startswith("pc")]
    out["embeddings"]=dict(n=int(len(le)),pc_doses={c:dose(le,c,"r_50sma") for c in pcs[:10]})
    # twins: for each of last 500, 20 nearest earlier, mean R
    X=le[pcs].values; Xn=X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-9)
    dates_arr=pd.to_datetime(le.entry_date).values; twin_r=[]; base_r=[]
    idx=np.argsort(dates_arr)
    for ii in idx[-500:]:
        earlier=np.where(dates_arr<dates_arr[ii]-np.timedelta64(63,"D"))[0]
        if len(earlier)<100: continue
        sim=Xn[earlier]@Xn[ii]; top=earlier[np.argsort(-sim)[:20]]
        twin_r.append(le.r_50sma.values[top].mean()); base_r.append(le.r_50sma.values[ii])
    if twin_r:
        td=pd.DataFrame(dict(twin_mean_r=twin_r,actual_r=base_r))
        out["embeddings"]["chart_twins"]=dict(n=int(len(td)),corr=round(float(td.corr().iloc[0,1]),3),
            dose=dose(td,"twin_mean_r","actual_r"))
    le.to_csv(f"{R}/leader_embeddings.csv.gz",index=False,compression="gzip")
except Exception as e:
    out["embeddings_error"]=repr(e)[:400]
# hourly / earnings / fund
out["hourly_earn_fund"]={}
for kind in ["hourly_logrs256","earn_cov","earn_flat","fund_stack128","fund_logrs128"]:
    col=f"{kind}_fc20"
    if col in s:
        g=s.dropna(subset=[col])
        out["hourly_earn_fund"][kind]=dict(n=int(len(g)),fc_dose=dose(g,col,"r_50sma"),
            width_dose=dose(g,f"{kind}_width20","r_50sma"))
if "earn_cov_fc20" in s and "earn_flat_fc20" in s:
    g=s.dropna(subset=["earn_cov_fc20","earn_flat_fc20"]).copy(); g["earn_delta"]=g.earn_cov_fc20-g.earn_flat_fc20
    out["hourly_earn_fund"]["earn_delta"]=dose(g,"earn_delta","r_50sma")
# sizing tiers leader15 + early pdh (chronological, max20 concurrent approx by exit date)
def sizing(g,score_col,sign=1):
    gg=g.dropna(subset=[score_col,"r_50sma"]).sort_values("entry_date").copy()
    gg["pct"]=gg[score_col].rank(pct=True)
    if sign<0: gg["pct"]=1-gg["pct"]
    results={}
    for name,risk_fn in [("flat025",lambda p:0.0025),("flat05",lambda p:0.005),
                         ("tier_01_05",lambda p:0.001+0.004*p),("tier_steep",lambda p:0.0005+0.0045*p**2)]:
        equity=1.0; peak=1.0; maxdd=0; open_pos=[]  # (exit_date, risk, r)
        # realise in exit order approx: process entries, settle exited before entry
        for _,row in gg.iterrows():
            still=[]
            for xd,risk,r in open_pos:
                if xd<=row.entry_date:
                    equity*= (1+risk*r); peak=max(peak,equity); maxdd=min(maxdd,equity/peak-1)
                else: still.append((xd,risk,r))
            open_pos=still
            if len(open_pos)>=20: continue
            open_pos.append((row.r_50sma_exit_date,risk_fn(row.pct),row.r_50sma))
        for xd,risk,r in open_pos:
            equity*=(1+risk*r); peak=max(peak,equity); maxdd=min(maxdd,equity/peak-1)
        yrs=max((pd.to_datetime(gg.entry_date.max())-pd.to_datetime(gg.entry_date.min())).days/365.25,1)
        cagr=equity**(1/yrs)-1
        results[name]=dict(final=round(float(equity),3),cagr=round(float(cagr),4),maxdd=round(float(maxdd),3),
                           mar=round(float(cagr/abs(maxdd)),3) if maxdd else None)
    return results
out["sizing"]={}
if "logrs256_q10_20" in lead: out["sizing"]["leader15_pessimism"]=sizing(lead,"logrs256_q10_20",sign=-1)
if "logrs256_width20" in lead: out["sizing"]["leader15_width"]=sizing(lead,"logrs256_width20",sign=1)
if len(early_basket)>300 and "logrs256_q10_20" in early_basket:
    out["sizing"]["early_pdh_pessimism"]=sizing(early_basket,"logrs256_q10_20",sign=-1)
# tonight card
try:
    ton=pd.read_csv(f"{R}/tonight4.csv")
    tf=f[f.kind.str.startswith("tonight_")].copy()
    for kind,g in tf.groupby("kind"):
        ton=ton.merge(g[["key","fc20","fc60","q10_20","width20"]].rename(columns=
            {"key":"ticker","fc20":kind+"_fc20","fc60":kind+"_fc60","q10_20":kind+"_q10","width20":kind+"_width"}),
            on="ticker",how="left")
    for c in ["tonight_logrs256_q10","tonight_logrs256_width","tonight_logatr128_fc20"]:
        if c in ton: ton[c+"_pct"]=ton[c].rank(pct=True)
    ton=ton.sort_values("tonight_logrs256_q10_pct",ascending=False) if "tonight_logrs256_q10_pct" in ton else ton
    ton.to_csv(f"{R}/tonight_card4.csv",index=False)
    out["tonight_top"]=ton.head(15).to_dict("records")
    out["tonight_n"]=int(len(ton))
except Exception as e:
    out["tonight_error"]=repr(e)[:400]
# examples: tail monsters in scared quintile leader15, model-loved losers
try:
    g=lead.dropna(subset=["logrs256_q10_20"]).copy()
    g["q"]=pd.qcut(g.logrs256_q10_20,5,labels=False,duplicates="drop")
    cols=["ticker","entry_date","r_50sma","rs_rating","greens","risk_atr"]
    out["examples"]=dict(scared_tail=g[g.q==0].nlargest(8,"r_50sma")[cols].to_dict("records"),
                         loved_losers=g[g.q==4].nsmallest(8,"r_50sma")[cols].to_dict("records"),
                         early_tail=early_basket.nlargest(8,"r_50sma")[["ticker","entry_date","r_50sma","points","rs_rating"]].to_dict("records") if len(early_basket) else [])
except Exception as e:
    out["examples_error"]=repr(e)[:300]
json.dump(out,open(f"{R}/summary4.json","w"),indent=1,default=str)
# flat results table
rows=[]
for setup,reads_d in out["setup_reads"].items():
    for read,d in reads_d.items():
        if d: rows.append(dict(setup=setup,read=read,n=d["n"],dose="/".join(str(x) for x in d["dose"]),
                               spread=d["spread"],shuffle=d["shuffle_share"],monotonic=d["monotonic"]))
pd.DataFrame(rows).to_csv(f"{R}/results_tables.csv",index=False)
print(json.dumps({k:out[k] for k in ["setup_plain","setup_exits"]},indent=1)[:6000])
print("keys",list(out.keys()))
# chart dose curves
try:
    import matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(15,8))
    panels=[("leader15_e5ur","logrs256_q10_20","Leader15 E5 q10 pessimism→"),
            ("leader15_e5ur","logrs256_width20","Leader15 width→"),
            ("ema21_ur","logrs256_fc20","EMA21 U&R fc→"),
            ("breakout52","logrs256_fc20","Breakout fc→")]
    # early pdh pooled + day3
    ax=axes.flat[0]
    for setup,read,title in panels:
        g=s[s.setup==setup]; d=dose(g,read,"r_50sma",shuffle=False)
        if d: ax.plot(range(1,6),d["dose"],marker="o",label=title)
    ax.axhline(0,color="k",lw=.8); ax.legend(fontsize=8); ax.set_title("Entry dose by setup (R)"); ax.set_xlabel("quintile low→high read")
    ax=axes.flat[1]
    if "logrs256_d3_q10_20" in lead:
        d=dose(lead,"logrs256_d3_q10_20","r_50sma",shuffle=False); ax.plot(range(1,6),d["dose"],marker="o",label="day3 q10")
        d=dose(lead,"logrs256_q10_20","r_50sma",shuffle=False); ax.plot(range(1,6),d["dose"],marker="o",label="entry q10")
    ax.axhline(0,color="k",lw=.8); ax.legend(); ax.set_title("Leader day3 vs entry")
    ax=axes.flat[2]
    for mult in (2,5):
        col=f"mid{mult}r_logrs256_width20"
        if col in lead:
            d=dose(lead,col,f"mid{mult}_remain_50",shuffle=False)
            if d: ax.plot(range(1,6),d["dose"],marker="o",label=f"+{mult}R width→remain")
    ax.axhline(0,color="k",lw=.8); ax.legend(); ax.set_title("Mid-trade exact remaining R")
    ax=axes.flat[3]
    for nm in ["bottom_score","top_score","canary_score"]:
        d=dose(m,nm,"fwd_spy60",shuffle=False)
        if d: ax.plot(range(1,6),[x*100 for x in d["dose"]],marker="o",label=nm)
    ax.axhline(0,color="k",lw=.8); ax.legend(); ax.set_title("Market scores → fwd SPY60 %")
    ax=axes.flat[4]
    g=early_basket
    if len(g)>200:
        for read in ["logrs256_q10_20","logrs256_width20","logatr128_width20"]:
            if read in g:
                d=dose(g,read,"r_50sma",shuffle=False)
                if d: ax.plot(range(1,6),d["dose"],marker="o",label=read)
    ax.axhline(0,color="k",lw=.8); ax.legend(fontsize=8); ax.set_title("Early-leader PDH dose (R)")
    ax=axes.flat[5]
    cf=out.get("counterfactual",{}).get("leader",{})
    for c in ["elasticity","v_torque","chop_drift"]:
        if cf.get(c): ax.plot(range(1,6),cf[c]["dose"],marker="o",label=c)
    ax.axhline(0,color="k",lw=.8); ax.legend(); ax.set_title("Counterfactual leader dose (R)")
    plt.tight_layout(); plt.savefig(f"{R}/dose_curves.png",dpi=130)
    print("chart saved")
except Exception as e:
    print("chart failed",repr(e)[:300])
