"""build_wide.py - every liquid name each 5th session, any RS (FUND-EARLY, 2026-12-25). All choices OURS.

For the "who will lead" question the early-leaders sample is too late (it starts at RS 40 with fresh names). Here: liquid (50-day dollar
volume $20M+, price $5+), every 5th session 2018-2026, any RS, with fundamentals known that day and forward outcomes:
  x2      high within 252 sessions at least twice the close;      lead252  a big-leader start (eval_lead.py) within 252 sessions;
  xs126 / xs252  return against QQQ;  xsu126 against the median liquid name;  plus the honest entries of edges/common.py.
Output: wide.parquet.     Rerun: python3 -I scripts/leader_greens/fundamentals/build_wide.py     (~1 min, after eval_lead.py)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "edges")]
import numpy as np
import pandas as pd

import common as c
import fund_attach as fa
from build_base import RC, group_ranks

OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))


def main():
    D = c.load_D()
    C, H, RS = (D[k].to_numpy(float) for k in ("C", "H", "RS"))
    idx, names = D["C"].index.astype("datetime64[ns]"), D["C"].columns
    r0 = int(np.searchsorted(idx, pd.Timestamp("2018-01-01")))
    ok = (D["liq"].to_numpy(bool) & np.isfinite(RS)).copy()
    ok[:, [names.get_loc("SPY"), names.get_loc("QQQ")]] = False
    samp = np.arange(r0, len(idx), 5)
    rr, j = np.nonzero(ok[samp])
    t = samp[rr]
    e = pd.DataFrame(dict(t=t, j=j, date=idx[t], ticker=names[j], rs=RS[t, j].astype("float32"), close=C[t, j].astype("float32")))
    n = len(idx)
    mx = pd.DataFrame(H[::-1]).rolling(252, min_periods=1).max().to_numpy()[::-1]
    mh = np.full_like(mx, np.nan)
    mh[:-1] = mx[1:]
    e["x2"] = np.where(t + 252 < n, (mh[t, j] / C[t, j] >= 2).astype(float), np.nan)
    q = D["qqq"].to_numpy(float)
    for h in (63, 126, 252):
        k = np.minimum(t + h, n - 1)
        f = np.where(t + h < n, C[k, j] / C[t, j] - 1, np.nan) * 100
        e[f"xs{h}"] = f - (q[k] / q[t] - 1) * 100
        e[f"xsu{h}"] = f - pd.Series(f).groupby(t).transform("median").to_numpy()
    s200 = D["s200"].to_numpy(float)
    e["over200"] = np.where(np.isfinite(s200[t, j]), (C[t, j] > s200[t, j]).astype(float), np.nan)
    hi = D["hi252"].to_numpy(float)
    e["off_hi"] = (C[t, j] / hi[t, j] - 1) * 100
    r3 = pd.DataFrame(np.log(C)).diff().rolling(63, min_periods=40).std().to_numpy() * 100
    e["vol63"] = r3[t, j].astype("float32")
    # sessions until the next big-leader start / any leader start
    st = pd.read_parquet(OUT / "lead_starts.parquet")
    st = st[st.offset == 0]
    nxt = np.full(len(e), np.inf)
    by = e.groupby("ticker").indices
    for tk, g in st[st.big].groupby("ticker"):
        if tk in by:
            i = by[tk]
            d0 = np.sort(idx.get_indexer(g.day0))
            k = np.searchsorted(d0, t[i], "left")
            nxt[i] = np.where(k < len(d0), d0[np.minimum(k, len(d0) - 1)] - t[i], np.inf)
    e["to_big_start"] = nxt
    e["lead252"] = np.where(t + 504 < n, (nxt <= 252).astype(float), np.nan)
    E = c.entries_R(D, e.t.values, e.j.values, look=20, cols=set(RC))
    # did the entry day itself trade at or under the prior day's low? (order inside the day unknown: worst case for the prior-low stop)
    L = D["L"].to_numpy(float)
    k = E.pdh_bar.to_numpy()
    E["pdh_day_hit_prior_low"] = np.where(k > 0, L[k, e.j.values] <= L[k - 1, e.j.values], False)
    R, ind = group_ranks(D)
    t2i = {}
    for k, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, k)
    e["industry"] = e.ticker.map(t2i)
    ci = {k: i for i, k in enumerate(R.columns)}
    jj = e.industry.map(ci)
    e["grp_rank"] = np.where(jj.notna(), R.to_numpy()[e.t.values, jj.fillna(0).astype(int).values], np.nan)
    qs = D["qqq"].rolling(200).mean().to_numpy()
    e["tape"] = np.where(q[t] > qs[t], "up", "down")
    e["year"] = e.date.dt.year
    A = fa.attach(e[["date", "ticker"]])
    pd.concat([e, E, A], axis=1).to_parquet(OUT / "wide.parquet")
    print(e.shape, e.groupby("year").size().to_dict(), "x2 base", round(np.nanmean(e.x2) * 100, 2), "lead252 base", round(np.nanmean(e.lead252) * 100, 2))


if __name__ == "__main__":
    main()
