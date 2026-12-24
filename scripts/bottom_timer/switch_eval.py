import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
from switch import on_mask, lift, cluster_boot
ev=pd.read_pickle("../data/setup_events.pkl")
dd=f["dd252"].values<=-0.05; lo5=pd.Series(spx).rolling(5,min_periods=1).min().values
def price_rule(th,rho,cd=20,win=1):
    c=(pd.Series(f["dd252"].values<=-th).rolling(win,min_periods=1).max().values.astype(bool))&(spx>=lo5*(1+rho)); out=[];last=-10**9
    for t in np.flatnonzero(c):
        if t-last>=cd and not c[t-1]: out.append(t); last=t
    return np.array(out,int)
def ens(fn,frac): return ensemble(json.load(open(fn))[:10],frac=frac)[0]
def dip(th,cd=20):
    c=f["dd252"].values<=-th; out=[];last=-10**9
    for t in np.flatnonzero(c):
        if t-last>=cd and not c[t-1]: out.append(t); last=t
    return np.array(out,int)
S={"main":ens("../results/tune_major_s6.json",0.3),"omega_style":ens("../results/tune_omega_s3.json",0.5),"credit_only":ens("../results/tune_major_credit_s9.json",0.3),
   "price_5_3.4":price_rule(0.05,0.034),"price_8_3.4_w10":price_rule(0.08,0.034,win=10),"price_5_2":price_rule(0.05,0.02),"dip5":dip(0.05),"dip10":dip(0.10),"his_omega":OM}
S.update(baselines())
def m(a,b): return (idx>=a)&(idx<=b)
P={"2000-08":m("2000-01-01","2008-12-31"),"2009-16":m("2009-01-01","2016-12-31"),"2017-22":m("2017-01-01","2022-12-31"),"2023-26":m("2023-01-01","2026-12-31")}
rows=[]
for nm,s in S.items():
    on=on_mask(s,n)
    r={"name":nm}
    for pn,pm in P.items():
        L,non,noff,dst,ron=lift(ev,on,dd,pm); r[pn]=round(L,3) if L==L else None; r[pn+"_nOn"]=non; r[pn+"_Ron"]=round(ron,3) if ron==ron else None
    allm=m("2000-01-01","2026-12-31"); ci=cluster_boot(ev,on,dd,allm,idx,B=500)
    L,non,noff,dst,ron=lift(ev,on,dd,allm); r["all_lift"]=round(L,3); r["all_ci5"]=round(ci[0],3); r["all_ci95"]=round(ci[3],3); r["stop_lift"]=round(dst,3)
    rows.append(r)
df=pd.DataFrame(rows).set_index("name"); pd.set_option("display.width",250)
print(df[["2000-08","2009-16","2017-22","2023-26","all_lift","all_ci5","all_ci95","stop_lift","2017-22_nOn","2017-22_Ron"]].to_string())
df.to_csv("../results/switch_lift_baselines.csv")
for pn,pm in P.items():
    e=ev[pm[ev.t.values]]; print(pn,"base meanR all %.3f dd %.3f"%(e.R.mean(), e.R[dd[e.t.values]].mean()))
