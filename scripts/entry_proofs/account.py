"""account.py: the leader-next account rules (risk on prior equity, position, gross and open-risk caps, one position a ticker) in numba.
"""
from core import *
@njit(cache=True)
def acct(K,J,EN,ST,AT,XI,XP,OP,RISK,C,cap,gross,heat,d0,use):
    n=C.shape[1]; m=len(K); cash=1e5; eqp=cash; curve=np.empty(n-d0); expo=np.empty(n-d0)
    pj=np.full(400,-1); psh=np.zeros(400); prk=np.zeros(400); pxi=np.zeros(400,np.int64); pq_=np.zeros(400,np.int64); held=np.zeros(C.shape[0],np.int64)
    pnl=np.full(m,np.nan); s=0
    while s<m and K[s]<d0: s+=1
    taken=0
    for d in range(d0,n):
        gn=0.; hn=0.
        for p in range(400):
            if pj[p]>=0: gn+=psh[p]*C[pj[p],d-1]; hn+=prk[p]
        while s<m and K[s]==d:
            q=s; s+=1
            if not use[q] or held[J[q]]: continue
            a=AT[q]; buy=EN[q]+.02*a; rps=buy-(ST[q]-.02*a)
            if not rps>0: continue
            sh=RISK[q]*eqp/rps
            if sh*buy>cap*eqp: sh=cap*eqp/buy
            if sh*buy>gross*eqp-gn: sh=max(0.,gross*eqp-gn)/buy
            r=sh*rps
            if r>0 and r>heat*eqp-hn: sh=sh*max(0.,heat*eqp-hn)/r; r=sh*rps
            if sh*buy<.01*eqp or r<.0005*eqp: continue
            for p in range(400):
                if pj[p]<0: break
            pj[p]=J[q]; psh[p]=sh; prk[p]=r; pxi[p]=-1 if OP[q] else XI[q]; pq_[p]=q; held[J[q]]=1; taken+=1
            cash-=sh*buy; gn+=sh*buy; hn+=r; pnl[q]=-sh*buy
        mv=0.
        for p in range(400):
            if pj[p]<0: continue
            if pxi[p]==d:
                q=pq_[p]; x=psh[p]*(XP[q]-.02*AT[q]); cash+=x; pnl[q]+=x; held[pj[p]]=0; pj[p]=-1
            else: mv+=psh[p]*C[pj[p],d]
        eqp=cash+mv; curve[d-d0]=eqp; expo[d-d0]=mv/eqp
    return curve,expo,pnl,taken
D0=int(np.searchsorted(dates,np.datetime64("2018-01-02"))); Cf=np.ascontiguousarray(pd.DataFrame(C.T).ffill().to_numpy().T)
S22=int(np.searchsorted(dates,np.datetime64("2022-01-01")))-D0
def cs(e):
    y=len(e)/252; c=(e[-1]/e[0])**(1/y)-1; pk=np.maximum.accumulate(e); dd=(e/pk-1).min(); return c*100,dd*100,c/-dd
def go(X,risk,cap=.25,gross=1.,heat=.05,use=None):
    a=lambda c:X[c].to_numpy(float)
    risk=np.broadcast_to(np.asarray(risk,float),(len(X),)).copy()
    cu,ex,pnl,tk=acct(X.k.to_numpy(np.int64),X.j.to_numpy(np.int64),a("entry"),a("stop"),a("atr"),X.xi.to_numpy(np.int64),a("xpx"),(X.why=="open").to_numpy(),risk,Cf,cap,gross,heat,D0,np.ones(len(X),bool) if use is None else use)
    c,d,m=cs(cu); c1,d1,m1=cs(cu[:S22]); c2,d2,m2=cs(cu[S22:])
    return dict(CAGR=c,DD=d,MAR=m,M1=m1,M2=m2,C1=c1,C2=c2,taken=tk,expo=ex.mean()*100,avgr=risk.mean()*100)
