"""delisted/ticker_reuse.py — symbols with a 45+ day hole in their bars: mostly a new company on an old symbol
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import pyarrow.parquet as pq,pandas as pd
P=pq.read_table(OUT / "prices.parquet",columns=["symbol","report_date","close","volume"],filters=[("report_date",">=","2016-01-01")]).to_pandas()
P["d"]=pd.to_datetime(P.report_date);P["dv"]=P.close.astype(float)*P.volume.astype(float);P=P.sort_values(["symbol","d"])
g=P.groupby("symbol");P["gap"]=g.d.diff().dt.days;P["r"]=g.close.transform(lambda s:s.astype(float).pct_change())
P["liq"]=g.dv.transform(lambda s:s.rolling(50,min_periods=20).mean()).ge(20e6);liq=set(P[P.liq].symbol)
z=P[(P.gap>45)&P.symbol.isin(liq)];print("liquid symbols",len(liq),"with a 45+ day hole",z.symbol.nunique());print(z[["symbol","d","gap","r","close"]].sort_values("d").tail(25).to_string())
