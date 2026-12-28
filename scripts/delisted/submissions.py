"""delisted/submissions.py — filing history of each $1B+ company that has a Form 25 or that the price file has no company number for; `pre` = tickers its report file names start with
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import json,requests,time,threading
from concurrent.futures import ThreadPoolExecutor
F=json.load(open(OUT / "float.json"));f25=json.load(open(OUT / "f25.json"));EX={"876661","1354457","1143313","1143362","1120193"}
f={}
for x in f25:
    if x["file_date"]<"2017": continue   # coverage.py starts in 2017; form25.py goes back to 2003
    for c in x["ciks"]: f.setdefault(str(int(c)),[]).append(x["file_date"])
import pyarrow.parquet as pq
known=set(pq.read_table(OUT / "filings.parquet",columns=["cik"]).to_pandas().cik.astype(int).astype(str))
big={c for y in F for c,v in F[y].items() if 1e9<=v[1]<5e12}
todo=sorted(c for c in big if c in f or c not in known);print("ever $1B+",len(big),"to read",len(todo),flush=True)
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
    r=d["filings"]["recent"];z=list(zip(r["filingDate"],r["form"],r["items"]));doc=[x.split("-")[0].upper() for b,x in zip(r["form"],r["primaryDocument"]) if b in("10-K","10-Q") and __import__("re").match(r"[a-z]{1,5}-?\d{8}\.htm|[a-z]{1,5}-\d{8}",x)]
    per=[a for a,b,_ in z if b.split("/")[0] in("10-K","10-Q","20-F","40-F","6-K","10-KT")]
    return c,dict(name=d["name"],tick=d.get("tickers"),sic=d.get("sicDescription"),last_per=max(per) if per else None,f15=[a for a,b,_ in z if b.startswith("15-")],
      bk=[a for a,_,i in z if "1.03" in (i or "")],mg=[a for a,b,i in z if {"2.01","5.01"}&set((i or "").split(","))][:4],
      mf=[a for a,b,_ in z if b.startswith(("DEFM","PREM","SC TO-T","SC 14D9","SC 13E3"))][:3],n301=[a for a,_,i in z if "3.01" in (i or "")][:4],f25=sorted(f.get(c,[])),pre=sorted(set(doc)))
with ThreadPoolExecutor(6) as ex: R=dict(ex.map(one,todo))
json.dump(R,open(OUT / "sub.json","w"));print("failed",sum(v is None for v in R.values()))
