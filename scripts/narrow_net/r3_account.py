#!/usr/bin/env python3
"""narrow_net/r3_account.py — NARROW-NET round 3 accounts (parallel): 10 slots, 0.5% risk, 20% cap, random order averaged over shuffles,
breaks + undercuts one per stock-day, at $1B / $5B / $10B, 2008-14 and 2015-26. The market zone is net new highs (10-day average) inside
the middle 60% of 2003-14 days. Every rule here is ours.
Rerun:  python3 -I scripts/narrow_net/r3_account.py --trades /p/r3_trades.parquet --out knowledge/narrow_net/r3 --shuffles 8
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from account2 import account  # noqa: E402
from r3_eval import four_cuts  # noqa: E402

Y = None
RULES = None
DATES = pd.DatetimeIndex(pd.read_pickle(__import__("os").environ.get("PANEL", "/home/claude/data/panel") + "/wide_meta.pkl")["dates"])


def job(args):
    key, nm, s = args
    x, take = RULES[key][nm]
    a, b = (2008, 2014) if key[1] == "2008-14" else (2015, 2026)
    days = DATES[(DATES.year >= a) & (DATES.year <= b)].values
    return key, nm, account(x, None, take, seed=s, days=days)


def build(path):
    y = pd.read_parquet(path)
    y = y[y.kind.isin(["pdh", "uar"])].copy()
    y["yr"] = y.date.dt.year
    y["is_pdh"] = (y.kind == "pdh").astype(float)
    y["n_ind_day"] = y.groupby(["date", "industry", "kind"]).R.transform("size").astype(float)
    y = y.sort_values(["date", "sym", "is_pdh"]).drop_duplicates(["date", "sym"]).reset_index(drop=True)
    dd = y.groupby("date").m_nhnl10.first()
    lo, hi = dd[dd.index.year < 2015].quantile([0.2, 0.8])
    zone = ((y.m_nhnl10 >= lo) & (y.m_nhnl10 <= hi)).to_numpy()
    rules = {}
    for floor in (1, 5, 10):
        for era, a, b in (("2008-14", 2008, 2014), ("2015-26", 2015, 2026)):
            z = ((y.yr >= a) & (y.yr <= b) & ((y.mcap_b >= floor) if floor > 1 else True)).to_numpy()
            x = y[z].reset_index(drop=True)
            zz = zone[z]
            c4 = four_cuts(x, prior_day_for_breaks=True)
            grp = ((x.ind_rs_rank <= 1) & (x.ind_br50.isna() | (x.ind_br50 >= 63))).to_numpy()
            rules[(floor, era)] = {"all": (x, np.ones(len(x), bool)), "four cuts": (x, c4), "market zone only": (x, zz),
                                   "four cuts + zone": (x, c4 & zz), "four cuts + #1 + group": (x, c4 & grp),
                                   "four cuts + #1 + group + zone": (x, c4 & grp & zz)}
    return rules, (lo, hi)


def init(path):
    global RULES
    RULES, _ = build(path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=8)
    a = ap.parse_args(argv)
    rules, (lo, hi) = build(a.trades)
    jobs = [(k, nm, s) for k, d in rules.items() for nm in d for s in range(a.shuffles)]
    res = {}
    with ProcessPoolExecutor(4, initializer=init, initargs=(a.trades,)) as ex:
        for k, nm, r in ex.map(job, jobs, chunksize=2):
            res.setdefault((k, nm), []).append(r)
    rows = []
    for (k, nm), rs in res.items():
        x, take = rules[k][nm]
        m = pd.DataFrame(rs).mean().to_dict()
        rows.append(dict(floor=k[0], era=k[1], rule=nm, share=take.mean(), keep_R=x.R[take].mean(), **m))
    A = pd.DataFrame(rows)
    A.to_csv(Path(a.out) / "account3.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250)
    print(f"zone {lo:.2f} to {hi:.2f}")
    print(A.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
