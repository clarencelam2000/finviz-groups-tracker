"""card_numbers.py (last step): the figures the app quotes -> knowledge/entry_proofs/card_numbers.json (docs/index.html ENTRY_PROOFS;
tests/test_entry_proofs.py checks they are equal). Prints the constant to paste.

Keys. cb = share of the drop won back after a leader's 15% break, crossed with RS. Trades: next session's break of tonight's high, stop
1 ATR under the fill, a day that touches both counts as stopped, 50-day exit once above it; ONE POSITION A NAME AT A TIME
(after_break_one_at_a_time.py). bands[] = the ladder by share lo..hi INSIDE RS 70+. half / under = half or more / under half back, both RS 70+;
half_lo / under_lo = the same with RS under 70; top30 = the same entry on the Top 30 by RS. n trades, r mean R, md median, w win share, aw / al
average win / loss, big share at 10R+, t3 without the best 3, h1 / h2 2018-21 / 2022-26, yp of yn years positive, r60 60-session exit, nh share of
trades followed by a close over the old peak within 120 sessions. years [year, half, under]; ci = 90% interval of half minus under, months redrawn;
nights = [share of nights half back was ahead of under half, mean gap] on the same night, RS 70+; tape = half's R with QQQ over / under its 200-day;
early = days 6 to 20 after the break [half, under]; hr = hourly fills 2024-26 with years; hold = median sessions held [winners, losers];
acct = [CAGR, max drawdown] of a 0.5%-risk account buying the list at random when it can't take all, and QQQ held.
fl = ex-leaders at the first 200-day reclaim by the RS line's share won back (cut 0.4), next prior-day-high break, prior-day-low stop, 50-day exit.
ck = [rule, flat 0.5%, QQQ held] for accounts on the Lab's Top 30 U&R list, 150 random versions: 5-6 of 6 checks at 0.5% and the rest at 0.1%, against flat 0.5%.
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
pk=ev.pk.to_numpy(); A_=pd.read_pickle(W/"trig15.pkl"); A_=A_[(A_.nm=="any")&(A_.op==1)]
CF=pd.DataFrame(C.T[::-1]).rolling(120,min_periods=1).max().to_numpy()[::-1].T   # highest close over sessions k .. k+119
def nh(u): u=u[u.k+119<N]; return rd((CF[u.j,u.k]>pk[u.e]).mean(),3)
R7=P[P.rs>=70]; bands=[]
for lo,hi in ((0,.25),(.25,.5),(.5,.75),(.75,None)):
    z=R7[(R7.rec>=(lo or -9))&(R7.rec<(hi or 9))]; u=one(z,"s50a"); bands.append(dict(lo=lo,hi=hi,**row(u,one(z,"t60")),nh=nh(u)))
G={k:row(K1[g,"s50a"],K1[g,"t60"]) for k,g in (("half","half+, RS 70+"),("under","under half, RS 70+"),("half_lo","half+, RS under 70"),("under_lo","under half, RS under 70"),("top30","Top 30 by RS"))}
hb,un=K1["half+, RS 70+","s50a"],K1["under half, RS 70+","s50a"]; G["half"]["nh"],G["under"]["nh"]=nh(hb),nh(un)
y=lambda u:u.groupby(yrs[u.k]).R.mean(); a,b=y(hb),y(un)
mon=dates.astype("datetime64[M]").astype(int); rg=np.random.default_rng(3); ms=np.unique(mon[np.r_[hb.k,un.k]])
M1,M2=(u.groupby(mon[u.k]).R.agg(["sum","size"]).reindex(ms).fillna(0).to_numpy() for u in (hb,un)); g_=[]
for _ in range(2000): i=rg.integers(0,len(ms),len(ms)); p1,p2=M1[i].sum(0),M2[i].sum(0); g_.append(p1[0]/p1[1]-p2[0]/p2[1])
ci=[rd(v) for v in np.percentile(g_,[5,95])]
c=R7.assign(cb=R7.rec>=.5).groupby(["k","cb"]).P_s50a.mean().unstack().dropna(); c=c[True]-c[False]; nights=[rd((c>0).mean()),rd(c.mean())]
up=Q200[hb.k-1]; tape=dict(up=rd(hb.R[up].mean()),down=rd(hb.R[~up].mean())); hold=[int(hb.hold[hb.R>0].median()),int(hb.hold[hb.R<=0].median())]
Z=A_[(A_.d>=6)&(A_.d<=20)&(A_.rs>=70)]; Z=Z[H[Z.j,Z.k]>H[Z.j,Z.k-1]]
early=[ (lambda u:[rd(u.R.mean()),len(u)])(one(z,"s50a")) for z in (Z[Z.rec>=.5],Z[Z.rec<.5])]
def hourly(z):
    z=z[z.k>=HD0].sort_values(["j","k"]); k,j=z.k.to_numpy(np.int64),z.j.to_numpy(np.int64); T=trades(k,j,H[j,k-1],0,4,("s50a",)); R=T.R_s50a.to_numpy(); xi=k+T.h_s50a.to_numpy(); keep=np.zeros(len(k),bool); lj=lx=-1
    for q in range(len(k)):
        if j[q]!=lj: lj=j[q]; lx=-1
        if k[q]>lx and np.isfinite(R[q]): keep[q]=True; lx=xi[q]
    R,k=R[keep],k[keep]; return dict(r=rd(R.mean()),n=len(R),t3=rd(np.sort(R)[:-3].mean()),y=[rd(R[yrs[k]==q].mean()) for q in (2024,2025,2026)])
RK=np.load(W/"RK.npy"); J,K=np.nonzero((H[:,1:]>H[:,:-1])&(np.nan_to_num(RK[:,:-1],nan=9e9)<=30))
hr=dict(half=hourly(P[(P.rec>=.5)&(P.rs>=70)]),under=hourly(P[(P.rec<.5)&(P.rs>=70)]),top30=hourly(pd.DataFrame(dict(k=K+1,j=J))))
acct={}
for k,g in (("half","half won back, RS 70+"),("under","under half won back, RS 70+"),("top30","Top 30 by RS")):
    T=lst(S[g]); rng=np.random.default_rng(1); q=pd.DataFrame([go(T.iloc[np.lexsort((rng.random(len(T)),T.k.to_numpy()))],.005) for _ in range(60)]); acct[k]=[rd(q.CAGR.median(),1),rd(q.DD.median(),0)]
c,dd,qm=cs(Cf[qj][D0:]); acct["qqq"]=[rd(c,1),rd(dd,0)]
e=pd.read_pickle(W/"fallen.pkl"); e=e[(e.trig=="ma200")&(e.pdh_bar>0)&e.Rpl.notna()].copy(); e["k"]=e.pdh_bar.astype(int); e["R"]=e.Rpl; h=e.rsl_share>=.4; q2=e.date.astype(str).str[:7].isin(["2025-04","2025-05","2025-06"])
fl=dict(cut=.4,all=rd(e.R.mean()),hi=row(e[h]),lo=row(e[~h]),luck=.026,x25=[rd(e.R[h&~q2].mean()),rd(e.R[~h&~q2].mean())],years=[[int(v),rd(e.R[h&(yrs[e.k]==v)].mean()),int((h&(yrs[e.k]==v)).sum()),rd(e.R[~h&(yrs[e.k]==v)].mean()),int((~h&(yrs[e.k]==v)).sum())] for v in range(2018,2027)])
r=pickle.load(open(W/"s4c.pkl","rb")); F,K5=r["flat .5"],r["pts>=5 .1"]
ck=dict(cagr=[rd(K5.CAGR.median(),1),rd(F.CAGR.median(),1),acct['qqq'][0]],dd=[rd(K5.DD.median(),0),rd(F.DD.median(),0),acct['qqq'][1]],mar=[rd(K5.MAR.median()),rd(F.MAR.median()),rd(qm)],beat=rd((K5.MAR>F.MAR).mean()),h1=rd((K5.M1>F.M1).mean()),h2=rd((K5.M2>F.M2).mean()),luck=.04,paths=len(F))
# 5-minute check: figures from five_minute_check.py's printed tables
m5=dict(frm="2026-09-11",to="2026-12-18",fill=[.72,.83],sd=[.25,.42],r=[-.11,-.31],w=[["≤ 0.15",-.23],["0.15–0.25",-.24],["0.25–0.35",-.36],["0.35–0.5",-.34],["0.5–0.75",-.38],["over 0.75",-.31]])
out=dict(version="2026-12-25",cb=dict(first="2018",last="2026",breaks=int(ev.shape[0]),bands=bands,**G,years=[[int(v),rd(a[v]),rd(b[v])] for v in a.index],ci=ci,nights=nights,early=early,hr=hr,tape=tape,hold=hold,acct=acct),fl=fl,ck=ck,m5=m5)
(REPO/"knowledge"/"entry_proofs"/"card_numbers.json").write_text(json.dumps(out,indent=1,ensure_ascii=False)+"\n")
print("const ENTRY_PROOFS = "+json.dumps(out,ensure_ascii=False,separators=(",",":"))+";")
