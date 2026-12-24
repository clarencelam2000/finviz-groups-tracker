import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
maj=json.load(open("../results/tune_major_s6.json"))[:10]
sm,v=ensemble(maj,frac=0.3)
st=sm[TEST[sm]]
def fwd(h): return np.r_[spx[h:]/spx[:-h]-1, np.full(h,np.nan)]
rng=np.random.default_rng(0)
out={}
for h in (5,20,60):
    fh=fwd(h); obs=np.nanmean(fh[st])
    pool=np.flatnonzero(TEST & ~np.isnan(fh))
    dd=f["dd252"].values; pool_dd=np.flatnonzero(TEST & ~np.isnan(fh) & (dd<=-0.05))
    r1=np.array([np.nanmean(fh[rng.choice(pool,len(st),replace=False)]) for _ in range(10000)])
    r2=np.array([np.nanmean(fh[rng.choice(pool_dd,len(st),replace=False)]) for _ in range(10000)])
    bs=np.array([np.nanmean(fh[rng.choice(st,len(st),replace=True)]) for _ in range(10000)])
    out[h]=dict(obs=obs, p_vs_all=(r1>=obs).mean(), mean_all=r1.mean(), p_vs_dd5=(r2>=obs).mean(), mean_dd5=r2.mean(), ci=np.nanpercentile(bs,[5,95]))
    print(f"fwd{h}: ours {obs*100:.2f}% | all days {r1.mean()*100:.2f}% p={out[h]['p_vs_all']:.3f} | days in >=5% drawdown {r2.mean()*100:.2f}% p={out[h]['p_vs_dd5']:.3f} | 90% bootstrap CI {out[h]['ci'][0]*100:.1f}..{out[h]['ci'][1]*100:.1f}")
# F1 permutation p
Fobs=score_truth(sm,B,spx,low,TEST)[0]; pos=np.flatnonzero(TEST)
Fr=[score_truth(np.sort(rng.choice(pos,len(st),replace=False)),B,spx,low,TEST)[0] for _ in range(3000)]
print(f"F1 test {Fobs:.3f}; random same count mean {np.mean(Fr):.3f}, p={np.mean(np.array(Fr)>=Fobs):.4f}")
# sensitivity to vote fraction / window
print("sensitivity (frac, within): F_test, n, fwd20")
for fr in (0.2,0.3,0.4,0.5,0.7):
    for wi in (1,3,5):
        s,_=ensemble(maj,frac=fr,within=wi); s2=s[TEST[s]]
        print(fr,wi, round(score_truth(s,B,spx,low,TEST)[0],2), len(s2), round(np.nanmean(fwd(20)[s2])*100,2) if len(s2) else None)
# label-definition sensitivity
for ddm in (0.06,0.08,0.10,0.12):
    for half in (20,30,45):
        Bx=label_bottoms(C["^GSPC"],dd_min=ddm,half=half)
        print("label dd",ddm,"half",half,"n_test_bottoms",int(TEST[Bx].sum()),"F",round(score_truth(sm,Bx,spx,low,TEST)[0],2))
# time in market & signal rate
print("signals/yr test", len(st)/(TEST.sum()/252))
# per-member test F
print("member test F:", [round(score_truth(run(r['w'],r['p']),B,spx,low,TEST)[0],2) for r in maj])
# pre-2007 check: 1991-2006 (train era) for VIX/price-only reliance
