#!/usr/bin/env python3
"""narrow_net/app_numbers.py — NARROW-NET-ZONE (2026-12-30): the tested numbers the app quotes (NARROW_TESTED in docs/index.html), from the
dated trades with round 3 and 4 features. Plain means of R, no cap. Every trade (breaks and undercuts can share a stock-day), the frozen
50-day exit, companies as they were. Breaks count the prior session's same-industry triggers; undercuts the same day's undercuts (as tested).
Rule order as built: four cuts -> + #1 in industry and healthy group -> + net new highs zone -> + 10% under the high at QQQ's low.
Each single rule's kept vs dropped R is read on the step where it was tested: the four cuts on every trigger, #1 / group / zone on the
four-cut list, off-high on the full-rule list. tests/test_narrow_live.py checks the app's constant against the saved JSON.
Rerun:  python3 -I scripts/narrow_net/app_numbers.py /p/r4_trades.parquet knowledge/narrow_net/app_numbers.json
"""
from __future__ import annotations

import json
import sys

import pandas as pd

ZONE = (0.32, 10.45)
FLOORS = (1, 5, 10)
COLS = ["kind", "date", "R", "mcap_b", "m_nhnl10", "ret63", "ind_top30", "n_ind_prev", "rsi21", "ind_rs_rank", "ind_br50",
        "off_hi_at_qlow", "industry"]


def r2(v) -> float:
    return round(float(v), 2)


def kd(R: pd.Series, m: pd.Series) -> list:
    """[kept R, dropped R, % kept]."""
    return [r2(R[m].mean()), r2(R[~m].mean()), round(100 * float(m.mean()))]


def masks(x: pd.DataFrame, kind: str) -> dict[str, pd.Series]:
    nind = x.n_ind_prev if kind == "pdh" else x.n_ind_day
    m = {"ret63": (x.ret63 <= 27) | x.ret63.isna(), "top": x.ind_top30 <= 5, "trig": nind <= 2,
         "rsi": ~((x.rsi21 > 65) & (kind == "pdh")),
         "first": x.ind_rs_rank <= 1, "group": (x.ind_br50 >= 63) | x.ind_br50.isna(),
         "zone": (x.m_nhnl10 >= ZONE[0]) & (x.m_nhnl10 <= ZONE[1]), "offq": x.off_hi_at_qlow <= -10}
    m["four"] = m["ret63"] & m["top"] & m["trig"] & m["rsi"]
    m["fg"] = m["four"] & m["first"] & m["group"]
    m["full"] = m["fg"] & m["zone"]
    m["add"] = m["full"] & m["offq"]
    return m


def main(src: str, out: str) -> None:
    X = pd.read_parquet(src, columns=COLS)
    X = X[X.kind.isin(["pdh", "uar"])]
    X["n_ind_day"] = X.groupby(["date", "industry", "kind"]).R.transform("size")
    res = {"floors": list(FLOORS), "zone": list(ZONE)}
    for kind, key in (("pdh", "brk"), ("uar", "und")):
        side = {}
        for f in FLOORS:
            x = X[(X.kind == kind) & (X.mcap_b >= f)]
            m = masks(x, kind)
            R = x.R
            row = {"all": [r2(R.mean()), len(x)],
                   "steps": [[r2(R[m[s]].mean()), round(100 * float(m[s].mean()), 1), int(m[s].sum())] for s in ("four", "fg", "full", "add")]}
            if f == 5:
                row["cut"] = {k: kd(R, m[k]) for k in ("ret63", "top", "trig") + (("rsi",) if kind == "pdh" else ())}
                four = m["four"]
                row["on_four"] = {k: kd(R[four], m[k][four]) for k in ("first", "group", "zone")}
                row["zone_all"] = kd(R, m["zone"])
                full = m["full"]
                row["offq"] = kd(R[full], m["offq"][full])
                bands = [(-99, -5), (-5, 0), (0, 2), (2, 4), (4, 6), (6, 8), (8, 10), (10, 12), (12, 99)]
                row["bands"] = [r2(R[(x.m_nhnl10 > lo) & (x.m_nhnl10 <= hi)].mean()) for lo, hi in bands]
                eras = x.date.dt.year >= 2015
                row["eras_full"] = [r2(R[full & ~eras].mean()), r2(R[full & eras].mean())]
            side[str(f)] = row
        res[key] = side
    Path_out = out
    with open(Path_out, "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
