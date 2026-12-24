import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
maj=json.load(open("../results/tune_major_s6.json"))[:10]; om=json.load(open("../results/tune_omega_s3.json"))[:10]
print("as of", idx[-1].date(), "SPX", spx[-1], "| ETF features last real date", C["HYG"].last_valid_index().date() if False else pd.read_pickle(DATA if False else "/mnt/project-files/bottom-timer/data/yahoo_adj.pkl")["Close"]["HYG"].last_valid_index().date())
for nm,grp in [("main",maj),("omegastyle",om)]:
    fire_nocd=0; armed=0; comps=[]
    for r in grp:
        w=np.array([r["w"][k] for k in FEATS]); S=Zm@w/w.sum(); p=dict(r["p"]); p2=dict(p); p2["C"]=1
        s=signals(S,spx,vts,p2); fire_nocd+= int(len(s) and s[-1]>=n-5)
        L=int(round(p["L"])); pk=pd.Series(S).rolling(L,min_periods=1).max().values; armed+=int(pk[-1]>=p["theta"]); comps.append(S[-1])
    print(nm, "members armed:",armed,"/10; would have fired in last 5 bars without cooldown:",fire_nocd,"/10; composite now mean %.2f"%np.mean(comps))
# chart
sm,_=ensemble(maj,frac=0.3); so,_=ensemble(om,frac=0.5)
w=(idx>=pd.Timestamp("2015-05-01"))
fig,ax=plt.subplots(figsize=(16,7)); ax.plot(idx[w],spx[w],lw=0.8,color="#3b82f6"); ax.set_yscale("log")
his=mk[mk.indicator=="Omega"].date
ax.scatter(his, [spx[idx.get_loc(d)]*0.93 for d in his], marker="^", s=90, color="#22c55e", label="His Omega (read off chart)")
for s_,c_,lab,off in [(sm,"#ef4444","Ours: main (major-bottom)",0.88),(so,"#a855f7","Ours: omega-style",0.83)]:
    s_=s_[w[s_]]; ax.scatter(idx[s_], spx[s_]*off, marker="^", s=60, color=c_, label=lab)
bb=B[w[B]]; ax.scatter(idx[bb], spx[bb], marker="o", s=25, facecolors="none", edgecolors="k", label="Hindsight bottoms (>=8% dd, ±30d low)")
ax.axvline(pd.Timestamp("2017-01-01"),color="gray",ls="--"); ax.text(pd.Timestamp("2017-02-01"),spx[w].max()*0.95,"out-of-sample →",color="gray")
ax.legend(loc="upper left"); ax.set_title("S&P 500: our bottom-timer signals vs TradeBeacon Omega markers"); fig.tight_layout()
fig.savefig("../results/signals_chart.png",dpi=110); print("chart saved")
