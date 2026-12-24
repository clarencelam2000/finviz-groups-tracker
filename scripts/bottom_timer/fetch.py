import yfinance as yf, pandas as pd
T=["SPY","^GSPC","^VIX","^VIX9D","^VIX3M","^VIX6M","^VVIX","^SKEW","HYG","JNK","LQD","IEF","TLT","SHY","^MOVE","^TNX","^IRX","RSP","IWM","EMB","BKLN","KRE",
   "XLK","XLF","XLE","XLV","XLI","XLB","XLY","XLP","XLU","^VXN","^RUT","^NYA","DX-Y.NYB","HG=F","GC=F"]
d=yf.download(T,start="1990-01-01",auto_adjust=True,progress=False)
d.to_pickle("data/yahoo_adj.pkl")
print(d["Close"].tail(3).T)
