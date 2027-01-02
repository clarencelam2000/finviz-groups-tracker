# ruff: noqa: B023, F841, F821  (inner functions use the loop iteration that defines them; eval2_locked execs eval2's setup; kept as run)
"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Rows, labels and ~300 signs for the bottom-confirmation study (PLAN.md). Everything at row t uses data up to close t.
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
import os
A=pd.read_pickle("data/yahoo_adj.pkl"); E=pd.concat([pd.read_pickle("raw/extra_yahoo.pkl"),pd.read_pickle("raw/extra_yahoo2.pkl")],axis=1)
THR=float(os.environ.get("THR","0.95")); DMIN=float(os.environ.get("DMIN","0.05")); MK=os.environ["MARKETS"].split(","); OUT=os.environ["OUT"]
def S(field,sym):
    for D in (E,A):
        if (field,sym) in D.columns:
            s=D[(field,sym)].dropna()
            if len(s): return s
    return None
BR=pd.read_parquet("data/breadth.parquet")
US=["^GSPC","^NDX","^RUT","^DJI"]; FOR=["^FTSE","^GDAXI","^N225","^HSI"]
def atr(h,l,c,n=14):
    tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1); return tr.ewm(alpha=1/n,adjust=False).mean()
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/w)
def lr(a,b): return np.log(a/b)
# cross-asset closes (US-only signs)
XS=["^VIX","^VIX3M","^VIX9D","^VVIX","^VXN","^MOVE","^SKEW","HYG","IEF","LQD","EMB","BKLN","TLT","DX-Y.NYB","^TNX","^IRX","CL=F","GC=F","HG=F","SPY","RSP","IWM","KRE","SMH","QQQ","XLF","XLY","XLP","XLK","XLU","XLI","XLB","XLE","XLV","IWF","IWD","SPHB","SPLV","MTUM"]
X=pd.DataFrame({s:S("Close",s) for s in XS if S("Close",s) is not None})
print("cross-asset missing:",[s for s in XS if s not in X])
SECT=["XLK","XLF","XLE","XLV","XLI","XLB","XLY","XLP","XLU"]
def build(m):
    c=S("Close",m); h=S("High",m).reindex(c.index); l=S("Low",m).reindex(c.index); o=S("Open",m).reindex(c.index); v=S("Volume",m)
    v=v.reindex(c.index) if v is not None else None
    if v is not None and (v.fillna(0)<=0).mean()>0.3: v=None
    if v is not None: v=v.where(v>0)
    d=pd.DataFrame(dict(c=c,h=h.fillna(c),l=l.fillna(c),o=o.fillna(c))); n=len(d); idx=d.index
    C=d.c.values; H=d.h.values; L=d.l.values; O=d.o.values
    a=atr(d.h,d.l,d.c).values; hi=d.c.rolling(252,min_periods=200).max().values
    ema={k:d.c.ewm(span=k,adjust=False).mean().values for k in (5,10,21)}; sma={k:d.c.rolling(k,min_periods=k).mean().values for k in (50,200)}
    r2=rsi(d.c,2).values; r14=rsi(d.c,14).values; ret=d.c.pct_change().values
    V=v.values if v is not None else None; v50=v.rolling(50,min_periods=30).mean().values if v is not None else None
    us=m in US
    if us:
        x=X.reindex(idx).ffill(limit=3); b=BR.reindex(idx)
    rows=[]; inep=False; ep=0; lowi=None; lid=0; ep_start=None; last_ep_end=-10**6; ncand=0
    for t in range(n):
        if np.isnan(hi[t]): continue
        if not inep:
            if C[t]<=THR*hi[t]: inep=True; ep+=1; ep_start=t; lowi=t; lid+=1; ncand=1; start_hi=hi[t]; ab200_start=C[t-1]>sma[200][t-1] if t>0 and not np.isnan(sma[200][t-1]) else np.nan; gap_since_last=t-last_ep_end
            else: continue
        else:
            if C[t]>=hi[t]: inep=False; last_ep_end=t; continue
            if C[t]<C[lowi]: lowi=t; lid+=1; ncand+=1; continue
        j=t-lowi
        if not (1<=j<=15) or not C[t]>C[lowi]: continue
        li=lowi; Lc=C[li]; depth=Lc/max(np.nanmax(C[max(0,ep_start-252):li+1]),1e-9)-1
        if depth>-(1-THR) or depth<=-DMIN: continue
        f=dict(mkt=m,date=idx[t],low_date=idx[li],low_id=f"{m}|{lid}",ep_id=f"{m}|{ep}",j=j,depth=depth,ncand=ncand)
        # labels
        fut=C[t+1:t+61]
        f["held20"]=float(np.all(fut[:20]>Lc)) if len(fut)>=20 else np.nan
        f["held40"]=float(np.all(fut[:40]>Lc)) if len(fut)>=40 else np.nan
        f["fwd20"]=C[t+20]/C[t]-1 if t+20<n else np.nan; f["fwd60"]=C[t+60]/C[t]-1 if t+60<n else np.nan
        stop=L[li]-0.1*a[li]; risk=max(C[t]-stop,0.5*a[t])
        if t+20<n:
            ex=C[t+20]
            for k in range(t+1,t+21):
                if L[k]<=stop: ex=min(O[k],stop); break
            f["R"]=(ex-C[t]-0.04*a[t])/risk
        else: f["R"]=np.nan
        # B-price inputs
        f["bounce_atr"]=(C[t]-Lc)/a[t]; f["bounce_pct"]=C[t]/Lc-1; f["d50"]=C[t]/sma[50][t]-1 if not np.isnan(sma[50][t]) else np.nan
        f["d200"]=C[t]/sma[200][t]-1 if not np.isnan(sma[200][t]) else np.nan
        g=lambda k: f.__setitem__(k[0],float(k[1]))
        # A. price since low
        for th in (1,2,3,4,5): f[f"A_bounce_atr{th}"]=float(f["bounce_atr"]>=th)
        for th in (0.02,0.03,0.04,0.05,0.07): f[f"A_bounce_pct{int(th*100)}"]=float(f["bounce_pct"]>=th)
        seg=slice(li+1,t+1); rs=ret[seg]
        for th in (0.01,0.0125,0.015,0.02):
            days=np.arange(li+1,t+1); cand=days[(days-li>=4)&(ret[days]>=th)]
            f[f"A_ftd_nov{int(th*10000)}"]=float(len(cand)>0)
            if V is not None: f[f"B_ftd{int(th*10000)}"]=float(any(V[k]>V[k-1] for k in cand))
        if j>=3:
            mid=C[li+1:t]; mn=mid.min() if len(mid) else np.inf
            for th in (0.01,0.02,0.03): f[f"A_retest{int(th*100)}"]=float(mn<=Lc*(1+th) and C[t]>mn*1.01)
        else:
            for th in (0.01,0.02,0.03): f[f"A_retest{int(th*100)}"]=0.0
        for k in (5,10,21): f[f"A_above_ema{k}"]=float(C[t]>ema[k][t])
        for k in (50,200): f[f"A_above_sma{k}"]=float(C[t]>sma[k][t]) if not np.isnan(sma[k][t]) else np.nan
        f["A_ema21_up"]=float(ema[21][t]>ema[21][t-1]); f["A_ema10_gt21"]=float(ema[10][t]>ema[21][t]); f["A_ema5_gt21"]=float(ema[5][t]>ema[21][t])
        f["A_new_rally_high"]=float(C[t]>=C[li:t+1].max())
        for k in (10,20): f[f"A_break_prelow_high{k}"]=float(C[t]>C[max(0,li-k):li].max())
        rng=H[li]-L[li]
        f["A_low_close_upper_half"]=float(rng>0 and (C[li]-L[li])/rng>=0.5); f["A_low_hammer"]=float(rng>0 and (C[li]-L[li])/rng>=0.7)
        f["A_low_key_reversal"]=float(L[li]<L[li-1] and C[li]>C[li-1])
        f["A_day_after_low_up2"]=float(ret[li+1]>=0.02) if li+1<=t else 0.0
        gu=[k for k in range(li+1,t+1) if O[k]>H[k-1]]; f["A_gapup1"]=float(len(gu)>=1); f["A_gapup2"]=float(len(gu)>=2)
        f["A_rsi2_70"]=float(r2[t]>70); f["A_rsi2_90"]=float(r2[t]>90); f["A_rsi14_50"]=float(r14[t]>50); f["A_rsi14_60"]=float(r14[t]>60)
        f["A_rsi14_low_u30"]=float(np.nanmin(r14[max(0,li-3):li+1])<30)
        up=(rs>0).astype(int); run=0
        for u in up[::-1]:
            if u: run+=1
            else: break
        f["A_up3"]=float(run>=3); f["A_up4"]=float(run>=4); f["A_upshare60"]=float(up.mean()>=0.6)
        f["A_close_top20"]=float(H[t]>L[t] and (C[t]-L[t])/(H[t]-L[t])>=0.8)
        f["A_wide_up_day"]=float(ret[t]>0 and (H[t]-L[t])>=1.5*a[t])
        f["A_big_up_day_since"]=float(np.nanmax(rs)>=0.025)
        mn5=C[max(0,t-4):t+1].min(); f["A_dec19_rule"]=float(C[t]/mn5-1>=0.034)
        f["A_above_low_day_high"]=float(C[t]>H[li])
        # B. volume
        if V is not None and not np.isnan(v50[li] if v50[li]==v50[li] else np.nan):
            f["B_cap_vol15"]=float(V[li]>=1.5*v50[li]); f["B_cap_vol20"]=float(V[li]>=2.0*v50[li])
            f["B_cap_vol5d"]=float(np.nanmax(V[max(0,li-4):li+1])>=2.0*v50[li])
            dvs=V[seg]; uv=np.nansum(dvs[rs>0]); dn=np.nansum(dvs[rs<0])
            f["B_upvol_gt_dn"]=float(uv>dn); f["B_upvol_15x"]=float(uv>1.5*dn)
            pv=V[li:t]; acc=int(np.sum((rs>=0.002)&(dvs>pv))); dist=int(np.sum((rs<=-0.002)&(dvs>pv)))
            f["B_acc2"]=float(acc>=2); f["B_acc3"]=float(acc>=3); f["B_dist0"]=float(dist==0); f["B_dist_le1"]=float(dist<=1)
            f["B_up_heavy_today"]=float(ret[t]>0 and V[t]>v50[t])
        # C-G US only
        if us:
            def xv(s,k=t):
                return x[s].values[k] if s in x else np.nan
            if not np.isnan(b.pct_above20.values[t]):
                B=b; p20=B.pct_above20.values; p50=B.pct_above50.values; p200=B.pct_above200.values; adv=B.adv_share.values; uvs=B.upvol_share.values; nl=B.nl_share.values; nh=B.nh_share.values; mc=B.mcclellan.values
                for th in (0.4,0.5,0.6,0.7): f[f"C_p20_{int(th*100)}"]=float(p20[t]>=th)
                for th in (0.3,0.4,0.5,0.6): f[f"C_p50_{int(th*100)}"]=float(p50[t]>=th)
                for th in (0.3,0.4,0.5): f[f"C_p200_{int(th*100)}"]=float(p200[t]>=th)
                for th in (0.2,0.3,0.4): f[f"C_p20_jump{int(th*100)}"]=float(p20[t]-p20[li]>=th)
                for th in (0.15,0.25): f[f"C_p50_jump{int(th*100)}"]=float(p50[t]-p50[li]>=th)
                w=p20[max(0,t-9):t+1]; f["C_thrust20_60"]=float(np.nanmin(w)<0.2 and p20[t]>0.6)
                f["C_thrust15_50"]=float(np.nanmin(w)<0.15 and p20[t]>0.5)
                ea=pd.Series(adv[max(0,t-40):t+1]).ewm(span=10,adjust=False).mean().values
                f["C_zweig"]=float(np.nanmin(ea[-11:])<0.40 and ea[-1]>0.615)
                sv=uvs[li:t+1]; f["C_90day1"]=float(np.nansum(sv>=0.9)>=1); f["C_90day2"]=float(np.nansum(sv>=0.9)>=2); f["C_80day1"]=float(np.nansum(sv>=0.8)>=1)
                f["C_adv5_60"]=float(np.nanmean(adv[t-4:t+1])>=0.6); f["C_adv5_65"]=float(np.nanmean(adv[t-4:t+1])>=0.65)
                f["C_nl_half"]=float(nl[t]<0.5*nl[li]) if nl[li]>0 else np.nan; f["C_nl_quarter"]=float(nl[t]<0.25*nl[li]) if nl[li]>0 else np.nan
                f["C_nl_low20"]=float(nl[li]>=0.2); f["C_nl_low10"]=float(nl[li]>=0.1); f["C_nh_gt_nl"]=float(nh[t]>nl[t])
                f["C_mc_pos"]=float(mc[t]>0); f["C_mc_50"]=float(mc[t]>50); f["C_mc_turn"]=float(np.nanmin(mc[li-5:t+1])<-50 and mc[t]>0)
                f["C_div_p20"]=float(p20[li]>np.nanmin(p20[max(0,li-30):li-2])+0.05); f["C_div_nl"]=float(nl[li]<0.7*np.nanmax(nl[max(0,li-30):li-2]))
                f["C_p10_80"]=float(B.pct_above10.values[t]>=0.8)
            vix=x["^VIX"].values if "^VIX" in x else None
            if vix is not None and not np.isnan(vix[t]):
                pk=np.nanmax(vix[max(0,li-5):t+1]); vl=vix[li]
                for th in (25,30,40): f[f"D_vixpeak{th}"]=float(pk>=th)
                for th in (0.85,0.75,0.65): f[f"D_vix_off{int(100-th*100)}"]=float(vix[t]<=pk*th)
                s10=np.nanmean(vix[t-9:t+1]); s20=np.nanmean(vix[t-19:t+1])
                f["D_vix_u10"]=float(vix[t]<s10); f["D_vix_u20"]=float(vix[t]<s20); f["D_vix_u10_20"]=float(vix[t]<s10 and vix[t]<s20)
                f["D_vix_lower_high"]=float(np.nanmax(vix[li+1:t+1])<vl) if t>li else np.nan
                f["D_vix_below_lowday"]=float(vix[t]<vl)
                f["D_vix_down3of5"]=float(np.sum(np.diff(vix[t-5:t+1])<0)>=3)
                z=(np.log(vix[t])-np.nanmean(np.log(vix[max(0,t-251):t+1])))/np.nanstd(np.log(vix[max(0,t-251):t+1]))
                f["D_vixz_u1"]=float(z<1); f["D_vixz_u05"]=float(z<0.5)
                v3=x["^VIX3M"].values if "^VIX3M" in x else None
                if v3 is not None and not np.isnan(v3[t]):
                    ts=vix/v3; tw=ts[max(0,li-10):t+1]
                    f["D_ts_back"]=float(np.nanmax(tw)>1); f["D_ts_turn"]=float(np.nanmax(tw)>1 and ts[t]<1)
                    f["D_ts_u95"]=float(ts[t]<0.95); f["D_ts_u90"]=float(ts[t]<0.90)
                v9=x["^VIX9D"].values if "^VIX9D" in x else None
                if v9 is not None and not np.isnan(v9[t]):
                    f["D_9d_u1"]=float(v9[t]<vix[t]); f["D_9d_turn"]=float(np.nanmax((v9/vix)[max(0,li-5):t+1])>1 and v9[t]<vix[t])
                for s,ths,nm in (("^VVIX",(0.85,0.75),"vvix"),("^VXN",(0.8,),"vxn"),("^MOVE",(0.9,0.8),"move")):
                    if s in x and not np.isnan(x[s].values[t]):
                        q=x[s].values; pk2=np.nanmax(q[max(0,li-5):t+1])
                        for th in ths: f[f"D_{nm}_off{int(100-th*100)}"]=float(q[t]<=pk2*th)
                if "^SKEW" in x and not np.isnan(xv("^SKEW")): f["D_skew130"]=float(xv("^SKEW")>130)
            # E. credit
            for num,den,nm in (("HYG","IEF","hy"),("LQD","IEF","ig"),("EMB","IEF","em"),("BKLN","SHY" if "SHY" in x else "IEF","bl")):
                if num in x and den in x and not np.isnan(xv(num)) and not np.isnan(xv(den)) and not np.isnan(xv(num,li)):
                    r=lr(x[num].values,x[den].values); rt=r[t]; rl=r[li]
                    f[f"E_{nm}_up05"]=float(rt-rl>=0.005); f[f"E_{nm}_up10"]=float(rt-rl>=0.01)
                    f[f"E_{nm}_a10"]=float(rt>np.nanmean(r[t-9:t+1])); f[f"E_{nm}_a20"]=float(rt>np.nanmean(r[t-19:t+1]))
                    w=r[max(0,li-20):li+1]; f[f"E_{nm}_led"]=float(np.nanargmin(w)<len(w)-3)
                    f[f"E_{nm}_hl"]=float(rl>np.nanmin(r[max(0,li-20):li-2])); f[f"E_{nm}_5d"]=float(rt>r[t-5])
            # F. other markets
            def ch(s,k): return xv(s)-xv(s,t-k) if s in x else np.nan
            if "HG=F" in x and "GC=F" in x and not np.isnan(xv("HG=F")):
                cg=lr(x["HG=F"].values,x["GC=F"].values); f["F_cuau5"]=float(cg[t]>cg[t-5]); f["F_cuau10"]=float(cg[t]>cg[t-10]); f["F_cuau_sl"]=float(cg[t]>cg[li])
            if "DX-Y.NYB" in x and not np.isnan(xv("DX-Y.NYB")): f["F_dx5"]=float(ch("DX-Y.NYB",5)<0); f["F_dx10"]=float(ch("DX-Y.NYB",10)<0)
            if "^TNX" in x and not np.isnan(xv("^TNX")): f["F_tnx_sl"]=float(xv("^TNX")>xv("^TNX",li)); f["F_tnx10"]=float(ch("^TNX",10)>0.1)
            if "TLT" in x and not np.isnan(xv("TLT")): f["F_tlt10"]=float(ch("TLT",10)<0)
            if "CL=F" in x and not np.isnan(xv("CL=F")): f["F_oil10"]=float(ch("CL=F",10)>0)
            if "GC=F" in x and "SPY" in x and not np.isnan(xv("GC=F")): g2=lr(x["GC=F"].values,x["SPY"].values); f["F_gold_spy10"]=float(g2[t]<g2[t-10])
            if "^IRX" in x and not np.isnan(xv("^IRX")): f["F_irx20"]=float(ch("^IRX",20)<-0.1)
            # G. leadership
            for num,den,nm in (("RSP","SPY","rsp"),("IWM","SPY","iwm"),("KRE","SPY","kre"),("SMH","SPY","smh"),("QQQ","SPY","qqq"),("XLF","SPY","xlf"),("XLY","XLP","xly_xlp"),("XLK","XLU","xlk_xlu"),("XLI","XLU","xli_xlu"),("IWF","IWD","growth"),("SPHB","SPLV","beta"),("MTUM","SPY","mtum"),("XLB","SPY","xlb"),("XLE","SPY","xle"),("XLV","SPY","xlv")):
                if num in x and den in x and not np.isnan(xv(num)) and not np.isnan(xv(num,li)) and not np.isnan(xv(num,t-10)):
                    r=lr(x[num].values,x[den].values); f[f"G_{nm}_sl"]=float(r[t]>r[li]); f[f"G_{nm}_10"]=float(r[t]>r[t-10])
            if all(s in x for s in SECT) and not np.isnan(xv("XLK")):
                ab=sum(xv(s)>np.nanmean(x[s].values[t-19:t+1]) for s in SECT); f["G_sect20_5"]=float(ab>=5); f["G_sect20_7"]=float(ab>=7); f["G_sect20_9"]=float(ab==9)
                f["G_sect_above_low7"]=float(sum(xv(s)>xv(s,li) for s in SECT)>=7)
        # H. the pullback itself
        f["H_tier10"]=float(-0.2<depth<=-0.1); f["H_tier20"]=float(depth<=-0.2); ln=li-ep_start
        f["H_len30"]=float(ln>=30); f["H_len60"]=float(ln>=60); f["H_fast"]=float(-depth/max(ln,1)>=0.003)
        f["H_ab200_start"]=float(ab200_start) if ab200_start==ab200_start else np.nan
        f["H_low_u200"]=float(Lc<sma[200][li]) if not np.isnan(sma[200][li]) else np.nan
        f["H_low_10u200"]=float(Lc<0.9*sma[200][li]) if not np.isnan(sma[200][li]) else np.nan
        f["H_gap250"]=float(gap_since_last>=250); f["H_ncand3"]=float(ncand>=3); f["H_ncand6"]=float(ncand>=6)
        rows.append(f)
    return pd.DataFrame(rows)
out=pd.concat([build(m) for m in MK],ignore_index=True)
sig=[c for c in out.columns if c[:2] in ("A_","B_","C_","D_","E_","F_","G_","H_")]
# percentile signs on continuous measures: cut points from S&P finding-year rows only (1985-2008)
ref=out[(out.mkt=="^GSPC")&(out.date<"2009-01-01")]
for k in ("bounce_atr","bounce_pct","d50","d200"):
    for q in (0.5,0.75):
        cut=ref[k].quantile(q); out[f"P_{k}_q{int(q*100)}"]=(out[k]>=cut).astype(float).where(out[k].notna())
out.to_parquet(OUT)
sig=[c for c in out.columns if len(c)>2 and c[1]=="_" and c[0] in "ABCDEFGHP"]
print("rows",len(out),"lows",out.low_id.nunique(),"signs",len(sig)); print(out.groupby("mkt").agg(rows=("j","size"),lows=("low_id","nunique"),eps=("ep_id","nunique"),held=("held20","mean")).round(3))
