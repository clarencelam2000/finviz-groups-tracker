import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
import tops as TP
R = {k: json.load(open(f"/mnt/project-files/bottom-timer/results/tune_{k}.json")) for k in ["truth_s2","omega_s3","robust_s4","hybrid_s5","major_s6"]}
rows=[]
for k, res in R.items():
    te=[r["truth_test"] for r in res]; ot=[r["omega_test"] for r in res]
    print(f"{k:10s} restarts={len(res)} truth-test F median {np.median(te):.2f} IQR {np.percentile(te,25):.2f}-{np.percentile(te,75):.2f} | omega-test median {np.median(ot):.2f}")
    rows.append(summarize(f"{k}_best", run(res[0]["w"], res[0]["p"])))
    for K,fr in [(10,0.3),(10,0.5)]:
        s,_=ensemble(res[:K],frac=fr); rows.append(summarize(f"{k}_ens{K}_f{fr}", s))
for k, s in baselines().items(): rows.append(summarize(k, s))
rows.append(summarize("HIS_omega_markers", OM))
df=pd.DataFrame(rows); df["n_test"]=[r["test_detail"].get("n_sig") for r in rows]; df["rec"]=[round(r["test_detail"].get("recall",0),2) for r in rows]; df["prec"]=[round(r["test_detail"].get("precision",0),2) for r in rows]
cols=["name","F_train","F_test","omega_F","test_fwd5_mean","test_fwd20_mean","test_fwd60_mean","test_fwd20_win","test_fwd60_win","n_test","rec","prec"]
pd.set_option("display.width",250); print(df[cols].to_string()); df.to_csv("/mnt/project-files/bottom-timer/results/eval_all.csv",index=False)
for rate in (1,2,3):
    Fs,R20=random_baseline(rate,TEST); print(f"random {rate}/yr: F med {np.median(Fs):.2f} p95 {np.percentile(Fs,95):.2f}; fwd20 p95 {np.percentile(R20,95):.4f}")
# tops baseline
rng=np.random.default_rng(1); pos=np.flatnonzero(TP.TEST); k=int(4*TP.TEST.sum()/252)
Ft=[TP.score_tops(np.sort(rng.choice(pos,k,replace=False)),TP.TEST)[0] for _ in range(1000)]
print("tops random 4/yr F med %.2f p95 %.2f"%(np.median(Ft),np.percentile(Ft,95)))
print("his AlphaTop on truth tops test:", TP.score_tops(TP.AT, TP.TEST))
