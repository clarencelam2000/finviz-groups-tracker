#!/usr/bin/env python3
"""position_health.py — what does the leader-health score say about a stock you already hold? (POSITIONS-HEALTH, 2026-12-25)

The score (leader_health.lh_score, -2 to +3) was built and tested on entries inside a leader's 15% pullback. Two questions
before it goes on the Positions cards:
  A. Inside a leader's 15% pullback, does tonight's level sort what comes next for a holder, and does a change since the
     last close add anything to the level?
  B. In an ordinary open trade (RS Top 30 breaks and undercuts, early-leader breaks) on days the stock is not in such a pullback, does it?

A holder's outcome: a close over the old peak within 120 sessions, and the next 63 sessions minus SPY (A);
the move from tonight's close to the trade's own exit (B). Every session counts, so neighbouring ones overlap.

Inputs   as scripts/edge_board_replay.py (LG_ROOT)
Rerun    python3 scripts/leader_greens/position_health.py | tee knowledge/leader_greens/position_health_out.txt    # ~1 min
Writes   knowledge/leader_greens/position_health.json (the app's POSITION_HEALTH; tests/test_pwa_position_health.py checks they're equal)
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import edge_board as eb  # noqa: E402
import edge_board_replay as er  # noqa: E402
import leader_health as lh  # noqa: E402
import theme_radar as tr  # noqa: E402

OUT = ROOT / "knowledge" / "leader_greens" / "position_health.json"
FWD, NH = 63, lh.LH_NH_SESSIONS
BANDS = ((0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 100))      # % under the old peak tonight
CARRY = (2020, 2025)        # the two years that made most of the average
MIN_NAMES = 40              # stocks a cell needs before the app shows it


def pullback_rows(P, R, F, peers, spy) -> pd.DataFrame:
    """One row per session a name is listed in a 15% pullback: score, the score a close before, what came next."""
    c, end = F["c"], len(F["dates"]) - 1
    rows = []
    for j, evs in lh.all_breaks(F, R).items():
        for ev in evs:
            t, pk = ev[0], ev[3]
            if t < 260:
                continue
            _, i = lh._status(F, j, t, pk, end)
            prev = lh.lh_score(F, R, t - 1, j, peers)["sc"]
            for u in range(t, i if i is not None else end + 1):
                s = lh.lh_score(F, R, u, j, peers)["sc"]
                hit = np.nanmax(c[u + 1:u + NH + 1, j]) > pk if u + NH <= end else np.nan      # whole windows only, as the score study
                x = ((c[u + FWD, j] / c[u, j]) - (spy[u + FWD] / spy[u])) * 100 if u + FWD <= end else np.nan
                rows.append((j, t, u, int(F["dates"][u][:4]), s, prev, (1 - c[u, j] / pk) * 100, float(hit), x))
                prev = s
    return pd.DataFrame(rows, columns=["j", "t", "u", "y", "s", "p", "dep", "nh", "x"])


def open_trade_rows(P, rs, score, R, F, peers, ind_of, inside: set) -> pd.DataFrame:
    """One row per session of each open trade, one trade at a time: the score, the score before, the move left to the exit."""
    keep, eb.MAP_BOXES = eb.MAP_BOXES, tuple((p, l) for p in ("lead10", "lead", "rest") for l in ("own", "mid", "with"))
    top = er.top_lists(P, rs, score, ind_of, P["c"]["SPY"])["st"]
    eb.MAP_BOXES = keep
    sig = {"st_b": top, "st_u": top, "em": er.early(P, rs, ind_of, P["c"]["SPY"])}
    by: dict[int, list] = {}
    for e, v in sig.items():
        for t, j, _ in v:
            by.setdefault(j, []).append((e, t))
    end, rows, seen = len(P["c"]) - 1, [], {}
    for j, evs in by.items():
        S = eb.series(*(P[k].iloc[:, j].to_numpy(float) for k in "ohlc"))
        busy: dict[str, int] = {}
        for e, t in sorted(evs, key=lambda v: v[1]):
            if t < busy.get(e, 0):
                continue
            r = eb.trade(S, e, t, end)
            if "k" not in r or r["x"] is None:
                busy[e] = end + 1 if r["st"] == "open" else t + max(1, eb.EDGES[e]["look"])
                continue
            busy[e] = r["x"]
            for i in range(r["k"], r["x"]):
                if (i, j) in inside:
                    continue
                if (i, j) not in seen:
                    seen[(i, j)] = lh.lh_score(F, R, i, j, peers)["sc"]
                if (i - 1, j) not in seen:
                    seen[(i - 1, j)] = lh.lh_score(F, R, i - 1, j, peers)["sc"]
                rows.append((e, j, P["c"].index[i].year, seen[(i, j)], seen[(i - 1, j)], (S["c"][r["x"]] / S["c"][i] - 1) * 100))
    return pd.DataFrame(rows, columns=["edge", "j", "y", "s", "p", "x"])


def main():
    warnings.filterwarnings("ignore")
    P = er.load_panel()
    ind_of: dict = {}
    for g, ms in json.load(open(er.LG / "panel" / "industry_members.json"))["industries"].items():
        for m in ms:
            ind_of.setdefault(tr.yahoo_symbol(m), g)
    Cf = P["c"].ffill(limit=5)
    rs, score = tr.rs_rating(Cf), tr.rs_score(Cf)
    F, R = lh.frames(P["c"], P["h"], P["l"], P["v"], P["o"]), rs.to_numpy(float)
    peers = lh.peers_of(F["cols"], ind_of)

    D = pullback_rows(P, R, F, peers, P["c"]["SPY"].ffill().to_numpy())
    D["band"] = np.select([(D.dep >= lo) & (D.dep < hi) for lo, hi in BANDS], range(len(BANDS)), default=0)     # over the peak never happens while listed
    rate = lambda g: round(float(g.nh.mean()), 2)  # noqa: E731
    cells = [{str(s): rate(g) for s, g in D[D.band == i].groupby("s") if g.nh.notna().any() and g.j[g.nh.notna()].nunique() >= MIN_NAMES} for i in range(len(BANDS))]
    out = {"version": "2026-12-25", "first": int(D.y.min()), "last": int(D.y.max()), "nh": NH, "bands": BANDS,
           "all": [rate(D[D.band == i]) for i in range(len(BANDS))], "cells": cells}
    once = D.sort_values("u").drop_duplicates(["j", "t", "s"])
    calm = D[~D.y.isin(CARRY)]
    print("A. After a leader's 15% drop, until a new high or 126 sessions")
    print(" new high within 120 sessions, by score:")
    print("   score      n names    all   first session at the level   without 2020/2025   2018-21  2022-26")
    for s, g in D.groupby("s"):
        print(f"   {s:+d} {len(g):8d} {g.j.nunique():5d}   {rate(g):.2f}            {rate(once[once.s == s]):.2f}                    {rate(calm[calm.s == s]):.2f}          {rate(g[g.y < 2022]):.2f}     {rate(g[g.y >= 2022]):.2f}")
    print("\n the same at an equal distance from the old peak (the app's table), columns = score -2 .. +3, last = all scores")
    for i, (lo, hi) in enumerate(BANDS):
        print(f"   {lo:3d}-{hi:<3d}% under  " + "  ".join(f"{cells[i][str(s)]:.2f}" if str(s) in cells[i] else "  . " for s in range(-2, 4)) + f"   | {out['all'][i]:.2f}")
    print("\n next 63 sessions minus SPY, points: average / median")
    for name, X in (("all years", D), ("without 2020 and 2025", calm), ("first session at each level", once)):
        print(f"   {name:28s}" + "  ".join(f"{s:+d} {g.x.mean():+.1f}/{g.x.median():+.1f}" for s, g in X.groupby("s")))
    print("\n by the change since the last close, new high within 120: just dropped / the same / just rose")
    for s, g in D.groupby("s"):
        print(f"   {s:+d}  " + "  ".join(f"{rate(h):.2f} ({len(h)})" if len(h) else "-" for h in (g[g.p > s], g[g.p == s], g[g.p < s])))

    T = open_trade_rows(P, rs, score, R, F, peers, ind_of, set(zip(D.u, D.j)))
    print("\nB. In an open trade: average move from tonight's close to the trade's exit, %")
    for e, g in T.groupby("edge"):
        print(f"  {eb.EDGES[e]['name'] if e == 'em' else 'RS Top 30, every box: ' + ('break' if e == 'st_b' else 'undercut')}")
        calm = g[~g.y.isin(CARRY)]
        print("    by score:  " + "  ".join(f"{s:+d} {h.x.mean():+.1f} ({len(h)})" for s, h in g.groupby("s")))
        print("    by change: " + "  ".join(f"{n} {h.x.mean():+.1f} ({len(h)})" for n, h in (("dropped", g[g.p > g.s]), ("same", g[g.p == g.s]), ("rose", g[g.p < g.s]))))
        print("    without 2020 and 2025: " + "  ".join(f"{s:+d} {h.x.mean():+.1f}" for s, h in calm.groupby("s")))
        a, b = g[g.s >= 2].groupby("y").x.mean(), g[g.s <= 0].groupby("y").x.mean()
        q = (a - b).dropna()
        print(f"    +2/+3 ahead of 0 and under in {int((q > 0).sum())} of {len(q)} years")
    OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
