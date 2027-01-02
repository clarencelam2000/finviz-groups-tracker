# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Build the training set for our own market model: all liquid US common stocks, daily OHLCV 2008-2026.
import pandas as pd, numpy as np, yfinance as yf, io, requests, os, time
OUT="/content/mi"; os.makedirs(OUT,exist_ok=True)
def log(*a): print(*a,flush=True); open(f"{OUT}/log.txt","a").write(" ".join(map(str,a))+"\n")
syms=[]
for url,col in [("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt","Symbol"),("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt","ACT Symbol")]:
    t=pd.read_csv(io.StringIO(requests.get(url,timeout=60).text),sep="|")
    t=t[(t.get("Test Issue","N")=="N")&(t["ETF"]=="N")]
    nm=t["Security Name"].str.lower()
    t=t[~nm.str.contains("warrant|right|unit|preferred|depositary|notes|%|trust|fund")]
    syms+=[s for s in t[col].astype(str) if s.isalpha() and len(s)<=5]
syms=sorted(set(syms)); log("candidate symbols",len(syms))
frames={}
for i in range(0,len(syms),250):
    ch=syms[i:i+250]
    for att in range(3):
        try:
            d=yf.download(ch,start="2008-01-01",end="2027-01-01",auto_adjust=True,progress=False,threads=True,group_by="ticker"); break
        except Exception as e: log("retry",e); time.sleep(20)
    for s in ch:
        try: x=d[s][["Open","High","Low","Close","Volume"]].dropna()
        except Exception: continue
        if len(x)<1000: continue
        dv=(x.Close*x.Volume).tail(500).median()
        if dv<5e6 or x.Close.iloc[-1]<3: continue
        frames[s]=x
    log(f"chunk {i//250+1}/{(len(syms)+249)//250} kept {len(frames)}")
panel=pd.concat(frames,names=["tk","date"]); panel.to_parquet(f"{OUT}/panel.parquet"); log("DONE tickers",len(frames),"rows",len(panel))
