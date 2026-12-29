import yfinance as yf
d=yf.download("^VIX",start="2001-01-01",end="2026-12-31",auto_adjust=False,progress=False,threads=False)["Close"]
d.to_csv("/content/vix_only.csv"); print(len(d))
