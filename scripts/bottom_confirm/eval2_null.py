"""BOTTOM-CONFIRM round 2 (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from the study work folder."""
# Null for the R read: random signs (fire at random, per row, at a given rate) through the same first-fire vs not-yet-lit matching.
import pandas as pd, numpy as np, sys
sys.argv=["x"]
import eval2 as E
T=pd.read_csv("results/signs2_table.csv"); print("all signs dR: median",T.dR.median(),"share >=0.10:",round((T.dR>=0.10).mean(),3),"both periods:",round(((T.dR>=0.1)&(T.dR_chk>=0.1)).mean(),3))
rng=np.random.default_rng(3); out=[]
for fk,ck in (("spx_find","spx_check"),("us_find_mod","us_check_mod")):
    for rate in (0.05,0.15,0.3):
        for k in range(40):
            for nm in (fk,ck):
                d=E.sets[nm].copy(); d["RND"]=(rng.random(len(d))<rate).astype(float)
            dF=E.sets[fk].copy(); dF["RND"]=(rng.random(len(dF))<rate).astype(float); dC=E.sets[ck].copy(); dC["RND"]=(rng.random(len(dC))<rate).astype(float)
            a=E.one(dF,"RND",boot=20) or {}; b=E.one(dC,"RND",boot=20) or {}
            out.append(dict(route=fk,rate=rate,dR=a.get("dR"),dR_chk=b.get("dR"),lift=a.get("lift"),lift_chk=b.get("lift")))
N=pd.DataFrame(out); print(N.groupby(["route","rate"])[["dR","dR_chk","lift","lift_chk"]].median().round(3))
print("random signs passing R bar (both >=0.10):",round(((N.dR>=0.1)&(N.dR_chk>=0.1)).mean(),3), " dR 95th pct:",round(N.dR.quantile(0.95),3))
N.to_csv("results/signs2_null.csv",index=False)
