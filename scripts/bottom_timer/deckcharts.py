import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":15,"axes.edgecolor":"#9AA3B2","axes.labelcolor":"#3A4556","xtick.color":"#3A4556","ytick.color":"#3A4556"})
NAVY="#14213D"; BLUE="#2B6CB0"; ORANGE="#D9732B"; GREY="#9AA3B2"; BG="#F7F6F1"
maj=json.load(open("../results/tune_major_s6.json"))[:10]; sm,_=ensemble(maj,frac=0.3)
his=mk[mk.indicator=="Omega"].date
w=(idx>=pd.Timestamp("2015-05-01"))
fig,ax=plt.subplots(figsize=(16.64,6.0),dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
ax.axvspan(pd.Timestamp("2017-01-01"),idx[-1],color="#E9E6DC",lw=0)
ax.plot(idx[w],spx[w],lw=1.2,color=NAVY); ax.set_yscale("log")
ax.scatter(his,[spx[idx.get_loc(d)]*0.90 for d in his],marker="^",s=140,color=ORANGE,zorder=3)
s_=sm[w[sm]]; ax.scatter(idx[s_],spx[s_]*0.82,marker="^",s=90,color=BLUE,zorder=3)
for sp in ["top","right"]: ax.spines[sp].set_visible(False)
ax.set_yticks([2000,3000,4000,5000,6000,7000]); ax.set_yticklabels(["2,000","3,000","4,000","5,000","6,000","7,000"])
ax.set_ylim(1500,8200); ax.set_xlim(pd.Timestamp("2015-05-01"),idx[-1]+pd.Timedelta(days=20))
fig.tight_layout(); fig.savefig("/home/user/deck/img/signals.png",facecolor=BG); plt.close()
# returns bars
labs=["Any day","Any day 5%+\nbelow high","Our main\nmodel","Our Omega-\nstyle model","His markers\n(as drawn)"]
f20=[1.06,1.56,2.30,3.08,8.36]; f60=[3.16,5.13,2.60,6.851,13.74]
fig,ax=plt.subplots(figsize=(16.64,6.0),dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
x=np.arange(len(labs)); bw=0.36
b1=ax.bar(x-bw/2,f20,bw,color=BLUE); b2=ax.bar(x+bw/2,f60,bw,color=ORANGE)
for sp in ["top","right","left"]: ax.spines[sp].set_visible(False)
ax.set_yticks([]); ax.set_xticks(x); ax.set_xticklabels([]); ax.set_ylim(0,15.5)
fig.tight_layout(); fig.savefig("/home/user/deck/img/returns.png",facecolor=BG); plt.close()
# bar geometry for labels
print("returns axes bbox", )
