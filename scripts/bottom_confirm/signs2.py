# ruff: noqa: B023, F841, F821  (inner functions use the loop iteration that defines them; eval2_locked execs eval2's setup; kept as run)
"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Round 2: ~50 new signs on the round-1 rows (bounce shape, cross-market, group behaviour). Everything uses data up to close t.
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
A=pd.read_pickle("data/yahoo_adj.pkl"); E=pd.read_pickle("raw/extra_yahoo.pkl")
def S(f,s):
    for D in (E,A):
        if (f,s) in D.columns:
            x=D[(f,s)].dropna()
            if len(x): return x
R=pd.read_parquet("data/rows.parquet").reset_index(drop=True)
WORLD=["^GSPC","^NDX","^RUT","^DJI","^FTSE","^GDAXI","^N225","^HSI"]; US=WORLD[:4]
SECT=["XLK","XLF","XLE","XLV","XLI","XLB","XLY","XLP","XLU"]
def ohlc(m):
    c=S("Close",m); h=S("High",m).reindex(c.index).fillna(c); l=S("Low",m).reindex(c.index).fillna(c); o=S("Open",m).reindex(c.index).fillna(c); v=S("Volume",m)
    v=v.reindex(c.index) if v is not None else None
    if v is not None and (v.fillna(0)<=0).mean()>0.3: v=None
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1); a=tr.ewm(alpha=1/14,adjust=False).mean()
    return dict(c=c,h=h,l=l,o=o,v=v,a=a,pos={d:i for i,d in enumerate(c.index)})
M={m:ohlc(m) for m in WORLD+SECT}
# close-only ATR proxy for cross assets: 14-day mean abs change
def cv(s): x=S("Close",s); return x, x.diff().abs().rolling(14,min_periods=10).mean()
XA={s:cv(s) for s in ["HYG","TLT","^VIX","RSP","IWM","SMH","XLY","XLP","SPY"]}
P=pd.read_parquet("data/panel_daily.parquet"); dmed=P.disp5.rolling(252,min_periods=60).median()
rows=[]
for _,r in R.iterrows():
    m=M[r.mkt]; t=m["pos"][r.date]; li=m["pos"][r.low_date]; C=m["c"].values; H=m["h"].values; L=m["l"].values; O=m["o"].values; a=m["a"].values
    Lc=C[li]; b=C[t]-Lc; f={}
    seg=range(li+1,t+1)
    gaps=sum(max(O[k]-C[k-1],0) for k in seg); f["N_gapshare50"]=float(b>0 and gaps/b>=0.5); f["N_gapshare30"]=float(b>0 and gaps/b>=0.3)
    cl=[(C[k]-L[k])/(H[k]-L[k]) for k in seg if H[k]>L[k]]; f["N_closeloc60"]=float(np.mean(cl)>=0.6) if cl else np.nan; f["N_closeloc70"]=float(np.mean(cl)>=0.7) if cl else np.nan
    runmax=np.maximum.accumulate(C[li:t+1]); dip=np.max((runmax-C[li:t+1])/a[t])
    f["N_dip_small"]=float(dip<=0.5); f["N_dip_big"]=float(dip>=1.5)
    dn=sum(C[k]<C[k-1] for k in seg); f["N_nodown"]=float(dn==0); f["N_fewdown"]=float(dn/max(r.j,1)<=0.25)
    sp=(b/a[t])/r.j; f["N_speed075"]=float(sp>=0.75); f["N_speed1"]=float(sp>=1.0)
    if m["v"] is not None:
        V=m["v"].values; vv=V[li+1:t+1]; v50=np.nanmean(V[max(0,li-50):li])
        if r.j>=4: h2=len(vv)//2; f["N_vol_rising"]=float(np.nanmean(vv[h2:])>np.nanmean(vv[:h2]))
        f["N_vol_above50"]=float(np.nanmean(vv)>v50); f["N_vol_drying"]=float(V[t]<V[li])
    rng=H[t-6:t+1]-L[t-6:t+1]; f["N_nr7"]=float(rng[-1]==rng.min()); f["N_inside"]=float(H[t]<=H[t-1] and L[t]>=L[t-1])
    f["N_newhigh_strong"]=float(C[t]>=C[li:t+1].max() and H[t]>L[t] and (C[t]-L[t])/(H[t]-L[t])>=0.75)
    f["N_weak_close"]=float(H[t]>L[t] and (C[t]-L[t])/(H[t]-L[t])<=0.25)
    ephi=np.nanmax(C[max(0,li-252):li+1]); dec=ephi-Lc
    f["N_retr382"]=float(dec>0 and b/dec>=0.382); f["N_retr50"]=float(dec>0 and b/dec>=0.5)
    f["N_two_above_lowhigh"]=float(C[t]>H[li] and C[t-1]>H[li] and t-1>li); f["N_above3dhigh"]=float(C[t]>H[t-3:t].max())
    # cross-market (world)
    cnt=n=early=0
    for w in WORLD:
        if w==r.mkt: continue
        mw=M[w]; d=r.date
        if d not in mw["pos"]: continue
        k=mw["pos"][d]; cw=mw["c"].values; aw=mw["a"].values
        if k<20: continue
        mn=cw[k-19:k+1].min(); n+=1; cnt+=(cw[k]-mn)>=2*aw[k]
        kl=mw["pos"].get(r.low_date)
        if kl is not None and kl>=20: early+=int(np.argmin(cw[kl-19:kl+1])<19-2)
    if n>=4: f["N_world_off2_50"]=float(cnt/n>=0.5); f["N_world_off2_75"]=float(cnt/n>=0.75); f["N_world_low_first"]=float(early/n>=0.5)
    if r.mkt in US:
        sf=so=sn=0
        for s in SECT:
            ms=M[s]
            if r.date not in ms["pos"] or r.low_date not in ms["pos"]: continue
            k=ms["pos"][r.date]; kl=ms["pos"][r.low_date]; cs=ms["c"].values; as_=ms["a"].values
            if kl<20: continue
            sn+=1; sf+=int(np.argmin(cs[kl-19:kl+1])<19-2); so+=int(cs[k]-cs[k-19:k+1].min()>=2*as_[k])
        if sn>=7: f["N_sect_low_first5"]=float(sf>=5); f["N_sect_low_first7"]=float(sf>=7); f["N_sect_off2_60"]=float(so/sn>=0.6); f["N_sect_off2_80"]=float(so/sn>=0.8)
        def bounce(s,atrs=False):
            x,ax=XA[s]
            if r.low_date not in x.index or r.date not in x.index: return np.nan
            v=(x[r.date]-x[r.low_date]); return v/ax[r.date] if atrs else v/x[r.low_date]
        hb=bounce("HYG",True)
        if hb==hb: f["N_hy_bounce_ge_idx"]=float(hb>=r.bounce_atr); f["N_hy_off1"]=float(hb>=1)
        tb=bounce("TLT"); 
        if tb==tb: f["N_risk_on_rot"]=float(tb<0)
        vb=bounce("^VIX",True)
        if vb==vb: f["N_vix_fall2atr"]=float(vb<=-2)
        ib=bounce("SPY")
        for s,nm in (("RSP","rsp"),("IWM","iwm"),("SMH","smh")):
            x=bounce(s)
            if x==x and ib==ib: f[f"N_{nm}_bounce_ge"]=float(x>=ib)
        xy,xp=bounce("XLY"),bounce("XLP")
        if xy==xy and xp==xp: f["N_xly_beats_xlp"]=float(xy>xp)
        if r.date in P.index and r.low_date in P.index:
            pt=P.loc[r.date]; pl=P.loc[r.low_date]
            f["N_cap_new20low30"]=float(pl.new20low>=0.3); f["N_new20low_t05"]=float(pt.new20low<=0.05)
            f["N_new20low_ratio"]=float(pl.new20low>0 and pt.new20low/pl.new20low<=0.2)
            f["N_stk_off2_50"]=float(pt.off2atr>=0.5); f["N_stk_off2_70"]=float(pt.off2atr>=0.7)
            f["N_lead_near_hi50"]=float(pt.leaders_near_hi>=0.5); f["N_lead_near_hi70"]=float(pt.leaders_near_hi>=0.7)
            f["N_stk_early_low50"]=float(pl.off1atr>=0.5); f["N_disp_high"]=float(pt.disp5>dmed.loc[r.date]) if dmed.loc[r.date]==dmed.loc[r.date] else np.nan
    rows.append(f)
N=pd.DataFrame(rows,index=R.index); R=pd.concat([R,N],axis=1); R.to_parquet("data/rows2.parquet")
print("new signs",N.shape[1]); print(N.notna().mean().round(2).to_dict())
