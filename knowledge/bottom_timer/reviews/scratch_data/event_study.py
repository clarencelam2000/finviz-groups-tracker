"""Reviewer scratch: event studies of candidate bottom features on cached data. Read-only on project data."""
import sys; sys.path.insert(0,"/mnt/project-files/bottom-timer/code")
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from model import get_data, label_bottoms
C,L,H,f,Z=get_data()
d=pd.read_pickle("/mnt/project-files/bottom-timer/data/yahoo_adj.pkl"); V=d["Volume"].reindex(C.index)
spx=C["^GSPC"]; lo=L["^GSPC"].fillna(spx); idx=spx.index; n=len(idx)
B=label_bottoms(spx); Bm=label_bottoms(spx,dd_min=0.10)
r=np.log(C).diff()
xr=(r.HYG.fillna(r.JNK)-(0.34*r.IEF+0.66*r.SHY)).cumsum()     # duration-matched HY excess return
xr=xr.where(r.HYG.fillna(r.JNK).notna().cumsum()>0)
vix=C["^VIX"]; dd=f.dd252
f20=spx.shift(-20)/spx-1; f60=spx.shift(-60)/spx-1
mae=pd.Series([lo.iloc[i+1:i+21].min()/spx.iloc[i]-1 if i+20<n else np.nan for i in range(n)],index=idx)
def first(cond,cd=20):
    cond=cond.fillna(False).values; out=[]; last=-999
    for t in np.flatnonzero(cond):
        if t-last>=cd and not cond[t-1]: out.append(t); last=t
    return np.array(out,int)
ev={}
ts=C["^VIX"]/C["^VIX3M"]
ev["TS inversion ends (max>=1.05 in 15d, >=3 inverted days in 10, now<0.97)"]=(ts.rolling(15).max()>=1.05)&((ts>=1).rolling(10).sum()>=3)&(ts<0.97)
t9=C["^VIX9D"]/vix
ev["VIX9D/VIX spike>=1.10 in 10d, now<=1.0"]=(t9.rolling(10).max()>=1.10)&(t9<=1.0)
vv=C["^VVIX"]/vix
ev["VVIX/VIX<=3.5 (VIX high, VVIX not confirming)"]=(vv<=3.5)
ev["VIX crush: VIX>=30 in 10d, now <=0.75x that peak"]=(vix.rolling(10).max()>=30)&(vix<=0.75*vix.rolling(10).max())
xdd=xr-xr.rolling(63,min_periods=20).max()
ev["Credit recovery: XR 63d dd<=-3%, XR +1% off 10d low"]=(xdd.rolling(10).min()<=-0.03)&(xr-xr.rolling(10).min()>=0.01)
ev["Credit-equity divergence: SPX 20d-low close in 3d, XR>=1% above 20d low, dd<=-7%"]=((spx<=spx.rolling(20).min()*1.0001).rolling(3).max()>0)&(xr-xr.rolling(20).min()>=0.01)&(dd<=-0.07)
secs=["XLK","XLF","XLE","XLV","XLI","XLB","XLY","XLP","XLU"]
ab=pd.concat([(C[s]>C[s].rolling(10).mean()).where(C[s].notna()) for s in secs],axis=1).mean(axis=1)
ev["Sector thrust: share>10dMA from <=1/9 to >=8/9 within 10d"]=(ab.rolling(10).min()<=1/9+1e-9)&(ab>=8/9-1e-9)
vr=V["^GSPC"]/V["^GSPC"].rolling(50).mean(); ret=spx.pct_change()
cap=((vr>=1.6)&(ret<=-0.02)&(dd<=-0.07))
ev["Capitulation volume (>=1.6x 50d, -2% day, dd<=-7%) then first up close in 5d"]=(cap.rolling(5).max()>0)&(ret>0)
rv=np.log(spx).diff().rolling(10).std()*np.sqrt(252)*100
ev["Realized>implied: 10d RV > VIX, dd<=-7%"]=(rv>vix)&(dd<=-0.07)
ev["Stretch: SPX <= -10% below 50dMA then +2% off 5d low"]=((spx/spx.rolling(50).mean()-1).rolling(5).min()<=-0.10)&(spx>=spx.rolling(5).min()*1.02)
ev["BASE: first day dd<=-10%"]=(dd<=-0.10)
# regime (no look-ahead)
ma200=spx.rolling(200).mean(); rising=ma200>ma200.shift(20)
crash=(spx/spx.rolling(63).max()-1<=-0.15)&(spx.rolling(63).max().shift(0)==spx.rolling(25).max())
reg=pd.Series(np.where(crash,"crash",np.where(rising&(dd>-0.15),"pullback","bear")),index=idx)
def stats(sig,mask):
    s=sig[mask[sig]]; b=B[mask[B]]
    if len(s)==0: return dict(n=0)
    near=np.array([np.any((x>=b-5)&(x<=b+15)) for x in s]); rec=np.mean([np.any((s>=y-5)&(s<=y+15)) for y in b]) if len(b) else np.nan
    return dict(n=len(s),prec=near.mean().round(2),rec=round(rec,2),f20=round(np.nanmean(f20.values[s])*100,2),f60=round(np.nanmean(f60.values[s])*100,2),
                win60=round(np.nanmean(f60.values[s]>0)*100),mae=round(np.nanmedian(mae.values[s])*100,1))
TR=np.asarray((idx>="1991-01-01")&(idx<="2016-12-31")); TE=np.asarray((idx>="2017-01-01")&(idx<=idx[n-61]))
rows=[]
for k,c in ev.items():
    s=first(c); rows.append({"event":k,**{f"tr_{a}":b for a,b in stats(s,TR).items()},**{f"te_{a}":b for a,b in stats(s,TE).items()}})
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",60)
out=pd.DataFrame(rows); print(out.to_string(index=False))
for a,b in [(TR,"train"),(TE,"test")]:
    m=a&np.asarray(dd<=-0.05); print("baseline any day dd<=-5%",b,"f20",round(np.nanmean(f20.values[m])*100,2),"f60",round(np.nanmean(f60.values[m])*100,2),"mae",round(np.nanmedian(mae.values[m])*100,1))
# main model signals by regime
sm=pd.read_csv("/mnt/project-files/bottom-timer/results/signals_main.csv",parse_dates=["date"])
sm["reg"]=reg.reindex(sm.date).values
print(sm.groupby(["reg"]).agg(n=("fwd20","size"),f20=("fwd20","mean"),f60=("fwd60","mean"),mae20=("mae20","median")).round(3))
print(sm[["date","reg","fwd20","fwd60"]].query("date>='2017'").to_string(index=False))
# all dd<=-5% days by regime, fwd60
x=pd.DataFrame({"reg":reg,"f20":f20,"f60":f60,"dd":dd}).dropna(); x=x[x.dd<=-0.05]
print(x.groupby("reg")[["f20","f60"]].agg(["mean","count"]).round(3))
out.to_csv("/mnt/project-files/bottom-timer/reviews/scratch_data/event_study_out.csv",index=False)
