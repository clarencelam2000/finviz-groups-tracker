"""examples.py: real trades behind each finding, with the hourly bars of the fill day. Prices are split-adjusted Yahoo bars."""
from walk import *
def bars(t,d):
    j=tix[t]; k=int(np.searchsorted(dates,np.datetime64(d))); b=HB[j,k-HD0]; print("   hourly O H L C:"," | ".join(f"{9+z if z else 9}:30 "+" ".join(f"{v:.2f}" for v in b[z]) for z in range(7) if np.isfinite(b[z,0]))); return j,k
def after_break(t,bd):
    ev=pd.read_pickle(W/"ev15.pkl"); X=pd.read_pickle(W/"pdh1atr.pkl"); j=tix[t]; e=int(np.flatnonzero((ev.j==j)&(dates[ev.t]==np.datetime64(bd)))[0]); r=ev.iloc[e]
    z=X[(X.e==e)&(X.op==1)].sort_values("k"); print(f"\n{t}: peak {r.pk:.2f} on {dates[int(r.pk_i)]}, broke 15% on {bd}")
    last=-1; done=0
    for q in z.itertuples():
        if q.k<=last: continue
        en=max(O[j,q.k],H[j,q.k-1]); s=en-A[j,q.k-1]; x=q.k+int(q.ph_s50a); lab="half+" if q.rec>=.5 else "under half"
        print(f"  {dates[q.k]} day {q.d} won back {q.rec*100:.0f}% RS {q.rs:.0f} [{lab}] buy {en:.2f} stop {s:.2f} -> {dates[x]} {q.P_s50a:+.2f}R"); last=x
        if q.rec>=.5: 
            if done==0: bars(t,str(dates[q.k]))
            done+=1
        if done>=3: break
def ur(t,d):
    j,k=bars(t,d); a=A[j,k-1]; pl=L[j,k-1]; T=trades([k],[j],[pl],1,0).iloc[0]; print(f"{t} {d}: prior low {pl:.2f}, open {O[j,k]:.2f} = {(O[j,k]-pl)/a:+.2f} ATR; filled {T.en:.2f} stop {T.stp:.2f} ({T.w:.2f} ATR), exit {dates[k+int(T.h_s50)]} {T.R_s50:+.2f}R")
if __name__=="__main__":
    for t,b in (("DASH","2024-05-02"),("AVGO","2025-01-27"),("PLTR","2025-02-21"),("INTC","2026-01-23"),("S","2026-10-16")): after_break(t,b)
    import pickle; U=pickle.load(open(W/"ur_h.pkl","rb"))[0]; U=U[(U.rk<=30)&U.en.notna()&(DV[U.j,U.k]>5e8)]; U["t"]=tick[U.j]; U["date"]=dates[U.k]
    for lab,m in (("open 0 to 0.25 ATR over the prior low",(U.og>0)&(U.og<=.25)),("open over 0.5 ATR",U.og>.5)):
        u=U[m]; print("\n",lab,len(u),round(u.R_s50.mean(),2)); print(u.sort_values("R_s50").iloc[[len(u)//2,-12,-8,-4,-2]][["t","date","og","w","sd","R_s50"]].round(2).to_string())
    e=pd.read_pickle(W/"fallen.pkl"); e=e[(e.trig=="ma200")&(e.pdh_bar>0)&(DV[e.j,e.t]>1e8)].sort_values("t"); e["buy"]=dates[e.pdh_bar.astype(int)]
    print("\nex-leaders, 200-day reclaims since mid-2025"); print(e[dates[e.t]>=np.datetime64("2025-05-01")][["ticker","date","buy","depth","rsl_share","price_share","R1_s50a","R1_t60"]].round(2).to_string())
