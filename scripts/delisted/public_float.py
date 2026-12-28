"""delisted/public_float.py — each filer's June market value held by the public, 2015 on (SEC XBRL frames)
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted).
Rerun, in order: form25.py (~2 min) ; public_float.py ; submissions.py (~3 min) ; coverage.py ; price_check.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import requests,json,time
H={"User-Agent":"research-script/1.0"};F={}
for y in range(2015,2026):
    for k in range(4):
        r=requests.get(f"https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/CY{y}Q2I.json",headers=H,timeout=40)
        if r.status_code==200: break
        time.sleep(2)
    F[y]={str(d["cik"]):[d["entityName"],d["val"],d["accn"]] for d in r.json()["data"]};time.sleep(.3)
    print(y,len(F[y]),*[sum(1 for v in F[y].values() if t*1e9<=v[1]<5e12) for t in(1,2,5,10)])
json.dump(F,open(OUT / "float.json","w"))
