#!/usr/bin/env python3
"""edge_board_takeoffs.py — is there any tested way to buy the top 3 names of an industry that just took off? (EDGE-BOARD, 2026-12-25)

Take-off = an industry whose 200-day trend rank enters the top 10% after 63 sessions outside it (leader_edges.group_slope).
Three more entries beside the next prior-day-high break already in the replay, all sold on a close under the 50-day, and the
plain 126-session hold; the industry's other members are the baseline.

Inputs   as scripts/edge_board_replay.py (LG_ROOT)
Rerun    python3 scripts/edge_board_takeoffs.py | tee knowledge/edge_board/takeoffs_out.txt     # ~20 s
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_board as eb  # noqa: E402
import edge_board_replay as er  # noqa: E402

RULE = {"exit": "s50"}


def entry(S: dict, t: int, end: int, how: str) -> tuple | None:
    """(session, fill, stop) for a take-off on session t."""
    c, l, o, a = S["c"], S["l"], S["o"], S["aw"]
    if how == "close, stop at the prior low":
        return t, c[t], l[t - 1]
    if how == "close, stop 1 ATR under":
        return t, c[t], c[t] - a[t]
    return (t + 1, o[t + 1], l[t]) if t < end else None      # next open, stop at the take-off day's low


def main():
    P = er.load_panel()
    C = P["c"]
    end = len(C) - 1
    M = er.pq(er.LG / "next/edges/edge3_takeoff_members.parquet")
    M = M[(M.kind == "takeoff") & M.group.str.startswith("I:")]
    pos = {d: i for i, d in enumerate(C.index)}
    S: dict = {}
    hows = ("close, stop at the prior low", "close, stop 1 ATR under", "next open, stop at the take-off day's low")
    rows = []
    for m in M.itertuples():
        j, t = int(m.j), pos[pd.Timestamp(m.date)]
        s = S.setdefault(j, eb.series(*(P[k].iloc[:, j].to_numpy() for k in "ohlc")))
        x = min(end, t + 126)
        r = {"top3": bool(m.top3), "y": C.index[t].year, "t": C.columns[j], "held 126 sessions, %": (s["c"][x] / s["c"][t] - 1) * 100}
        for how in hows:
            f = entry(s, t, end, how)
            ok = f is not None and f[2] < f[1] and s["aw"][f[0]] > 0
            r[how] = eb.walk(s, RULE, *f, s["aw"][f[0]], False, end)[0][-1] if ok else np.nan
        rows.append(r)
    D = pd.DataFrame(rows)
    print(f"{'entry':45s} {'names':12s} {'mean':>7s} {'n':>6s} {'no best 3':>10s} {'18-21':>7s} {'22-26':>7s}   best trade")
    for how in (*hows, "held 126 sessions, %"):
        for top, g in D.groupby("top3"):
            x = g[how].dropna()
            b = x.idxmax()
            print(f"{how:45s} {'top 3 by RS' if top else 'the rest':12s} {x.mean():+7.2f} {len(x):6d} {np.sort(x)[:-3].mean():+10.2f} "
                  f"{x[g.y < 2022].mean():+7.2f} {x[g.y >= 2022].mean():+7.2f}   {g.t[b]} {x[b]:+.0f}")


if __name__ == "__main__":
    main()
