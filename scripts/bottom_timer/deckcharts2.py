import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":17,"axes.edgecolor":"#9AA3B2","xtick.color":"#3A4556","ytick.color":"#14213D"})
BLUE="#2B6CB0"; ORANGE="#D9732B"; BG="#F7F6F1"; NAVY="#14213D"; GREY="#9AA3B2"
labs=["Any day","Any day 5%+\nbelow its high","Our main\nmodel","Our Omega-\nstyle model*","His markers\nas drawn"]
f20=[1.06,1.56,2.30,3.08,8.36]; f60=[3.16,5.13,2.60,6.851,13.74]
fig,ax=plt.subplots(figsize=(16.64,5.6),dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
x=np.arange(len(labs)); bw=0.36
ax.bar(x-bw/2,f20,bw,color=BLUE,label="Next 20 trading days"); ax.bar(x+bw/2,f60,bw,color=ORANGE,label="Next 60 trading days")
for i in range(len(x)):
    ax.text(x[i]-bw/2,f20[i]+0.25,f"+{f20[i]:.1f}%",ha="center",color=NAVY); ax.text(x[i]+bw/2,f60[i]+0.25,f"+{f60[i]:.1f}%",ha="center",color=NAVY)
for sp in ["top","right","left"]: ax.spines[sp].set_visible(False)
ax.set_yticks([]); ax.set_xticks(x); ax.set_xticklabels(labs,color=NAVY); ax.set_ylim(0,15.5); ax.legend(frameon=False,loc="upper left")
fig.tight_layout(); fig.savefig("/home/user/deck/img/returns.png",facecolor=BG); plt.close()
g=["All 28 inputs","Credit only","Price and breadth only","Credit + volatility","Volatility only","Macro only"]
v=[0.64,0.62,0.51,0.41,0.35,0.33]; c=[NAVY,BLUE,GREY,GREY,GREY,GREY]
fig,ax=plt.subplots(figsize=(16.64,5.8),dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
y=np.arange(len(g))[::-1]; ax.barh(y,v,color=c,height=0.62)
for yi,vi in zip(y,v): ax.text(vi+0.008,yi,f"{vi:.2f}",va="center",color=NAVY,fontsize=19)
ax.axvline(0.23,color=ORANGE,lw=2.5,ls="--"); ax.text(0.235,len(g)-0.45,"Random dates: 0.23",color="#B35A1A",fontsize=17,va="bottom")
ax.set_yticks(y); ax.set_yticklabels(g,fontsize=19); ax.set_xticks([]); ax.set_xlim(0,0.75)
for sp in ["top","right","bottom"]: ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig("/home/user/deck/img/drivers.png",facecolor=BG); plt.close()
