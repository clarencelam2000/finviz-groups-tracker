"""analyze_billboard_signs.py — do the breadth thrust and the QQQ pullback earn a place on the Billboard, and which
clock should the "QQQ overbought after a long calm run" sign use? (BILLBOARD-SIGNS, 2026-12-23)

Research only. Owner go-ahead 2026-12-23. knowledge/market-breadth-study-2026-12.md found two good-side market
readings on INDEX MEMBERS and never judged either against the app bar (working agreement rule 15). This script
judges them on the list the app picks from (radar Top 30 by the prior day's RS), with the bar's own checks, and
tests the owner's question on the overbought sign: should the calm count start at the FIRST close 8% under the high?

Signs (all read at the PRIOR session's close; no look-ahead):
  thrust     Nasdaq-100 % above the 50-day first closes over `hi` within `span` sessions of a close under `lo`
             (60 / 20 / 15), on for WINDOW sessions from that close (agm.p50_thrust: one event per washout)
  pullback   a QQQ close `dd` or more under its 252-session closing high within the last `win` sessions (8% / 20)
  pullback in an uptrend: the pullback while QQQ closes above its 200-day average (found here, one of about a dozen
             combinations tried; read its neighbours, not the one cell)
  washout    Nasdaq-100 % above the 50-day under 20 within 20 sessions (comparison only)
Clocks for the overbought sign (QQQ RSI(14) > 70 and more than 120 sessions since ...):
  last       the last close 8%+ under the high (the shipped, tested rule)
  first      the first such close since QQQ's last 252-session closing high (the owner's question)
  low        the lowest close since then (running low, known that day)
  recovered  the first new 252-session closing high after an 8% drop (nothing counts until it is made)

Trades: analyze_overheat_twin_sweep.radar_trades_topn (Focus gate, U&R of the prior low and prior-day-high breaks,
exits a close under the 50 SMA or 21 EMA, 0.02 ATR slippage a side, every trigger its own trade), 2017 -> 2026,
halves 2017-21 / 2022-26. Edge = R with the sign on minus the list's own R. Noise = the edge's 5th / 95th percentile
over NOISE_SHIFTS circular shifts of the on-sessions. drop1/3 = edge without the sign's best 1 / 3 trades.
QQQ table: return over the next 20 sessions after the event close, against every session (START, 2004) and against
sessions with QQQ 8%+ off its high in the last 20 (the fairer control: a thrust always follows a selloff).

Constants are in-file (research only, no app effect).

Rerun (bars ~10 min, then ~3 min; steps 1-2 are the breadth study's):
    python3 scripts/breadth_bars.py --cache CACHE --file SYMS.txt    # index members (dots as dashes) + radar names + QQQ SPY
    python3 scripts/analyze_market_breadth.py --build --breadth-dir BREADTH_DIR --bars-cache CACHE
    python3 scripts/analyze_billboard_signs.py --breadth-dir BREADTH_DIR --cache CACHE --out OUT
Check figure: Top 30, pdh, 50 SMA exit, clock "last": n 1,112, about -0.57R (the study's § 4b-4c).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_late_overheat as alo  # noqa: E402
import analyze_market_breadth as amb  # noqa: E402
import analyze_market_breadth_gates as agm  # noqa: E402
import analyze_overheat_twin_sweep as tw  # noqa: E402
import market_state as ms  # noqa: E402

WINDOW = 20                      # sessions a thrust stays "on"
THRUST_REF = (20, 60, 15)        # lo, hi, span (the breadth study's definition)
PULL_REF = (0.08, 20)            # drop, window
CLOCKS = ("last", "first", "low", "recovered")
CALM = 120
RSI_HOT = 70
SPLIT = 2022
MIN_HALF = 30


def clock_since(close: np.ndarray, drop=0.08, window=ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN) -> dict[str, np.ndarray]:
    """PURE. Sessions since the reset, per bar, for each clock in CLOCKS (inf before the first drop; 0 for
    `recovered` between a drop and the next new high). An episode opens at the first close `drop` under the rolling
    closing high and ends at the next new closing high."""
    c = np.asarray(close, float)
    peak = pd.Series(c).rolling(window, min_periods=min_periods).max().to_numpy()
    out = {k: np.full(len(c), np.inf) for k in CLOCKS}
    last = first = low = rec = None
    in_ep = False
    for i, x in enumerate(c):
        if np.isfinite(peak[i]):
            if in_ep and x >= peak[i]:
                in_ep, rec = False, i
            if x / peak[i] - 1 <= -drop:
                last = i
                if not in_ep:
                    in_ep, first, low = True, i, i
            if in_ep and x < c[low]:
                low = i
        for k, v in (("last", last), ("first", first), ("low", low)):
            if v is not None:
                out[k][i] = i - v
        if in_ep:
            out["recovered"][i] = 0
        elif rec is not None:
            out["recovered"][i] = i - rec
    return out


def within(event: np.ndarray, win: int) -> np.ndarray:
    """PURE. True from an event session until `win` sessions after it."""
    s = agm.sessions_since(np.asarray(event, bool))
    return np.nan_to_num(np.asarray(s, float), nan=np.inf) <= win


def drop_top_edge(r: np.ndarray, base: float, k: int) -> float:
    """PURE. Edge over `base` without the k best trades."""
    r = np.sort(np.asarray(r, float)[np.isfinite(r)])
    return float(r[:-k].mean() - base) if len(r) > k else np.nan


def cell(t: pd.DataFrame, ex: str, mask: np.ndarray, valid: np.ndarray) -> dict:
    """One sign on one list / setup / exit: R, edge, noise band, halves, years, top-trade dependence."""
    r, p, y = t[ex].to_numpy(float), t["prior"].to_numpy(int), t["year"].to_numpy(int)
    ok = np.isfinite(r) & (p >= 0)
    r, p, y = r[ok], p[ok], y[ok]
    m = mask & valid
    on = m[p]
    s, c = tw.session_sums(p, r, len(mask))
    base = float(r.mean())
    out = {"n": int(on.sum()), "base": base, "runs": tw.runs(m[valid]), "share": float(m[valid].mean() * 100)}
    if not on.any():
        return out
    lo, hi = tw.noise_band(m, s, c, base, valid)
    d = {"r": float(r[on].mean()), "rest": float(r[~on].mean()), "p05": lo, "p95": hi,
         "win": float((r[on] > 0).mean() * 100), "base_win": float((r > 0).mean() * 100),
         "big": float((r[on] >= 10).mean() * 100), "base_big": float((r >= 10).mean() * 100),
         "avgw": float(r[on & (r > 0)].mean()) if (on & (r > 0)).any() else np.nan,
         "drop1": drop_top_edge(r[on], base, 1), "drop3": drop_top_edge(r[on], base, 3)}
    d["edge"] = d["r"] - base
    for h, hm in (("h1", y < SPLIT), ("h2", y >= SPLIT)):
        k = on & hm
        d[h] = float(r[k].mean() - r[hm].mean()) if k.sum() >= MIN_HALF else np.nan
    yrs = [yy for yy in np.unique(y) if (on & (y == yy)).any()]
    d["better"] = sum(r[on & (y == yy)].mean() > r[y == yy].mean() for yy in yrs)
    d["years"] = len(yrs)
    return {**out, **d}


def f(x, nd=2):
    return tw._fmt(x, nd)


HDR = ("| sign | list | n | R | list R | edge | noise 5th / 95th | halves | years better | without best 1 / 3 | "
       "win (list) | 10R+ (list) | runs | sessions on |\n" + "|---" * 14 + "|")


def line(name: str, top: int, d: dict) -> str:
    if not d["n"]:
        return f"| {name} | Top {top} | 0 |" + " |" * 11
    star = "*" if d["edge"] > d["p95"] or d["edge"] < d["p05"] else ""
    return (f"| {name} | Top {top} | {d['n']:,} | {f(d['r'])} | {f(d['base'])} | {f(d['edge'])}{star} | "
            f"{f(d['p05'])} / {f(d['p95'])} | {f(d['h1'])} / {f(d['h2'])} | {d['better']}/{d['years']} | "
            f"{f(d['drop1'])} / {f(d['drop3'])} | {d['win']:.0f}% ({d['base_win']:.0f}%) | "
            f"{d['big']:.1f}% ({d['base_big']:.1f}%) | {d['runs']} | {d['share']:.1f}% |")


def index_rows(p50: pd.Series, etf: pd.DataFrame, dd: np.ndarray, start=amb.START) -> list[str]:
    """QQQ over the 20 sessions after a thrust, for neighbouring definitions, vs all sessions and vs pullback sessions."""
    c = etf["close"]
    fwd = (c.shift(-20) / c - 1) * 100
    ok = (c.index >= start) & fwd.notna()
    pull = within(np.nan_to_num(dd, nan=0.0) <= -0.08, 20)
    md = ["| event | times | QQQ after 20 sessions | up | 2004–15 | 2016–26 |", "|---" * 6 + "|"]

    def row(name, m):
        v = fwd[m & ok]
        a, b = v[v.index < "2016"], v[v.index >= "2016"]
        cut = lambda x: f"{x.mean():+.1f}%, {(x > 0).mean() * 100:.0f}% of {len(x)}" if len(x) else "–"  # noqa: E731
        return f"| {name} | {len(v):,} | {v.mean():+.2f}% | {(v > 0).mean() * 100:.0f}% | {cut(a)} | {cut(b)} |"
    md += [row("any session", np.ones(len(c), bool)), row("any session, QQQ 8%+ off its high in the last 20", pull)]
    for lo in (15, 20, 25, 30):
        for hi in (50, 55, 60, 65, 70):
            for span in (10, 15, 20):
                if sum(a != b for a, b in zip((lo, hi, span), THRUST_REF)) <= 1:
                    md.append(row(f"thrust {lo} → {hi} in {span}", agm.p50_thrust(p50, lo, hi, span).to_numpy()))
    return md


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--breadth-dir", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    qqq = pd.read_csv(a.cache / "QQQ.csv.gz", index_col="date")
    ndx = pd.read_csv(a.breadth_dir / "breadth_ndx.csv", index_col="date")
    spx = pd.read_csv(a.breadth_dir / "breadth_spx.csv", index_col="date")
    F = agm.market_frame(qqq, ndx, spx)
    cal, p50 = F.index, F["ndx_p50"]
    rsi, dd = F["qqq_rsi"].to_numpy(float), F["qqq_dd"].to_numpy(float)
    c = qqq["close"]
    a50, a200 = (c > c.rolling(50).mean()).to_numpy(), (c > c.rolling(200).mean()).to_numpy()
    above = lambda n: (c > c.rolling(n).mean()).to_numpy()  # noqa: E731
    valid = tw.scored_priors(cal, alo.TRADES_FROM)
    T = tw.radar_trades_topn(a.cache, a.out)
    T["prior"], T["year"] = tw.prior_index(cal, T["date"]), T["date"].str[:4].astype(int)

    thr = lambda lo=20, hi=60, sp=15, w=WINDOW: within(agm.p50_thrust(p50, lo, hi, sp).to_numpy(), w)  # noqa: E731
    pul = lambda d=0.08, w=20: within(np.nan_to_num(dd, nan=0.0) <= -d, w)  # noqa: E731
    clocks = clock_since(c.to_numpy())
    ref = {"thrust (20 → 60 in 15), 20 sessions": thr(), "pullback (QQQ 8% off, last 20)": pul(),
           "washout (under 20%, last 20)": within((p50 < 20).to_numpy(), 20),
           "pullback, QQQ above its 200-day": pul() & a200}
    doses = {
        "Thrust, neighbours": {**{f"from under {x}": thr(lo=x) for x in (15, 20, 25, 30)},
                               **{f"to over {x}": thr(hi=x) for x in (50, 55, 60, 65, 70)},
                               **{f"within {x} sessions": thr(sp=x) for x in (10, 15, 20)},
                               **{f"on for {x} sessions": thr(w=x) for x in (5, 10, 20, 40)}},
        "Pullback, neighbours": {**{f"{x:.0%} off, last 20": pul(d=x) for x in (.05, .06, .08, .10, .12, .15)},
                                 **{f"8% off, last {x}": pul(w=x) for x in (0, 5, 10, 20, 40, 60)}},
        "Do they add to each other, and to the trend?": {
            "thrust and pullback": thr() & pul(), "thrust, no pullback": thr() & ~pul(), "pullback, no thrust": pul() & ~thr(),
            "pullback, QQQ above its 50-day": pul() & a50, "pullback, QQQ below its 50-day": pul() & ~a50,
            "pullback, QQQ above its 200-day": pul() & a200, "pullback, QQQ below its 200-day": pul() & ~a200,
            "QQQ below its 50-day, no pullback": ~a50 & ~pul(), "QQQ above its 50-day (any)": a50},
        "Pullback in an uptrend (QQQ above its long average), neighbours": {
            **{f"{x:.0%} off, last 20, above 200-day": pul(d=x) & a200 for x in (.05, .06, .08, .10, .12)},
            **{f"8% off, last {x}, above 200-day": pul(w=x) & a200 for x in (0, 5, 10, 20, 40, 60)},
            **{f"8% off, last 20, above {n}-day": pul() & above(n) for n in (100, 150, 200, 250)},
            "above 200-day, no pullback": a200 & ~pul(), "above 200-day (any)": a200, "below 200-day (any)": ~a200},
        "Overbought sign: which clock?": {
            **{f"RSI > 70, > {CALM} since {k}": (np.nan_to_num(rsi) > RSI_HOT) & (clocks[k] > CALM) for k in CLOCKS},
            "RSI > 70, first says on, last says off": (np.nan_to_num(rsi) > RSI_HOT) & (clocks["first"] > CALM) & ~(clocks["last"] > CALM),
            "RSI > 70, neither calm": (np.nan_to_num(rsi) > RSI_HOT) & ~(clocks["first"] > CALM)},
    }
    BY_YEAR = [k for k in ref if not k.startswith("washout")]
    sub = {(n, s): T[T[f"top{n}"] & (T.setup == s)] for n in tw.TOP_NS for s in agm.SETUPS}
    md = ["# Billboard signs: thrust, pullback, and the overbought sign's clock (BILLBOARD-SIGNS)", "",
          "Written by `scripts/analyze_billboard_signs.py`. `*` = outside the shuffled-noise band. Halves = edge in "
          "2017–21 / 2022–26. Every sign is read at the prior close.", ""]
    for s in agm.SETUPS:
        for ex in agm.EXITS:
            md += [f"## {s}, {ex}: every list", "", HDR]
            md += [line(k, n, cell(sub[(n, s)], ex, m, valid)) for k, m in ref.items() for n in tw.TOP_NS] + [""]
    for title, group in doses.items():
        for s in agm.SETUPS:
            for ex in (agm.EXITS if "clock" in title or "uptrend" in title else ("r_sma50",)):
                md += [f"## {title} · {s}, {ex}, Top 30", "", HDR]
                md += [line(k, 30, cell(sub[(30, s)], ex, m, valid)) for k, m in group.items()] + [""]
    md += ["## By year, Top 30, 50 SMA exit (R with the sign on, n; list R)", "",
           "| year | " + " | ".join(f"{k.split(' (')[0].replace('pullback, QQQ', 'pullback +')} {s}" for k in BY_YEAR for s in agm.SETUPS) + " |", "|---" * 7 + "|"]
    for yy in [*sorted(T["year"].unique()), "all but 2020"]:
        cs = []
        for m in (ref[k] for k in BY_YEAR):
            for s in agm.SETUPS:
                t = sub[(30, s)]
                t = t[((t.year != 2020) if yy == "all but 2020" else (t.year == yy)) & t.r_sma50.notna()]
                on = m[t["prior"].to_numpy(int)]
                cs.append(f"{f(t.r_sma50[on].mean())} ({on.sum()}); {f(t.r_sma50.mean())}" if on.any() else f"–; {f(t.r_sma50.mean())}")
        md.append(f"| {yy} | " + " | ".join(cs) + " |")
    md += ["", "## QQQ itself after a thrust", ""] + index_rows(p50, qqq, dd)
    md += ["", "## State at the last bar", "", f"{cal[-1]}: Nasdaq-100 % above 50-day {p50.iloc[-1]:.1f}; QQQ {dd[-1] * 100:.1f}% from its "
           f"high; RSI {rsi[-1]:.1f}; " + "; ".join(f"{k}: {'on' if m[-1] else 'off'}" for k, m in ref.items())
           + f"; 200-day {c.rolling(200).mean().iloc[-1]:.2f} vs close {c.iloc[-1]:.2f}; sessions since " + ", ".join(f"{k} {clocks[k][-1]:.0f}" for k in CLOCKS)
           + "; last thrust " + str(cal[agm.p50_thrust(p50).to_numpy()][-1]), ""]
    (a.out / "billboard_signs.md").write_text("\n".join(md))
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
