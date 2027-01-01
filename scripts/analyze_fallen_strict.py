"""analyze_fallen_strict.py: the ex-leader comeback with entry-day stops counted (EDGE-STRICT-STOP, 2026-12-29).

The study (leader-edges-2026-12.md) bought an ex-leader's first close back over its 200-day over a prior day's high, stop at that day's low,
and didn't count a day that traded at both prices as stopped. Daily bars can't say which came first. This finds the same signals again from
the bars alone (`events`, no numba or saved study files) and runs scripts/edge_board.py's engine both ways, ex-leaders beside never-leaders.
Writes knowledge/leader_greens/edges/fallen_strict.json, which edge_card_numbers.py puts in place of the old 200-day row.

Rerun: python3 scripts/analyze_fallen_strict.py DIR     # DIR = saved 10-year Yahoo charts; ~1 minute
Check figure: ex-leaders without entry-day stops about +0.3R on about 1,070 trades, the study's row. Study: knowledge/leader-edges-2026-12.md.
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
import edge_board as eb  # noqa: E402
import leader_edges as le  # noqa: E402
import theme_radar as tr  # noqa: E402

FIRST = "2018-01-01"
OUT = Path(__file__).resolve().parent.parent / "knowledge" / "leader_greens" / "edges" / "fallen_strict.json"


def events(c, v, rs, first: int = 0) -> list[tuple[int, str, float]]:
    """PURE. One stock's sessions where its close came back over the 200-day for the first time since the low of a FL_DEPTH+ fall:
    (session, kind, the fall as a share; kind "exl" = led before the fall, "never" = no leader day in the window, "some" = led, but not just before the peak)."""
    c, rs, out = np.asarray(c, float), np.asarray(rs, float), []
    s200 = le._sma(c, 200)
    liq = (le._sma(c * np.asarray(v, float), 50) >= le.FL_LIQ_DV) & (c >= le.FL_LIQ_PX)
    hi = pd.Series(c).rolling(252, min_periods=200).max().to_numpy()
    lead, x = liq & (rs >= le.FL_RS_LEADER) & (c >= hi), np.r_[False, (c[1:] > s200[1:]) & (c[:-1] <= s200[:-1])]
    for t in np.nonzero(x & liq)[0]:
        if t < max(first, le.FL_LOOK + 1):
            continue
        w0 = t - le.FL_LOOK + 1
        p = w0 + int(np.argmax(c[w0:t + 1]))
        if p >= t:
            continue
        lo = p + int(np.argmin(c[p:t + 1]))
        r80 = (rs[lo + 1:t + 1] >= le.FL_RS_TRIG) & (rs[lo:t] < le.FL_RS_TRIG)
        if 1 - c[lo] / c[p] < le.FL_DEPTH or not (rs[p:t] < le.FL_RS_LOST).any() or x[lo + 1:t + 1].sum() != 1 or (r80[-1] and r80.sum() == 1):
            continue
        out.append((int(t), "exl" if lead[max(p - le.FL_LEAD_PRE, w0):p + 1].any() else "some" if lead[w0:t + 1].any() else "never", float(1 - c[lo] / c[p])))
    return out


def _one(a) -> list:
    path, rs = a
    d = tr.bars_from_chart(json.loads(Path(path).read_text()))
    if d is None or len(d) < 260:
        return []
    r = rs.reindex(d.index).to_numpy(float)
    S, n = eb.series(d["open"], d["high"], d["low"], d["close"]), len(d) - 1
    rule = {**eb.EDGES["fl"]}
    out = []
    for t, kind, fall in events(d["close"], d["volume"], r, int(d.index.searchsorted(pd.Timestamp(FIRST)))):
        row = [d.index[t], Path(path).stem, kind, fall]
        for strict in (False, True):
            f = eb.find_fill(S, q := {**rule, "strict": strict}, t, n)
            row.append(np.nan if f is None else eb.walk(S, q, *f, n)[0][-1])
        out.append(row)
    return out


def study(bars: Path) -> pd.DataFrame:
    """Every signal with its R, entry-day stops not counted (`loose`) and counted (`strict`)."""
    with ProcessPoolExecutor(3) as ex:
        files = [p for p in sorted(bars.glob("*.json")) if p.stem != "QQQ"]
        C = pd.DataFrame({p.stem: s for p, s in zip(files, ex.map(_close, files, chunksize=40)) if s is not None}).sort_index()
        rs = tr.rs_rating(C.ffill(limit=5))
        jobs = [(str(bars / f"{s}.json"), rs[s]) for s in C.columns if s != "SPY"]
        return pd.DataFrame([r for x in ex.map(_one, jobs, chunksize=30) for r in x], columns=["date", "t", "kind", "fall", "loose", "strict"])


def _close(p: Path):
    d = tr.bars_from_chart(json.loads(p.read_text()))
    return None if d is None else d["close"]


def row(r: pd.Series, y: pd.Series) -> dict:
    """PURE. One group's stats under the keys edge_card_numbers.py uses."""
    top, by = r.sort_values(ascending=False), r.groupby(y).mean()
    f = lambda v, n=2: round(float(v), n)  # noqa: E731
    return {"n": len(r), "r": f(r.mean()), "md": f(r.median()), "win": f((r > 0).mean(), 3), "aw": f(r[r > 0].mean()), "al": f(r[r <= 0].mean()), "r10": f((r >= 10).mean(), 3),
            "max": f(r.max(), 0), "pf": f(r[r > 0].sum() / -r[r <= 0].sum()), "t1": f(top.iloc[1:].mean()), "t3": f(top.iloc[3:].mean()),
            "h1": f(r[y < 2022].mean()), "h2": f(r[y >= 2022].mean()), "yp": int((by > 0).sum()), "yn": len(by)}


def numbers(T: pd.DataFrame, qqq: pd.Series, luck: float) -> dict:
    """What the ex-leader card quotes for its 200-day entry, entry-day stops counted (read by edge_card_numbers.py)."""
    T = T[T["kind"].isin(("exl", "never")) & T["strict"].notna()]
    y, r, on = T["date"].dt.year, T["strict"], T["kind"] == "exl"
    up = (qqq > qqq.rolling(200).mean()).reindex(T["date"], method="ffill").to_numpy()
    f = lambda q: round(float(r[q].mean()), 2)  # noqa: E731
    bins = pd.cut(T["fall"], [0.35, 0.45, 0.55, 0.7, 1.0], include_lowest=False)
    return {"row": {"exl": row(r[on], y[on]), "never": row(r[~on], y[~on])},
            "tape": {n: [f(on & q), f(~on & q), int((on & q).sum())] for n, q in (("up", up), ("down", ~up))},
            "years": [[int(k), f(on & (y == k)), f(~on & (y == k)), int((on & (y == k)).sum())] for k in sorted(y.unique())],
            "dose": [[str(b), int((on & (bins == b)).sum()), f(on & (bins == b))] for b in bins.cat.categories], "noise": round(luck, 2)}


def main() -> int:
    T = study(Path(sys.argv[1]))
    for k in ("loose", "strict"):
        for kind in ("exl", "never"):
            d = T[(T["kind"] == kind) & T[k].notna()]
            top = d[k].sort_values(ascending=False)
            print(cc.line(f"{k}, {kind}", d, k), f" trimmed {cc.trimmed(d[k]):+.2f}, without the best 3 {top.iloc[3:].mean():+.2f}")
        y = T[T["kind"].isin(("exl", "never")) & T[k].notna()]
        g = y.groupby([y["date"].dt.year, "kind"])[k].mean().unstack().round(2)
        on, m = y["kind"] == "exl", y["date"].dt.to_period("M").astype(str)
        print(f"  ahead {(g['exl'] > g['never']).sum()}/{len(g)}, month luck {cc.month_luck(y[k], on, m) * 100:.1f}%  {g.T.to_dict()}")
    OUT.write_text(json.dumps(numbers(T, _close(Path(sys.argv[1]) / "QQQ.json"), cc.month_luck(y[k], on, m)), separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
