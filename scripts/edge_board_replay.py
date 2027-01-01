#!/usr/bin/env python3
"""edge_board_replay.py — the edge board's rules run over ten years, as the live record's yardstick (EDGE-BOARD, 2026-12-25).

The studies' published R and the live log aren't like for like: studies sampled some lists weekly, counted overlapping
trades, and averaged finished trades only, while a young live record is mostly open trades and quick stop-outs. This runs
edge_board.trade(), the function that scores the live log, on every signal day of the leader study's price panel with the
live rule of one trade per name and edge at a time. It also replays the live record itself: started fresh on an evening in
the past, scored W sessions later, for every fifth evening and each length in edge_board.WINDOWS. The spread of those records
is the scoreboard's usual range, so trades that cluster in the same weeks widen it as they widen the live one.

Inputs   the leader studies' folder (LG_ROOT, default /mnt/project-files/leader-greens): panel/{o,h,l,c,v}.parquet (daily Yahoo
         bars, today's radar members, 2016-12-19 to 2026-12-18), (ex-leader triggers come from the bars since 2026-12-29),
         next/edges/edge3_takeoff_members.parquet (industry take-offs); data/research/lab_trades.json (rested legs)
Rerun    python3 scripts/edge_board_replay.py            # under a minute on 4 cores, needs polars (or pandas + pyarrow)
         python3 scripts/edge_board_replay.py --only cc,w30 DIR   # just these edges (cc, w30, fl, gp), from saved 10-year charts; keeps the rest
         EL=/tmp/el python3 scripts/edge_board_replay.py --dated-gaps    # the gap edge on companies as they were (panel: scripts/analyze_live_labels.py)
         EL=/tmp/el python3 scripts/edge_board_replay.py --dated         # EVERY edge on companies as they were, about 70 seconds: this is the committed file since 2026-12-31 (YARDSTICK-DATED);
                                                                         # any other mode puts today's companies back for the edges it touches
Check    the last block printed: the same trades without the one-at-a-time rule against each study's own R
Limits   without --dated, today's member lists; with it, most companies delisted before mid-2024 are still missing; the early-leader cuts were fitted on 2018-25, so that edge's
         replay is in-sample; without --dated, rested legs come from the Lab's table (Top 20 by RS, stop within 1 ATR)
Writes   knowledge/edge_board/backtest.json
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import char_read as cr  # noqa: E402
import edge_board as eb  # noqa: E402
from analyze_fallen_strict import events  # noqa: E402
import leader_edges as le  # noqa: E402
import leader_health as lh  # noqa: E402
import theme_radar as tr  # noqa: E402

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = eb.BACKTEST_JSON
FIRST = "2018-01-01"        # signals counted from here (a year of prices before it for RS)
EM_FIRST = "2020-01-01"     # early leaders: the study's walk-forward years
STEP = 5                    # sessions between two record starts
MIN_N = 5                   # a past record needs this many trades to count toward the range
G: dict = {}


def pq(p: Path) -> pd.DataFrame:
    """A parquet file as a DataFrame, with polars when pyarrow isn't there."""
    try:
        return pd.read_parquet(p)
    except ImportError:
        import polars as pl
        d = pl.read_parquet(p)
        ix = "__index_level_0__"
        out = pd.DataFrame({k: d[k].to_numpy() for k in d.columns if k != ix})
        return out.set_index(pd.to_datetime(d[ix].to_numpy())) if ix in d.columns else out


def load_panel() -> dict[str, pd.DataFrame]:
    F = {k: pq(LG / "panel" / f"{k}.parquet") for k in "ohlcv"}
    idx, cols = F["c"].index, F["c"].columns
    F = {k: v.reindex(index=idx, columns=cols).astype(float) for k, v in F.items()}
    cov = F["c"].notna().sum(axis=1) / F["c"].notna().sum(axis=1).rolling(20, min_periods=1).median()
    return {k: v[cov > 0.8] for k, v in F.items()}


def top_lists(P, rs, score, ind_of, spy) -> dict[str, list]:
    """The RS Top 30 map's boxes and the off-list reclaims, every session, as theme_radar.stack() / reclaims() read them."""
    C, H, L, V = P["c"], P["h"], P["l"], P["v"]
    cols = list(C.columns)
    F = C.ffill()
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * V).rolling(tr.DOLLAR_VOL_WINDOW, min_periods=tr.DOLLAR_VOL_WINDOW).mean() / 1e6
    hi = C.rolling(tr.TT_YEAR, min_periods=tr.TT_YEAR).max()
    pre = ((C > s50) & (dv >= tr.MOM_RANK_MIN_DOLLAR_VOL_M) & ((C / hi - 1) * 100 >= -tr.MOM_RANK_NEAR_HIGH_PCT)).to_numpy()
    pc = C.shift(1)
    t_ = np.fmax(np.fmax((H - L).to_numpy(), (H - pc).abs().to_numpy()), (L - pc).abs().to_numpy())
    atr = pd.DataFrame(t_, index=C.index, columns=cols).rolling(14, min_periods=14).mean().to_numpy()
    ext = (C.to_numpy() - s50.to_numpy()) / atr
    e9, e21 = (F.ewm(span=n, adjust=False).mean().to_numpy() for n in (9, 21))
    c, R, S, DV = F.to_numpy(), rs.to_numpy(float), score.to_numpy(float), dv.to_numpy()
    x = F.pct_change(fill_method=None)
    corr = x.rolling(60).corr(spy.ffill().pct_change()).to_numpy()
    g = {}
    for j, t in enumerate(cols):
        g.setdefault(ind_of.get(t), []).append(j)
    gi = {j: np.array(v) for k, v in g.items() if k is not None for j in v}
    skip = {j for j, t in enumerate(cols) if ind_of.get(t) in tr.RC_OWN_SKIP}
    un9, un21 = ((c < e) for e in (e9, e21))
    run = lambda b: b * (np.arange(len(b))[:, None] - np.maximum.accumulate(np.where(b, -1, np.arange(len(b))[:, None]), axis=0))  # noqa: E731
    r9, r21 = run(un9), run(un21)
    first = int(np.searchsorted(C.index.values, np.datetime64(FIRST)))
    out = {"st": [], "rc": []}
    lists: dict[int, list[int]] = {}
    order_name = np.argsort(np.argsort(cols))
    for i in range(first - tr.RC_LIST_SESSIONS - 1, len(C)):
        ok = np.nonzero(pre[i] & np.isfinite(R[i]) & np.isfinite(DV[i]))[0]
        o = ok[np.lexsort((order_name[ok], -DV[i][ok], -R[i][ok]))]
        lists[i] = list(o[:tr.RC_LIST_N])
        if i < first:
            continue
        sc = S[i]
        top = set(sorted(lists[i], key=lambda j: -sc[j])[:tr.RC_FIRST_TOP])
        for j in lists[i]:
            m = gi.get(j)
            v = sc[m] if m is not None else np.array([])
            v = v[np.isfinite(v)]
            place = int((v > sc[j]).sum()) + 1 if len(v) >= tr.RC_MIN_INDUSTRY else None
            cr = float(corr[i, j]) if np.isfinite(corr[i, j]) else None
            box = tr.stack_cell(place, j in top, cr, j in skip)
            if box in eb.MAP_BOXES and ext[i, j] <= tr.RL_EXT_MAX_ATR:
                out["st"].append((i, j, "|".join(box)))
        # off-list reclaims: gates read the evening before (p), closed back above after 1..10 closes under
        p = i - 1
        seen = {j for b in range(1, tr.RC_LIST_SESSIONS) for j in lists.get(p - b, [])} - set(lists[p])
        for j in seen:
            if not (DV[p, j] >= tr.MOM_RANK_MIN_DOLLAR_VOL_M and ext[p, j] <= tr.RL_EXT_MAX_ATR and np.isfinite(C.iat[i, j])):
                continue
            for name, e, r in (("e21", e21, r21), ("e9", e9, r9)):
                if c[i, j] > e[i, j] and r[p, j] > 0:
                    if r[p, j] <= tr.RC_MAX_UNDER:
                        out["rc"].append((i, j, name))
                    break
    return out


def early(P, rs, ind_of, spy) -> list:
    """leader_edges.emergence()'s list for every session, vectorised (tests/test_edge_board.py checks it against the app's code)."""
    C, V = P["c"].ffill(limit=5), P["v"].fillna(0)
    R = rs.to_numpy(float)
    vol = np.log(C).diff().rolling(63, min_periods=63).std().to_numpy() * 100
    off = (C / C.rolling(252, min_periods=200).min() - 1).to_numpy() * 100
    rl = C.div(spy.ffill(limit=5), axis=0)
    dd = (rl / rl.rolling(252, min_periods=126).max() - 1).to_numpy() * 100
    rise = R - rs.rolling(63, min_periods=10).min().to_numpy(float)
    cols = list(C.columns)
    g = {}
    for j, t in enumerate(cols):
        if t in ind_of:
            g.setdefault(ind_of[t], []).append(j)
    peers = np.zeros_like(R)
    hot = R >= 90
    for v in g.values():
        if len(v) - 1 >= le.EM_PEERS_MIN:
            peers[:, v] = hot[:, v].sum(axis=1)[:, None] - hot[:, v]
    x = dict(rs=R, vol63=vol, off_low252=off, rsl_dd252=dd, rs_rise63=rise, peers_rs90=peers)
    with np.errstate(invalid="ignore"):
        pts = sum(((x[k] >= cut) if d > 0 else (x[k] <= cut)).astype(int) for k, cut, d in le.EM_INPUTS)
        dv = (C * V).rolling(50, min_periods=50).mean().to_numpy()
        fresh = pd.DataFrame(np.nan_to_num(R) >= 90).rolling(le.EM_FRESH, min_periods=1).max().to_numpy() == 0
        ok = (dv >= le.EM_LIQ_DV) & (C.to_numpy() >= le.EM_LIQ_PX) & (R >= le.EM_RS_LO) & (R <= le.EM_RS_HI) & fresh
    a = int(np.searchsorted(C.index.values, np.datetime64(EM_FIRST)))
    I, J = np.nonzero(ok & (pts >= eb.EM_POINTS))
    return [(int(i), int(j), str(int(pts[i, j]))) for i, j in zip(I, J) if i >= a]


def leader_pullbacks(P, rs, ind_of) -> dict[str, list]:
    """leader_health's breaks with 3+ green flags, and every session at score +3 while the name is listed."""
    Fr = lh.frames(P["c"], P["h"], P["l"], P["v"], P["o"])
    R = rs.to_numpy(float)
    peers = lh.peers_of(Fr["cols"], ind_of)
    end = len(Fr["dates"]) - 1
    out = {"lhg": [], "lh3": []}
    for j, evs in lh.all_breaks(Fr, R).items():
        for ev in evs:
            t, pk = ev[0], ev[3]
            if t < 260 or Fr["dates"][t] < FIRST:
                continue
            n = lh.flags_at(Fr, R, t, j, peers)["n"]
            if n >= eb.LHG_MIN:
                out["lhg"].append((t, j, str(n)))
            st, i = lh._status(Fr, j, t, pk, end)
            for u in range(t, (i if i is not None else end + 1)):
                if lh.lh_score(Fr, R, u, j, peers)["sc"] == 3:
                    out["lh3"].append((u, j, "3"))
    return out


def run_symbol(a) -> tuple[list, dict]:
    """All trades of one stock: [edge, tag, t, once (kept under one at a time), R, closed, hold], and per edge the sums and
    counts of R of fresh records started at each G["starts"] and read WINDOWS sessions later."""
    j, sigs = a
    P, end, starts = G["P"], G["end"], G["starts"]
    S = eb.series(*(P[k][:, j] for k in "ohlc"))
    out, recs = [], {}
    for edge, evs in sigs.items():
        T = []                  # (signal session, first evening free again, fill, marks) of every signal
        fills = set()
        for t, tag in sorted(set(evs)):
            r = eb.trade(S, edge, t, end)
            if "k" not in r:
                T.append((t, max(t + 1, t + eb.EDGES[edge]["look"]), None, None))
                out.append([edge, tag, t, False, None, False, None])
                continue
            m = r["marks"]
            T.append((t, r["x"] if r["x"] is not None else end + 1, r["k"], m))
            out.append([edge, tag, t, False, r["r"] if r["k"] not in fills else None, r["x"] is not None, len(m) - 1])
            fills.add(r["k"])
        base = len(out) - len(T)
        busy = -1
        for i, (t, free, k, m) in enumerate(T):
            if t >= busy:       # busy = the first evening with nothing waiting or open, as edge_board.new_signals()
                busy = free
                out[base + i][3] = True
                if k is not None:
                    out[base + i][4] = m[-1]
        sums, cnts = np.zeros((len(starts), len(eb.WINDOWS))), np.zeros((len(starts), len(eb.WINDOWS)))
        ts = np.array([x[0] for x in T])
        for si, s0 in enumerate(starts):
            busy = -1
            for i in range(int(np.searchsorted(ts, s0)), len(T)):
                t, free, k, m = T[i]
                if t > s0 + eb.WINDOWS[-1]:
                    break
                if t < busy:
                    continue
                busy = free
                if k is None:
                    continue
                for wi, w in enumerate(eb.WINDOWS):
                    if s0 + w <= end and k <= s0 + w:
                        sums[si, wi] += m[min(s0 + w - k, len(m) - 1)]
                        cnts[si, wi] += 1
        recs[edge] = (sums, cnts)
    return out, recs


def _bars(f: Path) -> pd.DataFrame | None:
    return tr.bars_from_chart(json.loads(f.read_text()))


def panel_from_bars(folder: Path) -> dict:
    """The o/h/l/c/v frames from a folder of saved Yahoo charts (theme_radar.py --bars-cache, 10y), for --only."""
    files = sorted(folder.glob("*.json"))
    with Pool(3) as pool:
        D = {f.stem: d for f, d in zip(files, pool.map(_bars, files, chunksize=40)) if d is not None}
    F = {k[0]: pd.DataFrame({s: d[k] for s, d in D.items()}).astype(float) for k in ("open", "high", "low", "close", "volume")}
    return {k: v.loc[F["c"].notna().sum(axis=1) > len(D) * 0.5] for k, v in F.items()}


def broke_50(P, rs) -> list:
    """Every session a stock broke a 50-day that had been resistance, as char_read.block() lists it that evening (the edge board's `cc`)."""
    out, pos = [], {d: i for i, d in enumerate(P["c"].index)}
    dv = (P["c"] * P["v"]).rolling(20, min_periods=20).mean() / 1e6
    for j, t in enumerate(P["c"].columns):
        c = P["c"][t].dropna()
        if len(c) < cr.EMA_MIN_BARS + 20:
            continue
        h, l = (P[k][t].reindex(c.index).fillna(c).to_numpy(float) for k in "hl")  # noqa: E741
        L, vis = cr.lines(h, l, c.to_numpy(float)), []
        cr.read(h, l, c.to_numpy(float), L["s50"], L["atr"], vis)
        for v in vis:
            d = c.index[v["at"]]
            if (v["side"] > 0 and v["kind"] == "cross" and v["was"] >= cr.MIN_HELD and d >= pd.Timestamp(FIRST) and c.iloc[v["at"]] >= cr.MIN_PX
                    and dv[t][d] >= cr.MIN_DV_M and rs[t][d] >= cr.BROKE_RS):
                out.append((pos[d], j, str(v["was"])))
    return out


def back_30w(P, rs) -> list:
    """Every session a stock settled back over its 30-week average, as char_read.block() lists it that evening (the edge board's `w30`)."""
    out, pos = [], {d: i for i, d in enumerate(P["c"].index)}
    dv = (P["c"] * P["v"]).rolling(20, min_periods=20).mean() / 1e6
    for j, t in enumerate(P["c"].columns):
        c = P["c"][t].dropna()
        if len(c) < cr.WEEK_MIN * 5:
            continue
        h, l = (P[k][t].reindex(c.index).fillna(c) for k in "hl")  # noqa: E741
        crosses = cr.back_over_30w(pd.DataFrame({"high": h, "low": l, "close": c}))[0]
        L = cr.lines(h, l, c) if crosses else {}
        breaks = cr.resist_breaks(h, l, c, L["s50"], L["atr"]) if crosses else []
        for x in crosses:
            d = c.index[x["t"]]
            if d >= pd.Timestamp(FIRST) and c.iloc[x["t"]] >= cr.MIN_PX and dv[t][d] >= cr.MIN_DV_M and rs[t][d] >= cr.WEEK_RS:
                out.append((pos[d], j, eb.week_tag(rs[t][d], cr.both(x["t"], breaks))))
    return out


def fallen_200(P, rs) -> list:
    """Every ex-leader's first close back over its 200-day (analyze_fallen_strict.events, the edge board's `fl`)."""
    out, pos = [], {d: i for i, d in enumerate(P["c"].index)}
    for j, t in enumerate(P["c"].columns):
        c = P["c"][t].dropna()
        if t != "SPY" and len(c) > 260:
            r = rs[t].reindex(c.index).to_numpy(float)
            out += [(pos[c.index[i]], j, "ma200") for i, kind, _ in events(c, P["v"][t].reindex(c.index), r, int(c.index.searchsorted(pd.Timestamp(FIRST)))) if kind == "exl"]
    return out


def gap_over(P, rs) -> list:
    """The evening before every Top 30 stock opened over the prior day's high (the edge board's `gp`): the gap study's own trades
    (knowledge/entries_exits/top30_trades.csv.gz holds every prior-day-high break of that list, and a gap over the high is one). Evenings with no gap
    aren't in it, so this edge's `signals` / `filled` count entries only. The study's list drops names over 4 ATR above the 50-day before taking 30."""
    d = pd.read_csv(eb.ROOT / "knowledge/entries_exits/top30_trades.csv.gz", usecols=["date", "sym", "kind"])
    pos = {x.strftime("%Y-%m-%d"): i for i, x in enumerate(P["c"].index)}
    ci = {t: j for j, t in enumerate(P["c"].columns)}
    o, h = P["o"].to_numpy(float), P["h"].to_numpy(float)
    d = d[(d.kind == "pdh") & d.sym.isin(ci) & d.date.isin(pos)]
    return [(pos[x] - 1, ci[s], "") for x, s in zip(d.date, d.sym) if o[pos[x], ci[s]] > h[pos[x] - 1, ci[s]]]


def dated_gaps() -> tuple[dict, list]:
    """The gap edge on companies as they were (GAP-DATED): the panel of `scripts/analyze_live_labels.py` ($EL) and its Top 30 days that opened over the prior high,
    tagged near / far by the evening before's distance over the 50-day."""
    sys.path.insert(0, str(eb.ROOT / "scripts" / "dated_universe"))
    import patch
    F = patch.panel("dated", "pub")["F"]
    P = {k[0]: F[k] for k in ("open", "high", "low", "close", "volume")}
    d = pd.read_csv(eb.ROOT / "knowledge/live_labels/days_dated.csv.gz", usecols=["date", "sym", "gap_r", "ext"], keep_default_na=False, na_values=[""]).dropna(subset=["gap_r"])
    pos = {x.strftime("%Y-%m-%d"): i for i, x in enumerate(P["c"].index)}
    ci = {t: j for j, t in enumerate(P["c"].columns)}
    return P, [(pos[x] - 1, ci[s], "near" if e <= eb.GAP_NEAR_ATR else "far") for x, s, e in zip(d.date, d.sym, d.ext)]


CHARACTER = {"cc": broke_50, "w30": back_30w, "fl": fallen_200, "gp": gap_over}        # edges found from the bars alone (gp: and the saved Top 30 trades): --only can rerun them


def dated() -> None:
    """Every edge on companies as they were ($1B+ that evening, $EL), signals from 2018 (early leaders 2020): the live record's yardstick since 2026-12-31 (YARDSTICK-DATED).
    Before, all but the gap edge were read on today's member lists, where a stock that later sank or was bought is missing."""
    sys.path.insert(0, str(eb.ROOT / "scripts" / "dated_universe"))
    import analyze_rest_takeoff as rt
    P, gaps = dated_gaps()
    import patch
    P0 = patch.install("dated", "pub")
    C, ind, spy = P["c"], P0["ind"], P0["ix"]["SPY"]["close"]
    Cf = C.ffill(limit=5)
    rs, score = tr.rs_rating(Cf).where(P0["uni"].to_numpy(bool)), tr.rs_score(Cf)
    T = top_lists(P, rs, score, ind, spy)
    sig = {"st_u": T["st"], "st_b": T["st"], "rc": T["rc"], "em": early(P, rs, ind, spy), **leader_pullbacks(P, rs, ind), "gp": gaps, **{e: CHARACTER[e](P, rs) for e in ("cc", "w30", "fl")}, "rl": [], "gs": []}
    for lst, t, j, tag, *_ in rt.signals(P0, P, rs, FIRST)[0]:
        if lst in ("rl", "gs"):
            sig[lst].append((t, j, tag))
    by: dict[int, dict] = {}
    for e in eb.EDGES:
        for t, j, tag in sig[e]:
            by.setdefault(j, {}).setdefault(e, []).append((t, tag))
    starts = np.arange(int(np.searchsorted(C.index.values, np.datetime64(FIRST))), len(C) - 1, STEP)
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, end=len(C) - 1, starts=starts)
    with Pool(4) as pool:
        got = pool.map(run_symbol, sorted(by.items()), chunksize=16)
    rows, yr = [r for x, _ in got for r in x], np.array([d.year for d in C.index])
    res = {}
    for e in eb.EDGES:
        res[e] = summary(rows, e, tuple(sum(r[e][q] for _, r in got if e in r) for q in (0, 1)), starts, C, yr)
        print(f"{e:5s}", {k: res[e]["one"][k] for k in ("n", "r", "win", "h1", "h2")}, res[e]["window"].get("21"), flush=True)
    OUT.write_text(json.dumps({"made": time.strftime("%Y-%m-%d"), "companies": "as they were", "from": FIRST, "em_from": EM_FIRST, "to": C.index[-1].strftime("%Y-%m-%d"),
                               "windows": list(eb.WINDOWS), "edges": res}, separators=(",", ":")) + "\n")


def only(edges: list[str], folder: Path | None) -> None:
    """Replay these character edges alone and add them to the stored file; the other edges' numbers stay as they are. folder None = the gap edge on dated names."""
    P, gaps = dated_gaps() if folder is None else (panel_from_bars(folder), None)
    by: dict[int, dict] = {}
    rs = tr.rs_rating(P["c"].ffill(limit=5))
    for e in edges:
        for t, j, tag in gaps if gaps is not None else CHARACTER[e](P, rs):
            by.setdefault(j, {}).setdefault(e, []).append((t, tag))
    C = P["c"]
    starts = np.arange(int(np.searchsorted(C.index.values, np.datetime64(FIRST))), len(C) - 1, STEP)
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, end=len(C) - 1, starts=starts)
    with Pool(3) as pool:
        got = pool.map(run_symbol, sorted(by.items()), chunksize=16)
    rows = [r for x, _ in got for r in x]
    b = json.loads(OUT.read_text())
    for e in edges:
        b["edges"][e] = summary(rows, e, tuple(sum(r[e][q] for _, r in got if e in r) for q in (0, 1)), starts, C, np.array([d.year for d in C.index]))
        print(e, {k: v for k, v in b["edges"][e].items() if k != "window"})
    OUT.write_text(json.dumps(b, separators=(",", ":")) + "\n")


def summary(rows: list, e: str, tot, starts, C, yr) -> dict:
    X = [r for r in rows if r[0] == e]
    sigs, done = sum(r[3] for r in X), [r for r in X if r[4] is not None]
    one = [r for r in done if r[3]]
    return {"all": stats(done, yr), "one": stats(one, yr), "signals": sigs, "filled": round(len(one) / max(1, sigs), 3),
            "years": f"{EM_FIRST[:4] if e == 'em' else FIRST[:4]}–{C.index[-1]:%y}", "window": windows(*tot, first_start(starts, C, e)),
            "tags": {t: {k: stats([r for r in one if r[1] == t], yr)[k] for k in ("n", "r")} for t in sorted({r[1] for r in one} if e not in ("lh3", "fl", "cc", "gs") else ())}}


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--only":
        return only(sys.argv[2].split(","), Path(sys.argv[3]))
    if sys.argv[1:] == ["--dated"]:
        return dated()
    if sys.argv[1:] == ["--dated-gaps"]:
        return only(["gp"], None)
    t0 = time.time()
    P = load_panel()
    C = P["c"]
    cols = list(C.columns)
    ind = json.load(open(LG / "panel" / "industry_members.json"))["industries"]
    ind_of = {}
    for g, ms in ind.items():
        for m in ms:
            ind_of.setdefault(tr.yahoo_symbol(m), g)
    Cf = C.ffill(limit=5)
    rs, score = tr.rs_rating(Cf), tr.rs_score(Cf)
    spy = C["SPY"]
    print(f"panel {C.shape}, {C.index[0].date()} to {C.index[-1].date()}, {time.time() - t0:.0f}s", flush=True)
    sig: dict[str, list] = {"em": early(P, rs, ind_of, spy)}
    T = top_lists(P, rs, score, ind_of, spy)
    sig["st_u"], sig["st_b"], sig["rc"] = T["st"], T["st"], T["rc"]
    sig.update(leader_pullbacks(P, rs, ind_of))
    pos = {d.strftime("%Y-%m-%d"): i for i, d in enumerate(C.index)}
    ci = {t: j for j, t in enumerate(cols)}
    M = pq(LG / "next/edges/edge3_takeoff_members.parquet")
    M = M[(M.kind == "takeoff") & M.top3 & M.group.str.startswith("I:")]
    sig["gs"] = [(pos[pd.Timestamp(d).strftime("%Y-%m-%d")], int(j), g[2:]) for d, j, g in zip(M.date, M.j, M.group)]
    lab = json.loads((eb.ROOT / "data/research/lab_trades.json").read_text())
    K = lab["cols"]
    sig["rl"] = []
    for i in range(len(K["sym"])):
        if K["rk0"][i] is not None and K["rk0"][i] <= 20 and (K["leg"][i] or 0) >= 1.9 and (K["rest"][i] or 0) >= 3 and not (K["spk"][i] or 0) >= 0.6:
            d, t = lab["dates"][K["j"][i]], lab["syms"][K["sym"][i]]
            if d in pos and t in ci:
                sig["rl"].append((pos[d], ci[t], "quiet" if (K["vdu"][i] if K["vdu"][i] is not None else 9) <= 0.8 else "heavy"))
    print({k: len(v) for k, v in sig.items()}, f"{time.time() - t0:.0f}s", flush=True)
    by: dict[int, dict] = {}
    for e, v in sig.items():
        for t, j, tag in v:
            by.setdefault(j, {}).setdefault(e, []).append((t, tag))
    for e, find in CHARACTER.items():
        if e == "gp":       # kept as stored: its yardstick is on companies as they were (--dated-gaps)
            continue
        for t, j, tag in find(P, rs):
            by.setdefault(j, {}).setdefault(e, []).append((t, tag))
    first = int(np.searchsorted(C.index.values, np.datetime64(FIRST)))
    starts = np.arange(first, len(C) - 1, STEP)
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, end=len(C) - 1, starts=starts)
    rows, tot = [], {e: [0.0, 0.0] for e in eb.EDGES}
    with Pool(4) as pool:
        for r, recs in pool.imap(run_symbol, sorted(by.items()), chunksize=16):
            rows += r
            for e, (a, b) in recs.items():
                tot[e][0], tot[e][1] = tot[e][0] + a, tot[e][1] + b
    yr = np.array([d.year for d in C.index])
    res = {}
    for e in eb.EDGES:
        if e == "gp":
            res[e] = json.loads(OUT.read_text())["edges"][e]
            continue
        X = [r for r in rows if r[0] == e]
        sigs = sum(r[3] for r in X)
        tr_all = [r for r in X if r[4] is not None]
        one = [r for r in tr_all if r[3]]
        res[e] = {"all": stats(tr_all, yr), "one": stats(one, yr), "signals": sigs, "filled": round(len(one) / max(1, sigs), 3),
                  "years": f"{EM_FIRST[:4] if e == 'em' else FIRST[:4]}–{C.index[-1]:%y}", "window": windows(*tot[e], first_start(starts, C, e))}
        a, o = res[e]["all"], res[e]["one"]
        print(f"{e:5s} every signal n {a['n']:6d} R {a['r']:+.2f} | one at a time n {o['n']:6d} R {o['r']:+.2f} win {o['win']:.2f} halves {o['h1']} / {o['h2']}")
        tags = sorted({r[1] for r in one}) if e in ("st_u", "st_b", "em", "lhg", "rl", "w30") else []
        res[e]["tags"] = {t: {k: stats([r for r in one if r[1] == t], yr)[k] for k in ("n", "r")} for t in tags}
    OUT.write_text(json.dumps({"made": time.strftime("%Y-%m-%d"), "from": FIRST, "em_from": EM_FIRST, "to": C.index[-1].strftime("%Y-%m-%d"),
                               "windows": list(eb.WINDOWS), "edges": res}, separators=(",", ":")) + "\n")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB) in {time.time() - t0:.0f}s")


def stats(X: list, yr) -> dict:
    r = np.array([x[4] for x in X], float)
    if not len(r):
        return {"n": 0, "r": None, "win": None, "aw": None, "al": None, "h1": None, "h2": None, "big": None, "hold": None}
    y = yr[[x[2] for x in X]]
    f = lambda v: None if not len(v) else round(float(v.mean()), 3)  # noqa: E731
    return {"n": len(r), "r": f(r), "win": f(r > 0), "aw": f(r[r > 0]), "al": f(r[r <= 0]), "h1": f(r[y < 2022]), "h2": f(r[y >= 2022]),
            "big": f(r >= 10), "hold": int(np.median([x[6] for x in X]))}


def first_start(starts, C, edge: str) -> int:
    """Index of the first record start in the edge's own years."""
    return int(np.searchsorted(C.index.values[starts], np.datetime64(EM_FIRST if edge == "em" else FIRST)))


def windows(sums, cnts, lo: int) -> dict:
    """{length: [average R over past records, low, high (eb.BAND), median trades]}, records with MIN_N+ trades."""
    out = {}
    for wi, w in enumerate(eb.WINDOWS):
        if np.isscalar(sums):
            break
        a, n = sums[lo:, wi], cnts[lo:, wi]
        ok = n >= MIN_N
        if ok.sum() >= 40:
            v = a[ok] / n[ok]
            out[str(w)] = [round(float(x), 3) for x in (v.mean(), *np.percentile(v, eb.BAND))] + [int(np.median(n[ok]))]
    return out


if __name__ == "__main__":
    main()
