#!/usr/bin/env python3
"""analyze_rest_takeoff.py — rested legs and industry take-offs on companies as they were (EDGES-DATED-REST, 2026-12-31)

The last two lists on Today's Live edges that had only been tested on today's survivors. Each is found by the nightly rule and traded by the board's own engine
(edge_board.trade), one trade per stock and list at a time, on companies worth $1B+ that evening, in three periods.
Rested legs     theme_radar's label at the prior close (40-session high / low >= 1.9, 3+ sessions since the 10-session high, no one-day spike) on that evening's top 20 by RS.
    rl          the tested entry: an undercut and reclaim of a prior-session line with the low within 1 ATR, bought at that close, stop that low, 50-day exit
    u20         the same entry on the top 20 with no label: what the label adds
    bo / bo10   the card's breakout: the next session trades over the label day's high, stop that day's low (top 20 / top 10); b20 = the same break with no label
    near        the label's entry on RS ranks 21-50
    u50         the same entry on RS ranks 1-50 with each trade's leg, rest and volume reads: the label's parts one at a time, on enough trades to read the older periods; b50 the prior-day-high break on them
    u100 / b100 the same two on RS ranks 51-100, where the Nasdaq zone had not been tried: the check on what u50 shows
Industry take-offs    leader_edges' rule with DATED members: an industry's median-member index, its 200-day average's 21-session slope, ranked among industries; the first time in the top 10% after 63 sessions out.
    gs / gs_r   top 3 by RS / the other members: the board's entry (next break of a prior high within 20 sessions)
    gs_i        the same break, the same evening, on up to 3 stocks of similar RS from industries that did not take off
Known gaps      industries are the app's Finviz ones, or most of the name's Yahoo-industry peers' (patch.py); each stock keeps one industry for all years.
                Live also trades a name that is in the top 20 tonight and wasn't last night; here, as in the study, the evening before decides.
Rerun    for w in pub early first; do EL=/tmp/el python3 scripts/analyze_rest_takeoff.py trades --window $w --out /tmp/rt; done     (panel: knowledge/live-labels-2026-12.md § Rerun)
         the same loop with --arm today --out /tmp/rt_today, and with --arm liquid --out /tmp/rt_liquid
         python3 scripts/analyze_rest_takeoff.py report --out /tmp/rt --save knowledge/rest_takeoff
Study    knowledge/rest-takeoff-2026-12.md
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dated_universe")]
from analyze_turn_edges import ERAS, ev, market  # noqa: E402

BO = dict(name="", entry="over", look=1, stop="prior", exit="s50", strict=True)      # the card's breakout: tomorrow only; a day touching entry and stop counts as stopped
RULE = {"rl": "rl", "u20": "rl", "near": "rl", "u50": "rl", "u100": "rl", "b50": "_bo", "b100": "_bo", "bo": "_bo", "bo10": "_bo", "b20": "_bo", "gs": "gs", "gs_r": "gs", "gs_i": "gs"}
G: dict = {"reads": {}}


def dated_index(ret: np.ndarray, member: np.ndarray, least: int) -> np.ndarray:
    """PURE. An industry's index from its members of each evening: the median daily return of the names that were members the evening before, compounded; NaN until and where fewer than `least` had one."""
    r = np.where(np.vstack([np.zeros((1, member.shape[1]), bool), member[:-1]]), ret, np.nan)
    ok = np.isfinite(r).sum(1) >= least
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.where(ok, np.nanmedian(r, axis=1), np.nan)
    out = np.nancumprod(1 + np.nan_to_num(med)) * 100
    out[~ok] = np.nan
    return out


def rested_stock(a) -> list:
    """The rested-leg signals of one stock from its evenings on the RS list: (list, session, j, tag)."""
    import theme_radar as tr
    j, ev_ = a                                  # ev_ = {session: rank}
    c, h, l, v = (G["P"][k][:, j] for k in "chlv")
    have = np.nonzero(np.isfinite(c) & np.isfinite(l) & np.isfinite(h))[0]      # the nightly bars leave out sessions without a price
    at = {t: i for i, t in enumerate(have)}
    c, h, l, v = c[have], h[have], l[have], v[have]
    s = pd.Series(c)
    ema = {n: s.ewm(span=n, adjust=False).mean().to_numpy() for n in (9, 10, 21)}
    s50 = s.rolling(50, min_periods=50).mean().to_numpy()
    pc = np.r_[np.nan, c[:-1]]
    a14 = pd.Series(np.fmax(np.fmax(h - l, np.abs(h - pc)), np.abs(l - pc))).rolling(14, min_periods=14).mean().to_numpy()
    k, out = tr.RL_RISING_LOOKBACK, []
    for t, rank in ev_.items():
        p = at.get(t)
        if p is None or p < 69 or not a14[p] > 0:
            continue
        if not (ema[9][p] > ema[9][p - k] and ema[21][p] > ema[21][p - k] and 0 < (c[p] - s50[p]) / a14[p] <= tr.RL_EXT_MAX_ATR):
            continue
        r = tr._rl_reads(h, l, c, v, p)
        if r is None:
            continue
        tag = "" if not r["ok"] else "quiet" if r["vdu"] is not None and r["vdu"] <= tr.RL_QUIET_MAX else "heavy"
        out.append(("b50" if rank <= 50 else "b100", t, j, tag))
        if rank <= 20:
            out.append(("bo" if tag else "b20", t, j, tag))
            if tag and rank <= tr.RL_BO_RS_RANK_MAX:
                out.append(("bo10", t, j, tag))
        q = p + 1
        if q < len(c):
            G["reads"][(int(have[q]), j)] = (rank, r["leg"], r["rest"], r["spike"] if r["spike"] is not None else np.nan, r["vdu"] if r["vdu"] is not None else np.nan)
        if q < len(c) and any(l[q] < x < c[q] for x in (l[p], ema[9][p], ema[10][p], ema[21][p], s50[p])) and (c[q] - l[q]) <= tr.RL_STOP_MAX_ATR * a14[p]:
            out.append(("u50" if rank <= 50 else "u100", int(have[q]), j, tag))
            if rank <= 20:
                out.append(("rl" if tag else "u20", int(have[q]), j, tag))
            elif tag and rank <= 50:
                out.append(("near", int(have[q]), j, tag))
    return [(*x, G["reads"].get((x[1], j)) if RULE[x[0]] == "rl" else None) for x in out]


def one_stock(a) -> list:
    import edge_board as eb
    eb.EDGES["_bo"] = BO
    j, sigs = a
    S = eb.series(*(G["P"][k][:, j] for k in "ohlc"))
    out = []
    for lst, ts in sigs.items():
        rule, busy = RULE[lst], -1
        for t, tag, reads in sorted(set(ts), key=lambda x: x[0]):
            if t < busy:
                continue
            r = eb.trade(S, rule, t, G["end"])
            busy = max(t + 1, t + eb.EDGES[rule]["look"]) if "k" not in r else (r["x"] if r["x"] is not None else G["end"] + 1)
            if "k" in r:
                k = r["k"]
                b = k - (rule != "rl")          # what was known: the evening before a break, that close for an entry at the close
                out.append((lst, tag, t, k, b, j, r["r"], len(r["marks"]) - 1, S["am"][b] / S["c"][b] * 100, (r["e"] - r["s"]) / S["am"][b], (r["e"] - r["s"]) / r["e"] * 100, *(reads or [np.nan] * 5)))
    return out


def rs_lists(P, rs, top: int) -> dict:
    """{j: {session: rank}}: the radar's Top RS order (mom_ranks' pre-filter, RS rating, ties by $ volume) each evening."""
    import theme_radar as tr
    C, cols = P["c"], list(P["c"].columns)
    dv = (C * P["v"]).rolling(tr.DOLLAR_VOL_WINDOW, min_periods=tr.DOLLAR_VOL_WINDOW).mean() / 1e6
    hi = C.rolling(tr.TT_YEAR, min_periods=tr.TT_YEAR).max()
    pre = ((C > C.rolling(50, min_periods=50).mean()) & (dv >= tr.MOM_RANK_MIN_DOLLAR_VOL_M) & ((C / hi - 1) * 100 >= -tr.MOM_RANK_NEAR_HIGH_PCT)).to_numpy()
    R, DV, name = rs.to_numpy(float), dv.to_numpy(), np.argsort(np.argsort(cols))
    out: dict = {}
    for i in range(int(C.index.searchsorted(pd.Timestamp(G["from"]))) - 1, len(C)):
        ok = np.nonzero(pre[i] & np.isfinite(R[i]))[0]
        for rank, j in enumerate(ok[np.lexsort((name[ok], -DV[i][ok], -R[i][ok]))][:top], 1):
            out.setdefault(int(j), {})[i] = rank
    return out


def take_offs(P, uni, rs, ind) -> tuple[list, list]:
    """(signals, [[date, industry, top 3], …]) of the dated take-off rule."""
    import leader_edges as le
    C = P["c"]
    cols, ret, U = list(C.columns), C.ffill(limit=5).pct_change(fill_method=None).to_numpy(), uni.to_numpy(bool)
    groups: dict = {}
    for j, t in enumerate(cols):
        if t in ind:
            groups.setdefault(ind[t], []).append(j)
    I = pd.DataFrame({g: dated_index(ret[:, m], U[:, m], le.GS_MIN_MEMBERS) for g, m in groups.items() if len(m) >= le.GS_MIN_MEMBERS}, index=C.index)
    rank = le.slope_series(I).rank(axis=1, pct=True)
    E = le.takeoffs(rank)
    liq = ((((C * P["v"]).rolling(50, min_periods=50).mean() >= le.GS_LIQ_DV) & (C >= le.GS_LIQ_PX)).to_numpy()) & U
    R = rs.to_numpy(float)
    sig, log = [], []
    gi = {j: g for g, m in groups.items() for j in m}
    for i in np.nonzero(E.to_numpy(bool).any(1))[0]:
        if C.index[i] < pd.Timestamp(G["from"]):
            continue
        on = [g for g in E.columns if E[g].iat[i]]
        rk = rank.iloc[i]
        cool = [j for j in np.nonzero(liq[i] & np.isfinite(R[i]))[0] if gi.get(j) in rk.index and rk[gi[j]] < le.GS_TOP]
        for g in on:
            m = [j for j in groups[g] if liq[i, j] and np.isfinite(R[i, j])]
            if len(m) < le.GS_TOP3_MIN:
                continue
            m.sort(key=lambda j: -R[i, j])
            sig += [("gs", int(i), j, "") for j in m[:3]] + [("gs_r", int(i), j, "") for j in m[3:]]
            free = [j for j in cool]
            for j in m[:3]:                      # the nearest RS outside the leading industries
                if free:
                    x = min(free, key=lambda q: (abs(R[i, q] - R[i, j]), (q * 7919 + int(i)) % 9973))
                    free.remove(x)
                    sig.append(("gs_i", int(i), int(x), ""))
            log.append([C.index[i].strftime("%Y-%m-%d"), g, [cols[j] for j in m[:3]]])
    return sig, log


def signals(P0, P, rs, start: str) -> tuple[list, list]:
    """(every list's signals (list, session, j, tag[, reads]), the take-offs) from session `start` on; P = {o,h,l,c,v}, rs = the ratings of that evening's members."""
    C = P["c"]
    G.update({"from": start, "P": {k: P[k].to_numpy(float) for k in "ohlcv"}, "end": len(C) - 1})
    sig, log = take_offs(P, P0["uni"][C.columns], rs, P0["ind"])
    with Pool(4) as pool:
        sig += [x for v in pool.imap(rested_stock, sorted(rs_lists(P, rs, 100).items()), chunksize=8) for x in v]
    return sig, log


def trades(window: str, out: Path, arm: str = "dated") -> None:
    import patch
    P0 = patch.install(arm, window)
    import theme_radar as tr
    P = {k[0]: P0["F"][k] for k in ("open", "high", "low", "close", "volume")}
    C = P["c"]
    rs = tr.rs_rating(C.ffill(limit=5)).where(P0["uni"].reindex(columns=C.columns).fillna(False).to_numpy(bool))      # only names worth $1B+ that evening have a rating
    sig, log = signals(P0, P, rs, ERAS[window][0])
    by: dict = {}
    for lst, t, j, tag, *reads in sig:
        by.setdefault(j, {}).setdefault(lst, []).append((t, tag, reads[0] if reads else None))
    with Pool(4) as pool:
        rows = [r for x in pool.imap(one_stock, sorted(by.items()), chunksize=8) for r in x]
    D = pd.DataFrame(rows, columns=["edge", "tag", "t", "k", "b", "j", "r", "hold", "atr_pct", "stop_atr", "stop_pct", "rank", "leg", "rest", "spike", "vdu"])
    D["date"], D["sym"] = C.index[D.k], np.array(C.columns)[D.j]
    M = market(P0["ix"]["QQQ"]).reindex(C.index).ffill()
    for c in M:
        D[c] = M[c].to_numpy()[D.b]
    D["ind"] = D.sym.map(P0["ind"])
    D = D[D.date <= ERAS[window][1]]
    out.mkdir(parents=True, exist_ok=True)
    D.to_pickle(out / f"trades_{window}.pkl")
    (out / f"takeoffs_{window}.json").write_text(json.dumps([x for x in log if x[0] <= ERAS[window][1]]))
    print(window, C.shape, D.groupby(["edge", "tag"]).r.agg(["size", "mean"]).round(3).to_string(), len(log), "take-offs", flush=True)


def by_era(x: pd.DataFrame) -> list:
    """PURE. [[R, trades], ...] for the three periods."""
    return [[round(float(x.r[x.w == w].mean()), 4) if (x.w == w).any() else None, int((x.w == w).sum())] for w in ERAS]


def report(out: Path, others: dict, save: Path | None) -> dict:
    """others = {"today": dir, "liquid": dir}: the two other sets of companies, for the rested legs only."""
    load = lambda d: pd.concat([pd.read_pickle(d / f"trades_{w}.pkl").assign(w=w) for w in ERAS], ignore_index=True).astype({"zone": bool, "q200": bool})  # noqa: E731
    A = load(out)
    A["side"] = np.where(A.tag == "", A.edge, A.edge + " " + A.tag)
    sides = {"all": lambda x: x, "zone": lambda x: x[x.zone], "outside": lambda x: x[~x.zone], "over 200": lambda x: x[x.q200], "under 200": lambda x: x[~x.q200]}
    lists = {**{e: A[A.edge == e] for e in RULE}, **{k: A[A.side == k] for k in ("rl quiet", "rl heavy", "bo quiet", "bo heavy", "bo10 quiet", "bo10 heavy", "near quiet", "near heavy")}}
    R: dict = {"lists": {k: {n: by_era(f(x)) for n, f in sides.items()} for k, x in lists.items()}}
    cut = {"atr": ("atr_pct", [0, 2, 2.5, 3, 3.5, 4, 5, 99]), "leg": ("leg", [1, 1.15, 1.3, 1.5, 1.7, 1.9, 2.3, 99]), "volume": ("vdu", [0, .5, .65, .8, .9, 1, 1.2, 99]), "rest": ("rest", [-1, 0, 1, 2, 3, 5, 9])}
    R["steps"] = {k: {n: {str(b): by_era(x) for b, x in U.groupby(pd.cut(U[c], bins), observed=True)} for n, (c, bins) in cut.items()} for k in ("u50", "u100") for U in [lists[k]]}
    R["calm_in_zone"] = {f"ranks 1-{top}": {"calm": by_era(U[U.atr_pct <= 3]), "rest": by_era(U[U.atr_pct > 3])} for top in (50, 75, 100) for U in [A[A.edge.isin(["u50", "u100"]) & (A["rank"] <= top) & A.zone]]}
    q = lists["rl quiet"]
    q = q[(q.w == "pub") & q.q200].sort_values(["date", "sym"])
    run = best = 0
    for v in q.r:
        run = run + 1 if v <= 0 else 0
        best = max(best, run)
    srt = np.sort(q.r)
    R["quiet"] = {**ev(q.r), "median": round(float(q.r.median()), 2), "big": round(float((q.r >= 10).mean()), 3), "hold_big": int(q[q.r >= 10].hold.median()), "hold_lost": int(q[q.r <= 0].hold.median()), "losing_run": best, "less best 3": round(float(srt[:-3].mean()), 3),
                  "less best and worst 3": round(float(srt[3:-3].mean()), 3), "years": [[int(y), round(float(x.r.mean()), 2), len(x)] for y, x in q.groupby(q.date.dt.year)],
                  "best": [[s, str(d.date()), round(float(r), 1)] for s, d, r in q.nlargest(5, "r")[["sym", "date", "r"]].values], "stop_pct": round(float(q.stop_pct.median()), 2), "stop_atr": round(float(q.stop_atr.median()), 2),
                  "stops_under_0.1_atr": int((q.stop_atr < .1).sum())}
    Z = lists["u100"]
    R["fresh"] = {"years ahead": [int((g[True] > g[False]).sum()), len(g)] if (g := Z.groupby([Z.date.dt.year, "zone"]).r.mean().unstack().dropna()) is not None else None,
                  "limits moved": {f"{lo}-{hi}%": [by_era(Z[m]), by_era(Z[~m])] for lo, hi in ((3, 15), (4, 12), (5, 15), (4, 18), (2, 12)) for m in [(Z.below >= lo) & (Z.below <= hi)]},
                  "each evening once": {w: [round(float(z[z.zone == v].groupby("date").r.mean().mean()), 3) for v in (True, False)] for w in ERAS for z in [Z[Z.w == w]]},
                  "less each side's best 10 stocks": {w: [round(float(y[~y.sym.isin(y.groupby("sym").r.sum().nlargest(10).index)].r.mean()), 3) for v in (True, False) for y in [z[z.zone == v]]] for w in ERAS for z in [Z[Z.w == w]]}}
    from analyze_gap_trend_width import luck
    sets = lambda x: [(z.r.clip(-5, 30).to_numpy(), k - k.min(), z[["zone", "q200"]].to_numpy(float)) for w in ERAS for z in [x[x.w == w]] for k in [(z.date.dt.year * 4 + z.date.dt.quarter).to_numpy()]]  # noqa: E731
    R["fresh"]["luck"] = {n: {c: round(float(v), 4) for c, v in r.items()} for n, r in luck(sets(Z)).set_axis(["zone", "over its 200-day"]).iterrows()}
    for name, d in others.items():
        x = load(d)
        x = x[x.edge.isin(["rl", "u20"])]
        R[name] = {"rl quiet": by_era(x[x.tag == "quiet"]), "rl heavy": by_era(x[x.tag == "heavy"]), "u20": by_era(x[x.edge == "u20"]), "best": [[s, str(d_.date()), round(float(r), 1)] for s, d_, r in x[x.tag == "quiet"].nlargest(4, "r")[["sym", "date", "r"]].values]}
    if save:
        save.mkdir(parents=True, exist_ok=True)
        (save / "results.json").write_text(json.dumps(R, indent=1) + "\n")
        A.assign(date=A.date.dt.strftime("%Y-%m-%d"))[A.edge.isin(["rl", "bo10", "gs"])][["w", "edge", "tag", "date", "sym", "r", "hold", "atr_pct", "stop_atr", "stop_pct", "leg", "rest", "vdu", "below", "q200"]].round(3).to_csv(save / "trades.csv.gz", index=False)
    return R


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["trades", "report"])
    ap.add_argument("--window", choices=list(ERAS))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arm", default="dated", choices=["dated", "today", "liquid"])       # today = the control, today's companies on the same prices; liquid = any size that trades $15M+ a day
    ap.add_argument("--save", type=Path)
    a = ap.parse_args()
    if a.mode == "trades":
        trades(a.window, a.out, a.arm)
    else:
        got = report(a.out, {k: Path(f"{a.out}_{k}") for k in ("today", "liquid")}, a.save)
        print(json.dumps({k: got[k] for k in ("lists", "quiet", "fresh", "today", "liquid", "calm_in_zone")}))
