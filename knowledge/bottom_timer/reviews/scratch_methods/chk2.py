import sys, warnings, json, glob; warnings.filterwarnings("ignore")
sys.path.insert(0, "/mnt/project-files/bottom-timer/code")
import os; os.chdir("/mnt/project-files/bottom-timer/code")
from evaluate import *
from scipy.stats import spearmanr
maj=json.load(open("../results/tune_major_s6.json"))[:10]
sm,v=ensemble(maj,frac=0.3); st=sm[TEST[sm]]
print("n test sig", len(st), "F", round(score_truth(sm,B,spx,low,TEST)[0],3), score_truth(sm,B,spx,low,TEST)[1])
print("test bottoms:", [str(idx[b].date()) for b in B[TEST[B]]])
print("test signals:", [str(idx[s].date()) for s in st])
# pure precision: signal within [-5,+15] of a bottom only
def pureF(sig, mask, Bx=B):
    Bm=Bx[mask[Bx]]; Sg=sig[mask[sig]]
    if len(Sg)==0: return 0,0,0
    rec=np.mean([np.any((Sg>=b-5)&(Sg<=b+12)) for b in Bm]); prec=np.mean([np.any((s>=Bm-5)&(s<=Bm+15)) for s in Sg])
    return (0 if rec+prec==0 else 2*rec*prec/(rec+prec)), rec, prec
print("pure-bottom F/rec/prec main:", [round(x,2) for x in pureF(sm,TEST)])
# price-only nulls
c=spx; lo5=pd.Series(c).rolling(5,min_periods=1).min().values; dd=f["dd252"].values
rng=np.random.default_rng(0)
def cd_rule(cond, cd):
    out=[];last=-10**9
    for t in np.flatnonzero(cond):
        if t-last>=cd and t>0 and not cond[t-1]: out.append(t); last=t
    return np.array(out,int)
for ddth in (0.05,0.07,0.08):
  for rho in (0.02,0.034):
    for cdn in (10,20,30):
        cond=(dd<=-ddth)&(c>=lo5*(1+rho))
        # require recent drawdown: within last 10 days dd252<=-ddth
        s=cd_rule(cond,cdn)
        F,d_=score_truth(s,B,spx,low,TEST); pf=pureF(s,TEST)
        print(f"price-only dd>={ddth} bounce>={rho} cd{cdn}: n={TEST[s].sum()} F={F:.2f} rec={d_.get('recall',0):.2f} prec={d_.get('precision',0):.2f} pureF={pf[0]:.2f} fwd20={np.nanmean([spx[t+20]/spx[t]-1 for t in s[TEST[s]] if t+20<n])*100:.2f}")
# regime-matched random: draw 25 days from days with dd252<=-5% and bounce >=3.4% off 5d low, spaced >=10 apart
pool=np.flatnonzero(TEST&(dd<=-0.05)&(c>=lo5*1.034))
print("pool size", len(pool))
Fr=[]
for _ in range(2000):
    s=np.sort(rng.choice(pool,min(len(st),len(pool)),replace=False))
    Fr.append(score_truth(s,B,spx,low,TEST)[0])
Fr=np.array(Fr); Fobs=score_truth(sm,B,spx,low,TEST)[0]
print(f"regime-matched random F mean {Fr.mean():.3f} p95 {np.percentile(Fr,95):.3f} p(>=obs) {np.mean(Fr>=Fobs):.3f}")
pool2=np.flatnonzero(TEST&(dd<=-0.05))
Fr2=np.array([score_truth(np.sort(rng.choice(pool2,len(st),replace=False)),B,spx,low,TEST)[0] for _ in range(2000)])
print(f"dd>=5% random F mean {Fr2.mean():.3f} p95 {np.percentile(Fr2,95):.3f} p {np.mean(Fr2>=Fobs):.3f}")
# episodes / clustering
gaps=np.diff(st); ep=1+np.sum(gaps>60); print("signal gaps (days):", gaps.tolist(), "episodes (gap>60):", ep)
# cluster bootstrap of fwd20 excess over dd5 baseline mean
f20=np.r_[spx[20:]/spx[:-20]-1,np.full(20,np.nan)]
base_dd5=np.nanmean(f20[pool2])
lab=np.cumsum(np.r_[1,gaps>60]); x=f20[st]
cl=[x[lab==k] for k in np.unique(lab)]
bs=[]
for _ in range(10000):
    pick=rng.integers(0,len(cl),len(cl)); bs.append(np.nanmean(np.concatenate([cl[i] for i in pick])))
bs=np.array(bs); print(f"fwd20 mean {np.nanmean(x)*100:.2f}, cluster-bootstrap 90% CI {np.percentile(bs,5)*100:.2f}..{np.percentile(bs,95)*100:.2f}; P(mean<=dd5 base {base_dd5*100:.2f}) {np.mean(bs<=base_dd5):.3f}; P(<=0) {np.mean(bs<=0):.3f}")
# overlap of 20d windows
print("pairs of signals <20 bars apart:", int(np.sum(gaps<20)), " <60:", int(np.sum(gaps<60)))
# all restarts across runs
rows=[]
for fn in sorted(glob.glob("../results/tune_*.json")):
    r=json.load(open(fn))
    if "truth_test" not in r[0]: continue
    for x_ in r: rows.append((os.path.basename(fn), x_["obj"], x_["truth_train"], x_["truth_test"]))
R=pd.DataFrame(rows,columns=["run","obj","tr","te"])
print("total restarts", len(R), "runs", R.run.nunique())
print(R.groupby("run").agg(n=("te","size"),te_med=("te","median"),te_max=("te","max"),rho_obj_te=("te",lambda s: spearmanr(R.loc[s.index,"obj"],s)[0]),rho_tr_te=("te",lambda s: spearmanr(R.loc[s.index,"tr"],s)[0])).round(2).to_string())
print("overall max test F", R.te.max().round(3), "median", R.te.median().round(3), "sd", R.te.std().round(3))
