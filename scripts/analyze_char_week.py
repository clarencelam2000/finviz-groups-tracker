"""analyze_char_week.py — change of character on WEEKLY bars, in R (CC-WEEK, 2026-12-29)

The daily finding (scripts/analyze_char_change.py): breaking a 50-day that had held a stock down 3+ times beat other 50-day breaks.
Same question on weekly closes, for the averages weekly traders watch:
  w10 10-week (about the 50-day), w30 30-week (Weinstein; Minervini's 150-day), w40 40-week (about the 200-day), e21 21-week EMA
Rules are char_read.read() on weekly bars (Friday closes, weekly ATR): a visit = within 0.25 ATR, held = 0.5 ATR off again, broken = two
weekly closes past. Only the failed-break window differs: char_read.WEEK_FAIL weeks.
Trades run on DAILY bars, from the Friday that settles the signal:
  over   first trade over that week's high within LOOK sessions, stop at that week's low (tested as the daily list's twin)
  close  bought at that Friday's close, stop at that week's low
Exits: x50 first daily close under the 50-day; xw first weekly close under the average that was broken. A day that touches entry and stop
counts as stopped. SLIP 0.02 daily ATR a side. $5+, $20M+ a day, RS rating RS_MIN+ at the signal.
Universe: TODAY'S radar members, 10 years: every R reads too high; the gap between 3+ holds and fewer is the finding.

    python3 scripts/analyze_char_week.py build --bars DIR --out FILE.pkl     # DIR = theme_radar.py --bars-cache folder, 10y charts
    python3 scripts/analyze_char_week.py report --out FILE.pkl     # was resistance vs wasn't, all four averages
    python3 scripts/analyze_char_week.py back   --out FILE.pkl     # the finding: back over the 30-week, by RS; writes week_numbers.json
    python3 scripts/analyze_char_week.py early  --out FILE.pkl --breaks cc.entries.pkl   # CC-EARLY-TAPE; writes early_numbers.json
    python3 scripts/analyze_char_week.py features --bars DIR --out FILE.pkl --log
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_char_change as cc  # noqa: E402
import char_read as cr  # noqa: E402
import edge_board as eb  # noqa: E402
import theme_radar as tr  # noqa: E402

LOOK = 20         # sessions the buy over the week's high may take
RS_MIN = 60
MIN_WEEKS = cr.WEEK_MIN
MAS = {"w10": 10, "w30": 30, "w40": 40, "e21": 21}
ANY_EVERY = 6     # the baseline takes one Friday in this many per stock
NAMES = {"w10": "10-week", "w30": "30-week", "w40": "40-week", "e21": "21-week EMA"}


def wlines(w: pd.DataFrame) -> dict:
    """PURE. The weekly averages and weekly Wilder ATR, NaN until there is enough history (an EMA from 2 × its span)."""
    c = w["close"].to_numpy(float)
    out = {k: pd.Series(c).rolling(n).mean().to_numpy() for k, n in MAS.items() if k[0] == "w"}
    e = pd.Series(c).ewm(span=21, adjust=False).mean().to_numpy().copy()
    e[:41] = np.nan
    return {**out, "e21": e, "atr": cr.lines(w["high"], w["low"], w["close"])["atr"]}


def run(o, h, l, c, a, out, t: int, look: int, line: float, stop: float) -> float:  # noqa: E741
    """PURE. R of one trade. look 0 = bought at close t, else at the first trade over `line` in the next `look` sessions. out[i] = the
    exit rule's close. Entry and stop on the same day = stopped."""
    n, k, e = len(c), t, c[t]
    if look:
        k = next((i for i in range(t + 1, min(n, t + 1 + look)) if h[i] > line), None)
        if k is None:
            return float("nan")
        if l[t + 1:k].min(initial=np.inf) <= stop:      # the week's low went first: no setup left
            return float("nan")
        e = max(o[k], line)
    slip = cc.SLIP * a[t]
    e += slip
    risk = e - stop
    if not risk > 0:
        return float("nan")
    for i in range(k if look else k + 1, n):
        if l[i] <= stop:
            return (min(o[i], stop) - slip - e) / risk if i > k else (stop - slip - e) / risk
        if out[i] and i > (k if not look else k - 1):
            return (c[i] - slip - e) / risk
    return (c[-1] - e) / risk


def hash_week(t: str) -> int:
    """PURE. Which of the ANY_EVERY weeks this stock is sampled on, so the baseline covers every week of the calendar."""
    return sum(map(ord, t)) % ANY_EVERY


def stock(path: str) -> tuple | None:
    df = tr.bars_from_chart(json.loads(Path(path).read_text()))
    if df is None or len(df) < 330:
        return None
    df = df.ffill()
    w = cr.weekly(df)
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))  # noqa: E741
    D, W, last = cr.lines(h, l, c), wlines(w), w["last"].to_numpy()
    wh, wl, wc = (w[k].to_numpy(float) for k in ("high", "low", "close"))
    dv, rows = (df["close"] * df["volume"]).rolling(20).mean().to_numpy() / 1e6, []
    under50 = c < D["s50"]
    S = eb.series(o, h, l, c)
    held = cr.resist_breaks(h, l, c, D["s50"], D["atr"])
    app = lambda t: eb.trade(S, "w30", t, len(c) - 1).get("r", np.nan)  # noqa: E731

    def app_exits(t):       # the same entry with the app's own exits
        f = eb.find_fill(S, rule := {**eb.EDGES["w30"], "exit": "app"}, t, len(c) - 1)
        return np.nan if f is None else eb.walk(S, rule, *f, len(c) - 1)[0][-1]
    for ma in MAS:
        vis: list = []
        cr.read(wh, wl, wc, W[ma], W["atr"], vis, fail=cr.WEEK_FAIL)
        uw = np.zeros(len(c), bool)
        uw[last] = wc < W[ma]
        for v in vis:
            k = v["at"]
            t = last[k]
            if v["side"] < 0 or v["kind"] == "again" or k < MIN_WEEKS or c[t] < cc.MIN_PX or not dv[t] >= cc.MIN_DV_M:
                continue
            r = {"t": Path(path).stem, "date": df.index[t], "ma": ma, "kind": v["kind"], "was": v["was"], "up50": not under50[t]}
            for name, out in (("x50", under50), ("xw", uw)):
                for e, look in (("over", LOOK), ("close", 0)):
                    r[f"{e}_{name}"] = run(o, h, l, c, D["atr"], out, t, look, wh[k], wl[k]) if name == "xw" or not under50[t] else np.nan
            # weeks spent under the average before this cross, and how far under its 52-week closing high it stands
            u = v["i"] - 1
            while u >= 0 and wc[u] < W[ma][u]:
                u -= 1
            r["under"], r["off"] = v["i"] - 1 - u, wc[k] / wc[max(0, k - 51):k + 1].max() - 1
            if ma == "w30" and v["kind"] == "cross":
                r["app"], r["xapp"], r["cc"] = app(t), app_exits(t), cr.both(t, held)
            rows.append(r)
        for k in range(MIN_WEEKS + hash_week(Path(path).stem), len(w), ANY_EVERY):      # the baseline: any Friday close above the average
            t = last[k]
            if not wc[k] >= W[ma][k] or c[t] < cc.MIN_PX or not dv[t] >= cc.MIN_DV_M:
                continue
            r = {"t": Path(path).stem, "date": df.index[t], "ma": ma, "kind": "any", "was": 0, "up50": not under50[t], "under": 0, "off": wc[k] / wc[max(0, k - 51):k + 1].max() - 1}
            for name, out in (("x50", under50), ("xw", uw)):
                r[f"over_{name}"] = run(o, h, l, c, D["atr"], out, t, LOOK, wh[k], wl[k]) if name == "xw" or not under50[t] else np.nan
            if ma == "w30":
                r["app"] = app(t)
            rows.append(r)
    return Path(path).stem, df["close"], rows


def build(bars: Path, out: Path) -> None:
    with ProcessPoolExecutor(3) as ex:
        got = [x for x in ex.map(stock, sorted(str(f) for f in bars.glob("*.json")), chunksize=20) if x]
    C = pd.DataFrame({x[0]: x[1] for x in got}).sort_index()
    T = pd.DataFrame([r for x in got for r in x[2]])
    i, j = C.index.get_indexer(T["date"]), C.columns.get_indexer(T["t"])
    T["rs"] = tr.rs_rating(C).to_numpy()[i, j]
    spy = C["SPY"].ffill()
    T["spy_dd"] = (spy / spy.rolling(252, min_periods=60).max() - 1).to_numpy()[i] * 100      # SPY under its 52-week closing high, %
    m = C.rolling(200).mean()
    T["a200"] = (C > m).where(C.notna() & m.notna()).mean(axis=1).to_numpy()[i] * 100    # of the stocks with a 200-day, the share above it (as char_read.above_200)
    T.to_pickle(out)
    print(f"{len(got)} stocks, {len(T):,} rows, {T['date'].min():%Y-%m-%d} to {T['date'].max():%Y-%m-%d}")


def compare(X: pd.DataFrame, on: pd.Series, col: str, tag: str) -> None:
    X = X[X[col].notna()]
    on = on[X.index]
    a, b = X[on], X[~on]
    if min(len(a), len(b)) < 30:
        print(f"  {tag}: {len(a)} / {len(b)} trades")
        return
    y, m = X["date"].dt.year, X["date"].dt.to_period("M").astype(str)
    ya, yb = a.groupby(y[on])[col].mean(), b.groupby(y[~on])[col].mean()
    k = ya.index.intersection(yb.index)
    print(cc.line(f"{tag} 3+ holds", a, col))
    print(cc.line(f"{tag} fewer", b, col))
    print(f"      ahead {(ya[k] > yb[k]).sum()}/{len(k)} years; same month's others {(a[col] - m[on].map(b.groupby(m[~on])[col].mean())).mean():+.2f}R; "
          f"month luck {cc.month_luck(X[col], on, m) * 100:.1f}%; trimmed {cc.trimmed(a[col]):+.2f} / {cc.trimmed(b[col]):+.2f}")


def report(T: pd.DataFrame) -> None:
    for ma in MAS:
        for rs in (RS_MIN, 90):
            X = T[(T["ma"] == ma) & (T["kind"] == "cross") & (T["rs"] >= rs)]
            print(f"\n{NAMES[ma]}, two weekly closes above, RS {rs}+")
            for col in ("over_x50", "over_xw", "close_x50", "close_xw"):
                compare(X, X["was"] >= cr.MIN_HELD, col, col)
        X = T[(T["ma"] == ma) & T["kind"].isin(("changed", "first")) & (T["rs"] >= RS_MIN)]
        print(f"\n{NAMES[ma]}, first weekly hold from above, RS {RS_MIN}+ (3+ holds = had been resistance)")
        for col in ("over_x50", "over_xw"):
            compare(X, X["kind"] == "changed", col, col)


CARD = Path(__file__).resolve().parent.parent / "knowledge" / "character_change" / "week_numbers.json"
STUDY = "CC-WEEK 2026-12-29"
RS_STEPS = ((45, 59), (60, 74), (75, 89), (90, 99))


def back(T: pd.DataFrame) -> None:
    """The finding: a leader back over its 30-week, bought as Live edges does (over the prior day's high within 5 sessions, stop at that
    day's low, 50-day exit, a day touching both = stopped), against any Friday close above the 30-week at the same RS."""
    W = T[(T["ma"] == "w30") & T["kind"].isin(("cross", "any")) & T["app"].notna()]
    X, B = W[W["kind"] == "cross"], W[W["kind"] == "any"]
    st = lambda d: {"n": len(d), "r": round(d["app"].mean(), 2), "win": round((d["app"] > 0).mean(), 2), "aw": round(d["app"][d["app"] > 0].mean(), 1)}  # noqa: E731
    out = {"entry": "over prior high in 5, stop prior low", "steps": []}
    for lo, hi in RS_STEPS:
        x, b = X[X["rs"].between(lo, hi)], B[B["rs"].between(lo, hi)]
        print(cc.line(f"RS {lo}-{hi} back over the 30-week", x, "app"))
        print(cc.line(f"RS {lo}-{hi} any Friday above it", b, "app"))
        out["steps"].append([lo, st(x), st(b)])
    for lo in (cr.WEEK_RS, cr.WEEK_RS_TOP):
        x, b, w = X[X["rs"] >= lo], B[B["rs"] >= lo], W[W["rs"] >= lo]
        on, m, y = w["kind"] == "cross", w["date"].dt.to_period("M").astype(str), w["date"].dt.year
        ya, yb = (w[q].groupby(y[q])["app"].mean() for q in (on, ~on))
        gap = (x["app"] - m[on].map(b.groupby(m[~on])["app"].mean())).mean()
        luck = cc.month_luck(w["app"], on, m)
        print(f"RS {lo}+: {st(x)} vs {st(b)}; ahead {(ya > yb).sum()}/{len(ya)} years, same month {gap:+.2f}R, month luck {luck * 100:.1f}%, trimmed {cc.trimmed(x['app']):+.2f} / {cc.trimmed(b['app']):+.2f}")
        print("   years", {int(k): (round(ya[k], 2), round(yb[k], 2), int((y[on] == k).sum())) for k in ya.index})
        print(cc.line("   a resisting 50-day broke in the 10 sessions before", x[x["cc"] == True], "app"))  # noqa: E712
        print(cc.line("   it didn't", x[x["cc"] != True], "app"))  # noqa: E712
        for a, z in ((0, 3), (4, 8), (9, 20), (21, 999)):
            print(cc.line(f"   {a}-{z} weeks under before", x[x["under"].between(a, z)], "app"))
        for n, f in (("SPY within 5% of its high", lambda d: d["spy_dd"] > -5), ("SPY 5%+ under", lambda d: d["spy_dd"] <= -5)):
            print(cc.line(f"   {n}: back over", x[f(x)], "app"))
            print(cc.line(f"   {n}: any Friday", b[f(b)], "app"))
        k = "top" if lo == cr.WEEK_RS_TOP else "all"
        out[k], out[k + "Rest"] = st(x), st(b)
        out[k + "Both"] = st(x[x["cc"] == True])  # noqa: E712
        out["years" if k == "all" else "topYears"] = [[int(i), round(ya[i], 2), round(yb[i], 2)] for i in ya.index]
        if k == "all":
            out["midBoth"] = st(x[(x["cc"] == True) & (x["rs"] < cr.WEEK_RS_TOP)])  # noqa: E712
    CARD.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"wrote {CARD.name}")


WASHED = 35     # % of the stocks above their 200-day at the last Friday's close; under this = a washed-out market


def early(R: pd.DataFrame, T: pd.DataFrame) -> None:
    """CC-EARLY-TAPE: 50-day breaks (Live edges' entry, stop and exit) by how many stocks were above their 200-day, 3+ holds before vs the rest."""
    k = "over prior high in 5, stop prior low"
    a = T.drop_duplicates("date").set_index("date")["a200"].sort_index()
    R = R[R[k].notna()].assign(date=lambda d: pd.to_datetime(d["date"])).sort_values("date")
    R = pd.merge_asof(R, a.rename("a200"), left_on="date", right_index=True)
    a200 = R["a200"]
    out = []
    for lo, hi in ((0, 25), (25, 35), (35, 50), (50, 65), (65, 101), (0, WASHED), (WASHED, 101)):
        q = a200.between(lo, hi, inclusive="left")
        for name, d in (("3+ holds", R[q & (R["was"] >= cr.MIN_HELD)]), ("others", R[q & (R["was"] < cr.MIN_HELD)])):
            print(cc.line(f"{lo}-{hi}% above their 200-day: {name}", d, k), f" trimmed {cc.trimmed(d[k]):+.2f}")
            if WASHED not in (lo, hi) or hi - lo < 20:      # the five steps the app shows, not the two sums
                out = [*out, [lo]] if name == "3+ holds" else out
                out[-1].append({"n": len(d), "r": round(float(d[k].mean()), 2)})
    q = a200 < WASHED
    print("years under it", R[q].groupby([R["date"].dt.year, R["was"] >= cr.MIN_HELD])[k].agg(["size", "mean"]).round(2).unstack().to_string())
    for rs in (75, 90):
        print(cc.line(f"under {WASHED}%, RS {rs}+: 3+ holds", R[q & (R["was"] >= cr.MIN_HELD) & (R["rs"] >= rs)], k))
        print(cc.line(f"under {WASHED}%, RS {rs}+: others", R[q & (R["was"] < cr.MIN_HELD) & (R["rs"] >= rs)], k))
    (CARD.parent / "early_numbers.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("build", "report", "back", "early", "features"))
    ap.add_argument("--bars", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--breaks", type=Path, help="the .entries.pkl of analyze_char_change.py entries")
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)
    if a.mode == "build":
        build(a.bars, a.out)
    elif a.mode == "early":
        early(pd.read_pickle(a.breaks), pd.read_pickle(a.out))
    elif a.mode == "features":
        T = pd.read_pickle(a.out)
        X = T[(T["ma"] == "w30") & (T["kind"] == "cross") & (T["rs"] >= cr.WEEK_RS) & T["app"].notna() & T["xapp"].notna()]
        cc.features(a.bars, X.assign(x50=X["app"]), a.log, "back30w", STUDY)
    else:
        (back if a.mode == "back" else report)(pd.read_pickle(a.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
