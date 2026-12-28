"""delisted/form25.py — every Form 25 / 25-NSE (a security leaving an exchange) since 2017, from SEC full-text search
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import requests,json,time,calendar
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"research-script/1.0"}
def month(ym):
    y,m=ym;out=[];frm=0;tot=None
    while True:
        for k in range(5):
            try:
                r=requests.get("https://efts.sec.gov/LATEST/search-index",params={"q":"","forms":"25-NSE,25","startdt":f"{y}-{m:02d}-01","enddt":f"{y}-{m:02d}-{calendar.monthrange(y,m)[1]}","from":frm},headers=H,timeout=40)
                if r.status_code==200: j=r.json();break
            except Exception: pass
            time.sleep(2+k*2)
        else: return ym,None,out
        h=j["hits"]["hits"];tot=j["hits"]["total"]["value"]
        out+=[dict(id=x["_id"],**{k:x["_source"].get(k) for k in("ciks","display_names","file_date","form","sics")}) for x in h]
        frm+=len(h)
        if not h or frm>=tot: return ym,tot,out
        time.sleep(.35)
ms=[(y,m) for y in range(2017,2027) for m in range(1,13)]
with ThreadPoolExecutor(3) as ex: R=list(ex.map(month,ms))
bad=[(a,b,len(c)) for a,b,c in R if b is None or len(c)!=b]
rows=[x for _,_,c in R for x in c];json.dump(rows,open(OUT / "f25.json", "w"))
print(len(rows),"filings; incomplete months",bad)
import collections;print(collections.Counter(x["file_date"][:4] for x in rows));print(rows[:2])
