#!/usr/bin/env python3
"""analyze_close_names.py — do the stocks the app calls "close" turn on, and is it worth knowing early? (SIGNAL-NEAR-STUDY, 2026-12-31). Method and cut-offs OURS.

The app's SIGNALS list (docs/index.html) calls a stock close when it misses one condition by a small margin (SIG_NEAR, a guess). For seven edges this rebuilds that reading every evening on
companies as they were ($1B+ that evening), with the edges found by the replay's own finders (edge_board_replay.py) and traded by the board's engine (edge_board.trade). It asks:
  1. how often a close stock turns on within 1 / 3 / 5 / 10 / 20 sessions, beside the evening's other stocks, by distance (turn)
  2. whether signals that were close first pay the same as signals out of nowhere (own)
  3. whether buying the close stock early pays: one plain trade for all groups (early): over the prior day's high within 5 sessions, stop at the day before's low, a day that touches both counts as
     stopped, out on the first close under the 50-day once a close has been over it (many close stocks are still under theirs)
Edges  box (RS Top 30 best boxes), rc (off-list reclaims), em (early leaders), lh (leader pullback at health +3 or 3+ green flags), fl (ex-leader over its 200-day), cc (broke a resisting 50-day),
       w30 (back over the 30-week; read on week-ending evenings).
Not run  gap trade (its close reading needs 30 ETFs' bars), sales growers, rested legs (Lab table), the leader checklist; the "half won back" part of the leader pullback; the app shows only the 40
       ex-leaders nearest their 200-day, here all within 10%.
Timing   every reading is the evening's close; the plain trade fills on a later day.
Rerun    for w in pub early first; do EL=/tmp/el python3 scripts/analyze_close_names.py run --window $w --out /tmp/cn; done     (panel: knowledge/live-labels-2026-12.md § Rerun)
         python3 scripts/analyze_close_names.py report --out /tmp/cn --save knowledge/close_names
Study    knowledge/close-names-2026-12.md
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
EDGES = ["box", "rc", "em", "lh", "fl", "cc", "w30"]
WITHIN = (1, 3, 5, 10, 20)       # sessions a close stock gets to turn on
FRESH = 10                       # a close spell starts when the stock wasn't close (or on) for this many evenings
# Distance bins per close kind: the app's cut-off (SIG_NEAR) is one of the edges, so a tighter or looser one can be read off.
BINS = {"rc gap": (-9, .25, .5, 1, 2, 9), "fl 200-day": (0, 1, 2, 3, 5, 10), "cc 50-day": (0, .25, .5, 1, 1.5, 2), "w30 under": (0, 1, 2, 3, 5, 10), "box corr": (0, .025, .05, .1, .2),
        "box ext": (0, .25, .5, 1, 2), "lh drop": (0, 1, 2, 3, 5)}
G: dict = {}


def first_on(on: np.ndarray, t: np.ndarray, j: np.ndarray, end: int) -> np.ndarray:
    """PURE. Sessions from evening t to the next evening stock j is on (inf = never by `end`). on = sessions x stocks, bool."""
    nxt = np.full((len(on) + 1, on.shape[1]), np.inf)
    for i in range(min(end, len(on) - 1), -1, -1):
        nxt[i] = np.where(on[i], i, nxt[i + 1])
    return nxt[t + 1, j] - t


def starts(t: np.ndarray, j: np.ndarray, on: np.ndarray, gap: int = FRESH) -> np.ndarray:
    """PURE. Which close evenings open a spell: the stock was neither close nor on in the `gap` evenings before."""
    seen = on.copy()
    seen[t, j] = True
    c = np.vstack([np.zeros((1, seen.shape[1]), int), np.cumsum(seen, axis=0)])
    return c[t, j] - c[np.maximum(t - gap, 0), j] == 0


def box_miss(place, top: bool, corr, drug: bool, ext: float) -> tuple[str, float] | None:
    """PURE. The app's reading of a Top 30 stock off the best boxes: (the one condition it misses, by how much) when only one is missed. No cut-off here."""
    if place is None or corr is None:
        return None
    need = .2 if top else .5
    linked = corr >= .5 or (top and (corr >= .2 or drug))
    miss = [("place", place - 1.)] * (place > 1) + [("corr", need - corr)] * (not linked) + [("ext", ext - 4)] * (not ext <= 4)
    return miss[0] if len(miss) == 1 else None


def bars_reads(a) -> list:
    """One stock's close evenings for cc, w30 and fl: (kind, session, distance)."""
    import char_read as cr
    import leader_edges as le
    j, first = a
    P, out = G["P"], []
    c0 = P["c"][:, j]
    ok = np.nonzero(np.isfinite(c0))[0]
    if len(ok) < 260:
        return []
    c, r, dv = c0[ok], G["rs"][ok, j], G["dv20"][ok, j]
    h, l = (np.where(np.isfinite(P[k][ok, j]), P[k][ok, j], c) for k in "hl")
    gate = (c >= cr.MIN_PX) & (dv >= cr.MIN_DV_M)
    L, tr = cr.lines(h, l, c), []
    cr.read(h, l, c, L["s50"], L["atr"], None, tr)
    with np.errstate(all="ignore"):
        off = (c - L["s50"]) / L["atr"]
    held = np.array([x[0] for x in tr])
    out += [("cc 50-day", j, int(ok[i]), float(-off[i])) for i in np.nonzero((held <= -cr.MIN_HELD) & (off < 0) & (off >= -2) & (r >= cr.BROKE_RS) & gate)[0] if ok[i] >= first]
    w = cr.weekly(pd.DataFrame({"high": h, "low": l, "close": c}, index=G["idx"][ok]))
    wc, line, last = w["close"].to_numpy(), w["close"].rolling(cr.WEEK_MA).mean().to_numpy(), w["last"].to_numpy(int)
    for k in range(cr.WEEK_MIN - 1, len(w)):
        i = last[k]
        if ok[i] < first or not (r[i] >= cr.WEEK_RS and gate[i]):
            continue
        d = (1 - wc[k] / line[k]) * 100
        if d > 0:
            if d <= 10:
                out.append(("w30 under", j, int(ok[i]), float(d)))
        elif wc[k - 1] < line[k - 1]:
            out.append(("w30 one week", j, int(ok[i]), 0.))
    A = le.fl_arrays(c, P["v"][ok, j])
    with np.errstate(all="ignore"):
        cand = np.nonzero(A["liq"] & (c <= A["s200"]) & (c >= .9 * A["s200"]))[0]
    for i in cand:
        if ok[i] >= first and le.fl_signal(c[:i + 1], None, r[:i + 1], A)["armed"]:
            out.append(("fl 200-day", j, int(ok[i]), float((A["s200"][i] / c[i] - 1) * 100)))
    return out


def plain_trade(S: dict, t: int, end: int) -> tuple | None:
    """PURE. The one trade every group gets → (fill session, exit session, R) or None: over the prior high within 5 sessions, stop the day before's low (a day touching both = stopped),
    out on the first close under the 50-day once a close has been over it."""
    import edge_board as eb
    rule = eb.EDGES["cc"]
    f = eb.find_fill(S, rule, t, end)
    if f is None:
        return None
    k = f[0]
    over = np.nonzero(S["c"][k:] >= S["s50"][k:])[0]
    s50 = S["s50"].copy()
    s50[:k + (int(over[0]) if len(over) else len(s50))] = np.nan
    marks, x, _ = eb.walk({**S, "s50": s50}, rule, *f, end)
    return k, end + 1 if x is None else x, marks[-1]


def one_stock(a) -> list:
    """Trades of one stock, one at a time per group: (group, signal session, fill session, stock, R, engine)."""
    import edge_board as eb
    j, own, plain = a
    S, end, out = eb.series(*(G["P"][k][:, j] for k in "ohlc")), G["end"], []
    for e, ts in own.items():
        busy = -1
        for t in sorted(set(ts)):
            if t < busy:
                continue
            r = eb.trade(S, e, t, end)
            busy = max(t + 1, t + eb.EDGES[e]["look"]) if "k" not in r else (r["x"] if r["x"] is not None else end + 1)
            if "k" in r:
                out.append((e, t, r["k"], j, r["r"], "own", (r["e"] - r["s"]) / S["aw"][t]))
    for g, ts in plain.items():
        busy = -1
        for t in sorted(set(ts)):
            if t < busy:
                continue
            r = plain_trade(S, t, end)
            busy = t + 5 if r is None else r[1]
            if r:
                out.append((g, t, r[0], j, r[2], "plain", np.nan))
    return out


def run(window: str, out: Path) -> None:
    import patch
    P0 = patch.install("dated", window)
    import edge_board as eb
    import edge_board_replay as R
    import leader_health as lh
    import theme_radar as tr
    R.FIRST = R.EM_FIRST = ERAS[window][0]
    P = {k[0]: P0["F"][k] for k in ("open", "high", "low", "close", "volume")}
    C, cols, idx = P["c"], list(P["c"].columns), P["c"].index
    Cf = C.ffill(limit=5)
    rs, score, spy = tr.rs_rating(Cf), tr.rs_score(Cf), P0["ix"]["SPY"]["close"]
    d0, end = int(idx.searchsorted(pd.Timestamp(ERAS[window][0]))), len(C) - 1
    sig = R.top_lists(P, rs, score, P0["ind"], spy)
    # every Top 30 row with its place, link and distance: the same finder with its box test opened up
    real = tr.stack_cell, eb.MAP_BOXES, tr.RL_EXT_MAX_ATR
    tr.stack_cell = lambda place, top, corr, drug: (json.dumps([place, bool(top), corr, bool(drug)]), "")
    eb.MAP_BOXES, tr.RL_EXT_MAX_ATR = type("All", (), {"__contains__": lambda s, x: True})(), 1e9
    rows = R.top_lists(P, rs, score, P0["ind"], spy)["st"]
    tr.stack_cell, eb.MAP_BOXES, tr.RL_EXT_MAX_ATR = real
    c, s50, h, l = Cf.to_numpy(), C.rolling(50, min_periods=50).mean().to_numpy(), P["h"], P["l"]
    pc = C.shift(1)
    am = pd.DataFrame(np.fmax(np.fmax((h - l).to_numpy(), (h - pc).abs().to_numpy()), (l - pc).abs().to_numpy())).rolling(14, min_periods=14).mean().to_numpy()
    ext = (C.to_numpy() - s50) / am
    near: list = []
    listed = np.zeros(C.shape, bool)
    for t, j, enc in rows:
        listed[t, j] = True
        m = box_miss(*json.loads(enc[:-1]), ext[t, j])
        if m:
            near.append(("box " + m[0], j, t, float(m[1])))
    # off-list and still under the 9 or 21EMA (theme_radar.reclaims' watch)
    dv20 = (C * P["v"]).rolling(tr.DOLLAR_VOL_WINDOW, min_periods=tr.DOLLAR_VOL_WINDOW).mean().to_numpy() / 1e6
    was = pd.DataFrame(listed).rolling(tr.RC_LIST_SESSIONS - 1, min_periods=1).max().shift(1).fillna(0).to_numpy() > 0
    gap = np.full(C.shape, np.inf)
    Fa = C.ffill().to_numpy()
    for n in (9, 21):
        e = pd.DataFrame(Fa).ewm(span=n, adjust=False).mean().to_numpy()
        un, run_ = Fa < e, np.zeros(C.shape[1])
        for i in range(len(C)):
            run_ = np.where(un[i], run_ + 1, 0)
            hit = (run_ >= 1) & (run_ <= tr.RC_MAX_UNDER)
            gap[i] = np.where(hit, np.fmin(gap[i], (e[i] - Fa[i]) / am[i]), gap[i])
    w = was & ~listed & (dv20 >= tr.MOM_RANK_MIN_DOLLAR_VOL_M) & (ext <= tr.RL_EXT_MAX_ATR) & np.isfinite(gap) & np.isfinite(C.to_numpy())
    near += [("rc gap", int(j), int(t), float(gap[t, j])) for t, j in zip(*np.nonzero(w)) if t >= d0]
    pts, eb.EM_POINTS = eb.EM_POINTS, 4
    em = R.early(P, rs, P0["ind"], spy)
    eb.EM_POINTS = pts
    near += [("em 4 points", j, t, 1.) for t, j, g in em if int(g) == 4]
    # leader pullbacks: score 2 while listed, and leaders 10-15% under their high (the list starts at 15%)
    Fr, RA = lh.frames(P["c"], P["h"], P["l"], P["v"], P["o"]), rs.to_numpy(float)
    peers, on_lh = lh.peers_of(Fr["cols"], P0["ind"]), {"lhg": [], "lh3": []}
    lh_listed, lh_wait = np.zeros(C.shape, bool), np.zeros(C.shape, bool)      # on the app's pullback list; 3+ flags with their entry still to come (the app calls that on)
    H_, L_ = h.to_numpy(), l.to_numpy()
    for j, evs in lh.all_breaks(Fr, RA).items():
        for ev in evs:
            t, pk = ev[0], ev[3]
            if t < 260 or t < d0:
                continue
            _, i = lh._status(Fr, j, t, pk, end)
            lh_listed[t:i if i is not None else end + 1, j] = True
            if lh.flags_at(Fr, RA, t, j, peers)["n"] >= eb.LHG_MIN:
                on_lh["lhg"].append((t, j))
                stop = min(i if i is not None else end + 1, t + eb.EDGES["lhg"]["look"], end + 1)
                k = next((k for k in range(t + 1, stop) if L_[k, j] < L_[k - 1, j] <= H_[k, j]), stop)      # the dip entry's day
                lh_wait[t:k, j] = True
            for u in range(t, i if i is not None else end + 1):
                s = lh.lh_score(Fr, RA, u, j, peers)["sc"]
                if s == 3:
                    on_lh["lh3"].append((u, j))
                elif s == 2:
                    near.append(("lh score 2", j, u, 1.))
    with np.errstate(all="ignore"):
        drop = (1 - c / C.rolling(252, min_periods=200).max().to_numpy()) * 100
        lead = (RA >= 90) & (drop >= 10) & (drop < 15) & (dv20 >= 20) & ~lh_listed
    near += [("lh drop", int(j), int(t), float(15 - drop[t, j])) for t, j in zip(*np.nonzero(lead)) if t >= d0]
    G.update(P={k: P[k].to_numpy(float) for k in "ohlcv"}, rs=RA, dv20=dv20, idx=idx, end=end)
    with Pool(4) as pool:
        near += [x for r in pool.imap_unordered(bars_reads, [(j, d0) for j in range(len(cols))], chunksize=20) for x in r]
    fire = {"box": [(t, j) for t, j, _ in sig["st"]], "rc": [(t, j) for t, j, _ in sig["rc"]], "em": [(t, j) for t, j, g in em if int(g) >= pts], "lh": on_lh["lhg"] + on_lh["lh3"],
            "fl": [x[:2] for x in R.fallen_200(P, rs)], "cc": [x[:2] for x in R.broke_50(P, rs)], "w30": [x[:2] for x in R.back_30w(P, rs)]}
    own = {"st_u": fire["box"], "st_b": fire["box"], "rc": fire["rc"], "em": fire["em"], **on_lh, "fl": fire["fl"], "cc": fire["cc"], "w30": fire["w30"]}
    N = pd.DataFrame(near, columns=["kind", "j", "t", "dist"])
    N["edge"] = N.kind.str.split().str[0]
    live = P0["uni"].to_numpy() & (dv20 >= 20) & np.isfinite(C.to_numpy())
    base, keep = {}, []
    ONM: dict = {}
    for e in EDGES:
        on = np.zeros(C.shape, bool)
        if fire[e]:
            on[tuple(np.array(fire[e]).T)] = True
        if e == "lh":
            on |= lh_wait
        ONM[e] = on
        d = N[N.edge == e].copy()
        d = d[~on[d.t, d.j]]
        d["to"] = first_on(on, d.t.to_numpy(), d.j.to_numpy(), end)
        # one row per stock and evening for the start of a spell (two kinds can hold at once)
        d["start"] = False
        for _, g in d.groupby("kind"):
            d.loc[g.index, "start"] = starts(g.t.to_numpy(), g.j.to_numpy(), on)
        keep.append(d)
        m = live & ~on
        m[d.t, d.j] = False
        m[:d0] = False
        if e == "w30":
            wk = np.zeros(len(C), bool)
            wk[np.unique(d.t)] = True
            m &= wk[:, None]
        tt, jj = np.nonzero(m)
        to = first_on(on, tt, jj, end)
        base[e] = {"n": len(tt), **{str(n): float((to[tt <= end - n] <= n).mean()) for n in WITHIN}}
    N = pd.concat(keep, ignore_index=True)
    # groups for the plain trade: close stocks (each kind's app cut-off), the edge's own signals, and a fixed 1-in-25 draw of all liquid stocks
    plain: dict = {}
    N["app"] = in_app(N)
    for e in EDGES:
        d = N[(N.edge == e) & N.app]
        for t, j in zip(d.t, d.j):
            plain.setdefault(j, {}).setdefault("close " + e, []).append(int(t))
        for t, j in fire[e]:
            plain.setdefault(j, {}).setdefault("on " + e, []).append(int(t))
    for t, j in zip(*np.nonzero(live)):
        if t >= d0 and (t * 7 + j * 13) % 25 == 0:
            plain.setdefault(int(j), {}).setdefault("any", []).append(int(t))
    ob: dict = {}
    for e, v in own.items():
        for t, j in v:
            ob.setdefault(int(j), {}).setdefault(e, []).append(int(t))
    with Pool(4) as pool:
        rows = [r for x in pool.imap_unordered(one_stock, [(j, ob.get(j, {}), plain.get(j, {})) for j in sorted(set(ob) | set(plain))], chunksize=16) for r in x]
    T = pd.DataFrame(rows, columns=["group", "t", "k", "j", "r", "engine", "stop"])
    # what was the stock in the FRESH evenings before the signal?
    edge_of = {"st_u": "box", "st_b": "box", "lhg": "lh", "lh3": "lh"}
    T["edge"] = [edge_of.get(g, g.split()[-1]) for g in T.group]
    T["before"] = "again"       # on in the FRESH evenings before too; else newly on, from close or from nowhere
    for e in EDGES:
        m = np.zeros(C.shape, bool)
        d = N[(N.edge == e) & N.app]
        m[d.t, d.j] = True
        cs = np.vstack([np.zeros((1, m.shape[1]), int), np.cumsum(m, axis=0)])
        q = (T.edge == e) & (T.engine == "own")
        tt, jj = T.t[q].to_numpy(), T.j[q].to_numpy()
        was_c = cs[tt, jj] - cs[np.maximum(tt - FRESH, 0), jj] > 0
        so = np.vstack([np.zeros((1, m.shape[1]), int), np.cumsum(ONM[e], axis=0)])
        new = so[tt, jj] - so[np.maximum(tt - FRESH, 0), jj] == 0
        T.loc[q, "before"] = np.where(~new, "again", np.where(was_c, "close", "nowhere"))
    q = T.group.str.startswith("close ")
    for e in EDGES:         # did the close stock turn on before the plain trade was filled, or within 10 sessions of the evening?
        s = q & (T.edge == e)
        T.loc[s, "to"] = first_on(ONM[e], T.t[s].to_numpy(), T.j[s].to_numpy(), end)
    cap = caps(idx, cols, C.to_numpy())
    # is it getting nearer? the distance now against the evening before (weekly for the 30-week kinds, so not read there)
    prev = N[["kind", "j", "t", "dist"]].assign(t=N.t + 1).rename(columns={"dist": "was"})
    N = N.merge(prev, on=["kind", "j", "t"], how="left")
    N["nearer"] = np.where(N.was.isna(), None, N.dist < N.was)
    qqq = P0["ix"]["QQQ"]["close"]
    below = ((1 - qqq / qqq.rolling(252, min_periods=60).max()) * 100).reindex(idx).ffill().to_numpy()
    for D in (N, T):
        D["cap"] = cap[D.t, D.j]
        D["date"], D["zone"] = idx[D.t], (below[D.t] >= 4) & (below[D.t] <= 15)
    last = pd.Timestamp(ERAS[window][1])
    out.mkdir(parents=True, exist_ok=True)
    pd.to_pickle({"near": N[N.date <= last], "trades": T[T.date <= last], "base": base, "end": end, "sessions": end - d0 + 1, "on": {e: len(set(v)) for e, v in fire.items()}}, out / f"{window}.pkl")
    print(window, C.shape, {e: len(set(v)) for e, v in fire.items()}, N.kind.value_counts().to_dict(), flush=True)
    print(T.groupby("group").r.agg(["size", "mean"]).round(3).to_string(), flush=True)


def caps(idx: pd.DatetimeIndex, cols: list, c: np.ndarray) -> np.ndarray:
    """Market cap in $B that evening (dated shares x price; NaN without a share count)."""
    import os
    el = Path(os.environ.get("EL", "/tmp/el"))
    m = pd.read_pickle(el / "wide_meta.pkl")
    at = {n: k for k, n in enumerate(m["names"])}
    rows, js = pd.DatetimeIndex(m["dates"]).get_indexer(idx), [at.get(x, -1) for x in cols]
    s = np.load(el / "wide_SHR.npy", mmap_mode="r")[rows][:, js]
    return np.where(np.array(js) >= 0, s, np.nan) * c / 1e9


def in_app(N: pd.DataFrame) -> pd.Series:
    """PURE. The rows inside the app's own cut-offs (SIG_NEAR, and its lists)."""
    lim = {"box place": 1, "box corr": .1, "box ext": 1, "cc 50-day": 1, "w30 under": 5}
    return N.dist <= N.kind.map(lim).fillna(np.inf)


def ev(r: pd.Series) -> dict:
    """PURE. Trades, average R, win rate, average win and loss, 10R+ trades, and R with the best and worst 3 out."""
    r = r.sort_values()
    return {"n": len(r), "R": round(float(r.mean()), 3) if len(r) else None, "win": round(float((r > 0).mean() * 100), 1) if len(r) else None,
            "avg_win": round(float(r[r > 0].mean()), 2) if (r > 0).any() else None, "avg_loss": round(float(r[r <= 0].mean()), 2) if (r <= 0).any() else None,
            "r10": int((r >= 10).sum()), "trim3": round(float(r[3:-3].mean()), 3) if len(r) > 20 else None}


def turn(d: pd.DataFrame, end: int) -> dict:
    """PURE. Share of evenings that turned on within each of WITHIN sessions; an evening too near the data's end for a window isn't counted in it."""
    return {"n": len(d), **{str(n): round(float((d.to[d.t <= end - n] <= n).mean()), 4) if (d.t <= end - n).any() else None for n in WITHIN}}


def same_distance(d: pd.DataFrame, end: int, bins: tuple) -> list | None:
    """PURE. [nearer, not nearer]: share on within 5 sessions, compared inside each distance bin and averaged by the bins' sizes (so distance itself is taken out)."""
    d = d[d.nearer.notna() & (d.t <= end - 5)]
    g = pd.DataFrame({"b": pd.cut(d.dist, bins), "nr": d.nearer.astype(bool), "y": d.to <= 5}).groupby(["b", "nr"], observed=True).y.agg(["mean", "size"]).unstack().dropna()
    if not len(g):
        return None
    w = g["size"].sum(axis=1)
    return [round(float((g["mean"][k] * w).sum() / w.sum()), 4) for k in (True, False)]


def still_on(own: pd.DataFrame, least: int = 10) -> dict:
    """PURE. Signals of a stock on already against fresh ones (from close or from nowhere) of the same edge, both with `least`+ trades: [edges ahead, edges], and the gap in R weighted by the still-on trades."""
    g = own.assign(a=own.before == "again").groupby(["group", "a"]).r.agg(["mean", "size"]).unstack().dropna()
    g = g[(g["size"] >= least).all(axis=1)]
    gap, n = g["mean"][True] - g["mean"][False], g["size"][True]
    return {"ahead": [int((gap > 0).sum()), len(g)], "gap": round(float((gap * n).sum() / n.sum()), 3) if len(g) else None}


def pooled_odds(res: dict) -> dict:
    """PURE. The app's table: per close kind and distance bin, the share on within 5 and 10 sessions over every era (evenings added up), and the lowest and highest era."""
    out: dict = {}
    for o in res.values():
        for k, bins in o["dist"].items():
            for b, v in bins.items():
                out.setdefault(k, {}).setdefault(b, []).append(v)
    return {k: {b: {"n": sum(x["n"] for x in v), **{w: round(sum(x["n"] * (x[w] or 0) for x in v) / sum(x["n"] for x in v), 3) for w in ("5", "10")},
                    "eras": [round(x["10" if k.startswith("w30") else "5"] or 0, 3) for x in v]} for b, v in bins.items()} for k, bins in out.items()}


def report(out: Path, save: Path) -> None:
    res = {}
    for w in ERAS:
        f = out / f"{w}.pkl"
        if not f.exists():
            continue
        X = pd.read_pickle(f)
        N, T, end = X["near"], X["trades"], X["end"]
        o = res[w] = {"sessions": X["sessions"], "on": X["on"], "base": {e: {k: round(v, 5) for k, v in b.items()} for e, b in X["base"].items()}, "turn": {}, "dist": {}, "own": {}, "plain": {}, "years": {}}
        A = N[N.app]
        for e in EDGES:
            d = A[A.edge == e].drop_duplicates(["t", "j"])
            o["turn"][e] = {"evenings": turn(d, end), "starts": turn(d[d.start], end), "zone": turn(d[d.zone], end), "out": turn(d[~d.zone], end), "nearer": turn(d[d.nearer == True], end), "not nearer": turn(d[d.nearer == False], end),  # noqa: E712
                            "cap": {f"${b}B+": turn(d[d.cap >= b], end) for b in (5, 10)}, "a_night": round(len(d) / X["sessions"], 1),
                            "new_a_night": round(float(d.start.sum()) / X["sessions"], 2)}
            o["years"][e] = {int(y): turn(g, end)["5"] for y, g in d.groupby(d.date.dt.year)}
        for k, d in N.groupby("kind"):
            if k in BINS:
                b = pd.cut(d.dist, BINS[k])
                o["dist"][k] = {f"{i.left:g}-{i.right:g}": turn(g, end) for i, g in d.groupby(b, observed=True)}
            else:
                o["dist"][k] = {str(v): turn(g, end) for v, g in d.groupby(d.dist.round().clip(upper=5))}
        own = T[T.engine == "own"]
        for g, d in own.groupby("group"):
            o["own"][g] = {**{k: ev(d.r[d.before == k]) for k in ("close", "nowhere", "again")}, "zone": {k: ev(d.r[(d.before == k) & d.zone]) for k in ("close", "nowhere", "again")},
                           "stop 0.1+ ATR": {k: ev(d.r[(d.before == k) & (d.stop >= .1)]) for k in ("close", "nowhere", "again")},
                           "cap": {f"${b}B+": {k: ev(d.r[(d.before == k) & (d.cap >= b)]) for k in ("close", "nowhere", "again")} for b in (5, 10)}}
        o["pooled"] = {k: {z: ev(own.r[(own.before == k) & m]) for z, m in (("all", own.zone | True), ("zone", own.zone), ("out", ~own.zone))} for k in ("close", "nowhere", "again")}
        o["still on"] = still_on(own)
        o["same distance"] = {k: same_distance(N[N.kind == k], end, BINS[k]) for k in BINS if not k.startswith(("w30", "lh"))}
        pl = T[T.engine == "plain"]
        for g, d in pl.groupby("group"):
            o["plain"][g] = {"all": ev(d.r), "zone": ev(d.r[d.zone]), "out": ev(d.r[~d.zone])}
            if g.startswith("close "):
                before = d.t + d.to < d.k      # known the evening before the fill (the fill day's own close comes after it)
                o["plain"][g] |= {"on before the fill": ev(d.r[before]), "not on yet": ev(d.r[~before]), "years ahead of any": None}
                y = pl[pl.group.isin([g, "any"])].groupby([pl.date.dt.year, "group"]).r.mean().unstack().dropna()
                o["plain"][g]["years ahead of any"] = f"{int((y[g] > y['any']).sum())} of {len(y)}"
    res_all, odds = res, pooled_odds(res)
    save.mkdir(parents=True, exist_ok=True)
    (save / "results.json").write_text(json.dumps({**res_all, "odds": odds}, indent=1))
    for w, o in res.items():
        print(f"\n== {w} ({o['sessions']} sessions)\nturned on within          1     3     5    10    20   (others in 5)  a night / new")
        for e, d in o["turn"].items():
            for k in ("evenings", "starts"):
                print(f"{e:4s} {k:9s} {d[k]['n']:7d}", *(f"{(d[k][str(n)] or 0) * 100:5.1f}" for n in WITHIN), f"  ({o['base'][e]['5'] * 100:.2f})  {d['a_night']} / {d['new_a_night']}")
        for k, d in o["dist"].items():
            print(k, {b: (v["n"], round((v["5"] or 0) * 100, 1), round((v["10"] or 0) * 100, 1)) for b, v in d.items()})
        for e, d in o["turn"].items():
            print(e, "within 5:", {k: (d[k]["n"], round((d[k]["5"] or 0) * 100, 1)) for k in ("zone", "out", "nearer", "not nearer")}, {k: round((v["5"] or 0) * 100, 1) for k, v in d["cap"].items()},
                  "years", [round((v or 0) * 100) for v in o["years"][e].values()])
        print("own trade: newly on from close | newly on from nowhere | was on already")
        for g, d in o["own"].items():
            print(f"{g:5s}", *(f"{d[k]['n']:6d} {d[k]['R']}R" for k in ("close", "nowhere", "again")), {b: [v["R"] for v in d[x].values()] for b, x in (("zone", "zone"), ("stop.1", "stop 0.1+ ATR"))},
                  {b: [(x["n"], x["R"]) for x in v.values()] for b, v in d["cap"].items()})
        print("all edges together:", {k: {z: (x["n"], x["R"]) for z, x in v.items()} for k, v in o["pooled"].items()}, "\nstill on vs fresh, same edge:", o["still on"], "\nnearer / not, same distance:", o["same distance"])
        print("plain trade: all | on before the fill | not on yet | years ahead of any")
        for g, d in o["plain"].items():
            print(f"{g:10s}", f"{d['all']['n']:6d} {d['all']['R']}R win {d['all']['win']}", "" if "not on yet" not in d else f"| {d['on before the fill']['n']} {d['on before the fill']['R']} | {d['not on yet']['n']} {d['not on yet']['R']} | {d['years ahead of any']}")
    print("\nodds, all eras")
    for k, v in odds.items():
        print(k, {b: (x["n"], x["5"], x["10"], x["eras"]) for b, x in v.items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("run", "report"))
    ap.add_argument("--window", choices=list(ERAS), default="pub")
    ap.add_argument("--out", type=Path, default=Path("/tmp/cn"))
    ap.add_argument("--save", type=Path, default=ROOT / "knowledge" / "close_names")
    a = ap.parse_args()
    run(a.window, a.out) if a.mode == "run" else report(a.out, a.save)
