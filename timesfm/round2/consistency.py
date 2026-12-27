"""Monotonicity + slice/shuffle consistency for headline dose curves (one judge among many).
Shuffle: permute feature within origin/year slices, compare dose spread (Q5-Q1) — footnote evidence."""
import json, numpy as np, pandas as pd
P="/home/hatch/workspace/finance/timesfm-pilot/round2/"
rng=np.random.default_rng(7)
def qbin(s,n=5):
    return pd.Series(np.minimum(n-1,((s.rank(method="first")-1)*n//max(s.notna().sum(),1)).astype(int)),index=s.index)
def dose_means(d,feat,target,group=None):
    d=d.dropna(subset=[feat,target]).copy()
    d["q"]=d.groupby(group)[feat].transform(lambda s:qbin(s)) if group else qbin(d[feat])
    return d.groupby("q")[target].mean()
def mono(means):
    diffs=np.diff(means.values)
    return dict(means=[round(float(x),3) for x in means.values],
                steps_up=int((diffs>0).sum()),steps_down=int((diffs<0).sum()),
                spearman_q_vs_mean=round(float(pd.Series(means.values).corr(pd.Series(range(len(means))),method="spearman")),3),
                spread_q5_q1=round(float(means.iloc[-1]-means.iloc[0]),3))
def shuffle_spread(d,feat,target,group=None,n=200):
    d=d.dropna(subset=[feat,target]).copy(); obs=dose_means(d,feat,target,group)
    obs_spread=abs(obs.iloc[-1]-obs.iloc[0]); hits=0
    for _ in range(n):
        d2=d.copy()
        if group: d2[feat]=d2.groupby(group)[feat].transform(lambda s:rng.permutation(s.values))
        else: d2[feat]=rng.permutation(d2[feat].values)
        m=dose_means(d2,feat,target,group)
        if abs(m.iloc[-1]-m.iloc[0])>=obs_spread: hits+=1
    return round(hits/n,3)
out={}
ev=pd.read_csv(P+"events.csv.gz"); ev["era"]=np.where(ev.year<=2022,"2020-22","2023-26")
ev["width"]=ev.ev_logrs256_entry_q90_20-ev.ev_logrs256_entry_q10_20
ev["greens"]=((ev.g1_above200>0.10).astype(int)+(ev.g2_ret126>=0.30).astype(int)
              +(ev.g3_vol_ratio<2).astype(int)+(ev.g4_peer_rs>=75).astype(int))
tests=[("event_width->R",ev,"width","r_50sma",None),
       ("event_q10->R",ev,"ev_logrs256_entry_q10_20","r_50sma",None),
       ("event_fc20->R",ev,"ev_logrs256_entry_fc20","r_50sma",None),
       ("event_atrfc20->R",ev,"ev_logatr128_entry_fc20","r_50sma",None),
       ("event_relvolfc20->R",ev,"ev_relvol128_entry_fc20","r_50sma",None),
       ("event_greens->R",ev,"greens","r_50sma",None)]
mo=pd.read_csv(P+"monthly2.csv.gz")
tests+=[("monthly_h60fc->excess60",mo,"mo_logrs256_h60_fc60","fwd_excess60","origin"),
        ("monthly_atrfc->atr_ratio",mo,"mo_logatr128_fc20","fwd_atr_ratio20","origin"),
        ("monthly_relvolfc->excess20",mo,"mo_relvol128_fc20","fwd_excess20","origin")]
gr=pd.read_csv(P+"groups.csv")
tests+=[("group_fc20->fwd_rs20",gr,"grp_logrs256_fc20","fwd_rs20","origin"),
        ("group_trail_rs63->fwd_rs20",gr,"trail_rs63","fwd_rs20","origin")]
for name,d,feat,target,group in tests:
    m=dose_means(d,feat,target,group); rec=mono(m)
    rec["shuffle_share_spread_ge_obs"]=shuffle_spread(d,feat,target,group)
    # slice consistency: sign of spread by era/year where available
    if "year" in d:
        spreads={}
        for y,sub in d.groupby("year"):
            if sub[feat].notna().sum()>100:
                mm=dose_means(sub,feat,target,group if group and sub[group].nunique()>1 else None)
                spreads[int(y)]=round(float(mm.iloc[-1]-mm.iloc[0]),3)
        rec["spread_by_year"]=spreads
        rec["years_same_sign_as_overall"]=f"{sum(1 for v in spreads.values() if np.sign(v)==np.sign(rec['spread_q5_q1']))}/{len(spreads)}"
    out[name]=rec; print(name,rec)
json.dump(out,open(P+"consistency.json","w"),indent=1)
print("wrote consistency.json")
