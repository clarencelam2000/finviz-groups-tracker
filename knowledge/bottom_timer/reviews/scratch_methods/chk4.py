import sys, warnings, json; warnings.filterwarnings("ignore")
sys.path.insert(0, "/mnt/project-files/bottom-timer/code")
import os; os.chdir("/mnt/project-files/bottom-timer/code")
from evaluate import *
maj=json.load(open("../results/tune_major_s6.json"))[:10]
sm,_=ensemble(maj,frac=0.3)
c=spx; lo5=pd.Series(c).rolling(5,min_periods=1).min().values; dd=f["dd252"].values
cond=(dd<=-0.05)&(c>=lo5*1.034); out=[];last=-10**9
for t in np.flatnonzero(cond):
    if t-last>=20 and not cond[t-1]: out.append(t); last=t
po=np.array(out)
W=OMWIN
def m10(sig): return sum(np.any(np.abs(sig-o)<=10) for o in OM), int(W[sig].sum())
print("Omega within 10 bars: main", m10(sm), "price-only", m10(po))
rng=np.random.default_rng(0); pool=np.flatnonzero(W&(dd<=-0.05)); k=W[sm].sum()
r=[sum(np.any(np.abs(np.sort(rng.choice(pool,k,replace=False))-o)<=10) for o in OM) for _ in range(2000)]
print("random same count in dd>=5%: mean", np.mean(r), "p(>=8)", np.mean(np.array(r)>=8))
