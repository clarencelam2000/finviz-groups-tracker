import json, os, warnings; warnings.filterwarnings("ignore")
from evaluate import *
GROUPS = {"credit": ["hy_dd63", "hy_ch20_z", "ig_dd63", "em_dd63"],
          "vol": ["vix_z", "vix_spike", "vix_ts3m", "vix_ts6m", "vix9d_ts", "vvix_z", "vxn_z", "move_z", "skew_z"],
          "pricebreadth": ["dd252", "dd63", "ma50", "ma200", "rsi2", "rsi14", "ret5", "ret20", "sect_below50", "rsp_spy", "iwm_rel", "kre_rel"],
          "macro": ["tnx_ch20", "dxy_z", "cu_au"]}
rows=[]
def fwdm(s,h): s=s[TEST[s]]; return np.nanmean([spx[t+h]/spx[t]-1 for t in s if t+h<n])
for g in ["credit","vol","pricebreadth","macro","credit+vol","ALL"]:
    fn="../results/tune_major_s6.json" if g=="ALL" else f"../results/tune_major_{g}_s9.json"
    if not os.path.exists(fn): print("missing",g); continue
    res=json.load(open(fn)); 
    allow=set(FEATS) if g=="ALL" else set(sum([GROUPS[x] for x in g.split("+")],[]))
    for r in res: r["w"]={k:(v if k in allow else 0.0) for k,v in r["w"].items()}
    med=np.median([score_truth(run(r["w"],r["p"]),B,spx,low,TEST)[0] for r in res])
    s,_=ensemble(res[:10],frac=0.3); F=score_truth(s,B,spx,low,TEST)[0]
    rows.append((g,round(med,2),round(F,2),int(TEST[s].sum()),round(fwdm(s,20)*100,2),round(fwdm(s,60)*100,2)))
print(pd.DataFrame(rows,columns=["group","median_test_F_restarts","ens_test_F","n_test","fwd20","fwd60"]).to_string())
