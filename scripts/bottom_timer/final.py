import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
maj=json.load(open("../results/tune_major_s6.json"))[:10]; om=json.load(open("../results/tune_omega_s3.json"))[:10]
sm,vm=ensemble(maj,frac=0.3); so,vo=ensemble(om,frac=0.5)
his=mk[mk.indicator=="Omega"].date.dt.date.tolist()
def near(s, ref, tol=6):
    d=[abs(np.busday_count(min(s,r),max(s,r))) for r in ref]; j=int(np.argmin(d)); return (ref[j], d[j]) if d[j]<=tol else (None,None)
for name,sig,v in [("MAIN (major-bottom ensemble)",sm,vm),("OMEGA-STYLE (rare, tuned to his dates 2015-21)",so,vo)]:
    ft=fwd_table(sig,spx,low,idx); ft["period"]=np.where(TRAIN[sig],"train",np.where(idx[sig]>=pd.Timestamp("2017-01-01"),"test","pre"))
    ft["his_omega_within_6d"]=[near(d,his)[0] for d in ft.date]
    ft["nearest_true_bottom"]=[idx[B[np.argmin(np.abs(B-s))]].date() if np.min(np.abs(B-s))<=20 else None for s in sig]
    ft.to_csv(f"../results/signals_{'main' if 'MAIN' in name else 'omegastyle'}.csv",index=False)
    print("\n==",name,"; all signals since 2015:"); 
    x=ft[ft.date>=pd.Timestamp("2015-01-01").date()].copy()
    for c in ["fwd5","fwd20","fwd60","mae20"]: x[c]=(x[c]*100).round(1)
    print(x.to_string(index=False))
    print("latest vote fraction:", {str(idx[i].date()): round(v[i],2) for i in range(n-8,n)})
# his dates vs our signals
print("\nHis Omega dates -> our nearest signal (main / omega-style):")
for d in his:
    a=[idx[s].date() for s in sm if abs(np.busday_count(min(idx[s].date(),d),max(idx[s].date(),d)))<=10]
    b=[idx[s].date() for s in so if abs(np.busday_count(min(idx[s].date(),d),max(idx[s].date(),d)))<=10]
    print(d, a, b)
# current state of each main member
print("\nmember state on latest bars:")
for r in maj[:10]:
    w=np.array([r["w"][k] for k in FEATS]); S=Zm@w/w.sum(); L=int(round(r["p"]["L"])); pk=pd.Series(S).rolling(L,min_periods=1).max().values
    s=run(r["w"],r["p"]); print(round(S[-1],2),"peak",round(pk[-1],2),"theta",round(r["p"]["theta"],2),"last sig",idx[s[-1]].date())
w=np.mean([[r["w"][k] for k in FEATS] for r in maj],axis=0); print("\navg weights main:", sorted(zip(FEATS,np.round(w/w.sum(),3)),key=lambda t:-t[1])[:12])
w=np.mean([[r["w"][k] for k in FEATS] for r in om],axis=0); print("avg weights omega-style:", sorted(zip(FEATS,np.round(w/w.sum(),3)),key=lambda t:-t[1])[:12])
print("params main:", [{k:round(v,3) for k,v in r["p"].items()} for r in maj[:3]])
