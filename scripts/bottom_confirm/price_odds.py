"""BOTTOM-CONFIRM (2027-01-01), research only: see knowledge/bottom-confirm-2027-01.md. Run from a work folder holding
data/ (bottom_timer pickles from the research-data branch, breadth.parquet) and raw/extra_yahoo.pkl; paths are that folder's."""
# The odds ladder: share of DAYS (1-15 sessions after a pullback low, closing above it) whose low then held, by ATRs off the low. Four US indexes.
import pandas as pd
A=pd.read_parquet("data/rows.parquet"); A=A[A.held20.notna()&A.mkt.isin(["^GSPC","^NDX","^RUT","^DJI"])]
A["bb"]=pd.cut(A.bounce_atr,[0,1,2,3,4,99],labels=["0-1","1-2","2-3","3-4","4+"])
A["period"]=A.low_date.map(lambda d:"2023-26" if d>=pd.Timestamp("2023-01-01") else "1985-2022")
A["era"]=A.low_date.map(lambda d:"1985-2008" if d<pd.Timestamp("2009-01-01") else ("2009-2022" if d<pd.Timestamp("2023-01-01") else "2023-26"))
g=A.groupby(["period","bb"],observed=True).agg(held_days=("held20","mean"),held40_days=("held40","mean"),fwd20=("fwd20","mean"),fwd60=("fwd60","mean"),R=("R","mean"),days=("j","size"),lows=("low_id","nunique")).round(3)
g.to_csv("results/price_odds.csv"); A.groupby(["era","bb"],observed=True).held20.mean().round(3).unstack().to_csv("results/price_odds_eras.csv")
# per low: first day each low reaches the bucket (one count per low)
first=A.sort_values("j").groupby(["low_id","bb"],observed=True).head(1)
first.groupby(["period","bb"],observed=True).agg(held_lows=("held20","mean"),lows=("low_id","size")).round(3).to_csv("results/price_odds_per_low.csv")
print(g); print(open("results/price_odds_per_low.csv").read())
