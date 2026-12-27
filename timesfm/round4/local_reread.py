"""Round4 local re-reads of round1-3 CSVs (free, pre-GPU). Dose lenses only."""
import json, numpy as np, pandas as pd
rng=np.random.default_rng(11)
B="/home/hatch/workspace/finance/timesfm-pilot"; R=f"{B}/round4"
s=pd.read_csv(f"{B}/round3/setups_with_forecasts.csv.gz",low_memory=False)
m=pd.read_csv(f"{B}/round3/market_daily.csv.gz"); sur=pd.read_csv(f"{B}/round3/surprise.csv.gz")
f=pd.read_csv(f"{B}/round3/forecasts.csv.gz",low_memory=False)
out={}
def dose(df,x,y,q=5):
    d=df[[x,y]].dropna()
    if len(d)<120 or d[x].nunique()<q: return None
    try: bins=pd.qcut(d[x],q,labels=False,duplicates="drop")
    except Exception: return None
    g=d.groupby(bins)[y].mean(); ns=d.groupby(bins)[y].size()
    obs=g.iloc[-1]-g.iloc[0]; cnt=0; B_=150; xv=d[x].values; yv=d[y].values
    for _ in range(B_):
        b=pd.qcut(rng.permutation(xv),q,labels=False,duplicates="drop")
        mm=pd.Series(yv).groupby(b).mean()
        if abs(mm.iloc[-1]-mm.iloc[0])>=abs(obs): cnt+=1
    mono=bool(np.all(np.diff(g.values)>=0) or np.all(np.diff(g.values)<=0))
    return dict(n=int(len(d)),dose=[round(float(v),3) for v in g],ns=[int(v) for v in ns],
                spread=round(float(obs),3),shuffle_share=round(cnt/B_,3),monotonic=mono)
# wings
s["upper_wing"]=s.logrs256_q90_20-s.logrs256_fc20; s["lower_wing"]=s.logrs256_fc20-s.logrs256_q10_20
s["upper_over_atr"]=s.upper_wing/np.maximum(s.atrpct_e,1e-4); s["lower_over_atr"]=s.lower_wing/np.maximum(s.atrpct_e,1e-4)
s["skew_norm"]=s.logrs256_skew20/np.maximum(s.logrs256_width20,1e-9)
for setup,g in s.groupby("setup"):
    out.setdefault("wings",{})[setup]={c:dose(g,c,"r_50sma") for c in
        ["upper_wing","lower_wing","upper_over_atr","lower_over_atr","skew_norm","logrs256_width20"]}
    # residual width on atrpct+corr60 (beta proxy) within setup
    gg=g[["logrs256_width20","atrpct_e","corr60","r_50sma"]].dropna()
    X=np.column_stack([np.ones(len(gg)),np.log(np.maximum(gg.atrpct_e,1e-4)),gg.corr60])
    coef,*_=np.linalg.lstsq(X,gg.logrs256_width20.values,rcond=None)
    gg=gg.assign(width_resid=gg.logrs256_width20.values-X@coef)
    out["wings"][setup]["width_resid_atr_corr"]=dose(gg,"width_resid","r_50sma")
    out["wings"][setup]["corr_width_atr"]=round(float(g[["logrs256_width20","atrpct_e"]].corr().iloc[0,1]),3)
    out["wings"][setup]["corr_width_corr60"]=round(float(g[["logrs256_width20","corr60"]].corr().iloc[0,1]),3)
# sign by depth proxies in r3: rs21 (recent), g1 above200, risk_atr, atrpct
lead=s[s.setup=="leader_break_ur"].copy()
for var in ["rs21","g1","risk_atr","atrpct_e","corr60","peer_rs"]:
    lead["terc"]=pd.qcut(lead[var],3,labels=False,duplicates="drop")
    out.setdefault("sign_by_depth_leader",{})[var]={
        int(t):dose(g,"logrs256_q10_20","r_50sma") for t,g in lead.groupby("terc")}
    out["sign_by_depth_leader"][var+"_plain"]={int(t):round(float(g.r_50sma.mean()),3) for t,g in lead.groupby("terc")}
# greens approx r3: g1>0.10,g2>=log1.3,g3<2,peer>=75
s["greens_approx"]=((s.g1>0.10).astype(int)+(s.g2>=np.log(1.3)).astype(int)+(s.g3<2).astype(int)+(s.peer_rs>=75).astype(int))
out["greens_x_tf_leader"]={}
for gv,g in lead.assign(greens_approx=s.loc[lead.index,"greens_approx"]).groupby("greens_approx"):
    out["greens_x_tf_leader"][int(gv)]=dict(n=int(len(g)),plain=round(float(g.r_50sma.mean()),3),
        q10_dose=dose(g,"logrs256_q10_20","r_50sma"),fc_dose=dose(g,"logrs256_fc20","r_50sma"))
# market bottom/top through every setup + washout proxy
def rank01(series,invert=False):
    r=series.rank(pct=True); return 1-r if invert else r
bottom=[("vix",False),("vix_vix3m_ratio",False),("breadth200",True),("breadth50",True),("spy_dd252",True),("newlow_frac",False),("stockbee_4pct_net",True),("mcclellan_osc",True)]
top=[("breadth200",False),("spy_vs_sma200",False),("spy_rsi14",False),("newhigh_frac",False),("vix",True),("qqq_vs_sma50",False),("dispersion",True)]
for nm,parts in [("bottom_score",bottom),("top_score",top)]:
    m[nm]=pd.concat([rank01(m[c],inv) for c,inv in parts if c in m],axis=1).mean(axis=1)
midx=m.set_index("date")
s["bottom_score"]=s.entry_date.map(midx.bottom_score); s["top_score"]=s.entry_date.map(midx.top_score)
s["vix_m"]=s.entry_date.map(midx.vix)
out["market_through_setups"]={}
for setup,g in s.groupby("setup"):
    out["market_through_setups"][setup]={c:dose(g,c,"r_50sma") for c in ["bottom_score","top_score","vix_m"]}
# surprise v2 normalized breach
sg=f[f.kind=="surprise_logrs256"].copy()
sur2=sur.merge(sg,left_on=["origin","ticker"],right_on=[sg.key.str.split("|").str[0],sg.key.str.split("|").str[1]],how="inner",suffixes=("","_f"))
if len(sur2):
    sur2["surprise"]=sur2.actual_rs20-sur2.fc20
    sur2["breach_norm"]=np.where(sur2.actual_rs20>sur2.q90_20,(sur2.actual_rs20-sur2.q90_20)/np.maximum(sur2.width20,1e-6),
                        np.where(sur2.actual_rs20<sur2.q10_20,(sur2.actual_rs20-sur2.q10_20)/np.maximum(sur2.width20,1e-6),0))
    out["surprise_v2"]=dict(n=int(len(sur2)),surprise_dose=dose(sur2,"surprise","fwd_excess_21_60"),
        breach_dose=dose(sur2,"breach_norm","fwd_excess_21_60"),
        up_breach_fwd=round(float(sur2.loc[sur2.breach_norm>0,"fwd_excess_21_60"].mean()),4),
        down_breach_fwd=round(float(sur2.loc[sur2.breach_norm<0,"fwd_excess_21_60"].mean()),4),
        inside_fwd=round(float(sur2.loc[sur2.breach_norm==0,"fwd_excess_21_60"].mean()),4),
        up_breach_n=int((sur2.breach_norm>0).sum()),down_breach_n=int((sur2.breach_norm<0).sum()))
# day3 innovation vs price progress proxy: d3 fc minus entry fc, within squat/green
if "logrs256_d3_fc20" in lead:
    lead["tf_innov_d3"]=lead.logrs256_d3_fc20-lead.logrs256_fc20
    out["day3_innovation"]=dict(all=dose(lead,"tf_innov_d3","r_50sma"),
        squat3=dose(lead[lead.squat3==1],"tf_innov_d3","r_50sma"),
        nosquat=dose(lead[lead.squat3==0],"tf_innov_d3","r_50sma"),
        green=dose(lead[lead.green_d1==1],"tf_innov_d3","r_50sma"),
        red=dose(lead[lead.green_d1==0],"tf_innov_d3","r_50sma"))
json.dump(out,open(f"{R}/local_reread.json","w"),indent=1)
print(json.dumps(out,indent=1)[:9000])
