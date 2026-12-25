"""card_numbers.py (last step): the figures the app quotes -> knowledge/entry_proofs/card_numbers.json (docs/index.html ENTRY_PROOFS;
tests/test_entry_proofs.py checks they are equal). Prints the constant to paste.

Keys. cb = share of the drop won back after a leader's 15% break. Trades: next session's break of tonight's high, stop 1 ATR under the
fill, a day that touches both counts as stopped, 50-day exit once above it; ONE POSITION A NAME AT A TIME (after_break_one_at_a_time.py).
  bands[] lo..hi share; n trades, r mean R, md median, w win share, aw / al average win / loss, big share at 10R+, t3 without the best 3,
  h1 / h2 2018-21 / 2022-26, yp of yn years positive, r60 60-session exit, nh share of sessions followed by a close over the old peak
  within 120 sessions. half = half or more back and RS 70+; half_lo = same, RS under 70; under = under half; top30 = the same entry on the Top 30 by RS.
  years [year, half, under]; early = days 6 to 20 after the break (half RS 70+, under); hr = hourly fills 2024-26 (same rule) with years;
  tape = every-signal R (60-session exit) for half back by QQQ vs its 200-day, stretches [from, to, R]; luck = share of 100 swaps of break histories
  reaching the gap; acct = CAGR / max drawdown of a 0.5%-risk account buying the list at random when it can't take all, and QQQ held.
fl = ex-leaders at the first 200-day reclaim by the RS line's share won back (cut 0.4), next prior-day-high break, prior-day-low stop, 50-day exit.
ck = accounts on the Lab's Top 30 U&R list, 150 random versions: 5-6 of 6 checks at 0.5% and the rest at 0.1%, against flat 0.5%.
m5 = the same U&R signals on hourly and 5-minute bars (Sep 11 to Dec 18, 2026), owner stop; w = by stop width on 5-minute bars."""
import json, pickle
from walk import *
from after_break_one_at_a_time import one
from after_break_account import lst, S, go, cs, D0, Cf
rd=lambda v,d=2: None if v is None or not np.isfinite(v) else round(float(v),d)
P=pd.read_pickle(W/"pdh1atr.pkl"); P=P[P.op==1]; K1=pd.read_pickle(W/"oneat.pkl"); ev=pd.read_pickle(W/"ev15.pkl")
def row(u,u60=None):
    s=st(u.R,u.k); a,b=map(int,s["yrs"].split("/"))
    d=dict(n=s["n"],r=rd(s["R"]),md=rd(s["med"]),w=rd(s["win"]/100,3),aw=rd(s["avgW"]),al=rd(s["avgL"]),big=rd(s["r10"]/100,3),t3=rd(s["x3"]),h1=rd(s["h1"]),h2=rd(s["h2"]),yp=a,yn=b)
    if u60 is not None: d["r60"]=rd(u60.R.mean())
    return d
pk=ev.pk.to_numpy(); A_=pd.read_pickle(W/"trig15.pkl"); A_=A_[(A_.nm=="any")&(A_.op==1)]; Q=A_[A_.d>=21]; Q=Q[Q.k+119<N].copy()
CF=pd.DataFrame(C.T[::-1]).rolling(120,min_periods=1).max().to_numpy()[::-1].T   # highest close over sessions k .. k+119
Q["nh"]=CF[Q.j,Q.k]>pk[Q.e]
bands=[]
for g,lo,hi in (("won back <25%",0,.25),("25-50%",.25,.5),("50-75%",.5,.75),("75%+",.75,None)):
    q=Q[(Q.rec>=(lo or -9))&(Q.rec<(hi or 9))]; bands.append(dict(lo=lo,hi=hi,**row(K1[g,"s50a"],K1[g,"t60"]),nh=rd(q.nh.mean(),3)))
G={k:row(K1[g,"s50a"],K1[g,"t60"]) for k,g in (("half","half+, RS 70+"),("half_lo","half+, RS under 70"),("under","under half"),("top30","Top 30 by RS"))}
G["half"]["nh"]=rd(Q[(Q.rec>=.5)&(Q.rs>=70)].nh.mean(),3); G["under"]["nh"]=rd(Q[Q.rec<.5].nh.mean(),3)
y=lambda u:u.groupby(yrs[u.k]).R.mean(); a,b=y(K1["half+, RS 70+","s50a"]),y(K1["under half","s50a"])
Z=A_[(A_.d>=6)&(A_.d<=20)]; Z=Z[H[Z.j,Z.k]>H[Z.j,Z.k-1]]
early=[ (lambda u:[rd(u.R.mean()),len(u)])(one(z,"s50a")) for z in (Z[(Z.rec>=.5)&(Z.rs>=70)],Z[Z.rec<.5])]
def hourly(z):
    z=z[z.k>=HD0].sort_values(["j","k"]); k,j=z.k.to_numpy(np.int64),z.j.to_numpy(np.int64); T=trades(k,j,H[j,k-1],0,4,("s50a",)); R=T.R_s50a.to_numpy(); xi=k+T.h_s50a.to_numpy(); keep=np.zeros(len(k),bool); lj=lx=-1
    for q in range(len(k)):
        if j[q]!=lj: lj=j[q]; lx=-1
        if k[q]>lx and np.isfinite(R[q]): keep[q]=True; lx=xi[q]
    R,k=R[keep],k[keep]; return dict(r=rd(R.mean()),n=len(R),t3=rd(np.sort(R)[:-3].mean()),y=[rd(R[yrs[k]==q].mean()) for q in (2024,2025,2026)])
RK=np.load(W/"RK.npy"); J,K=np.nonzero((H[:,1:]>H[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=30))
hr=dict(half=hourly(P[(P.rec>=.5)&(P.rs>=70)]),under=hourly(P[P.rec<.5]),top30=hourly(pd.DataFrame(dict(k=K+1,j=J))))
z=P[P.rec>=.5]; up=Q200[z.k-1]; D=dates[z.k]; seg=[["2018-11","2019-02"],["2022-04","2023-01"],["2025-03","2025-05"],["2026-11","2026-12"]]
f=[]
for s,e in seg:
    m=(~up)&(D>=np.datetime64(s+"-01"))&(D<np.datetime64(e+"-01")+np.timedelta64(31,"D")); f.append([s,e,rd(z.P_t60[m].mean(),1)])
tape=dict(up=rd(z.P_t60[up].mean()),down=rd(z.P_t60[~up].mean()),st=f)
acct={}
for k,g in (("half","half won back, RS 70+"),("under","under half won back"),("top30","Top 30 by RS")):
    T=lst(S[g]); rng=np.random.default_rng(1); q=pd.DataFrame([go(T.iloc[np.lexsort((rng.random(len(T)),T.k.to_numpy()))],.005) for _ in range(60)]); acct[k]=[rd(q.CAGR.median(),1),rd(q.DD.median(),0)]
c,dd,_=cs(Cf[qj][D0:]); acct["qqq"]=[rd(c,1),rd(dd,0)]
e=pd.read_pickle(W/"fallen.pkl"); e=e[(e.trig=="ma200")&(e.pdh_bar>0)&e.Rpl.notna()].copy(); e["k"]=e.pdh_bar.astype(int); e["R"]=e.Rpl; h=e.rsl_share>=.4; q2=e.date.astype(str).str[:7].isin(["2025-04","2025-05","2025-06"])
fl=dict(cut=.4,hi=row(e[h]),lo=row(e[~h]),luck=.026,x25=[rd(e.R[h&~q2].mean()),rd(e.R[~h&~q2].mean())],years=[[int(v),rd(e.R[h&(yrs[e.k]==v)].mean()),int((h&(yrs[e.k]==v)).sum()),rd(e.R[~h&(yrs[e.k]==v)].mean()),int((~h&(yrs[e.k]==v)).sum())] for v in range(2018,2027)])
r=pickle.load(open(W/"s4c.pkl","rb")); F,K5=r["flat .5"],r["pts>=5 .1"]
ck=dict(cagr=[rd(K5.CAGR.median(),1),rd(F.CAGR.median(),1)],dd=[rd(K5.DD.median(),0),rd(F.DD.median(),0)],mar=[rd(K5.MAR.median()),rd(F.MAR.median())],beat=rd((K5.MAR>F.MAR).mean()),h1=rd((K5.M1>F.M1).mean()),h2=rd((K5.M2>F.M2).mean()),luck=.04,paths=len(F))
# 5-minute check: figures from five_minute_check.py's printed tables
m5=dict(frm="2026-09-11",to="2026-12-18",fill=[.72,.83],sd=[.25,.42],r=[-.11,-.31],w=[["≤ 0.15",-.23],["0.15–0.25",-.24],["0.25–0.35",-.36],["0.35–0.5",-.34],["0.5–0.75",-.38],["over 0.75",-.31]])
out=dict(version="2026-12-25",cb=dict(first="2018",last="2026",breaks=int(ev.shape[0]),bands=bands,**G,years=[[int(v),rd(a[v]),rd(b[v])] for v in a.index],early=early,hr=hr,tape=tape,luck=0.0,acct=acct),fl=fl,ck=ck,m5=m5)
(REPO/"knowledge"/"entry_proofs"/"card_numbers.json").write_text(json.dumps(out,indent=1,ensure_ascii=False)+"\n")
print("const ENTRY_PROOFS = "+json.dumps(out,ensure_ascii=False,separators=(",",":"))+";")
