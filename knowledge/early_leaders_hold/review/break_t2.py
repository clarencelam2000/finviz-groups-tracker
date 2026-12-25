import sys; sys.path.insert(0,'/tmp/rev2/code')
from t1 import *
from concurrent.futures import ProcessPoolExecutor
m=P.m
cfg=[(th,w,tn,h,g) for th in (.2,.25,.3,.35,.4,.45,.5) for w in (63,126,189,252) for tn in ('none','q50','q200') for h in (126,189,252,378) for g in (0,.5,.6,.7)]
def part(k):
    run2(sg[:],wash); out={}
    qq=dict(none=np.ones(W.T,bool),q50=P.q50,q200=P.q200)
    sgs={g:(base&(grs>=g) if g else base) for g in (0,.5,.6,.7)}
    for i,(th,w,tn,h,g) in enumerate(cfg):
        if i%4!=k: continue
        gt=(m.uni200.rolling(w).min()<=th).to_numpy()&qq[tn]
        out[i]=run2(sgs[g],gt,hold=h)[0].astype(np.float32)
    return out
if __name__=='__main__':
    t=time.time()
    with ProcessPoolExecutor(3) as ex:
        o={}; [o.update(x) for x in ex.map(part,range(4))]
    X=np.array([o[i] for i in range(len(cfg))]); np.save('/tmp/rev2/sweep_eq.npy',X); pd.to_pickle(cfg,'/tmp/rev2/cfg.pkl'); print(X.shape,time.time()-t)
