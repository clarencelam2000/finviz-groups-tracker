"""analyze_char_change.py — does a change of character pay, in R? (CC-STUDY, 2026-12-29)

A change = an average that held a stock down 3+ times, is broken, and then holds it up (scripts/char_read.py, the app's own rules).
The question is what the CHARACTER adds, so every trade here has the same entry, stop and exits; only the history differs:
  changed  first hold from above after the average had been resistance (3+ visits held from below)
  first    first hold from above after crossing an average that hadn't been resistance
  again    a later hold from above
  cross    bought on the cross itself, was = visits it had held as resistance (3+ = "broke above")
Entry: the close that settles it (0.5 ATR back off the line; for a cross, the second close past it). Stop: the lowest low since the
touch (since the first close past the line for a cross). Exits: first close under the 50-day average (x50) or the 21EMA (x21); the
stop fills at the open on a gap. SLIP 0.02 ATR a side. Down side: what the stock did next, against the same day's other stocks.
Universe: the radar's ~2,300 stocks, $5+ and $20M+ a day at the entry, 10 years of Yahoo daily bars. TODAY'S members: every R reads
too high; the gaps between kinds are the finding.

    python3 scripts/analyze_char_change.py build --bars DIR --out FILE.pkl     # DIR = theme_radar.py --bars-cache folder, 10y charts
    python3 scripts/analyze_char_change.py report --out FILE.pkl
    python3 scripts/analyze_char_change.py broke --out FILE.pkl                # the 50-day break: holds, RS, years, luck, trims
    python3 scripts/analyze_char_change.py entries --bars DIR --out FILE.pkl   # the same signal bought eight other ways, and late
    python3 scripts/analyze_char_change.py features --bars DIR --out FILE.pkl [--log]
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
import char_read as cr  # noqa: E402
import edge_board as eb  # noqa: E402
import eval_harness as eh  # noqa: E402
import theme_radar as tr  # noqa: E402

SLIP = 0.02
MIN_PX = 5.0
MIN_DV_M = 20.0
WARMUP = 260
FWD = (20, 60)
RS_MIN = 60          # RS rating the 50-day break is listed from
STUDY = "CC-STUDY 2026-12-29"
CARD = Path(__file__).resolve().parent.parent / "knowledge/character_change/card_numbers.json"   # entries: what the app states


def trade(o, h, l, c, a, line, t: int, stop: float) -> tuple[float, int]:  # noqa: E741
    """PURE. (R, sessions held) of a buy at close t with this stop, out on the first close under `line`; open trades marked at the end."""
    e, n = c[t] + SLIP * a[t], len(c)
    risk = e - stop
    if not risk > 0:
        return float("nan"), 0
    for i in range(t + 1, n):
        if l[i] <= stop:
            return (min(o[i], stop) - SLIP * a[t] - e) / risk, i - t
        if c[i] < line[i]:
            return (c[i] - SLIP * a[t] - e) / risk, i - t
    return (c[-1] - e) / risk, n - 1 - t


def stock(path: str) -> tuple | None:
    p = Path(path)
    df = tr.bars_from_chart(json.loads(p.read_text()))
    if df is None or len(df) < WARMUP + 30:
        return None
    df = df.ffill()
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))  # noqa: E741
    L = cr.lines(h, l, c)
    a, dv = L["atr"], (df["close"] * df["volume"]).rolling(20).mean().to_numpy() / 1e6
    rows, S = [], None
    for ma in cr.MAS:
        vis: list = []
        cr.read(h, l, c, L[ma], a, vis)
        for v in vis:
            t = v["at"]
            if t < WARMUP or c[t] < MIN_PX or not dv[t] >= MIN_DV_M:
                continue
            r = {"t": p.stem, "date": df.index[t], "ma": ma, "side": v["side"], "kind": v["kind"], "n": v["n"], "was": v["was"], "gap": t - v["i"],
                 "up50": c[t] > L["s50"][t]}
            for k in FWD:
                r[f"f{k}"] = (c[t + k] / c[t] - 1) * 100 if t + k < len(c) else np.nan
            r["a20"] = (c[t + 20] - c[t]) / a[t] if t + 20 < len(c) else np.nan
            if v["side"] > 0:
                stop = l[v["i"]:t + 1].min()
                r["sa"] = (c[t] - stop) / a[t]
                r["x50"], r["d50"] = trade(o, h, l, c, a, L["s50"], t, stop) if c[t] > L["s50"][t] else (np.nan, 0)
                r["x21"], r["d21"] = trade(o, h, l, c, a, L["e21"], t, stop) if c[t] > L["e21"][t] else (np.nan, 0)
                r["xapp"] = np.nan
                if ma == "s50" and v["kind"] != "again" and c[t] > stop:   # the app's own exits (edge_board.walk = advance())
                    S = S or eb.series(o, h, l, c)
                    r["xapp"] = eb.walk(S, {"exit": "app"}, t, c[t], stop, S["am"][t - 1], False, len(c) - 1)[0][-1]
            rows.append(r)
    return p.stem, df["close"], pd.Series(dv, index=df.index), rows


def build(bars: Path, out: Path) -> None:
    files = sorted(str(f) for f in bars.glob("*.json"))
    with ProcessPoolExecutor(2) as ex:
        got = [x for x in ex.map(stock, files, chunksize=20) if x]
    C, D = (pd.DataFrame({x[0]: x[k] for x in got}).sort_index() for k in (1, 2))
    T = pd.DataFrame([r for x in got for r in x[3]])
    R = tr.rs_rating(C)
    ok = (C >= MIN_PX) & (D >= MIN_DV_M)
    i, j = C.index.get_indexer(T["date"]), C.columns.get_indexer(T["t"])
    T["rs"], T["rs20"] = R.to_numpy()[i, j], R.shift(20).to_numpy()[i, j]
    for k in FWD:   # against the same day's median liquid stock
        T[f"m{k}"] = T[f"f{k}"] - ((C.shift(-k) / C - 1) * 100).where(ok).median(axis=1).to_numpy()[i]
    spy = C["SPY"] if "SPY" in C else None
    if spy is not None:
        T["spy_up"] = (spy > spy.rolling(200).mean()).to_numpy()[i]
        T["spy_line"] = (spy > pd.Series(cr.lines(spy.ffill(), spy.ffill(), spy.ffill())["e21"], C.index)).to_numpy()[i]
    T.to_pickle(out)
    print(f"{len(got)} stocks, {len(T):,} rows, {T['date'].min()} to {T['date'].max()}")


def line(name: str, d: pd.DataFrame, col: str) -> str:
    d = d[d[col].notna()].sort_values("date")
    if len(d) < 30:
        return f"  {name:<34} n {len(d)}"
    x = eh.distribution(d[col], years=pd.to_datetime(d["date"]).dt.year.to_numpy(), dates=d["date"].to_numpy())
    return (f"  {name:<34} n {x['n']:>6}  {x['mean']:+.2f}R  med {x['median']:+.2f}  win {x['win'] * 100:.0f}%  win {x['avg_win']:+.1f} loss {x['avg_loss']:+.1f}"
            f"  10R+ {x['share_10r'] * 100:.1f}%  17-21 {x['h1']:+.2f}  22-26 {x['h2']:+.2f}  years {x['years_pos']}")


KINDS = (("changed (was resistance)", lambda d: d["kind"] == "changed"), ("changed, resistance 5+ times", lambda d: (d["kind"] == "changed") & (d["was"] >= 5)),
         ("first hold, wasn't resistance", lambda d: d["kind"] == "first"), ("later hold", lambda d: d["kind"] == "again"),
         ("cross, was resistance", lambda d: (d["kind"] == "cross") & (d["was"] >= 3)), ("cross, wasn't", lambda d: (d["kind"] == "cross") & (d["was"] < 3)))


def report(T: pd.DataFrame) -> None:
    U = T[T["side"] > 0]
    for ma in cr.MAS:
        for col in ("x50", "x21"):
            print(f"\n{ma} up side, exit {col}")
            for name, f in KINDS:
                print(line(name, U[(U["ma"] == ma) & f(U)], col))
    print("\nBy RS rating at the entry (x50)")
    for ma in cr.MAS:
        for lo, hi in ((90, 99), (70, 89), (40, 69), (1, 39)):
            for name, f in KINDS[:1] + KINDS[2:5]:
                print(line(f"{ma} RS {lo}-{hi} {name.split(' (')[0]}", U[(U["ma"] == ma) & U["rs"].between(lo, hi) & f(U)], "x50"))
    print("\nWhat the stock did next vs the same day's median liquid stock (points)")
    for side, w in ((1, "up"), (-1, "down")):
        for ma in cr.MAS:
            for name, f in KINDS:
                d = T[(T["side"] == side) & (T["ma"] == ma) & f(T)]
                d90 = d[d["rs"] >= 90]
                print(f"  {w:<4} {ma} {name:<32} n {len(d):>6}  20d {d['m20'].mean():+.2f}  60d {d['m60'].mean():+.2f}   RS 90+: n {len(d90):>5} 20d {d90['m20'].mean():+.2f}  60d {d90['m60'].mean():+.2f}")


def broke50(T: pd.DataFrame) -> pd.DataFrame:
    """PURE. The set the finding is about: crosses above a 50-day that had been resistance (MIN_HELD+ visits), RS RS_MIN+."""
    return T[(T["side"] > 0) & (T["ma"] == "s50") & (T["kind"] == "cross") & (T["was"] >= cr.MIN_HELD) & (T["rs"] >= RS_MIN) & T["x50"].notna() & T["xapp"].notna()]


def crosses(T: pd.DataFrame, rs: float = RS_MIN) -> pd.DataFrame:
    """PURE. Every cross above the 50-day at this RS rating or better: the finding's set and the ones it is compared with."""
    return T[(T["side"] > 0) & (T["ma"] == "s50") & (T["kind"] == "cross") & (T["rs"] >= rs)]


def trimmed(x) -> float:
    """PURE. Mean without the best and the worst 1%."""
    s = np.sort(np.asarray(x, float))
    k = len(s) // 100
    return float(s[k:len(s) - k].mean())


def month_luck(x, on, month, runs: int = 400, seed: int = 1) -> float:
    """PURE. Share of shuffles, labels swapped only within a month, whose gap is at least the real one."""
    x, on = np.asarray(x, float), np.asarray(on, bool)
    c, rng = pd.factorize(np.asarray(month))[0], np.random.default_rng(seed)
    real, home, hits = x[on].mean() - x[~on].mean(), np.lexsort((np.arange(len(x)), c)), 0
    for _ in range(runs):
        s = np.empty(len(x), bool)
        s[home] = on[np.lexsort((rng.random(len(x)), c))]
        hits += x[s].mean() - x[~s].mean() >= real
    return hits / runs


def broke(T: pd.DataFrame) -> None:
    for rs in (60, 70, 90):
        X = crosses(T, rs)
        X = X[X["x50"].notna()]
        m, y, on = X["date"].dt.to_period("M").astype(str), X["date"].dt.year, X["was"] >= cr.MIN_HELD
        print(f"\nCross above the 50-day, RS {rs}+, by how often it had held the stock down (exit x50)")
        for lo, hi in ((0, 2), (3, 99), (0, 0), (1, 2), (3, 3), (4, 4), (5, 6), (7, 99)):
            print(line(f"{lo}-{hi} holds", X[X["was"].between(lo, hi)], "x50"))
        a, b = X[on], X[~on]
        ya, yb = a.groupby(y[on])["x50"].mean(), b.groupby(y[~on])["x50"].mean()
        same = (a["x50"] - m[on].map(b.groupby(m[~on])["x50"].mean())).mean()
        print(f"  by year {' '.join(f'{k}:{ya[k]:+.2f}/{yb[k]:+.2f}' for k in ya.index)}  ahead {(ya > yb).sum()}/{len(ya)}")
        print(f"  over the same month's others {same:+.2f}R; within-month luck {month_luck(X['x50'], on, m) * 100:.1f}%; without the best and worst 1% {trimmed(a['x50']):+.2f} / {trimmed(b['x50']):+.2f}")
        print(f"  stops 0.1 ATR or wider {a[a['sa'] >= .1]['x50'].mean():+.2f} / {b[b['sa'] >= .1]['x50'].mean():+.2f}; the app's exits {a['xapp'].mean():+.2f} / {b['xapp'].mean():+.2f}")


# name: the edge board's own rule (scripts/edge_board.py), so a row here is what the live record would score
ENTRIES = {"close, stop day's low": ("close", "day", "s50", 0), "close, stop day's low, app exits": ("close", "day", "app", 0),
           "over prior high in 5, stop prior low": ("over", "prior", "s50", 5), "same, entry-day stops not counted": ("over", "prior", "s50", 5, False),
           "same, app exits": ("over", "prior", "app", 5),
           "over prior high in 5, stop entry day": ("over", "day01", "s50", 5), "dip under prior low in 5": ("dip", "day01", "s50", 5),
           "undercut and close back in 5": ("undercut", "day", "app", 5)}
LATE = (0, 1, 2, 3, 5, 10)


def _entries(a) -> list:
    path, sig = a
    df = tr.bars_from_chart(json.loads(Path(path).read_text())).ffill()
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))  # noqa: E741
    L, S, out = cr.lines(h, l, c), eb.series(o, h, l, c), []
    for d, was, rs, gap in sig:
        t, r = df.index.get_loc(d), []
        for e, st, x, look, *lenient in ENTRIES.values():      # strict: a day touching entry and stop is a loss
            k = eb.find_fill(S, rule := {"entry": e, "stop": st, "exit": x, "look": look, "strict": not lenient}, t, len(c) - 1)
            r.append(np.nan if k is None else eb.walk(S, rule, *k, len(c) - 1)[0][-1])
        stop = l[t - gap:t + 1].min()
        for k in LATE:       # still valid k sessions later: no touch of the stop, no close back under
            u = t + k
            bad = u >= len(c) or (k and (l[t + 1:u + 1].min() <= stop or (c[t + 1:u + 1] < L["s50"][t + 1:u + 1]).any()))
            r.append(np.nan if bad else trade(o, h, l, c, L["atr"], L["s50"], u, stop)[0])
        out.append((d, was, rs, *r))
    return out


def entries(bars: Path, T: pd.DataFrame, save: Path | None = None) -> None:
    jobs = [(str(bars / f"{s}.json"), list(zip(g["date"], g["was"], g["rs"], g["gap"]))) for s, g in crosses(T).groupby("t")]
    names = [*ENTRIES, *(f"bought {k} sessions later" for k in LATE)]
    with ProcessPoolExecutor(3) as ex:
        R = pd.DataFrame([r for x in ex.map(_entries, jobs, chunksize=30) for r in x], columns=["date", "was", "rs", *names])
    if save:
        R.to_pickle(save)        # read by analyze_char_week.py early
    for k in names:
        for tag, d in (("3+ holds", R[R["was"] >= cr.MIN_HELD]), ("others", R[R["was"] < cr.MIN_HELD])):
            print(line(f"{k}: {tag}"[:46].ljust(46), d, k), f" trimmed {trimmed(d[k].dropna()):+.2f}")
    k, y = names[2], pd.to_datetime(R["date"]).dt.year
    R, on = R[R[k].notna()], R["was"] >= cr.MIN_HELD
    on = on[R.index]
    ya, yb = (R[q].groupby(y)[k].mean() for q in (on, ~on))
    m = pd.to_datetime(R["date"]).dt.to_period("M").astype(str)
    print(f"in the app: ahead in {(ya > yb).sum()} of {len(ya)} years; over the same month's others {(R[on][k] - m[on].map(R[~on].groupby(m[~on])[k].mean())).mean():+.2f}R; "
          f"within-month luck {month_luck(R[k], on, m) * 100:.1f}%, RS 90+ {month_luck(R[k][R['rs'] >= 90], on[R['rs'] >= 90], m[R['rs'] >= 90]) * 100:.1f}%")
    st = lambda d: {"n": len(d), "r": round(d[k].mean(), 2), "win": round((d[k] > 0).mean(), 2), "aw": round(d[k][d[k] > 0].mean(), 1)}  # noqa: E731
    CARD.write_text(json.dumps({"entry": k, "flag": st(R[on]), "rest": st(R[~on]), "hot": st(R[on & (R["rs"] >= 90)]), "hotRest": st(R[~on & (R["rs"] >= 90)]),
                                "years": [[int(i), round(ya[i], 2), round(yb[i], 2)] for i in ya.index]}, separators=(",", ":")) + "\n")
    print("RS 90+, over prior high:", line("", R[(R["was"] >= cr.MIN_HELD) & (R["rs"] >= 90)], names[2]))


_X = None


def _fam(fam):
    import feature_library as fl
    return fam, *fl.read(_X[0], fam, *_X[1:])


def features(bars: Path, A: pd.DataFrame, log: bool, trades: str = "broke50", study: str = STUDY) -> None:
    """Every feature of feature_library.py on these trades (t, date, xapp and x50 = R with the app's and the 50-day exit): top fifth minus bottom fifth, against its own shuffles."""
    global _X
    from multiprocessing import Pool

    import analyze_feature_split as afs
    import feature_library as fl
    A = A.sort_values(["date", "t"], kind="stable").reset_index(drop=True)
    P = {s: json.loads((bars / f"{s}.json").read_text()) for s in sorted({p.stem for p in bars.glob("*.json")})}
    D = {s: d for s, p in P.items() if (d := tr.bars_from_chart(p)) is not None and len(d) > 60}
    day = D["SPY"].index
    F = {k: pd.DataFrame({s: d[k] for s, d in D.items() if s not in ("SPY", "QQQ")}).reindex(day) for k in ("open", "high", "low", "close", "volume")}
    sp = {s: [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"])
              for v in P[s]["chart"]["result"][0].get("events", {}).get("splits", {}).values()] for s in F["close"].columns}
    B = tr.load_baskets()
    x = fl.context(F, D["SPY"], D["QQQ"], B["industry"], B.get("theme", {}), splits=sp)
    _X = (x, day.get_indexer(A["date"]), F["close"].columns.get_indexer(A["t"]))
    with Pool(3) as pool:
        got = list(pool.imap_unordered(_fam, sorted(fl.FAMILIES, key=lambda f: f != "group")))
    meta = pd.DataFrame([(f, n, t) for fam in fl.FAMILIES for f, _, tx in got if f == fam for n, t in tx.items()], columns=["family", "name", "text"])
    V = {n: a for _, v, _ in got for n, a in v.items()}
    X, year = np.column_stack([np.where(np.isfinite(V[n]), V[n], np.nan) for n in meta["name"]]).astype(float), A["date"].dt.year.to_numpy()
    HL = [afs.sides(X[:, i], year) for i in range(X.shape[1])]
    hi, lo = (np.stack([z[k] for z in HL]) for k in (0, 1))
    rows = []
    for col, ex in (("xapp", "eng_no2c"), ("x50", "s50a")):
        r = A[col].to_numpy(float)
        g, own, al = afs.split_all(r, year, hi, lo)
        for i, (fam, n, _) in enumerate(meta.itertuples(index=False)):
            h = [float(r[hi[i] & p].mean() - r[lo[i] & p].mean()) if min((hi[i] & p).sum(), (lo[i] & p).sum()) >= 20 else np.nan for p in (year < afs.MAIN_FROM, year >= afs.MAIN_FROM)]
            rows.append({"study": study, "trades": trades, "exit": ex, "family": fam, "feature": n, "n": int(hi[i].sum() + lo[i].sum()), "gap": g[i], "gap_before": h[0], "gap_since": h[1],
                         "luck_own": own[i], "luck_all": al[i], "auc_big": afs.auc(X[:, i], r >= afs.BIG_R, r <= afs.STOPPED_R), "auc_win": afs.auc(X[:, i], r > 0, r <= 0)})
    Q = pd.DataFrame(rows)
    print(f"{len(A):,} trades, {len(meta)} features; mean xapp {A['xapp'].mean():+.2f}R, x50 {A['x50'].mean():+.2f}R")
    for ex in ("eng_no2c", "s50a"):
        q = Q[Q["exit"] == ex].sort_values("luck_own")
        print(f"{ex}: {(q['luck_own'] <= .05).sum()} at own luck <= 5% (chance: {len(q) * .05:.0f})")
        i = {n: k for k, n in enumerate(meta["name"])}
        for t in q.head(14).itertuples():
            f = " ".join(f"{v:+.2f}" for v in afs.fifths(X[:, i[t.feature]], A["xapp" if ex == "eng_no2c" else "x50"].to_numpy(float), year))
            print(f"  {t.feature:<16} {f}  gap {t.gap:+.2f} ({t.gap_before:+.2f} / {t.gap_since:+.2f}) own {t.luck_own * 100:.1f}% all {t.luck_all * 100:.0f}%")
    if log:
        old, afs.STUDY = afs.STUDY, study
        afs.log(Q, meta)
        afs.STUDY = old


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("build", "report", "broke", "entries", "features"))
    ap.add_argument("--bars", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--log", action="store_true", help="features: write knowledge/features/results.csv and the library page")
    a = ap.parse_args(argv)
    if a.mode == "build":
        build(a.bars, a.out)
    elif a.mode == "broke":
        broke(pd.read_pickle(a.out))
    elif a.mode == "entries":
        entries(a.bars, pd.read_pickle(a.out), a.out.with_suffix(".entries.pkl"))
    elif a.mode == "features":
        features(a.bars, broke50(pd.read_pickle(a.out)), a.log)
    else:
        report(pd.read_pickle(a.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
