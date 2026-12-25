"""run_lab.py — the app's Top RS figures on companies as they were: runs the studies' own scripts through patch.install() (DATED-UNIVERSE-RERUN; ours).
Rerun: python3 run_lab.py dated|today pub|early|first OUT    after build_lab.py ... 100 OUT. Writes OUT/<arm>_<window>/lab.json and the studies' own reports."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import install

LAST_YEAR = {"pub": 2026, "early": 2017, "first": 2007}
APP = "r_eng_no2c"


def two(d, m, r=APP):
    """PURE. [R with, trades with, R without, trades without] of trade table d by mask m."""
    m = np.asarray(m, bool)
    x = d[r].to_numpy(float)
    f = lambda v: round(float(np.nanmean(v)), 2) if len(v) else None  # noqa: E731
    return [f(x[m]), int(m.sum()), f(x[~m]), int((~m).sum())]


def halves(d, m, r=APP, split=2022):
    """PURE. two() before `split` and since."""
    y = d.year.to_numpy()
    m = np.asarray(m, bool)
    return [two(d[y < split], m[y < split], r), two(d[y >= split], m[y >= split], r)]


def years_ahead(d, m, r=APP):
    """PURE. (years the marked trades beat the rest, years with both)."""
    m = np.asarray(m, bool)
    a, b = d[m].groupby("year")[r].mean(), d[~m].groupby("year")[r].mean()
    x = (a - b).dropna()
    return [int((x > 0).sum()), len(x)]


def row(d, m, r=APP):
    return {"all": two(d, m, r), "halves": halves(d, m, r), "years": years_ahead(d, m, r)}


def main(arm, window, out):
    P = install(arm, window)
    import analyze_entries_exits as ee
    ee.symbols = lambda: [*P["F"]["close"].columns, "SPY", "QQQ"]
    import analyze_leaders_linked as ll
    import analyze_reclaim_watch as rw
    import analyze_spy_linked as sl
    import analyze_stacked_edges as se
    import market_state as ms
    from analyze_rank_volume import app_list
    base = Path(out) / f"{arm}_{window}"
    app = base / "top100"
    ly = LAST_YEAR[window]
    T = pd.read_pickle(app / "trades.pkl")
    if T.year.max() > ly:
        T = T[T.year <= ly]
        T.to_pickle(app / "trades.pkl")
    nil = Path("/nonexistent")
    if not (base / "spy_linked.md").exists():
        sl.main(["--cache", str(nil), "--app", str(app), "--md", str(base / "spy_linked.md")])
    D, signs = se.build(nil, app)
    D = se.cell(D).assign(year=lambda d: d.date.dt.year)
    (base / "stacked.md").write_text("\n".join(se.tables(D) + signs))
    J = {"arm": arm, "window": window, "first": str(T.date.min().date()), "last": str(T.date.max().date())}
    J["stack"] = {"grid": se.grid(D), "all": {e: [round(float(se.pick(D, e)[APP].mean()), 2), len(se.pick(D, e))] for e in ("breaks", "undercuts")}}
    und, brk, u21 = se.pick(D, "undercuts"), se.pick(D, "breaks"), se.pick(D, "u21")
    J["place"] = {"u21 #1 in industry": row(u21, u21.place == 1), "u21 #1 and top 10": row(u21, u21.p == "lead10"), "breaks #1 in industry": row(brk, brk.place == 1), "breaks #1 and top 10": row(brk, brk.p == "lead10"),
                  "undercuts #1 and top 10": row(und, und.p == "lead10")}
    J["link"] = {"breaks 0.5+": row(brk, brk.k == "with"), "undercuts 0.5+": row(und, und.k == "with"),
                 "breaks under 0.2": row(brk[~brk.drug], brk[~brk.drug].c60 < .2), "undercuts under 0.2": row(und[~und.drug], und[~und.drug].c60 < .2)}
    J["dip"] = {"first": row(u21[u21.place == 1], u21[u21.place == 1].u9), "rest": row(u21[u21.place > 1], u21[u21.place > 1].u9)}
    J["sign 40% follow SPY"] = {"breaks": row(brk, brk.sign), "undercuts": row(und, und.sign)}
    F = {k: v.reindex(P["ix"]["SPY"].index) for k, v in P["F"].items()}
    top30 = app_list(F, 30).fillna(False).to_numpy(bool)
    C = F["close"]
    N = T[T.now]
    t = N[top30[N.j.to_numpy() - 1, C.columns.get_indexer(N.sym)]]
    q = P["ix"]["QQQ"]["close"].reindex(C.index).ffill()
    since = [i if v is None else v for i, v in enumerate(ms.sessions_since_drop(q.tolist()))]
    hot = np.array([bool(r is not None and r > ms.OB_RSI_LEVEL and s > ms.OB_CALM_SESSIONS) for r, s in zip(ms.rsi_wilder(q.tolist()), since)])
    pull = np.asarray(ll.pullback(q), bool)
    lists = {"pdh": t[t.setup == "pdh"], "uar_pdl": t[t.setup == "uar_pdl"]}
    J["top30"] = {k: [round(float(d.r_s50.mean()), 2), len(d), round(float(d[APP].mean()), 2)] for k, d in lists.items()}
    for n, flag in (("QQQ overbought", hot), ("QQQ pullback above 200-day", pull)):
        J[n] = {k: row(d, flag[d.j.to_numpy() - 1], "r_s50") for k, d in lists.items()}
    u = t[t.setup.str.startswith("uar_") & t.e9_up & t.e21_up & (t.stop_atr <= 1)].sort_values("stop_atr").drop_duplicates(["sym", "date"])
    J["checks 5-6 of 6"] = row(u, u.checks >= 5, "r_s50")
    one, same = rw.split_watch(T_top30(T, top30, C))
    one = one[one.days <= 10]
    J["reclaim off the list"] = {"base": round(float(same[APP].mean()), 2), "base22": round(float(same[same.year >= 2022][APP].mean()), 2), "r": round(float(one[APP].mean()), 2), "n": len(one), "r22": round(float(one[one.year >= 2022][APP].mean()), 2)}
    (base / "lab.json").write_text(json.dumps(J, indent=1, default=float))
    print(json.dumps(J, indent=1, default=float))


def T_top30(T, top30, C):
    """The Top 30 build's table out of the Top 100 one: `now` = on the Top 30 the evening before, `recent` = on it within 25 closes."""
    i, p = C.columns.get_indexer(T.sym), T.j.to_numpy() - 1
    rec = pd.DataFrame(top30).rolling(25, min_periods=1).max().to_numpy(bool)
    return T.assign(now=T.now.to_numpy(bool) & top30[p, i], recent=T.recent.to_numpy(bool) & rec[p, i])


if __name__ == "__main__":
    main(*sys.argv[1:4])
