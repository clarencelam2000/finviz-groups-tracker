"""delisted/public_float.py — each filer's market value held by the public, by the year of its own reporting date, and its largest total assets (SEC XBRL frames)
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import requests,json,time
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"research-script/1.0"}
def g(a):
    tag,y,q=a;u=f"https://data.sec.gov/api/xbrl/frames/{tag}/USD/CY{y}Q{q}I.json"
    for k in range(4):
        r=requests.get(u,headers=H,timeout=60)
        if r.status_code==200: time.sleep(.4);return a,r.json()["data"]
        time.sleep(2)
    return a,None
J=[("dei/EntityPublicFloat",y,q) for y in range(2015,2027) for q in(1,2,3,4)]+[("us-gaap/Assets",y,q) for y in range(2015,2027) for q in(2,4)]
with ThreadPoolExecutor(3) as ex: R=dict(ex.map(g,J))
print("none:",[a for a,v in R.items() if v is None])
F={};A={}
for (tag,y,q),v in R.items():
    for d in v or []:
        c=str(d["cik"])
        if "Float" in tag: F.setdefault(str(y),{}).setdefault(c,["",0,""]);F[str(y)][c]=max(F[str(y)][c],[d["entityName"],d["val"],d["end"]],key=lambda t:t[2])
        else: A[c]=max(A.get(c,0),d["val"])
json.dump(F,open(OUT / "float.json","w"));json.dump(A,open(OUT / "assets.json","w"));print({y:len(v) for y,v in F.items()})
