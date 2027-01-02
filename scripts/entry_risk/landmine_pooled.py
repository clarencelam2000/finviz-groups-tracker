"""The pooled landmine table in knowledge/entry-risk-2027-01.md (Finding 1, 2010-24), by days to the next report.

Inputs: ROWS = rows.parquet from scripts/entry_risk/landmine_build.py; DATES = knowledge/entry_risk/sec_8k_item202_dates.csv.gz.
A report is "due" when the next 8-K item 2.02 filing comes 1-15 calendar days after the setup date (a filing on the setup date
itself is already out that evening, so it doesn't count: allow_exact_matches=False). Tickers with no filing at all (foreign
filers, 6-K) are left out. Run: ROWS=/path/rows.parquet python3 scripts/entry_risk/landmine_pooled.py
Check: within 15 days 53,253 entries, 5.37%; not within 15 days 243,017, 0.96%.
"""
import os
import pandas as pd

R = pd.read_parquet(os.environ.get("ROWS", "rows.parquet"))
E = pd.read_csv(os.environ.get("DATES", "knowledge/entry_risk/sec_8k_item202_dates.csv.gz"), parse_dates=["date"])
R = R[R.E.notna() & (R.date.dt.year <= 2024) & R.tk.isin(set(E.tk))].copy()
R["date"] = R.date.astype("datetime64[ns]")
E = E.assign(date=E.date.astype("datetime64[ns]"), nxt=lambda x: x.date).sort_values("date")
m = pd.merge_asof(R.sort_values("date"), E[["tk", "date", "nxt"]], on="date", by="tk", direction="forward", allow_exact_matches=False)
m["days"] = (m.nxt - m.date).dt.days
m["bin"] = pd.cut(m.days.fillna(9999), [0, 5, 10, 15, 30, 60, 99999], labels=["1-5", "6-10", "11-15", "16-30", "31-60", "61+ or none"])
t = m.groupby("bin", observed=True).y_landmine.agg(["size", "mean"])
due = m.days.le(15)
print(t.round(4)); print("within 15:", int(due.sum()), round(m[due].y_landmine.mean(), 4), " not:", int((~due).sum()), round(m[~due].y_landmine.mean(), 4))
print("excluding same-day stops:", round(m[due & (m.sameday_stop == 0)].y_landmine.mean(), 4), round(m[~due & (m.sameday_stop == 0)].y_landmine.mean(), 4))
