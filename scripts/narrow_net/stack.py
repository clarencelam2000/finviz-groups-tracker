#!/usr/bin/env python3
"""narrow_net/stack.py — the cuts that held, stacked, with each one taken out once; a combined day-ranking score picked on 2018-21
and read on 2022-26; and the account with half risk into earnings (NARROW-NET, 2026-12-29). Research only; every rule here is ours.
Rerun:  python3 -I scripts/narrow_net/stack.py --trades /path/nn_trades.parquet --out knowledge/narrow_net
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import account  # noqa: E402

STACKS = {
    "und": {"21EMA 0-2 ATR": lambda d: d.ext_e21.between(0, 2, inclusive="left"),
            "50-day 2+ ATR": lambda d: d.ext_s50 >= 2,
            "5-session move < 2 ATR": lambda d: d.atrmv5 < 2,
            "owner stack 9>21 rising": lambda d: d.stack1 == 1},
    "pdh": {"above the 21EMA": lambda d: d.ext_e21 >= 0,
            "$100M+ a day": lambda d: d.dvol20 >= 100,
            "10-session move < 3 ATR": lambda d: d.atrmv10 < 3},
}
SCORE = ["rsi21", "sweet21", "ext_s50", "e9_e21", "ret20", "dvol20"]   # pre-chosen from the 2018-21 bands (ours)


def ev(r):
    r = r.dropna()
    return dict(n=len(r), R=r.mean(), win=(r > 0).mean() * 100, big10=(r >= 10).mean() * 100, med=r.median(), mn=r.min(), mx=r.max())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    T = pd.read_parquet(a.trades)
    T["yr"] = T.date.dt.year
    T["sweet21"] = -(T.ext_e21 - 1.5).abs()
    out = Path(a.out)
    rows = []
    for L in ("t30_pdh", "t30_und", "lab_uar"):
        d = T[T.list == L]
        S = STACKS["pdh" if L == "t30_pdh" else "und"]
        masks = {k: f(d).fillna(True).astype(bool) for k, f in S.items()}
        variants = {"all trades": pd.Series(True, index=d.index), "all cuts": np.logical_and.reduce(list(masks.values()))}
        for k in masks:
            variants[f"all cuts but {k}"] = np.logical_and.reduce([m for j, m in masks.items() if j != k])
        for nm, m in variants.items():
            k_, x = d[m], d[~m]
            rows.append(dict(list=L, variant=nm, **ev(k_.R), R_drop=x.R.mean(), n_drop=len(x), h1=k_[k_.yr <= 2021].R.mean(),
                             h2=k_[k_.yr >= 2022].R.mean(), yrs_pos=int((k_.groupby("yr").R.mean() > 0).sum()),
                             totR=k_.R.sum() / d.R.sum(), top3_out=k_.R.drop(k_.R.nlargest(3).index).mean()))
    St = pd.DataFrame(rows)
    St.to_csv(out / "stack.csv", index=False, float_format="%.4g")
    # combined score: each feature's rank within the day, averaged; signs fixed from the 2018-21 bands
    rk = []
    for L in ("t30_pdh", "t30_und", "lab_uar"):
        d = T[T.list == L].copy()
        d = d[d.groupby("date").R.transform("size") >= 3]
        z = pd.concat([d.groupby("date")[f].rank(pct=True) for f in SCORE], axis=1).mean(axis=1)
        d["score"] = z
        d["rk"] = d.groupby("date").score.rank(ascending=False, method="first")
        d["nd"] = d.groupby("date").score.transform("size")
        for era, m in (("2018-21", d.yr <= 2021), ("2022-26", d.yr >= 2022), ("all", d.yr > 0)):
            x = d[m]
            r = dict(list=L, era=era, days=x.date.nunique(), all=x.R.mean())
            for K in (1, 2, 3):
                r[f"top{K}"] = x[x.rk <= K].R.mean()
                r[f"bottom{K}"] = x[x.rk > x.nd - K].R.mean()
            r["top_half"] = x[x.rk <= x.nd / 2].R.mean()
            r["bottom_half"] = x[x.rk > x.nd / 2].R.mean()
            rk.append(r)
    Rk = pd.DataFrame(rk)
    Rk.to_csv(out / "score_rank.csv", index=False, float_format="%.4g")
    # account variants on lab_uar
    d = T[T.list == "lab_uar"].copy()
    cal = {x: i for i, x in enumerate(np.sort(d.date.unique()))}
    d["j_day"] = d.date.map(cal)
    sc = pd.concat([d.groupby("date")[f].rank(pct=True) for f in SCORE], axis=1).mean(axis=1)
    acc = [dict(order="combined score", **account(d, sc))]
    for era, m in (("2018-21", d.yr <= 2021), ("2022-26", d.yr >= 2022)):
        x = d[m]
        rnd = pd.DataFrame([account(x, None, seed=s) for s in range(20)])
        acc.append(dict(order=f"random {era}", **rnd.mean().to_dict()))
        acc.append(dict(order=f"combined score {era}", **account(x, sc[m])))
        acc.append(dict(order=f"RSI(21) {era}", **account(x, x.rsi21)))
    # half risk 0-5 sessions before earnings, random order (risk change only)
    e = d.assign(lab_stp=np.where(d.to_earn < 6, d.lab_stp * 2, d.lab_stp))   # same stop, half the position = twice the stop for sizing
    e["R"] = np.where(d.to_earn < 6, d.R / 2, d.R)                                # and the trade's account effect halves
    rnd_e = pd.DataFrame([account(e, None, seed=s) for s in range(20)])
    rnd_b = pd.DataFrame([account(d, None, seed=s) for s in range(20)])
    acc.append(dict(order="random, full risk into earnings", **rnd_b.mean().to_dict()))
    acc.append(dict(order="random, half risk 0-5 sessions before earnings", **rnd_e.mean().to_dict()))
    cuts = d[d.ext_e21.between(0, 2, inclusive="left") & (d.ext_s50 >= 2) & (d.atrmv5 < 2)]
    rnd_c = pd.DataFrame([account(cuts, None, seed=s) for s in range(20)])
    acc.append(dict(order="random, after the three U&R cuts", **rnd_c.mean().to_dict()))
    A = pd.DataFrame(acc)
    A.to_csv(out / "account_variants.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250)
    print(St.round(2).to_string(index=False))
    print(Rk.round(2).to_string(index=False))
    print(A.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
