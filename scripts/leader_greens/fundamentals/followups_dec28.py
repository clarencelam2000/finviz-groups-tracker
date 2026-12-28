"""followups_dec28.py (FUND-FOLLOWUPS, 2026-12-28): the owner's Dec 28 questions on the sales-growth doc. Every cut is OURS.
1. True / false positives for clean growth on quiet names (dated panel, one row per name a week, 2011-26), per row and per company-year.
2. The bad cases: 40%+ down at the year's end, raw and against the same date, volatility fifth and RS band; by volatility fifth.
3. Big-leader starts the flag missed: size and dollar volume at the breakout against the ones it caught.
Inputs: $FUND (dated_panel.parquet, lead_starts.parquet from dated.py / leaders.py) and the dated panel in $EL (wide_*.npy, wide_meta.pkl).
Rerun: python3 -I followups_dec28.py   (~1 min) -> $FOUT/followups_*.csv"""
import os
from pathlib import Path
import numpy as np
import pandas as pd

FUND = Path(os.environ.get("FUND", "/mnt/project-files/fundamentals"))
EL = Path(os.environ.get("EL", "/tmp/el"))
FOUT = Path(os.environ.get("FOUT", "knowledge/leader_greens/fundamentals"))
e = pd.read_parquet(FUND / "dated_panel.parquet")
q = e[e.pts.between(0, 3) & e.x2.notna()].copy()
q["C"] = q.C.astype(bool)
q["dbl"], q["f40"] = q.x2 == 100, q.fell40 == 100


def cm(d, unit):
    tp, fp = int((d.C & d.dbl).sum()), int((d.C & ~d.dbl).sum())
    fn, tn = int((~d.C & d.dbl).sum()), int((~d.C & ~d.dbl).sum())
    return dict(unit=unit, flagged=tp + fp, TP=tp, FP=fp, FN=fn, TN=tn, precision=100 * tp / (tp + fp), recall=100 * tp / (tp + fn),
                false_alarm=100 * fp / (fp + tn), base=100 * d.dbl.mean(), lift=(tp / (tp + fp)) / d.dbl.mean())


cy = q.groupby(["ticker", "year"]).agg(C=("C", "max"), dbl=("dbl", "max")).reset_index()
CM = pd.DataFrame([cm(q, "name-week"), cm(cy, "company-year")])
CM.to_csv(FOUT / "followups_confusion.csv", index=False)
print(CM.round(2).to_string())

rows = [dict(cut="raw", clean_dbl=100 * q[q.C].dbl.mean(), rest_dbl=100 * q[~q.C].dbl.mean(), clean_f40=100 * q[q.C].f40.mean(), rest_f40=100 * q[~q.C].f40.mean())]
z = q[q.volq.notna()]
for h in ("x2", "fell40"):
    c = z.groupby(["t", "volq", "rsb", "C"])[h].agg(["mean", "size"]).reset_index()
    m = c[c.C].merge(c[~c.C], on=["t", "volq", "rsb"], suffixes=("1", "0"))
    rows.append(dict(cut=f"same date, volatility, RS: {h}", clean=np.average(m.mean1, weights=m.size1), rest=np.average(m.mean0, weights=m.size1)))
for v, d in z.groupby("volq"):
    rows.append(dict(cut=f"volatility fifth {int(v)}", clean_dbl=d[d.C].x2.mean(), rest_dbl=d[~d.C].x2.mean(), clean_f40=d[d.C].fell40.mean(), rest_f40=d[~d.C].fell40.mean()))
B = pd.DataFrame(rows)
B.to_csv(FOUT / "followups_bad_cases.csv", index=False)
print(B.round(2).to_string())
bad = q[q.C & q.f40].groupby("ticker").agg(weeks=("t", "size"), first=("date", "min"), industry=("industry", "first")).sort_values("weeks", ascending=False)
bad.head(25).to_csv(FOUT / "followups_bad_names.csv")

d = pd.read_parquet(FUND / "lead_starts.parquet")
k = "Sales up 25%+ two quarters running"
d = d[(d.offset == 0) & d.big & d[k].notna()].copy()
m = pd.read_pickle(EL / "wide_meta.pkl")
IX, dates = {n: i for i, n in enumerate(m["names"])}, pd.DatetimeIndex(m["dates"])
C, SHR, V = (np.load(EL / f"wide_{x}.npy", mmap_mode="r") for x in ("C", "SHR", "V"))
out = []
for _, r in d.iterrows():
    j = IX.get(r.ticker)
    t = min(dates.searchsorted(r.day0), len(dates) - 1)
    if j is None:
        out.append((np.nan, np.nan))
        continue
    out.append((SHR[t, j] * C[t, j] / 1e9, np.nanmean(C[max(0, t - 49):t + 1, j] * V[max(0, t - 49):t + 1, j]) / 1e6))
d[["mcap_b", "dollar_vol_m"]] = out
d["carried"] = d[k] == 1
S = d.groupby("carried").agg(n=("ticker", "size"), mcap_b=("mcap_b", "median"), dollar_vol_m=("dollar_vol_m", "median"), mult=("mult", "median"), losing=("Losing money", "mean"))
S.to_csv(FOUT / "followups_missed_size.csv")
print(S.round(2).to_string())
d[~d.carried].sort_values("mult", ascending=False)[["ticker", "day0", "mult", "mcap_b", "dollar_vol_m", "Losing money"]].head(25).to_csv(FOUT / "followups_missed_top.csv", index=False)
