#!/usr/bin/env python3
"""edge_board_overlap.py — does a stock on two edge lists the same evening do better than one on a single list? (EDGE-BOARD, 2026-12-25)

Every signal of the 10-year replay, split by how many different lists its stock was on that evening. The two RS Top 30
entries count as one list, and so do the two leader-pullback ones, because they read the same thing. An ex-leader stays on
its list 20 sessions and a 3+ flag leader 40, as in the app; the others count for that evening.

Inputs   as scripts/edge_board_replay.py (LG_ROOT)
Rerun    python3 scripts/edge_board_overlap.py | tee knowledge/edge_board/overlap_out.txt      # about a minute on 4 cores
Limits   as the replay; every signal is counted (not one trade at a time), so neighbouring evenings overlap
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edge_board as eb  # noqa: E402
import edge_board_replay as er  # noqa: E402
import theme_radar as tr  # noqa: E402

LIST = {"em": "early leader", "st": "RS Top 30 box", "rc": "off the Top 30", "lhg": "leader pullback", "lh3": "leader pullback", "fl": "ex-leader"}
STAYS = {"fl": 20, "lhg": 40}
G: dict = {}


def trades(a) -> list:
    j, sigs = a
    S = eb.series(*(G["P"][k][:, j] for k in "ohlc"))
    out = []
    for e, t in sigs:
        for edge in (("st_u", "st_b") if e == "st" else (e,)):
            r = eb.trade(S, edge, t, G["end"])
            if "r" in r:
                out.append((edge, j, t, r["k"], r["r"], " + ".join(sorted(G["live"][(j, t)]))))
    return out


def main():
    P = er.load_panel()
    C = P["c"]
    cols, end = list(C.columns), len(C) - 1
    ind_of: dict = {}
    for g, ms in json.load(open(er.LG / "panel" / "industry_members.json"))["industries"].items():
        for m in ms:
            ind_of.setdefault(tr.yahoo_symbol(m), g)
    Cf = C.ffill(limit=5)
    rs, score, spy = tr.rs_rating(Cf), tr.rs_score(Cf), C["SPY"]
    top = er.top_lists(P, rs, score, ind_of, spy)
    sig = {"em": er.early(P, rs, ind_of, spy), "st": top["st"], "rc": top["rc"], **er.leader_pullbacks(P, rs, ind_of)}
    pos, ci = {d: i for i, d in enumerate(C.index)}, {t: j for j, t in enumerate(cols)}
    E = er.pq(er.LG / "next/edges/edge2_live_events.parquet")
    E = E[(E.trig == "ma200") & E.exl]
    sig["fl"] = [(pos[pd.Timestamp(d)], ci[t], "") for d, t in zip(E.date, E.ticker)]
    live, by = {}, {}
    for e, v in sig.items():
        for t, j, _ in v:
            by.setdefault(j, []).append((e, t))
            for u in range(t, min(end, t + STAYS.get(e, 0)) + 1):
                live.setdefault((j, u), set()).add(LIST[e])
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, end=end, live=live)
    with Pool(4) as pool:
        rows = [x for r in pool.imap_unordered(trades, sorted(by.items()), chunksize=16) for x in r]
    D = pd.DataFrame(rows, columns=["edge", "j", "t", "k", "r", "lists"]).drop_duplicates(["edge", "j", "k"])
    D["y"], D["two"] = [C.index[t].year for t in D.t], D.lists.str.contains(" + ", regex=False)
    print(f"{'edge':5s} {'one list':>16s} {'two or more':>16s}   by half (one / two)              years ahead   two without the best stock")
    for e, g in D.groupby("edge"):
        a, b = g[~g.two], g[g.two]
        half = "  ".join(f"{h}: {a.r[m(a)].mean():+.2f} / {b.r[m(b)].mean():+.2f}" for h, m in (("18-21", lambda x: x.y < 2022), ("22-26", lambda x: x.y >= 2022)))
        d = (b.groupby("y").r.mean() - a.groupby("y").r.mean()).dropna()
        best = b.groupby("j").r.sum().idxmax()
        print(f"{e:5s} {a.r.mean():+6.2f}R ({len(a):6d}) {b.r.mean():+6.2f}R ({len(b):5d})   {half}   {int((d > 0).sum())} of {len(d)}        {b.r[b.j != best].mean():+.2f}R without {cols[best]}")
    print("\nPairs with 50+ trades:")
    for (e, p), g in D[D.two].groupby(["edge", "lists"]):
        if len(g) >= 50:
            print(f"  {e:5s} {p:45s} {g.r.mean():+6.2f}R ({len(g)})")


if __name__ == "__main__":
    main()
