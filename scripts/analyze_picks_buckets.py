"""analyze_picks_buckets.py: does each nightly Picks bucket earn its place beside the tested lists? (PICKS-FROM-LISTS, 2026-12-29)

One trade for every list, so only the list differs: over the prior day's high within 5 sessions of being listed, stop at that day's low, out on
a close under the 50-day, a day touching entry and stop = stopped, 0.02 ATR slippage a side (scripts/edge_board.py's engine). Stocks above their
50-day at the signal. Every listed night counts as a signal (the fair way to compare lists on the same night: the baseline is every stock that night). Beside it, `once` =
one open trade per stock and list, as an account would hold it; there each list's trades fall on different nights, so don't compare its gaps by night.
  real   the picks history as it was written (June 2026 on), by bucket and the app's Focus list, beside tested lists on the same dates
  long   2018 on: the industry buckets rebuilt from prices (analyze_picks_sources.proxy_selection), beside the same tested lists
Tested lists: Top 30 by RS (collect_picks' filters), RS 90+, cc / w30 / fl (Live edges, first listed that night), any radar stock ($20M+ a day).
Today's stocks only: every R reads too high; the gap to "any radar stock" is the read.

Rerun: python3 scripts/analyze_picks_buckets.py real DIR     # DIR = saved 10-year Yahoo charts; seconds
       python3 scripts/analyze_picks_buckets.py long DIR     # ~1.5 minutes. Study: knowledge/picks-buckets-2026-12.md
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_char_change as cc  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
import edge_board as eb  # noqa: E402
import edge_board_replay as rp  # noqa: E402
import picks_store  # noqa: E402
import replay_picks  # noqa: E402
import theme_radar as tr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RULE = {**eb.EDGES["w30"]}
REAL_BARS = 700      # sessions kept for `real`: enough for a year of RS and 60 weekly bars before June 2026
G: dict = {}


def one_at_a_time(S: dict, days: np.ndarray, end: int) -> list[tuple[int, float]]:
    """PURE. (signal day, R) of each trade a list's days in one stock give, no new one until the last is sold. Open trades are marked."""
    out, free = [], -1
    for t in days:
        if t < free or not S["c"][t] > S["s50"][t]:
            continue
        f = eb.find_fill(S, RULE, int(t), end)
        if f is None:
            continue
        marks, out_at, _ = eb.walk(S, RULE, *f, end)
        out.append((int(t), marks[-1]))
        free = end + 1 if out_at is None else max(out_at, t + 1)
    return out


def every_day(S: dict, days: np.ndarray, end: int) -> list[tuple[int, float]]:
    """PURE. (signal day, R) of the trade from each of these days, whether or not an earlier one is still open."""
    fills = {int(t): eb.find_fill(S, RULE, int(t), end) for t in days if S["c"][t] > S["s50"][t]}
    R = {k: eb.walk(S, RULE, *f, end)[0][-1] for f in fills.values() if f for k in [f[0]]}      # the same fill day = the same trade
    return [(t, R[f[0]]) for t, f in fills.items() if f]


def _stock(j: int) -> tuple[list, list]:
    S, end = eb.series(*(G["P"][k][:, j] for k in "ohlc")), len(G["P"]["c"]) - 1
    M = {k: m[:, j] for k, m in G["M"].items()}
    return [(j, t, r) for t, r in every_day(S, np.nonzero(np.any(list(M.values()), axis=0))[0], end)], [(k, j, t, r) for k, m in M.items() for t, r in one_at_a_time(S, np.nonzero(m)[0], end)]


def top_rs(P: dict, rs: pd.DataFrame, n: int = 30) -> pd.DataFrame:
    """The Top RS list each night, as collect_picks.select_top_rs filters it."""
    C, dv = P["c"], (P["c"] * P["v"]).rolling(20, min_periods=15).mean() / 1e6
    ok = (dv >= 20) & (C >= 0.8 * C.rolling(252, min_periods=200).max()) & (C > C.rolling(50).mean())
    return aps.top_n_per_row(tr.rs_score(C.ffill(limit=5)), ok, n)


def masks(P: dict) -> dict[str, pd.DataFrame]:
    C, rs = P["c"], tr.rs_rating(P["c"].ffill(limit=5))
    dv = (C * P["v"]).rolling(20, min_periods=15).mean() / 1e6
    liquid = (dv >= 20) & (C >= 5)
    M = {"any radar stock": liquid, "any, within 20% of its high": liquid & (C >= 0.8 * C.rolling(252, min_periods=200).max()), "RS 90+": liquid & (rs >= 90), "Top 30 RS": top_rs(P, rs)}
    for name, e in (("broke a resisting 50-day", "cc"), ("back over the 30-week", "w30"), ("ex-leader over the 200-day", "fl")):
        m = np.zeros(C.shape, bool)
        for t, j, _ in rp.CHARACTER[e](P, rs):
            m[t, j] = True
        M[name] = pd.DataFrame(m, C.index, C.columns)
    ind = json.loads((ROOT / "data/themes/industry_members.json").read_text())["industries"]
    mem = {g: c for g, v in ind.items() if len(c := [t for x in v if (t := tr.yahoo_symbol(x)) in C.columns]) >= aps.MIN_GROUP_NAMES}
    R = aps.basket_returns(C, mem)
    for name, kw in (("rotation", (14, 0, 0)), ("leaders", (0, 7, 0)), ("all green", (0, 0, 4)), ("all three", (14, 7, 4))):
        sel, m = aps.proxy_selection(R, *kw), pd.DataFrame(False, C.index, C.columns)
        for g, c in mem.items():
            m[c] = m[c].to_numpy() | sel[g].to_numpy()[:, None]
        M[f"rebuilt {name}"] = m & liquid & (C >= 0.8 * C.rolling(252, min_periods=200).max())
    M["rebuilt all three, RS 90+"] = M["rebuilt all three"] & M["RS 90+"]
    return M


def real_masks(C: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DatetimeIndex]:
    D = picks_store.load_history_df(ROOT / "data/picks/history", usecols=["date", "ticker", "list_category"])
    D["t"] = D["ticker"].map(tr.yahoo_symbol)
    D = D[D["t"].isin(C.columns) & D["date"].isin(C.index.strftime("%Y-%m-%d"))]
    F = pd.concat([replay_picks.replay(d, "focus").head(100).assign(date=d) for d in sorted(D["date"].unique())])
    F["t"] = F["ticker"].map(tr.yahoo_symbol)
    F = F[F["t"].isin(C.columns)]
    out = {}
    for name, d in [("all picks", D), ("Focus list (first 100)", F), *((f"bucket: {k}", v) for k, v in D.groupby("list_category"))]:
        m = np.zeros(C.shape, bool)
        m[C.index.get_indexer(pd.to_datetime(d["date"])), C.columns.get_indexer(d["t"])] = True
        out[name] = pd.DataFrame(m, C.index, C.columns)
    return out, pd.DatetimeIndex(sorted(pd.to_datetime(D["date"].unique())))


def report(P: dict, M: dict, days: pd.DatetimeIndex) -> None:
    G.update(P={k: P[k].to_numpy(float) for k in "ohlc"}, M={k: m.to_numpy(bool) for k, m in M.items()})
    with ProcessPoolExecutor(4) as ex:          # forked after G is set, so the workers share the frames
        got = list(ex.map(_stock, range(P["c"].shape[1]), chunksize=20))
    E, O = pd.DataFrame([r for x, _ in got for r in x], columns=["j", "t", "r"]), pd.DataFrame([r for _, x in got for r in x], columns=["list", "j", "t", "r"])
    E["date"] = P["c"].index[E["t"]]
    y, any_ = E["date"].dt.year, G["M"]["any radar stock"][E["t"], E["j"]]
    night, year = E[any_].groupby("t")["r"].mean(), E[any_].groupby(y)["r"].mean()
    for name, m in G["M"].items():
        d, o = E[m[E["t"], E["j"]]], O.loc[O["list"] == name, "r"]
        if len(d) < 30:
            print(f"{name:<34} {len(d)} signals")
            continue
        b = d.groupby(y[d.index])["r"].mean()
        print(cc.line(name, d, "r"), f" same night {(d['r'] - d['t'].map(night)).mean():+.2f}  ahead {(b > year.reindex(b.index)).sum()}/{len(b)}  a night {M[name].loc[days].sum(axis=1).mean():.1f}  once {o.mean():+.2f} ({len(o):,})")


def main() -> int:
    mode, P = sys.argv[1], rp.panel_from_bars(Path(sys.argv[2]))
    P = {k: v.drop(columns=["SPY", "QQQ"], errors="ignore").iloc[-REAL_BARS if mode == "real" else 0:] for k, v in P.items()}
    C, M = P["c"], masks(P)
    if mode == "long":
        days = C.index[C.index >= "2018-02-01"]
        M = {k: m & (C.index >= days[0])[:, None] for k, m in M.items()}
    else:
        X, days = real_masks(C)
        M = {**X, **{k: m & np.isin(C.index, days)[:, None] for k, m in M.items()}}
        M["all picks, RS 90+"], M["all picks, under RS 90"] = X["all picks"] & M["RS 90+"], X["all picks"] & ~M["RS 90+"]
    print(f"{mode}: {days[0]:%Y-%m-%d} to {days[-1]:%Y-%m-%d}, {len(days)} nights")
    report(P, M, days)
    return 0


if __name__ == "__main__":
    sys.exit(main())
