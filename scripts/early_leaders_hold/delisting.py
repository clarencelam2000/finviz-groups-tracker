"""delisting.py — how many $1B+ companies are missing from the panel, and how they ended (ours). SEC only: XBRL frames dei/EntityPublicFloat
(every filer's June market value held by the public, from 2009) and each missing company's submissions file.
missing = its CIK has no ticker in today's defeatbeta list. failed = an 8-K item 1.03 (bankruptcy) in its last 3 years of filings, or 3.01
(listing notice) with no merger item; bought = 8-K item 2.01 / 5.01 / 3.01+3.03 near the end, or a merger proxy / tender form.
Rerun: python3 -I delisting.py  (~5 min, 8 requests a second) -> $OUT/sec_missing.csv, sec_missing_by_year.csv"""
import os, json, time, concurrent.futures as cf, urllib.request
from pathlib import Path
import pandas as pd
OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); UA = {"User-Agent": "research-client/1.0", "Accept-Encoding": "identity"}
def get(u):
    for k in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30))
        except Exception: time.sleep(1.5 * (k + 1))
    return None
F = {}
for y in range(2009, 2026):
    d = get(f"https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/CY{y}Q2I.json"); time.sleep(.2)
    if d: F[y] = pd.DataFrame(d["data"])[["cik", "entityName", "val"]].drop_duplicates("cik")
    print(y, None if y not in F else (len(F[y]), int((F[y].val >= 1e9).sum())), flush=True)
A = pd.concat([f.assign(year=y) for y, f in F.items()]); A = A[(A.val >= 1e9) & (A.val < 5e12)]
have = {int(v["cik_str"]) for v in json.load(open(Path(os.environ.get("HF", "/tmp/hf/db")) / "tickers.json")).values() if v["cik_str"]}
A["missing"] = ~A.cik.isin(have); miss = A[A.missing].groupby("cik").agg(name=("entityName", "last"), last_float_year=("year", "max"), val=("val", "last")).reset_index(); print("missing companies", len(miss), "of", A.cik.nunique(), flush=True)
t0 = time.time()
def one(c):
    d = get(f"https://data.sec.gov/submissions/CIK{int(c):010d}.json")
    if not d: return dict(cik=c, outcome="unknown")
    r = pd.DataFrame(d["filings"]["recent"]); 
    if not len(r): return dict(cik=c, outcome="unknown")
    r["d"] = pd.to_datetime(r.filingDate); last = r.d.max(); z = r[r.d >= last - pd.Timedelta(days=1100)]
    it = ",".join(z["items"].fillna("")).split(","); fm = set(z.form); k25 = r[r.form.str.startswith("25")].d.max()
    b3 = r[r["items"].fillna("").str.contains("1.03", regex=False)].d; bk = "1.03" in it; ma = bool({"2.01", "5.01"} & set(it)) or any(f.startswith(("SC TO", "DEFM", "SC 14D9", "SC 13E3", "PREM")) for f in fm)
    return dict(cik=c, tickers=",".join(d.get("tickers") or []), sic=d.get("sicDescription"), last=str(last.date()), bankrupt=str(b3.min().date()) if bk and len(b3) else None, form25=str(k25.date()) if k25 == k25 else None, outcome="failed" if bk else ("bought" if ma else ("still files" if last > pd.Timestamp("2026-06-01") else "other")))
rows = []
with cf.ThreadPoolExecutor(6) as ex:
    fut = []
    for c in miss.cik: fut.append(ex.submit(one, c)); time.sleep(.125)
    rows = [f.result() for f in fut]
M = miss.merge(pd.DataFrame(rows), on="cik"); M.to_csv(OUT / "sec_missing.csv", index=False); print(M.outcome.value_counts(), round(time.time() - t0))
o = M.set_index("cik").outcome; gone = pd.to_datetime(M.set_index("cik")["last"]); A["outcome"] = A.cik.map(o); A["bk"] = pd.to_datetime(A.cik.map(M.set_index("cik").bankrupt))
A["fail_2y"] = (A.outcome == "failed") & (A.bk < pd.to_datetime((A.year + 2).astype(str) + "-07-01"))      # within two years of that June
B = A.groupby("year").agg(companies=("cik", "nunique"), missing=("missing", "mean"), bought=("outcome", lambda x: (x == "bought").mean()), failed=("outcome", lambda x: (x == "failed").mean()), failed_2y=("fail_2y", "mean"), still=("outcome", lambda x: (x == "still files").mean())).round(4); B.to_csv(OUT / "sec_missing_by_year.csv"); print(B)
