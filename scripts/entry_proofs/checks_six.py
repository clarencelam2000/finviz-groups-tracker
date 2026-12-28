"""checks_six.py: only the 6-of-6 names on the dated panel of checks_dated.py, and what the idle cash could do in QQQ (first pass, ours; picked
after seeing the ladder, so read it as a lead). Prints years, tape, the account with and without 2020 and its best 10 trades, the same account
with spare cash in QQQ, and random picks of the same number of trades per year.
Usage: checks_six.py [first year, as checks_dated.py]. About a minute.
"""
import checks_dated as cd
import numpy as np, pandas as pd
from account import acct, cs
def one(T,C,dt,rng,cap,d0):
    o=np.lexsort((rng.random(len(T)),T.j.to_numpy())); o=o[rng.random(len(T))[o]<.8]; Y=T.iloc[o]; f=lambda c,Y=Y:Y[c].to_numpy(float)
    cu,ex,p,tk=acct(Y.j.to_numpy(np.int64),Y.cj.to_numpy(np.int64),f("entry"),f("stop"),f("atr"),Y.xi.to_numpy(np.int64),f("xpx"),(Y.why==3).to_numpy(),np.full(len(Y),.005),C,cap,1.,.05,d0,np.ones(len(Y),bool)); return cu,ex,tk
def main():
    T,C,dt,Q=cd.table(); T["year"]=dt.year.to_numpy()[T.j]; d0=int(dt.searchsorted(f"{max(cd.Y0+2,2003)}-01-02")); T=T[T.j>=d0].reset_index(drop=True)
    q=pd.Series(Q).ffill(); qr=q.pct_change().fillna(0).to_numpy()[d0:]; u=(q>q.rolling(200).mean()).to_numpy()[T.j]; y=dt.year.to_numpy()[d0:]
    ann=lambda r,m:(np.prod(1+r[m])**(252/m.sum())-1)*100; a=y<2022; no=y!=2020; every=y>0
    def acc(Z,cap,n=40):
        rng=np.random.default_rng(7); O=[]
        for _ in range(n):
            cu,ex,tk=one(Z,C,dt,rng,cap,d0); r=np.r_[0,cu[1:]/cu[:-1]-1]; mx=r+(1-np.r_[0,ex[:-1]])*qr; m=np.cumprod(1+mx)
            O.append(dict(CAGR=ann(r,every),DD=cs(cu)[1],to21=ann(r,a),from22=ann(r,~a),no2020=ann(r,no),mix=ann(mx,every),mixDD=cs(m)[1],mix21=ann(mx,a),mix22=ann(mx,~a),mixno20=ann(mx,no),taken=tk,expo=ex.mean()*100))
        return pd.DataFrame(O).median().round(1).to_dict()
    print("QQQ, price: all",ann(qr,every).round(1),"DD",round(cs(np.cumprod(1+qr))[1],1),"to 21",ann(qr,a).round(1),"from 22",ann(qr,~a).round(1),"without 2020",ann(qr,no).round(1))
    six=(T.pts==6).to_numpy(); hi=(T.pts>=5).to_numpy(); top=T.index.isin(T[six].sort_values("r").index[-10:]); L=[]
    print("6 of 6 by year",T[six].groupby("year").r.agg(["size","mean"]).round(2).T.to_dict()); print("6 of 6, QQQ over its 200-day",round(T.r[six&u].mean(),2),(six&u).sum(),"under",round(T.r[six&~u].mean(),2),(six&~u).sum())
    print(pd.DataFrame([dict(list=n,cap=cp,**acc(z,cp)) for n,z,cp in (("6 of 6",T[six],.05),("6 of 6",T[six],.10),("6 of 6",T[six],.15),("6 of 6, best 10 out",T[six&~top],.10),("5-6",T[hi],.10),("5-6, QQQ up",T[hi&u],.10))]).to_string(index=False))
    rng=np.random.default_rng(3); Y=T.year.to_numpy()
    for _ in range(80): p=np.sort(np.concatenate([rng.choice(np.flatnonzero(Y==v),((Y==v)&six).sum(),replace=False) for v in np.unique(Y)])); L.append(acc(T.iloc[p],.10,3)["CAGR"])
    print("same number a year at random, 10% cap: CAGR median, 95th, best",np.percentile(L,[50,95,100]).round(1))
if __name__=="__main__": main()
