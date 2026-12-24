import sys, warnings, json; warnings.filterwarnings("ignore")
sys.path.insert(0, "/mnt/project-files/bottom-timer/code")
import os; os.chdir("/mnt/project-files/bottom-timer/code")
from evaluate import *
maj=json.load(open("../results/tune_major_s6.json"))[:10]
rng=np.random.default_rng(1)
Fs=[];N=[]
for k in range(200):
    mods=[]
    for r in maj:
        w={f_:(rng.random() if rng.random()<0.4 else 0.0) for f_ in FEATS}
        if sum(w.values())==0: w[FEATS[0]]=1
        mods.append({"w":w,"p":r["p"]})
    s,_=ensemble(mods,frac=0.3); Fs.append(score_truth(s,B,spx,low,TEST)[0]); N.append(TEST[s].sum())
Fs=np.array(Fs); print(f"random weights, tuned params, ensemble: test F mean {Fs.mean():.3f} median {np.median(Fs):.3f} p90 {np.percentile(Fs,90):.3f} share>=0.64 {np.mean(Fs>=0.641):.2f}; nsig med {np.median(N)}")
# in-sample 2008-16 for comparison
# boundary leakage: train signals in last 60 bars of 2016 using 2017 data
tr_end=np.flatnonzero(TRAIN)[-1]; print("train end", idx[tr_end].date())
