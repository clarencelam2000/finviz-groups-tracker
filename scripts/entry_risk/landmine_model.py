"""ENTRY-RISK (2027-01-01), research only: see knowledge/entry-risk-2027-01.md. Run once outside the repo on a frozen
price panel (yfinance, 2,153 listed US stocks, 2008-26); input and output paths below are that machine's, kept as run."""
# Walk-forward per PLAN.md. Test years 2017..2024; train on years before with a 30-session gap; 2025-26 untouched.
import pandas as pd, numpy as np, json, lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
df=pd.read_parquet("rows.parquet"); df["date"]=df.date.astype("datetime64[ns]")
ea=pd.read_csv("earnings_8k202.csv",parse_dates=["date"]); ea["date"]=ea.date.astype("datetime64[ns]")
have=set(ea.tk)
# earnings_soon: a 2.02 filing within the next 11 sessions (~15 calendar days); sessions since last filing
ea=ea.sort_values(["tk","date"])
df=df.sort_values(["tk","date"])
nxt=pd.merge_asof(df[["tk","date"]].sort_values("date"),ea.rename(columns={"date":"edate"}).sort_values("edate"),left_on="date",right_on="edate",by="tk",direction="forward",allow_exact_matches=False)
prv=pd.merge_asof(df[["tk","date"]].sort_values("date"),ea.rename(columns={"date":"pdate"}).sort_values("pdate"),left_on="date",right_on="pdate",by="tk",direction="backward")
df=df.merge(nxt[["tk","date","edate"]],on=["tk","date"]).merge(prv[["tk","date","pdate"]],on=["tk","date"])
df["earn_known"]=df.tk.isin(have)
df["earnings_soon"]=((df.edate-df.date).dt.days<=15).astype(float); df.loc[~df.earn_known,"earnings_soon"]=np.nan
df["days_since_earn"]=(df.date-df.pdate).dt.days
F=["earnings_soon","days_since_earn","gap_share","gap_mabs","gap_worst","R_atr","atr_ratio","atr60_pct","ldv","ext50","rng5","rng20","breadth50"]
B1=["earnings_soon","gap_mabs","R_atr"]
ent=df[df.trig&df.R_atr.notna()].copy(); ent["year"]=ent.date.dt.year
def ece(p,y,b=10):
    q=pd.qcut(p.rank(method="first"),b,labels=False); d=pd.DataFrame(dict(p=p,y=y,q=q)).groupby("q").agg(p=("p","mean"),y=("y","mean"),n=("y","size"))
    return float((d.n*(d.p-d.y).abs()).sum()/d.n.sum())
def top_ratio(p,y):
    # top fifth by count: rank first, since isotonic output has many ties (review of PR 796)
    r=p.rank(method="first"); top=r>len(r)*0.8; t=y[top].mean(); b=y[~top].mean(); return float(t/b) if b>0 else None
res={"label":{}, "notes":["SPY above 50-day replaced by universe breadth (share above 50-day) because SPY is not in the panel"]}
for lab,data in [("y_landmine",ent),("y_gap",df.assign(year=df.date.dt.year))]:
    out=[]
    for yr in range(2017,2025):
        tr=data[(data.date<pd.Timestamp(f"{yr}-01-01")-pd.Timedelta(days=45))]; te=data[data.year==yr]
        va=tr[tr.date.dt.year==yr-1]; tr2=tr[tr.date.dt.year<yr-1]
        Xtr=tr2[F].astype(float); Xva=va[F].astype(float); Xte=te[F].astype(float)
        m=lgb.LGBMClassifier(n_estimators=400,learning_rate=0.03,num_leaves=31,min_child_samples=200,subsample=0.8,subsample_freq=1,colsample_bytree=0.8,verbose=-1)
        m.fit(Xtr,tr2[lab]); iso=IsotonicRegression(out_of_bounds="clip").fit(m.predict_proba(Xva)[:,1],va[lab])
        pm=pd.Series(iso.predict(m.predict_proba(Xte)[:,1]),index=te.index)
        b1=LogisticRegression(max_iter=1000).fit(tr[B1].fillna(tr[B1].median()),tr[lab]); pb=pd.Series(b1.predict_proba(te[B1].fillna(tr[B1].median()))[:,1],index=te.index)
        y=te[lab].astype(float); base=tr[lab].mean()
        bs=lambda p, y=y: ((p-y)**2).mean()
        ex=te.earnings_soon==0
        row=dict(year=yr,n=len(te),rate=round(y.mean(),4),ratio_M=round(top_ratio(pm,y),2),ratio_B1=round(top_ratio(pb,y),2),
                 bss_M_vs_B1=round(1-bs(pm)/bs(pb),4),ece_M=round(ece(pm,y),4),
                 ex_earn_ratio_M=round(top_ratio(pm[ex],y[ex]),2) if ex.sum()>1000 else None,
                 ex_earn_ratio_B1=round(top_ratio(pb[ex],y[ex]),2) if ex.sum()>1000 else None,
                 ex_earn_bss=round(1-((pm[ex]-y[ex])**2).mean()/((pb[ex]-y[ex])**2).mean(),4) if ex.sum()>1000 else None,
                 rate_earn_soon=round(y[te.earnings_soon==1].mean(),4), rate_no_earn=round(y[ex].mean(),4))
        if lab=="y_landmine":
            st=te.stopped10==1; c=pm.quantile(0.8)
            row["overshoot_top"]=round(te.y_overshoot[st&(pm>=c)].mean(),3); row["overshoot_rest"]=round(te.y_overshoot[st&(pm<c)].mean(),3)
            sup=te.superset
            row["superset_ratio_M"]=round(top_ratio(pm[sup],y[sup]),2)
        out.append(row); print(lab,row,flush=True)
    o=pd.DataFrame(out)
    res["label"][lab]=dict(years=out,years_ratio_M_ge2=int((o.ratio_M>=2).sum()),halves=[round(o[o.year<=2020].ratio_M.mean(),2),round(o[o.year>=2021].ratio_M.mean(),2)],
        B1_share_of_M_lift=round(float(((o.ratio_B1-1)/(o.ratio_M-1)).median()),2), mean_ece=round(o.ece_M.mean(),4), mean_bss=round(o.bss_M_vs_B1.mean(),4))
    imp=dict(zip(F,m.feature_importances_.tolist())); res["label"][lab]["importance_last_year"]=imp
def _clean(x):
    if isinstance(x,dict): return {k:_clean(v) for k,v in x.items()}
    if isinstance(x,list): return [_clean(v) for v in x]
    return None if isinstance(x,float) and x!=x else x
json.dump(_clean(res),open("results.json","w"),indent=1,default=str,allow_nan=False); print("DONE")
