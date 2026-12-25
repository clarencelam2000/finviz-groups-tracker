#!/usr/bin/env python3
"""position_health.py — what does the leader-health score say about a stock you already hold? (POSITIONS-HEALTH, 2026-12-25)

The score (leader_health.lh_score, -2 to +3) was built and tested on entries inside a leader's 15% pullback. Two questions
before it goes on the Positions cards:
  A. Inside a leader's 15% pullback, does tonight's level sort what comes next for a holder, and does a change since the
     last close add anything to the level?
  B. In an ordinary open trade (RS Top 30 breaks and undercuts, early-leader breaks) that is not in such a pullback, does it?

A holder's outcome: the return over the next 63 sessions minus SPY's, and a close over the old peak within 120 sessions (A);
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
                rows.append((j, int(F["dates"][u][:4]), s, prev, float(hit), x))
                prev = s
    return pd.DataFrame(rows, columns=["j", "y", "s", "p", "nh", "x"])


def open_trade_rows(P, rs, score, R, F, peers, ind_of) -> pd.DataFrame:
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
    cell = lambda g: {"n": len(g), "names": int(g.j.nunique()), "nh": round(float(g.nh.mean()), 2), "x": round(float(g.x.mean()), 1), "md": round(float(g.x.median()), 1)}  # noqa: E731
    out = {"version": "2026-12-25", "first": int(D.y.min()), "last": int(D.y.max()), "fwd": FWD, "nh": NH, "all": cell(D), "lv": {}}
    print("A. Inside a leader's 15% pullback\n score      n names  new high in 120   63 sessions vs SPY: mean  median    2018-21  2022-26")
    for s, g in D.groupby("s"):
        v = cell(g)
        out["lv"][str(s)] = {**v, **{k: cell(h) for k, h in (("dn", g[g.p > s]), ("eq", g[g.p == s]), ("up", g[g.p < s])) if len(h)}}
        print(f"  {s:+d} {v['n']:7d} {v['names']:5d}        {v['nh']:.2f}                    {v['x']:+6.1f}  {v['md']:+6.1f}     {g.x[g.y < 2022].mean():+6.1f}   {g.x[g.y >= 2022].mean():+6.1f}")
    hi, lo = D[D.s >= 2].groupby("y").x.mean(), D[D.s <= -1].groupby("y").x.mean()
    d = (hi - lo).dropna()
    out["years"] = [int((d > 0).sum()), len(d)]
    print("  +2/+3 minus -1/-2 by year:", ", ".join(f"{y} {v:+.1f}" for y, v in d.items()))
    print("\n  By the change since the last close (63 sessions vs SPY, new high in 120)\n score        just dropped              the same               just rose")
    for s, v in out["lv"].items():
        print(f"  {int(s):+d}   " + "   ".join(f"{v[k]['x']:+5.1f} {v[k]['nh']:.2f} ({v[k]['n']:6d})" if k in v else " " * 21 for k in ("dn", "eq", "up")))

    T = open_trade_rows(P, rs, score, R, F, peers, ind_of)
    print("\nB. In an open trade: average move from tonight's close to the trade's exit, %")
    for e, g in T.groupby("edge"):
        print(f"  {eb.EDGES[e]['name'] if e == 'em' else 'RS Top 30, every box: ' + ('break' if e == 'st_b' else 'undercut')}")
        print("    by score:  " + "  ".join(f"{s:+d} {h.x.mean():+.1f} ({len(h)})" for s, h in g.groupby("s")))
        print("    by change: " + "  ".join(f"{n} {h.x.mean():+.1f} ({len(h)})" for n, h in (("dropped", g[g.p > g.s]), ("same", g[g.p == g.s]), ("rose", g[g.p < g.s]))))
        a, b = g[g.s >= 2].groupby("y").x.mean(), g[g.s <= 0].groupby("y").x.mean()
        q = (a - b).dropna()
        print(f"    +2/+3 ahead of 0 and under in {int((q > 0).sum())} of {len(q)} years")
    OUT.write_text(json.dumps(out, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
