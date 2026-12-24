import json, warnings; warnings.filterwarnings("ignore")
from evaluate import *
from kpis import per_signal, summarize, coverage, simulate
hi = H["^GSPC"].fillna(C["^GSPC"]).values
def ens(fn, frac): r=json.load(open(fn))[:10]; return ensemble(r, frac=frac)[0]
def dip_rule(th, cd=20):
    dd=f["dd252"].values; c=dd<=-th; out=[]; last=-10**9
    for t in np.flatnonzero(c):
        if t-last>=cd and not c[t-1]: out.append(t); last=t
    return np.array(out,int)
S = {"main": ens("../results/tune_major_s6.json",0.3), "omega_style": ens("../results/tune_omega_s3.json",0.5),
     "credit_only": ens("../results/tune_major_credit_s9.json",0.3), "dip5": dip_rule(0.05), "dip10": dip_rule(0.10), "dip15": dip_rule(0.15),
     "his_omega": OM}
S.update(baselines())
rows=[]
for name, sig in S.items():
    s = sig[TEST[sig]]
    d = summarize(per_signal(s, spx, low, hi))
    d.update(coverage(s, B, spx, TEST)); d["name"]=name
    for hold, stop in [(20,None),(20,0.05),(60,None),(60,0.08)]:
        sm = simulate(s, spx, low, hold, stop)
        d[f"sim{hold}_{stop}_exp"]=sm.get("expectancy"); d[f"sim{hold}_{stop}_win"]=sm.get("win"); d[f"sim{hold}_{stop}_worst"]=sm.get("worst"); d[f"sim{hold}_{stop}_dd"]=sm.get("equity_maxdd"); d[f"sim{hold}_{stop}_n"]=sm.get("trades")
    rows.append(d)
df=pd.DataFrame(rows).set_index("name")
df.to_csv("../results/kpi_round2_baseline.csv")
pd.set_option("display.width",250); pd.set_option("display.max_columns",60)
cols=["n","ret20_mean","ret20_median","ret20_min","ret20_max","ret20_win","mae20_mean","mae20_worst","mfe20_mean","ret60_mean","ret60_median","ret60_min","mae60_mean","mae60_worst","above_low_mean","early_share","caught","bottoms","missed_rally60_mean"]
print((df[cols]).round(3).to_string())
print((df[[c for c in df.columns if c.startswith("sim")]]).round(3).T.to_string())
# random in-drawdown baseline distribution of mae20 and ret20 for count 25
rng=np.random.default_rng(0); pool=np.flatnonzero(TEST & (f["dd252"].values<=-0.05) & (np.arange(n)<n-60))
R=[summarize(per_signal(np.sort(rng.choice(pool,25,replace=False)),spx,low,hi)) for _ in range(300)]
R=pd.DataFrame(R); print("random 25 days in >=5% drawdown: mean of", R[["ret20_mean","ret20_median","mae20_mean","ret60_mean","mae60_mean","above_low_mean"]].mean().round(4).to_dict())
