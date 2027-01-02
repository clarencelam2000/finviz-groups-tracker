#!/usr/bin/env python3
"""narrow_net/r4_account.py — NARROW-NET round 4: round 3's full rule (four cuts + #1 in industry + healthy group + market zone) with
the round-4 adds, as accounts. Same account as r4_stress.py (10 slots, 0.5% risk, 20% cap, 8 shuffles), with and without idle cash in QQQ.
Adds (ours, round numbers, not fitted): off its 52-week high by 10%+ at QQQ's 63-day low; ATR no more than 1.1x its level 50 sessions ago;
1+ gap down of 1 ATR on 2x volume in the last 126 sessions.
Rerun:  python3 -I scripts/narrow_net/r4_account.py --trades /p/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 8
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r4_stress as rs  # noqa: E402
from r3_eval import four_cuts  # noqa: E402

J = None


def build(path):
    y = pd.read_parquet(path)
    y = y[y.kind.isin(["pdh", "uar"])].copy()
    y["yr"] = y.date.dt.year
    y["is_pdh"] = (y.kind == "pdh").astype(float)
    y["n_ind_day"] = y.groupby(["date", "industry", "kind"]).R.transform("size").astype(float)
    y = y.sort_values(["date", "sym", "is_pdh"]).drop_duplicates(["date", "sym"]).reset_index(drop=True)
    import dated_lists as dl  # noqa: PLC0415
    qret = pd.Series(dl.ADJ[:, dl.iQ], index=dl.dates).pct_change()  # total return
    out = {}
    for floor in (1, 5, 10):
        for era, a, b in (("2008-14", 2008, 2014), ("2015-26", 2015, 2026)):
            z = ((y.yr >= a) & (y.yr <= b) & ((y.mcap_b >= floor) if floor > 1 else True)).to_numpy()
            x = y[z].reset_index(drop=True)
            c4 = four_cuts(x, prior_day_for_breaks=True)
            grp = ((x.ind_rs_rank <= 1) & (x.ind_br50.isna() | (x.ind_br50 >= 63))).to_numpy()
            zone = ((x.m_nhnl10 >= rs.ZONE[0]) & (x.m_nhnl10 <= rs.ZONE[1])).to_numpy()
            full = c4 & grp & zone
            off = (x.off_hi_at_qlow <= -10).to_numpy()
            atc = (x.atr_contract50 <= 1.1).to_numpy()
            gd = (x.bigdn_n126 >= 1).to_numpy()
            days = dl.dates[(dl.dates.year >= a) & (dl.dates.year <= b)].values
            out[(floor, era)] = dict(x=x, qret=qret, days=days, rules={
                "round 3 full rule": dict(take=full), "+ off-high OR ATR contracting": dict(take=full & (off | atc)),
                "+ off-high at QQQ low": dict(take=full & off), "+ ATR contracting": dict(take=full & atc), "+ any of the three": dict(take=full & (off | atc | gd)),
                "+ off-high OR ATR contracting, idle cash in QQQ": dict(take=full & (off | atc), qret=True)})
    return out


def _init(p):
    global J
    J = build(p)


def job(a):
    k, nm, s = a
    spec = dict(J[k]["rules"][nm])
    if spec.pop("qret", False):
        spec["qret"] = J[k]["qret"]
    return k, nm, rs.account(J[k]["x"], seed=s, days=J[k]["days"], **spec)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--shuffles", type=int, default=8)
    a = ap.parse_args(argv)
    meta = build(a.trades)
    jobs = [(k, nm, s) for k, v in meta.items() for nm in v["rules"] for s in range(a.shuffles)]
    res = {}
    with ProcessPoolExecutor(4, initializer=_init, initargs=(a.trades,)) as ex:
        for k, nm, r in ex.map(job, jobs, chunksize=2):
            res.setdefault((k, nm), []).append(r)
    A = pd.DataFrame([dict(floor=k[0], era=k[1], rule=nm, share=meta[k]["rules"][nm]["take"].mean(), **pd.DataFrame(v).mean().to_dict())
                      for (k, nm), v in res.items()])
    A.to_csv(Path(a.out) / "account4b.csv", index=False, float_format="%.4g")
    print(A.round(2).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
