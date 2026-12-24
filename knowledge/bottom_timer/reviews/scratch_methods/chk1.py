import sys, warnings, json; warnings.filterwarnings("ignore")
sys.path.insert(0, "/mnt/project-files/bottom-timer/code")
import os; os.chdir("/mnt/project-files/bottom-timer/code")
import numpy as np, pandas as pd
d = pd.read_pickle("/mnt/project-files/bottom-timer/data/yahoo_adj.pkl")
C = d["Close"]
g = C["^GSPC"].dropna()
# alignment: correlation of ETF daily returns with GSPC returns at lags
for tk in ["SPY","HYG","IWM","XLF","RSP"]:
    x = C[tk].reindex(g.index).pct_change(); y = g.pct_change()
    print(tk, {lag: round(x.corr(y.shift(lag)),3) for lag in (-1,0,1)})
# last valid dates
print({tk: str(C[tk].last_valid_index().date()) for tk in ["^GSPC","SPY","HYG","IEF","^VIX","^VIX3M"]})
# raw index vs ETF date mismatch
print("dates in SPY not in GSPC:", len(C["SPY"].dropna().index.difference(g.index)), "GSPC not SPY since 1994:", len(g.index[g.index>"1994-01-01"].difference(C["SPY"].dropna().index)))
