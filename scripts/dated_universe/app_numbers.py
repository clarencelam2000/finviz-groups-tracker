"""app_numbers.py — every Top RS and QQQ figure the app shows, in the app's own shape, on this panel (DATED-UNIVERSE-RERUN; ours).
One function per constant of docs/index.html. Run on arm "today" it should land on the published constant; run on "dated" it is what the app now shows.
Rerun: python3 app_numbers.py dated|today pub|early|first OUT   after build_lab.py and run_lab.py. Writes OUT/<arm>_<window>/app.json."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import install

APP, S50 = "r_eng_no2c", "r_s50"
SPLIT = 2022


def r2(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 2)


def r1(x):
    return round(float(x), 1)


def pct(m):
    return round(float(np.mean(m)) * 100)


def shape(r):
    """PURE. [% won, average win, average loss]."""
    r = np.asarray(r, float)
    return [pct(r > 0), r1(r[r > 0].mean()), r2(r[r <= 0].mean())]


def sign(d, on, edge_only=False, col=S50):
    """PURE. A market sign on trades d (column year): on against the whole list, in the shape of the Billboard's constants."""
    r, on, y = d[col].to_numpy(float), np.asarray(on, bool), d.year.to_numpy()
    ok = np.isfinite(r)
    r, on, y = r[ok], on[ok], y[ok]
    o = {"r": r2(r[on].mean()), "listR": r2(r.mean()), "n": int(on.sum()), "win": pct(r[on] > 0), "listWin": pct(r > 0), "avgWin": r1(r[on & (r > 0)].mean()),
         "listAvgWin": r1(r[r > 0].mean()), "big": r1((r[on] >= 10).mean() * 100), "listBig": r1((r >= 10).mean() * 100)}
    yrs = [k for k in np.unique(y) if (on & (y == k)).any()]
    o["better"], o["years"] = int(sum(r[on & (y == k)].mean() > r[y == k].mean() for k in yrs)), len(yrs)
    o["lost"] = [int(k) for k in yrs if r[on & (y == k)].mean() < 0]
    o["behind"] = [int(k) for k in yrs if r[on & (y == k)].mean() < r[y == k].mean()]
    for k, h in (("edgeH1", y < SPLIT), ("edgeH2", y >= SPLIT)):
        o[k] = r2(r[on & h].mean() - r[h].mean()) if (on & h).sum() >= 30 else None
    k = y != 2020
    o["no2020"] = [r2(r[on & k].mean()), r2(r[k].mean())]
    return o


def main(arm, window, out):
    P = install(arm, window)
    import analyze_entries_exits as ee
    ee.symbols = lambda: [*P["F"]["close"].columns, "SPY", "QQQ"]
    import analyze_billboard_signs as bb
    import analyze_leaders_linked as ll
    import analyze_overheat_twin_sweep as tw
    import analyze_reclaim_watch as rw
    import analyze_stacked_edges as se
    import market_state as ms
    from analyze_big_volume import drop_top
    from analyze_rank_volume import app_list
    from run_lab import T_top30
    base = Path(out) / f"{arm}_{window}"
    app = base / "top100"
    T = pd.read_pickle(app / "trades.pkl")
    F = {k: v.reindex(P["ix"]["SPY"].index) for k, v in P["F"].items()}
    C = F["close"]
    J = {"first": str(T.date.min().date()), "last": str(T.date.max().date())}
    # who was on each list the evening before
    N = T[T.now]
    at = lambda d, X: X[d.j.to_numpy() - 1, C.columns.get_indexer(d.sym)]  # noqa: E731
    lists = {n: app_list(F, n).fillna(False).to_numpy(bool) for n in (10, 20, 30, 50)}
    sub = {(n, s): N[at(N, L) & (N.setup == s).to_numpy()] for n, L in lists.items() for s in ("pdh", "uar_pdl")}
    q = P["ix"]["QQQ"]["close"].reindex(C.index).ffill()
    rsi = np.array([np.nan if v is None else v for v in ms.rsi_wilder(q.tolist())], float)
    since = np.array([i if v is None else v for i, v in enumerate(ms.sessions_since_drop(q.tolist()))])
    first = int(T.j.min()) - 1
    valid = np.arange(len(C)) >= first
    on = lambda d, f: np.asarray(f, bool)[d.j.to_numpy() - 1]  # noqa: E731

    def noise(d, f):
        """The Billboard study's own shuffled-noise test: is the sign's edge outside the band?"""
        e = pd.DataFrame({"r_sma50": d[S50].to_numpy(float), "prior": d.j.to_numpy() - 1, "year": d.year.to_numpy()})
        c = bb.cell(e, "r_sma50", np.asarray(f, bool), valid)
        return c, bool(np.isfinite(c.get("edge", np.nan)) and not c["p05"] <= c["edge"] <= c["p95"])

    # QQQ overbought
    hot = lambda lvl: (np.nan_to_num(rsi) > lvl) & (since > ms.OB_CALM_SESSIONS)  # noqa: E731
    f = hot(ms.OB_RSI_LEVEL)
    c, clear = noise(sub[(30, "pdh")], f)
    J["QQQ_OB_TESTED"] = {"pdh": {**sign(sub[(30, "pdh")], on(sub[(30, "pdh")], f)), "runs": c["runs"], "clear": clear}, "uar": {**sign(sub[(30, "uar_pdl")], on(sub[(30, "uar_pdl")], f)), "clear": noise(sub[(30, "uar_pdl")], f)[1]},
                          "curve": [[lv, r2(e["edge"]), z] for lv in (55, 60, 65, 70, 75, 80) for e, z in [noise(sub[(30, "pdh")], hot(lv))]],
                          "topN": [[n, r2(noise(sub[(n, "pdh")], f)[0]["edge"])] for n in lists]}
    # QQQ pullback above its 200-day
    dd = (q / q.rolling(ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN).max() - 1).fillna(0).to_numpy()
    pul = lambda d=.08, w=20: bb.within(dd <= -d, w)  # noqa: E731
    above = lambda n: (q > q.rolling(n).mean()).to_numpy()  # noqa: E731
    f = pul() & above(200)
    near = {**{f"{x:.0%} off": pul(d=x) & above(200) for x in (.05, .06, .10, .12)}, **{f"last {x}": pul(w=x) & above(200) for x in (0, 5, 10, 40, 60)}, **{f"over {n}-day": pul() & above(n) for n in (100, 150, 250)}}
    o = {}
    for k, s in (("pdh", "pdh"), ("uar", "uar_pdl")):
        d = sub[(30, s)]
        c, z = noise(d, f)
        nb = {lab: noise(d, m) for lab, m in near.items()}
        o[k] = {**sign(d, on(d, f)), "clear": z, "runs": c["runs"], "neighbours": len(nb), "neighboursAhead": sum(v[0]["edge"] > 0 for v in nb.values()), "neighboursClear": sum(v[1] for v in nb.values()),
                "under200": r2(d[S50][on(d, pul() & ~above(200))].mean()), "noPullback": r2(d[S50][on(d, above(200) & ~pul())].mean())}
    J["QQQ_PB_TESTED"] = {**o, "topN": [[n, *(v for s in ("pdh", "uar_pdl") for v in (r2(sub[(n, s)][S50][on(sub[(n, s)], f)].mean()), r2(sub[(n, s)][S50].mean())))] for n in lists],
                          "topNclear": [[n, noise(sub[(n, "pdh")], f)[1], noise(sub[(n, "uar_pdl")], f)[1]] for n in lists]}
    # the checklist
    t = N[at(N, lists[30])]
    u = t[t.setup.str.startswith("uar_") & t.e9_up & t.e21_up & (t.stop_atr <= 1)].sort_values("stop_atr").drop_duplicates(["sym", "date"])
    hi, lo = u[u.checks >= 5], u[u.checks < 5]
    ya, yb = hi.groupby("year")[S50].mean(), lo.groupby("year")[S50].mean()
    w = hi[S50] > 0
    J["TOP_RS_CHECKS_HISTORY"] = {"hi": {"n": len(hi), "r": r2(hi[S50].mean()), "win": pct(w), "avgWin": r1(hi[S50][w].mean()), "avgLoss": r1(-hi[S50][~w].mean()), "r22": r2(hi[hi.year >= SPLIT][S50].mean()), "noBest3": r2(np.sort(hi[S50].to_numpy())[:-3].mean())},
                                  "lo": {"n": len(lo), "r": r2(lo[S50].mean()), "r22": r2(lo[lo.year >= SPLIT][S50].mean())}, "yearsBetter": int((ya > yb).sum()), "years": len(ya), "losingYears": ", ".join(map(str, ya[ya < 0].index))}
    # the leaders sign
    D, _ = se.build(Path("/nonexistent"), app)
    D = se.cell(D).assign(year=lambda d: d.date.dt.year)
    A = pd.read_pickle(app / "spy_linked.pkl")
    top30 = pd.DataFrame(lists[30], index=C.index, columns=C.columns)
    flag = (ll.share_linked(C.ffill().pct_change(fill_method=None), P["ix"]["SPY"]["close"].reindex(C.index).pct_change(), top30) >= ll.LEVEL).to_numpy()
    o = {}
    for k, e in (("pdh", "breaks"), ("uar", "undercuts")):
        d = se.pick(A[A.who == "top30"], e)
        m, r = flag[d.j.to_numpy() - 1], d[APP]
        x, wide = ll.by_stretch(r.to_numpy(float), d.j.to_numpy() - 1, flag), se.pick(A[A.who != "top30"], e)
        mw = flag[wide.j.to_numpy() - 1]
        y = d.date.dt.year
        g = r[m].groupby(y[m]).mean() - r[~m].groupby(y[~m]).mean()
        o[k] = {"r": r2(r[m].mean()), "listR": r2(r.mean()), "off": r2(r[~m].mean()), "n": int(m.sum()), "trim": r2(x["bw3"]), "wide": [r2(wide[APP][mw].mean()), r2(wide[APP][~mw].mean())], "behind": [int(v) for v in g[g < 0].index], "halves": [r2(r[m & (y < SPLIT)].mean() - r[~m & (y < SPLIT)].mean()), r2(r[m & (y >= SPLIT)].mean() - r[~m & (y >= SPLIT)].mean())]}
    J["LINKED_TESTED"] = {**o, "runs": ll.runs(flag[first:])}
    # the place x link map
    pick, u21 = {e: se.pick(D, e) for e in ("breaks", "undercuts")}, se.pick(D, "u21")
    J["STACK_GRID"], J["STACK_ALL"] = se.grid(D), {e: r2(x[APP].mean()) for e, x in pick.items()}
    ab = lambda x: [r2(x[x.u9][APP].mean()), r2(x[~x.u9][APP].mean())]  # noqa: E731
    J["STACK_DIP"] = {"first": ab(u21[u21.place == 1]), "rest": ab(u21[u21.place > 1])}
    J["STACK_BEST"] = {}
    for e, x in pick.items():
        g = x[(x.p == "lead10") & (x.k == "with")]
        s = g.groupby("sym")[APP].sum().idxmax()
        J["STACK_BEST"][e] = {"old": r2(g[g.year < SPLIT][APP].mean()), "now": r2(g[g.year >= SPLIT][APP].mean()), "sym": s, "without": r2(g[g.sym != s][APP].mean()), "listWithout": r2(x[x.sym != s][APP].mean()), "without3": r2(drop_top(g, 3, APP)), "n": len(g)}
    J["STACK_SHAPE"] = {e: {p: shape(x[x.p == p][APP]) for p in se.PLACES} for e, x in pick.items()}
    a, b = u21[u21.place == 1], u21[u21.place > 1]
    ten = a.p == "lead10"
    J["IND_FIRST_HISTORY"] = {"r": r2(a[APP].mean()), "n": len(a), "rest": r2(b[APP].mean()), "nRest": len(b), "top": r2(a[ten][APP].mean()), "nTop": int(ten.sum()), "low": r2(a[~ten][APP].mean()), "nLow": int((~ten).sum())}
    x = {e: d[~d.drug] for e, d in pick.items()}
    J["OWN_MOVES_HISTORY"] = {k: v for e, a_ in (("breaks", "brk"), ("undercuts", "und")) for d in [x[e]] for m in [d.c60 < .2] for k, v in
                              ((a_, r2(d[m][APP].mean())), ("n" + a_.capitalize(), int(m.sum())), (a_ + "Rest", r2(d[~m][APP].mean())))}
    # reclaims off the list
    one, same = rw.split_watch(T_top30(T, lists[30], C))
    one = one[one.days <= 10]
    day = lambda z, col=APP, v=None: one.date.map((same[col] if v is None else v).groupby(same.date).mean())[z.index]  # noqa: E731
    op, opb = rw.at_next_open(one), rw.at_next_open(same)
    r = one[APP]
    J["RECLAIM_HISTORY"] = {"n": len(one), "r": r2(r.mean()), "base": r2(day(one).mean()), "r22": r2(r[one.year >= SPLIT].mean()), "base22": r2(day(one[one.year >= SPLIT]).mean()), "open": r2(op.mean()), "openBase": r2(day(one, v=opb)[op.notna()].mean()),
                            "win": pct(r > 0), "avgWin": r1(r[r > 0].mean()), "avgLoss": r1(-r[r <= 0].mean())}
    (base / "app.json").write_text(json.dumps(J, indent=1, default=float) + "\n")
    for k, v in J.items():
        print(k, json.dumps(v, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:4])
