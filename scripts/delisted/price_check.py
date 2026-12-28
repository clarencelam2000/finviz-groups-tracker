"""delisted/price_check.py — the file's bars against Yahoo's on 60 radar names (seed 7), and which delisted names it holds. Needs prices.parquet (stock_prices.parquet, same dataset, 480 MB)
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import pyarrow.parquet as pq,pandas as pd,random,json,requests,time
f=pq.ParquetFile(OUT / "prices.parquet");print(f.schema_arrow.names,f.metadata.num_rows)
t=pq.read_table(OUT / "prices.parquet",columns=["symbol","report_date"]).to_pandas()
t["report_date"]=pd.to_datetime(t.report_date);L=t.groupby("symbol").report_date.agg(["min","max","size"])
print("symbols",len(L));e=L[L["max"]<"2026-12-01"];print("ended before Dec 2026",len(e));print(e["max"].dt.to_period("Q").value_counts().sort_index().to_dict())
for s in("TWTR","ATVI","SIVB","FRC","CELG","XLNX","SPLK","PXD","HES","DFS","BBBY","WBA","ANSS","JNPR"): print(s,tuple(map(str,L.loc[s])) if s in L.index else "absent")
random.seed(7);live=L[(L["max"]>="2026-12-23")&(L["min"]<"2018-01-01")&(L["size"]>2000)].index.tolist()
R=json.load(open(Path(__file__).resolve().parents[2] / "data/themes/industry_members.json"));rad=set(x if isinstance(x,str) else x[0] for v in R.get("members",R.get("industries",{})).values() for x in (v if isinstance(v,list) else v.get("tickers",[])))
live=[s for s in live if s in rad];samp=random.sample(live,60);print("live radar pool",len(live))
P=pq.read_table(OUT / "prices.parquet",filters=[("symbol","in",samp)]).to_pandas();P["d"]=pd.to_datetime(P.report_date);out=[]
for s in samp:
    try:
        r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=10y&interval=1d&events=split",headers={"User-Agent":"Mozilla/5.0"},timeout=20);j=r.json()["chart"]["result"][0]
    except Exception: out.append((s,None,None,None,None));time.sleep(1);continue
    q=j["indicators"]["quote"][0];y=pd.DataFrame({k:q[k] for k in("open","high","low","close","volume")},index=pd.to_datetime(j["timestamp"],unit="s").normalize()).dropna()
    m=P[P.symbol==s].set_index("d");m=y.join(m[["open","high","low","close","volume"]].astype(float),rsuffix="_h").loc[:"2026-12-18"]
    h=m.dropna();e=(h.close_h/h.close-1).abs();r1=(h.high_h/h.high-1).abs().combine((h.low_h/h.low-1).abs(),max)
    out.append((s,len(m)-len(h),(e>.005).mean(),(r1>.01).mean(),e.max()));time.sleep(.3)
o=pd.DataFrame(out,columns=["s","missing_days","close_off_.5%","hl_off_1%","max"]);print("fetched",o["max"].notna().sum());print(o[["missing_days","close_off_.5%","hl_off_1%","max"]].describe().round(4).loc[["mean","50%","max"]]);print(o[(o["close_off_.5%"]>.001)|(o.missing_days>2)].round(4).to_string())
