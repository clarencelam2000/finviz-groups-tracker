"""ENTRY-RISK (2027-01-01), research only: see knowledge/entry-risk-2027-01.md. Run once outside the repo on a frozen
price panel (yfinance, 2,153 listed US stocks, 2008-26); input and output paths below are that machine's, kept as run."""
# 8-K Item 2.02 ("Results of Operations") filing dates per ticker from SEC EDGAR submissions. Generic UA, <= 5 req/s.
import requests, time, sys, pandas as pd
UA={"User-Agent":"personal-research-script research@example.invalid","Accept-Encoding":"gzip, deflate"}
tks=[l.strip() for l in open(sys.argv[1]) if l.strip()]
m=requests.get("https://www.sec.gov/files/company_tickers.json",headers=UA,timeout=60).json()
cik={v["ticker"].upper():int(v["cik_str"]) for v in m.values()}
rows=[]; miss=[]; t0=time.time()
def grab(url):
    for a in range(4):
        r=requests.get(url,headers=UA,timeout=60)
        if r.status_code==200: return r.json()
        time.sleep(2+a*3)
    return None
for i,t in enumerate(tks):
    c=cik.get(t.upper().replace(".","-"))
    if not c: miss.append(t); continue
    j=grab(f"https://data.sec.gov/submissions/CIK{c:010d}.json"); time.sleep(0.22)
    if not j: miss.append(t); continue
    blocks=[j["filings"]["recent"]]
    for f in j["filings"].get("files",[]):
        k=grab("https://data.sec.gov/submissions/"+f["name"]); time.sleep(0.22)
        if k: blocks.append(k)
    for b in blocks:
        for form,date,items in zip(b.get("form",[]),b.get("filingDate",[]),b.get("items",[])):
            if form in("8-K","8-K/A") and "2.02" in str(items): rows.append((t,date))
    if i%200==0: print(i,len(tks),len(rows),f"{time.time()-t0:.0f}s",flush=True)
df=pd.DataFrame(rows,columns=["tk","date"]).drop_duplicates(); df.to_csv("earnings_8k202.csv",index=False)
open("earnings_missing.txt","w").write("\n".join(miss)); print("done",df.tk.nunique(),"tickers",len(df),"dates; missing",len(miss))
