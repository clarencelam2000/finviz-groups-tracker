"""group_base.py (step 9): a group index's first 252-day high after a 63-session base, by base length, on outcomes that don't depend on older peaks.
"""
from core import *
import pq
P=LG+"/opt3/"
g=pq.read(P+"gevents.parquet"); g=g[g["def"]=="B_idxhi_base63"].copy()
idf=pq.read(P+"gidx.parquet"); names=list(idf.columns); I=idf.to_numpy(float); qq=C[qj]
g["gi2"]=[names.index(x) for x in g.group]; t=g.t.to_numpy(int); gi=g.gi2.to_numpy()
assert (pd.to_datetime(dates[t])==pd.to_datetime(g.date)).all()
g["base"]=g.g_since_hi252
lv=I[t,gi]; run=np.fmax.accumulate(np.nan_to_num(I),0); g["at_ath"]=lv>=run[t,gi]*0.9999
n=len(I)
def path(up,dn,h=126):
    out=[]
    for a,b in zip(t,gi):
        r=np.nan
        if a+h<n:
            r=0.
            for k in range(a+1,a+h+1):
                x=I[k,b]/I[a,b]-1
                if x<=-dn: r=0.;break
                if x>=up: r=1.;break
        out.append(r)
    return np.array(out)
g["up10b5"]=path(.10,.05)*100; g["up15b7"]=path(.15,.075)*100
fw=lambda h:np.array([I[min(a+h,n-1),b]/I[a,b]*100-100 if a+h<n else np.nan for a,b in zip(t,gi)])
g["nh_own_22_63"]=np.array([100.*(np.nanmax(I[a+22:a+64,b])>np.nanmax(I[a:a+22,b])) if a+63<n else np.nan for a,b in zip(t,gi)])
B=[62,84,105,147,210,252,336,3000]
g["b"]=pd.cut(g.base,B); g["yr"]=yrs[t]
r=g.groupby("b",observed=True).agg(n=("t","size"),ath=("at_ath","mean"),nh63_old=("y_g_nh63","mean"),nh_own=("nh_own_22_63","mean"),up10b5=("up10b5","mean"),up15b7=("up15b7","mean"),x21=("y_g_xsmed21","mean"),x63=("y_g_xsmed63","mean"),x126=("y_g_xsmed126","mean"),x126med=("y_g_xsmed126","median"),x252=("y_g_xsmed252","mean"),topq63=("y_g_topq_at63","mean"),leg15=("y_g_leg15x_252","mean"),new90=("y_g_new90sh_63","mean"))
print(r.round(2).to_string())
print("\nold outcome split by whether the index was at its all-time high"); print(g.groupby(["b","at_ath"],observed=True).y_g_nh63.agg(["mean","size"]).round(2).unstack().to_string())
for h,m in (("h1",g.yr<=2021),("h2",g.yr>=2022)): print(h); print(g[m].groupby("b",observed=True).agg(n=("t","size"),nh_own=("nh_own_22_63","mean"),up10b5=("up10b5","mean"),x63=("y_g_xsmed63","mean"),x126=("y_g_xsmed126","mean"),leg15=("y_g_leg15x_252","mean")).round(2).to_string())
g.to_pickle(W/"gbase.pkl")

# ---- the event against same-return groups ----
f=pq.read(P+"gfeat.parquet",columns=["t","gi","group","g_ret63","g_ret126","g_at_hi252","g_since_hi252","y_g_nh63","y_g_xsmed63","y_g_xsmed126","y_g_xsmed252","y_g_leg15x_252","ev_B_idxhi_base63","rk_g_ret63","g_ext200"])
idf=pq.read(P+"gidx.parquet"); I=idf.to_numpy(float); names=list(idf.columns); n=len(I)
nm={x:i for i,x in enumerate(names)}; f["g2"]=f.group.map(nm).astype(int)
# up 10% before down 5% within 126 for every group-day (vectorised by group)
@njit
def race(I,up,dn,h):
    n,m=I.shape; R=np.full((n,m),np.nan)
    for b in range(m):
        for a in range(n-h):
            if not I[a,b]>0: continue
            r=0.
            for k in range(a+1,a+h+1):
                x=I[k,b]/I[a,b]-1
                if x<=-dn: break
                if x>=up: r=1.; break
            R[a,b]=r
    return R
R=race(I,.10,.05,126); f["race"]=R[f.t.to_numpy(),f.g2.to_numpy()]*100
run=np.fmax.accumulate(np.nan_to_num(I),0); f["ath"]=I[f.t,f.g2]>=run[f.t,f.g2]*.9999
E=f[f.ev_B_idxhi_base63==1].copy()
cols=["race","y_g_nh63","y_g_xsmed63","y_g_xsmed126","y_g_xsmed252","y_g_leg15x_252"]
def ctl(E,mask,k=5):
    F=f[mask]; by={t:x for t,x in F.groupby("t")}; out=[]
    for r in E.itertuples():
        x=by.get(r.t)
        if x is None: continue
        x=x[x.g2!=r.g2]
        if len(x)==0: continue
        i=np.argsort(np.abs(x.g_ret63.to_numpy()-r.g_ret63))[:k]
        out.append(x[cols].iloc[i].mean())
    return pd.DataFrame(out).mean()
print("events",len(E)); print(pd.DataFrame({"base-high event":E[cols].mean(),"at ATH":E[E.ath][cols].mean(),"252d high, under ATH":E[~E.ath][cols].mean(),
 "ctl same ret63, any":ctl(E,np.ones(len(f),bool)),"ctl same ret63, at 252 high, no base":ctl(E,(f.g_at_hi252==1)&(f.g_since_hi252<21)),"ctl same ret63, not at high":ctl(E,f.g_at_hi252==0),"all group-days":f[cols].mean()}).round(2).T.to_string())
E["yr"]=yrs[E.t]; print(E.groupby("yr")[cols].mean().round(2).to_string())
