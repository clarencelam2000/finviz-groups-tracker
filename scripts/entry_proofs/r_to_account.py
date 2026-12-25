"""r_to_account.py: "if the R is so much better, why aren't we making more?" (owner's doc comment, 2026-12-25). First pass, ours.
The Lab's Top 30 U&R list (bought at the close, stop known): what each stop width asks for, what a position cap lets through, what the
stock itself moved, and account versions with other stops, exits, caps, slot sizes and adds on 60 random versions of the list each.
Needs W/lab30f.pkl (sizing_facts.py). About a minute.
"""
from sizing_lib import *
k,j=X.k.to_numpy(np.int64),X.j.to_numpy(np.int64); en=X.entry.to_numpy(); at=X.atr.to_numpy(); own=X.stop.to_numpy(); NT=C.shape[0]
def rows(k,j,en,s,a,x):
    R,xi,w,_,_=sim(k,j,en,s,a,x); r=en-s+.04*a
    return pd.DataFrame(dict(k=k,j=j,entry=en,stop=s,atr=a,xi=xi,xpx=R*r+en+.04*a,why=np.where(w==3,"open","x"),R=R,w=r/en,hold=xi-k)).reset_index(drop=True)
def versions(T,n=60,seed=7,sub=.8,risk=.005,add=None,**kw):
    """same 80% draws and same-day order as sizing_lib.paths; add = second units that follow their first leg's draw."""
    rng=np.random.default_rng(seed); out=[]
    for _ in range(n):
        keep=rng.random(len(X))<sub; u=rng.random(len(X)); ok=keep&T.R.notna().to_numpy(); Y=T.assign(u=u,rk=risk)[ok]
        if add is not None: Z=add[keep[add.q.to_numpy()]].assign(u=lambda d,u=u:u[d.q.to_numpy()],rk=lambda d:d.risk); Y=pd.concat([Y,Z])
        o=np.lexsort((Y.u.to_numpy(),Y.k.to_numpy())); Y=Y.iloc[o]; out.append(run(Y,**kw))
    return pd.DataFrame(out)
C2=np.vstack([Cf,Cf])                      # an add is held under the ticker's second row, so both legs can be open
def run(Y,cap=.25,gross=1.,heat=.05):
    f=lambda c:Y[c].to_numpy(float)
    cu,ex,pnl,tk=acct(Y.k.to_numpy(np.int64),Y.j.to_numpy(np.int64),f("entry"),f("stop"),f("atr"),Y.xi.to_numpy(np.int64),f("xpx"),(Y.why=="open").to_numpy(),f("rk"),C2,cap,gross,heat,D0,np.ones(len(Y),bool))
    c,d,m=cs(cu); t=np.isfinite(pnl)
    return dict(CAGR=c,DD=d,MAR=m,C1=cs(cu[:S22])[0],C2=cs(cu[S22:])[0],taken=tk,expo=ex.mean()*100,R=Y.R.to_numpy()[t].mean())
def adds(T,x,up=2.,risk=.0025):
    """second unit at the first close `up` ATR over the first buy while the first leg is open; its stop is the first buy price."""
    q=[];d=[]
    for i,(kk,jj,e,a,xx) in enumerate(zip(T.k,T.j,T.entry,T.atr,T.xi)):
        c=C[jj,kk+1:xx]; h=np.flatnonzero(c>=e+up*a)
        if len(h): q.append(i); d.append(kk+1+h[0])
    q=np.array(q);d=np.array(d); jj=T.j.to_numpy()[q]; Z=rows(d,jj,C[jj,d],T.entry.to_numpy()[q],A[jj,d],x); Z["j"]=jj+NT; Z["q"]=q; Z["risk"]=risk; return Z.dropna(subset=["R"])
pdl=np.minimum(L[j,k-1],L[j,k])-.1*at; sw=np.min([L[j,k-i] for i in range(10)],0)-.1*at
STOPS={"under the day's low":own,"under the 2-day low":pdl,"under the 10-day low":sw,"1 ATR":en-at,"2 ATR":en-2*at}
B=rows(k,j,en,own,at,"s50")
if __name__=="__main__":
    print("check: R rebuilt vs published",round(B.R.mean(),3),round(X.R.mean(),3))
    # 1. what the trade asks for and what it gets
    B["sa"]=X.stop_atr.to_numpy(); B["want"]=.005/B.w; B["mv"]=B.R*B.w*100; B["loss"]=np.where(B.R<=0,B.R*B.w*100,np.nan); r=[]
    for lab,m in [("up to 0.25 ATR",B.sa<=.25),("0.25-0.5",(B.sa>.25)&(B.sa<=.5)),("0.5-0.75",(B.sa>.5)&(B.sa<=.75)),("over 0.75",B.sa>.75),("all",B.sa>-1),("5-6 checks",X.pts>=5),("4 or fewer",X.pts<=4)]:
        z=B[m.to_numpy()]; g=dict(stop=lab,n=len(z),R=z.R.mean(),stop_pct=z.w.median()*100,wants=z.want.median()*100,over25=(z.want>.25).mean()*100,move=z.mv.mean(),win_mv=z.mv[z.R>0].mean(),win=(z.R>0).mean()*100,hold=z.hold.mean(),per_day=z.mv.sum()/z.hold.clip(lower=1).sum()*100)
        for cp in (.10,.15,.25,.5): g[f"acct@{int(cp*100)}"]=(np.minimum(z.want,cp)*z.mv).mean()*100
        r.append(g)
    print("R, stop as % of price, position 0.5% asks for, the stock's own move %, bps of move per day held, account bps per trade by cap"); tab(r)
    # 2. gap risk: what one trade cost the account, by cap
    r=[]
    for cp in (.05,.10,.15,.20,.25,.35,.5):
        l=np.minimum(B.want,cp)*B.mv; r.append(dict(cap=cp,worst=l.min(),p01=np.percentile(l,.1),over_half=(l<-.55).mean()*100,over_1=(l<-1).mean()*100,over_2=(l<-2).sum()))
    print("one trade's loss, % of account"); tab(r)
    # 3. account versions
    r=[]
    def add(n,T,**kw): d=versions(T,**kw); r.append(dict(version=n,**d.median().to_dict(),ahead=np.nan if n==base else (d.MAR.to_numpy()>F.MAR.to_numpy()).mean()*100)); return d
    base="as published: day's low, 50-day exit, 25% cap"; F=None; F=versions(B); add(base,B)
    for cp in (.05,.10,.15,.5): add(f"same, {int(cp*100)}% cap",B,cap=cp)
    add("same, 0.25% risk, 10% cap",B,cap=.10,risk=.0025)
    for n,s in STOPS.items():
        for x in ("s50","t60","t120","ch3"):
            if n=="under the day's low" and x=="s50": continue
            T=rows(k,j,en,s,at,x); add(f"stop {n}, exit {x}, 15% cap",T,cap=.15)
    for n in ("under the day's low","under the 10-day low","2 ATR"):
        T=rows(k,j,en,STOPS[n],at,"s50"); Z=adds(T,"s50"); add(f"stop {n}, half size, add half at +2 ATR",T,cap=.10,risk=.0025,add=Z)
    p5=(X.pts>=5).to_numpy(); rk=np.where(p5,.005,.001)
    for n in ("under the day's low","under the 10-day low","2 ATR"):
        T=rows(k,j,en,STOPS[n],at,"s50"); add(f"stop {n}, 0.5% on 5-6 checks else 0.1%, 15% cap",T,cap=.15,risk=rk)
    T=B[p5].reindex(B.index); add("5-6 checks only, 15% cap",T,cap=.15)
    tab(r); q=Cf[qj][D0:]; print("QQQ held",cs(q),cs(q[:S22])[0],cs(q[S22:])[0])
