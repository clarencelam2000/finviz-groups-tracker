"""build_insider.py - open-market insider trades by filing date from Forms 3/4/5 (FUND-EARLY, 2026-12-25). All choices OURS.

Keeps officers' and directors' (and 10% owners', flagged apart) common-stock purchases (code P) and sales (code S) with a price;
one row per ticker x filing date: dollars and distinct people. Usable from the first session after the filing date.
Output: $FUND_ROOT/insider_daily.parquet.     Rerun: python3 -I scripts/leader_greens/fundamentals/build_insider.py  (~1 min)
"""
import csv
import multiprocessing as mp
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sec as s

CAP = 5e8  # a single trade over $500M is a data error or a sponsor block (ours)


def one(p):
    rd = lambda z, n, c: pd.read_csv(z.open(n), sep="\t", dtype=str, usecols=c, quoting=csv.QUOTE_NONE, on_bad_lines="skip")  # noqa: E731
    with zipfile.ZipFile(p) as z:
        sub = rd(z, "SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK"])
        own = rd(z, "REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"]).drop_duplicates("ACCESSION_NUMBER")
        t = rd(z, "NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_DATE"])
    t = t[t.TRANS_CODE.isin(["P", "S"])]
    t = t.merge(sub[sub.DOCUMENT_TYPE == "4"], on="ACCESSION_NUMBER").merge(own, on="ACCESSION_NUMBER")
    t["usd"] = pd.to_numeric(t.TRANS_SHARES, errors="coerce") * pd.to_numeric(t.TRANS_PRICEPERSHARE, errors="coerce")
    t = t[(t.usd > 0) & (t.usd < CAP)]
    t["cik"] = pd.to_numeric(t.ISSUERCIK, errors="coerce")
    r = t.RPTOWNER_RELATIONSHIP.fillna("").str.lower()
    t["who"] = "ten"
    t.loc[r.str.contains("officer|director"), "who"] = "od"
    return t[["cik", "FILING_DATE", "TRANS_CODE", "who", "RPTOWNERCIK", "usd"]]


def main():
    m = pd.read_csv(s.OUT / "cik_map.csv")[["ticker", "cik"]]
    with mp.Pool(4) as p:
        t = pd.concat(p.map(one, sorted((s.SCR / "own/ins").glob("*.zip"))), ignore_index=True)
    t = t[t.cik.isin(m.cik)]
    t["filed"] = pd.to_datetime(t.FILING_DATE, format="%d-%b-%Y")
    t = t.groupby(["cik", "filed", "TRANS_CODE", "who", "RPTOWNERCIK"], as_index=False).usd.sum().merge(m, on="cik")
    t.to_parquet(s.OUT / "insider_daily.parquet")
    print(len(t), t.ticker.nunique(), t.groupby([t.filed.dt.year, "TRANS_CODE", "who"]).usd.agg(["size", "sum"]).unstack([1, 2]).round(0).to_string())


if __name__ == "__main__":
    main()
