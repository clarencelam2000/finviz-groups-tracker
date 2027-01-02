# ruff: noqa: B023, F841, F821  (inner functions use the loop iteration that defines them; eval2_locked execs eval2's setup; kept as run)
"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Locked 2023-26 read for the two R candidates that beat the random-sign 95th percentile (0.49R) in both finding and checking years.
import json, warnings; warnings.filterwarnings("ignore")
src=open("code/eval2.py").read().split("spx=D[D.mkt")[0].replace('D=D[(D.low_date<"2023-01-01")&D.held20.notna()]','D=D[(D.low_date>="2023-01-01")&D.held20.notna()]')
exec(src)
out={}
for s in ("D_vix_lower_high","G_xlf_sl"):
    for lab,d in (("US",D[D.mkt.isin(US)]),("S&P",D[D.mkt=="^GSPC"])):
        out[f"{s}|{lab}"]=one(d,s,boot=400)
print(json.dumps(out,indent=0)); json.dump(out,open("results/signs2_locked.json","w"),indent=1)
