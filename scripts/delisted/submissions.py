"""delisted/submissions.py — filing history of each company that was ever $1B+ and has a Form 25
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted).
Rerun, in order: form25.py (~2 min) ; public_float.py ; submissions.py (~3 min) ; coverage.py ; price_check.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import json,requests,time,threading
from concurrent.futures import ThreadPoolExecutor
F=json.load(open(OUT / "float.json"));f25=json.load(open(OUT / "f25.json"));EX={"876661","1354457","1143313","1143362","1120193"}
f={}
for x in f25:
    for c in x["ciks"]: f.setdefault(str(int(c)),[]).append(x["file_date"])
big={c for y in F for c,v in F[y].items() if 1e9<=v[1]<5e12}
todo=sorted(big&set(f));print("ever $1B+",len(big),"of which any Form 25 since 2017",len(todo),flush=True)
L=threading.Lock();nx=[0.]
def one(c):
    for k in range(5):
        with L:
            w=max(0,nx[0]-time.time());nx[0]=max(nx[0],time.time())+.125
        time.sleep(w)
        try:
            r=requests.get(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json",headers={"User-Agent":"research-script/1.0"},timeout=30)
            if r.status_code==200: d=r.json();break
        except Exception: pass
        time.sleep(1.5*(k+1))
    else: return c,None
    r=d["filings"]["recent"];z=list(zip(r["filingDate"],r["form"],r["items"]))
    per=[a for a,b,_ in z if b.split("/")[0] in("10-K","10-Q","20-F","40-F","6-K","10-KT")]
    return c,dict(name=d["name"],tick=d.get("tickers"),sic=d.get("sicDescription"),last_per=max(per) if per else None,f15=[a for a,b,_ in z if b.startswith("15-")][:3],
      bk=[a for a,_,i in z if "1.03" in (i or "")],mg=[a for a,b,i in z if {"2.01","5.01"}&set((i or "").split(","))][:4],
      mf=[a for a,b,_ in z if b.startswith(("DEFM","PREM","SC TO-T","SC 14D9","SC 13E3"))][:3],n301=[a for a,_,i in z if "3.01" in (i or "")][:4],f25=sorted(f[c]))
with ThreadPoolExecutor(6) as ex: R=dict(ex.map(one,todo))
json.dump(R,open(OUT / "sub.json","w"));print("failed",sum(v is None for v in R.values()))
