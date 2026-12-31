#!/usr/bin/env python3
"""analyze_turn_edges.py — do the gap trade's market reads sort the other Live edges too? (TURN-EDGES, 2026-12-30)

Every edge on Today's Live edges list, found by the replay's own finders (edge_board_replay.py) and traded by the board's own engine (edge_board.trade), one trade per stock and edge at a time,
on companies as they were ($1B+ that evening), in three periods. Then split by what was known the evening before the fill: the Nasdaq's six trend states (the "turn" = back over a 50-day that
still falls), its 4-15% zone, and whether the stock is calm (14-day ATR up to 4% of price).
Not run: rested legs (their finder needs the Lab's table) and industry take-offs (their list needs dated industry members).
Baseline  `any`: a stock no list traded that day (dropped in `report` when a list's signal or fill in it falls on the same day). Every $1B+, $20M+ a day stock over its 50-day whose ticker falls in a fixed 1-in-25 draw that evening, bought on the next break of its prior high as `cc` is.
Rerun    for w in pub early first; do EL=/tmp/el python3 scripts/analyze_turn_edges.py trades --window $w --out /tmp/te; done     (panel: knowledge/live-labels-2026-12.md § Rerun)
         python3 scripts/analyze_turn_edges.py report --out /tmp/te --save knowledge/turn_edges
Study    knowledge/turn-edges-2026-12.md
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dated_universe")]

ERAS = {"pub": ("2018-01-01", "2026-12-18"), "early": ("2008-01-02", "2017-12-31"), "first": ("2002-01-02", "2007-12-31")}
EDGES = ["st_u", "st_b", "em", "lhg", "lh3", "fl", "cc", "w30", "rc"]
TOP = ["st_u", "st_b", "rc"]       # the lists made from the RS Top 30
G: dict = {}


def market(q: pd.DataFrame) -> pd.DataFrame:
    """PURE. The Nasdaq (QQQ bars) at each close: six trend states that never overlap, the zone, over its 200-day. Same rules as gap_checks.py."""
    c = q["close"].dropna()
    a = {"21": c.ewm(span=21, adjust=False, min_periods=21).mean(), "50": c.rolling(50).mean(), "200": c.rolling(200).mean()}
    up = {"21": a["21"] > a["21"].shift(5), "50": a["50"] > a["50"].shift(10), "200": a["200"] > a["200"].shift(20)}
    full = (c > a["21"]) & (a["21"] > a["50"]) & (a["50"] > a["200"]) & up["21"] & up["50"] & up["200"]
    none = (c < a["21"]) & (a["21"] < a["50"]) & (a["50"] < a["200"]) & ~up["21"] & ~up["50"] & ~up["200"]
    over = c > a["50"]
    st = np.select([full, none, over & ~up["50"], ~over & ~up["50"], ~over & up["50"]], ["full up", "full down", "turn", "under falling", "under rising"], "over rising")
    below = (1 - c / c.rolling(252, min_periods=60).max()) * 100
    return pd.DataFrame({"state": st, "below": below, "zone": (below >= 4) & (below <= 15), "q200": c > a["200"]}, index=c.index)


def one_stock(a) -> list:
    """The trades of one stock: edge, signal session, fill session, R, sessions held, calm read at the close before the fill."""
    import edge_board as eb
    j, sigs = a
    S = eb.series(*(G["P"][k][:, j] for k in "ohlc"))
    out = []
    for edge, ts in sigs.items():
        rule = "cc" if edge == "any" else edge
        busy = -1
        for t in sorted(set(ts)):
            if t < busy:
                continue
            r = eb.trade(S, rule, t, G["end"])
            busy = max(t + 1, t + eb.EDGES[rule]["look"]) if "k" not in r else (r["x"] if r["x"] is not None else G["end"] + 1)
            if "k" in r:
                k = r["k"]
                out.append((edge, t, k, j, r["r"], len(r["marks"]) - 1, S["am"][k - 1] / S["c"][k - 1] * 100, (r["e"] - r["s"]) / S["am"][k - 1]))
    return out


def trades(window: str, out: Path) -> None:
    import patch
    P0 = patch.install("dated", window)
    import edge_board_replay as R
    import theme_radar as tr
    R.FIRST = R.EM_FIRST = ERAS[window][0]
    P = {k[0]: P0["F"][k] for k in ("open", "high", "low", "close", "volume")}
    C = P["c"]
    Cf = C.ffill(limit=5)
    rs, score = tr.rs_rating(Cf), tr.rs_score(Cf)
    spy = P0["ix"]["SPY"]["close"]
    T = R.top_lists(P, rs, score, P0["ind"], spy)
    sig = {"st_u": T["st"], "st_b": T["st"], "rc": T["rc"], "em": R.early(P, rs, P0["ind"], spy), **R.leader_pullbacks(P, rs, P0["ind"]),
           "fl": R.fallen_200(P, rs), "cc": R.broke_50(P, rs), "w30": R.back_30w(P, rs)}
    dv = (C * P["v"]).rolling(20, min_periods=20).mean()
    ok = (P0["uni"] & (dv >= 2e7) & (C > C.rolling(50).mean())).to_numpy()
    d0 = C.index.searchsorted(pd.Timestamp(ERAS[window][0]))
    sig["any"] = [(i, j, "") for i, j in zip(*np.nonzero(ok)) if i >= d0 and (i * 7 + j * 13) % 25 == 0]
    by: dict = {}
    for e, v in sig.items():
        for t, j, *_ in v:
            by.setdefault(j, {}).setdefault(e, []).append(t)
    print(window, C.shape, {k: len(v) for k, v in sig.items()}, flush=True)
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, end=len(C) - 1)
    with Pool(4) as pool:
        rows = [r for x in pool.imap(one_stock, sorted(by.items()), chunksize=16) for r in x]
    D = pd.DataFrame(rows, columns=["edge", "t", "k", "j", "r", "hold", "atr_pct", "stop_atr"])
    D["date"], D["sym"] = C.index[D.k], np.array(C.columns)[D.j]
    M = market(P0["ix"]["QQQ"]).reindex(C.index).ffill()
    for c in M:
        D[c] = M[c].to_numpy()[D.k - 1]          # the evening before the fill
    D = D[D.date <= ERAS[window][1]]
    out.mkdir(parents=True, exist_ok=True)
    D.to_pickle(out / f"trades_{window}.pkl")
    print(D.groupby("edge").r.agg(["size", "mean"]).round(3), flush=True)


def ev(r: pd.Series) -> dict:
    return {"n": len(r), "R": round(float(r.mean()), 4) if len(r) else None, "win": round(float((r > 0).mean()), 3) if len(r) else None, "aw": round(float(r[r > 0].mean()), 2) if (r > 0).any() else None}


def split(x: pd.DataFrame, on: np.ndarray) -> list:
    """[[R on, R off, n on, n off] for each period]."""
    out = []
    for w in ERAS:
        m = (x.w == w).to_numpy()
        a, b = x.r[m & on], x.r[m & ~on]
        out.append([*(round(float(v.mean()), 4) if len(v) else None for v in (a, b)), len(a), len(b)])
    return out


def report(out: Path, save: Path | None) -> dict:
    from analyze_gap_trend_width import luck
    A = pd.concat([pd.read_pickle(out / f"trades_{w}.pkl").assign(w=w) for w in ERAS], ignore_index=True)
    A["zone"], A["q200"] = A.zone.astype(bool), A.q200.astype(bool)
    E, base = A[A.edge != "any"].reset_index(drop=True), A[A.edge == "any"].reset_index(drop=True)
    listed = set(zip(E.w, E.j, E.t)) | set(zip(E.w, E.j, E.k))      # the same stock traded on a list with that signal or fill day: not a stock on no list
    base = base[[(w, j, t) not in listed and (w, j, k) not in listed for w, j, t, k in zip(base.w, base.j, base.t, base.k)]].reset_index(drop=True)
    A = pd.concat([E, base], ignore_index=True)
    top = E[E.edge.isin(TOP)].reset_index(drop=True)
    reads = {"zone": lambda x: x.zone, "turn": lambda x: x.state == "turn", "calm": lambda x: x.atr_pct <= 4, "over its 200-day": lambda x: x.q200,
             "full uptrend": lambda x: x.state == "full up", "full downtrend": lambda x: x.state == "full down"}
    on = {k: f(E).to_numpy() for k, f in reads.items()}
    R: dict = {"edges": {e: {w: ev(A.r[(A.edge == e) & (A.w == w)]) for w in ERAS} for e in [*EDGES, "any"]}, "pooled": {w: ev(E.r[E.w == w]) for w in ERAS}}
    R["split"] = {k: {**{e: split(A[A.edge == e], f(A[A.edge == e]).to_numpy()) for e in [*EDGES, "any"]}, "all": split(E, on[k]), "top30": split(top, f(top).to_numpy()), "others": split(E[~E.edge.isin(TOP)], on[k][~E.edge.isin(TOP).to_numpy()])} for k, f in reads.items()}
    R["ahead"] = {k: sum(v[e][i][0] > v[e][i][1] for e in EDGES for i in range(3)) for k, v in R["split"].items()}
    R["zone_by_200"] = {f"{'over' if q else 'under'} 200, {'in' if z else 'outside'}": {w: ev(E.r[(E.q200 == q) & (E.zone == z) & (E.w == w)]) for w in ERAS} for q in (True, False) for z in (True, False)}
    R["zone_by_200_any"] = {f"{'over' if q else 'under'} 200, {'in' if z else 'outside'}": {w: ev(base.r[(base.q200 == q) & (base.zone == z) & (base.w == w)]) for w in ERAS} for q in (True, False) for z in (True, False)}
    cut = lambda x: pd.cut(x.below, [-1, 1, 4, 8, 15, 25, 99], labels=["within 1%", "1-4%", "4-8%", "8-15%", "15-25%", "over 25%"])  # noqa: E731
    R["depth"] = {k: {str(b): {w: ev(x.r[(cut(x) == b) & (x.w == w)]) for w in ERAS} for b in cut(x).cat.categories} for k, x in (("lists", E), ("any", base))}
    R["zone_edges_moved"] = {f"{lo}-{hi}%": split(E, ((E.below >= lo) & (E.below <= hi)).to_numpy()) for lo, hi in ((3, 15), (4, 12), (4, 18), (5, 15), (6, 18), (2, 12))}
    R["calm_cut_moved_top30"] = {str(c): split(top, (top.atr_pct <= c).to_numpy()) for c in (3, 3.5, 4, 4.5, 5, 6)}
    R["top30_zone_calm"] = {f"{'in' if z else 'outside'}, {'calm' if c else 'bigger mover'}": {w: ev(top.r[(top.zone == z) & ((top.atr_pct <= 4) == c) & (top.w == w)]) for w in ERAS} for z in (True, False) for c in (True, False)}
    yr = lambda x, m: {int(y): [round(float(x.r[(x.date.dt.year == y) & m].mean()), 3) if ((x.date.dt.year == y) & m).any() else None, round(float(x.r[(x.date.dt.year == y) & ~m].mean()), 3)] for y in sorted(x.date.dt.year.unique())}  # noqa: E731
    R["zone_years"], R["calm_years_top30"] = yr(E, E.zone), yr(top, top.atr_pct <= 4)
    ex = E[E.date.dt.year != 2020]
    R["zone_less_2020"] = split(ex, ex.zone.to_numpy())[0]
    trim = {}
    for w in ERAS:
        z = E[E.w == w]
        g = [z[(z.zone == v) & ~z.sym.isin(z[z.zone == v].groupby("sym").r.sum().nlargest(10).index)].r.mean() for v in (True, False)]
        d = z.groupby("date").agg(r=("r", "mean"), zone=("zone", "first"))
        trim[w] = {"less each side's best 10 stocks": [round(float(x), 3) for x in g], "each evening counted once": [round(float(d.r[d.zone == v].mean()), 3) for v in (True, False)]}
    R["zone_checks"] = trim

    def sets(x):
        got = []
        for w in ERAS:
            z = x[x.w == w]
            q = (z.date.dt.year * 4 + z.date.dt.quarter).to_numpy()
            got.append((z.r.clip(-5, 30).to_numpy(), q - q.min(), np.column_stack([f(z).to_numpy(float) for f in reads.values()])))
        return got
    R["luck"] = {n: {k: {c: round(float(v), 4) for c, v in r.items()} for k, r in luck(sets(x)).set_axis(list(reads)).iterrows()} for n, x in (("lists", E), ("top30", top), ("any", base))}
    if save:
        save.mkdir(parents=True, exist_ok=True)
        (save / "results.json").write_text(json.dumps(R, indent=1) + "\n")
    return R


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["trades", "report"])
    ap.add_argument("--window", choices=list(ERAS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--save", type=Path)
    a = ap.parse_args()
    if a.mode == "trades":
        trades(a.window, a.out)
    else:
        R = report(a.out, a.save)
        for k in ("edges", "ahead", "zone_by_200", "zone_checks", "luck"):
            print(k, json.dumps(R[k]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
