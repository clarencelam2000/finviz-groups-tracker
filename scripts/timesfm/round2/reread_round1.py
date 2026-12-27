"""Round-2 free re-read of round-1 results.csv.gz: quantile shape, veto, dose by era/year, tail/path.
No GPU. Output: reread.json + printed tables. Monthly origins only (all 83)."""
import json, numpy as np, pandas as pd
import os
P=os.environ.get("TIMESFM_DATA",".")+"/"
df=pd.read_csv(P+"results.csv.gz", parse_dates=["origin"])
df=df[df.origin_kind=="monthly"].copy()
df["year"]=df.origin.dt.year
df["era"]=np.where(df.year<=2022,"2020-22","2023-26")
# quantile shape features (log-price quantiles at 20d, and RS quantiles)
for h in (5,10,20):
    up=df[f"tf_q90_ret{h}"]-df[f"tf_q50_ret{h}"]; dn=df[f"tf_q50_ret{h}"]-df[f"tf_q10_ret{h}"]
    df[f"skew{h}"]=up/np.maximum(dn,1e-6)
    df[f"width{h}"]=df[f"tf_q90_ret{h}"]-df[f"tf_q10_ret{h}"]
    df[f"downside{h}"]=df[f"tf_q10_ret{h}"]
df["rs_skew20"]=(df.tf_rs_q90_20-df.tf_rs_q50_20)/np.maximum(df.tf_rs_q50_20-df.tf_rs_q10_20,1e-6)
df["rs_width20"]=df.tf_rs_q90_20-df.tf_rs_q10_20
df["path_slope"]=df.tf_rs_fc20-df.tf_rs_fc5  # forecast RS gain days 6-20 vs first 5
df["early_share"]=df.tf_rs_fc5/np.where(np.abs(df.tf_rs_fc20)>1e-4,df.tf_rs_fc20,np.nan)

def quintiles(d, feat, target="fwd_excess20"):
    d=d.dropna(subset=[feat,target]).copy()
    d["q"]=d.groupby("origin")[feat].transform(lambda s: np.minimum(4,(s.rank(pct=True)*5).astype(int).clip(0,4)) if False else pd.Series(np.minimum(4,((s.rank(method="first")-1)*5//max(len(s),1)).astype(int)),index=s.index))
    g=d.groupby("q")[target].agg(["mean","median","count",lambda s:(s>0).mean()])
    g.columns=["mean_pct","median_pct","n","win"]; g[["mean_pct","median_pct"]]*=100
    return g.round(3)

def ic(d, feat, target="fwd_excess20"):
    vals=[]
    for _,g in d.dropna(subset=[feat,target]).groupby("origin"):
        if len(g)>30: vals.append(g[feat].corr(g[target],method="spearman"))
    return round(float(np.mean(vals)),4), len(vals)

out={}
feats=["tf_rs_fc20","tf_rs_fc5","tf_rs_fc10","skew20","skew10","skew5","rs_skew20","width20","rs_width20",
       "downside20","path_slope","rs21","rs63","rs126","corr60","atr14pct"]
print("== IC vs fwd excess 5/10/20 (monthly origins, all years) ==")
for f in feats:
    row={h:ic(df,f,f"fwd_excess{h}")[0] for h in (5,10,20)}
    out[f"ic_{f}"]=row; print(f,row)
print("\n== Quintile dose (mean fwd_excess20 %) ==")
for f in ["tf_rs_fc20","skew20","rs_skew20","width20","downside20","path_slope"]:
    q=quintiles(df,f); out[f"dose_{f}"]=q.to_dict("index"); print(f); print(q)
# leader cohort + veto + skew inside leaders
df["leader"]=df.groupby("origin").rs126.transform(lambda s:s>=s.quantile(.8))
for name,d in [("all",df),("leader",df[df.leader]),("corr60ge.5",df[df.corr60>=.5]),
               ("leader+corr60",df[df.leader&(df.corr60>=.5)])]:
    print(f"\n== {name} n={len(d)} plain mean excess20 {d.fwd_excess20.mean()*100:.2f}% ==")
    for f in ["tf_rs_fc20","skew20","rs_skew20","downside20"]:
        q=quintiles(d,f); print(f,"Q means",list(q.mean_pct),"IC",ic(d,f))
        out[f"{name}_{f}_dose"]=list(q.mean_pct)
    # veto: drop bottom quintile of tf_rs_fc20
    d2=d.copy(); d2["q"]=d2.groupby("origin").tf_rs_fc20.transform(lambda s:np.minimum(4,(s.rank(pct=True)*5).astype(int).clip(0,4)) if False else pd.Series(np.minimum(4,((s.rank(method="first")-1)*5//max(len(s),1)).astype(int)),index=s.index))
    for lab,sub in [("plain",d2),("veto_Q1",d2[d2.q>0]),("topQ",d2[d2.q==4]),("Q1only",d2[d2.q==0])]:
        print(lab, "n",len(sub),"excess20%",round(sub.fwd_excess20.mean()*100,2),
              "win",round((sub.fwd_excess20>0).mean(),3),
              "mae20%",round(sub.mae20.mean()*100,2),"mfe20%",round(sub.mfe20.mean()*100,2),
              "tail>10%",round((sub.fwd_ret20>.10).mean(),3),"tail>20%",round((sub.fwd_ret20>.20).mean(),3))
        out[f"{name}_{lab}"]=dict(n=int(len(sub)),excess20_pct=round(sub.fwd_excess20.mean()*100,3),
            win=round(float((sub.fwd_excess20>0).mean()),3),mae20_pct=round(sub.mae20.mean()*100,3),
            mfe20_pct=round(sub.mfe20.mean()*100,3),tail10=round(float((sub.fwd_ret20>.10).mean()),3))
    # veto by era/year
    for era,sub in d2.groupby("era"):
        print(" era",era,"plain",round(sub.fwd_excess20.mean()*100,2),
              "vetoQ1",round(sub[sub.q>0].fwd_excess20.mean()*100,2),
              "topQ",round(sub[sub.q==4].fwd_excess20.mean()*100,2))
    yr=d2.groupby("year").apply(lambda s: pd.Series(dict(
        plain=s.fwd_excess20.mean()*100, veto=s[s.q>0].fwd_excess20.mean()*100,
        topQ=s[s.q==4].fwd_excess20.mean()*100))).round(2)
    print(yr); out[f"{name}_by_year"]=yr.to_dict("index")
# sizing read: 0.5R bottom quintile / 1R mid / 1.5R top (excess-return units, plain=1R all)
d=df.copy(); d["q"]=d.groupby("origin").tf_rs_fc20.transform(lambda s:np.minimum(4,(s.rank(pct=True)*5).astype(int).clip(0,4)) if False else pd.Series(np.minimum(4,((s.rank(method="first")-1)*5//max(len(s),1)).astype(int)),index=s.index))
for name,sub in [("all",d),("leader",d[d.leader])]:
    w=sub.q.map({0:.5,1:1,2:1,3:1,4:1.5}); w_down=sub.q.map({0:.5,1:1,2:1,3:1,4:1})
    print(name,"plain mean%",round(sub.fwd_excess20.mean()*100,3),
          "size-down-Q1 only (per unit risk)%",round((w_down*sub.fwd_excess20).sum()/w_down.sum()*100,3),
          "0.5/1/1.5 tiered (per unit risk)%",round((w*sub.fwd_excess20).sum()/w.sum()*100,3))
    out[f"sizing_{name}"]=dict(plain=round(sub.fwd_excess20.mean()*100,3),
        down_only=round(float((w_down*sub.fwd_excess20).sum()/w_down.sum()*100),3),
        tiered=round(float((w*sub.fwd_excess20).sum()/w.sum()*100),3))
json.dump(out,open(P+"round2/reread.json","w"),indent=1,default=str)
print("\nwrote reread.json rows",len(df))
