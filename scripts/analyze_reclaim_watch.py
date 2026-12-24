"""analyze_reclaim_watch.py — is a reclaim watch list worth building, and was the shuffle test fair? (RECLAIM-WATCH, 2026-12-23)

Research only. Two parts, both on analyze_entries_exits.py's trades.

NOISE  The owner's question about U&R-21-BENT: "are we sure about each part of this methodology". The reading: a 21EMA
       undercut and rally made more after 1+ closes under the 9EMA than straight down from above it. Each choice in that
       shuffle is swapped one at a time. Main version, fixed before it was run: all years together, best of all 12 cuts,
       readings slid along the calendar inside each year so neighbouring days stay together (`slide`), against dealing them
       out trade by trade (`deal`). Fresh check: the one reading, nothing searched, on stocks that had LEFT the Top 30
       (list `recent` and not `now`), which no part of the first study's 21EMA work used.
WATCH  First close back above the 9 or 21EMA on stocks off the Top 30 but on it within 25 sessions, stop at the day's low.
       Once per stock-day. Baseline: any close of the same kind of stock on the SAME day (list `recent`, not `now`), so the
       market is held fixed. Luck: random picks from that day's baseline, as many as there were reclaims (`draw`).

Rerun (after analyze_entries_exits.py fetch / build; ~1 min):
    python3 scripts/analyze_reclaim_watch.py --cache /tmp/bars10y --out /tmp/ee/top30 --md knowledge/entries_exits/reclaim_watch.md
Check figure: 21EMA U&R after 1+ closes under the 9EMA, 50-day exit, 2022-26 = +0.71R on 1,369.
Study: knowledge/reclaim-study-2026-12.md.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_uar21_pullback as up  # noqa: E402
from analyze_entries_exits import MAIN_FROM, SLIPPAGE_ATR  # noqa: E402
from entries_exits_report import table  # noqa: E402

RUNS = 4000          # shuffles / draws per line
R_CAP = 10.0         # the "winners capped" reading of R: less swing from single trades, so a small real gap shows sooner
EXITS = {"s50a": "50-day close exit", "eng_no2c": "the app's exit rules"}


def slide(groups, rng) -> np.ndarray:
    """PURE. One index per trade: each year's trades (in date order) shifted round by a random amount."""
    ix = np.empty(sum(map(len, groups)), int)
    for g in groups:
        ix[g] = np.roll(g, rng.integers(1, max(2, len(g))))
    return ix


def deal(groups, rng) -> np.ndarray:
    """PURE. One index per trade: each year's trades in random order."""
    ix = np.empty(sum(map(len, groups)), int)
    for g in groups:
        ix[g] = rng.permutation(g)
    return ix


def gaps(R, cuts, parts) -> np.ndarray:
    """PURE. R = (trades, runs). For each cut (row) and run: mean where the cut is true minus where not, worst over `parts`."""
    M, out = np.asarray(cuts, float), None
    for y in parts:
        A, B, V = M[:, y], 1 - M[:, y], R[y]
        g = A @ V / np.maximum(A.sum(1, keepdims=True), 1) - B @ V / np.maximum(B.sum(1, keepdims=True), 1)
        out = g if out is None else np.minimum(out, g)
    return out


def shuffled(r, year, how, runs, seed=11) -> np.ndarray:
    """PURE. (trades, runs): the results moved against the readings, inside each year."""
    groups, rng = [np.nonzero(year == y)[0] for y in np.unique(year)], np.random.default_rng(seed)
    return np.stack([r[how(groups, rng)] for _ in range(runs)], 1)


def luck(r, year, real: int, cuts, parts, how, fair=True, runs=RUNS) -> tuple[float, float]:
    """PURE. (gap of cut number `real`, share of shuffled runs whose best cut matches it). Trades in date order.
    fair: every cut is ranked against its OWN shuffles and the best rank counts (Westfall-Young min-p). Otherwise the
    biggest raw gap counts, and a cut with a few trades on one side, which swings most, sets the line for all."""
    g0 = gaps(r[:, None], cuts, parts)[real, 0]
    G = gaps(shuffled(r, year, how, runs), cuts, parts)
    if not fair:
        return float(g0), float(((G.max(0) >= g0).sum() + 1) / (runs + 1))
    rank = np.stack([np.searchsorted(np.sort(-x), -x, side="right") for x in G]).min(0)     # 1 = the run's best cut was that cut's top shuffle
    return float(g0), float(((rank <= (G[real] >= g0).sum() + 1).sum() + 1) / (runs + 1))


def years_line(r, year, real: int, cuts, how, runs=RUNS) -> tuple[int, float]:
    """PURE. (years the reading led, share of shuffled runs whose best cut leads in as many)."""
    ys = np.unique(year)

    def lead(R):
        return sum((gaps(R, cuts, [year == y]) > 0).astype(int) for y in ys)
    k = int(lead(r[:, None])[real, 0])
    return k, float(((lead(shuffled(r, year, how, runs)).max(0) >= k).sum() + 1) / (runs + 1))


def noise_audit(T: pd.DataFrame, exits=EXITS) -> list[str]:
    out = ["## The shuffle test, one choice at a time", "",
           "Share of shuffled runs that match the real gap (bar: 5%). List now, 21EMA rising, stop <= 1 ATR.", "",
           "| Version | " + " | ".join(f"{v}: gap | luck matches" for v in exits.values()) + " |", "|---|" + "---|---|" * len(exits)]
    d = T[T.now].sort_values(["date", "sym"], kind="stable")
    yr = d.year.to_numpy()
    allc = [up.split(d, f, c)[0].to_numpy() for f, cs in up.CUTS.items() for c in cs]       # allc[0] = under9 >= 1, the reading
    names = [f"{f} {'<=' if f in up.LOW_IS_DEEP else '>='} {c}" for f, cs in up.CUTS.items() for c in cs]
    main_ = yr >= MAIN_FROM
    big = [m for m in allc if min((m & main_).sum(), (~m & main_).sum()) >= up.MIN_SIDE]
    whole, halves = [np.ones(len(d), bool)], [main_, ~main_]
    specs = [("As published: worse of two periods, best raw gap of 9 cuts, dealt trade by trade", halves, big, deal, "r", False),
             ("... with all 12 cuts", halves, allc, deal, "r", False),
             ("Planned main: all years, best raw gap of 12, whole stretches of days slid", whole, allc, slide, "r", False),
             ("**Corrected main: same, each cut against its own luck**", whole, allc, slide, "r", True),
             ("Corrected, dealt trade by trade", whole, allc, deal, "r", True), ("Corrected, worse of two periods", halves, allc, slide, "r", True),
             ("Corrected, the 9 cuts with 200+ trades a side", whole, big, slide, "r", True),
             (f"Corrected, winners capped at {R_CAP:.0f}R", whole, allc, slide, "cap", True), ("Corrected, move in ATR instead of R", whole, allc, slide, "atr", True),
             ("This one reading only (nothing searched)", whole, allc[:1], slide, "r", True)]

    def value(x, ex, kind):
        r = x[f"r_{ex}"].to_numpy()
        return r if kind == "r" else np.minimum(r, R_CAP) if kind == "cap" else r * x.stop_atr.to_numpy()
    for name, parts, cuts, how, kind, fair in specs:
        cells = [luck(value(d, ex, kind), yr, 0, cuts, parts, how, fair) for ex in exits]
        out.append(f"| {name} | " + " | ".join(f"{g:+.2f}{' ATR' if kind == 'atr' else 'R'} | {p * 100:.0f}%" for g, p in cells) + " |")
    cells = [years_line(d[f"r_{ex}"].to_numpy(), yr, 0, allc, slide) for ex in exits]
    out.append("| Years it led, out of 9, best of 12 | " + " | ".join(f"{k} | {p * 100:.0f}%" for k, p in cells) + " |")
    G = {ex: gaps(shuffled(d[f"r_{ex}"].to_numpy(), yr, slide, RUNS), allc, whole) for ex in exits}
    R0 = {ex: gaps(d[f"r_{ex}"].to_numpy()[:, None], allc, whole)[:, 0] for ex in exits}
    out += ["", "### Every cut tried, against its own luck (all years)", "", "| Cut | Trades each side | " + " | ".join(f"{v}: gap | its own 95% line | luck matches" for v in exits.values()) + " |", "|---|---|" + "---|---|---|" * len(exits)]
    out += [f"| {n} | {m.sum():,} / {(~m).sum():,} | " + " | ".join(f"{R0[ex][i]:+.2f} | {np.percentile(G[ex][i], 95):+.2f} | {(G[ex][i] >= R0[ex][i]).mean() * 100:.0f}%" for ex in exits) + " |" for i, (n, m) in enumerate(zip(names, allc))]
    out += ["", "### Fresh check: the same reading on stocks that had left the Top 30 (nothing searched)", "",
            "| Trades | " + " | ".join(f"{v}: gap | luck matches" for v in exits.values()) + " |", "|---|" + "---|---|" * len(exits)]
    f = T[T.recent & ~T.now].sort_values(["date", "sym"], kind="stable")
    for name, g in (("all years", f), (f"{MAIN_FROM}-26", f[f.year >= MAIN_FROM]), (f"before {MAIN_FROM}", f[f.year < MAIN_FROM])):
        for kind, u in (("r", "R"), ("atr", " ATR")):
            m = (g.under9 >= 1).to_numpy()
            cells = [luck(value(g, ex, kind), g.year.to_numpy(), 0, [m], [np.ones(len(g), bool)], slide) for ex in exits]
            out.append(f"| {name}: {m.sum():,} after, {(~m).sum():,} straight | " + " | ".join(f"{a:+.2f}{u} | {p * 100:.0f}%" for a, p in cells) + " |")
    out += table("Off the Top 30: 21EMA U&R", f, [(f"{n}, {v}", m, ex) for ex, v in exits.items()
                 for n, m in (("after 1+ closes under the 9EMA", f.under9 >= 1), ("straight down", f.under9 == 0))], "Trades")
    return out


def draw(ev: pd.DataFrame, base: pd.DataFrame, col: str, runs=RUNS, seed=3) -> tuple[float, float, float]:
    """PURE. (mean of ev, mean of same-day baseline, share of random same-day picks that do as well)."""
    rng = np.random.default_rng(seed)
    b = {k: v.to_numpy() for k, v in base.groupby("date")[col]}
    e = ev[ev.date.isin(list(b))]
    cnt = e.groupby("date").size()
    sims = sum(b[k][rng.integers(0, len(b[k]), (runs, n))].sum(1) for k, n in cnt.items()) / len(e)
    return float(e[col].mean()), float(sims.mean()), float(((sims >= e[col].mean()).sum() + 1) / (runs + 1))


def split_watch(T: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """PURE. (reclaims off the list, one per stock-day; every other close off the list)."""
    off = T[T.recent & ~T.now]
    rec = off[off.setup.isin(["rec_e9_lod", "rec_e21_lod"])].sort_values("setup")
    base = off[off.setup == "any"].copy()
    # the reclaims are closes too: leave them out of the baseline they are measured against
    base = base[~base.set_index(["sym", "date"]).index.isin(rec.set_index(["sym", "date"]).index)]
    one = rec.drop_duplicates(["sym", "date"])
    return one, base


def watch(T: pd.DataFrame) -> list[str]:
    one, base = split_watch(T)
    rec = T[T.recent & ~T.now & T.setup.isin(["rec_e9_lod", "rec_e21_lod"])]
    e9, e21 = rec[rec.setup == "rec_e9_lod"], rec[rec.setup == "rec_e21_lod"]
    uar = T[T.now & (T.setup == "uar_e21")]
    n = rec.groupby(["sym", "date"]).setup.nunique()
    both = one[one.set_index(["sym", "date"]).index.isin(n[n > 1].index)]
    rows = [("9 or 21EMA, 1-10 closes under", one[one.days <= 10]), ("9EMA, 1 close under", e9[e9.days == 1]), ("9EMA, 2-3", e9[e9.days.between(2, 3)]),
            ("9EMA, 4-10", e9[e9.days.between(4, 10)]), ("9EMA, 11-20", e9[e9.days > 10]), ("21EMA, 1-10", e21[e21.days <= 10]), ("21EMA, 11-20", e21[e21.days > 10]),
            ("both averages the same day", both), ("1-10, RS still 90+", one[(one.days <= 10) & (one.rs >= 90)]),
            ("1-10, RS under 90", one[(one.days <= 10) & (one.rs < 90)]), ("1-10, market up", one[(one.days <= 10) & one.m_both]),
            ("1-10, market not up", one[(one.days <= 10) & ~one.m_both]), ("1-10, stop 0.1 ATR or wider", one[(one.days <= 10) & (one.stop_atr >= .1)])]
    out = ["", "## The watch list: stocks off the Top 30, back above the 9 or 21EMA", "",
           f"{len(one):,} reclaims, {len(one) / T.date.nunique():.1f} a day. Baseline = any other close of a stock off the list that day.", ""]
    for ex, lab in EXITS.items():
        out += [f"### Against the same day's baseline, {lab}", "", "| Reclaim | Period | Trades | R/trade | Baseline | Luck matches | ATR/trade | Baseline | Luck matches |", "|---|---|---|---|---|---|---|---|---|"]
        for name, d in rows:
            for per, m, bm in (("all", d.year > 0, base.year > 0), (f"{MAIN_FROM}-26", d.year >= MAIN_FROM, base.year >= MAIN_FROM), ("before", d.year < MAIN_FROM, base.year < MAIN_FROM)):
                x, b = d[m].copy(), base[bm].copy()
                if len(x) < 30:
                    continue
                for z in (x, b):
                    z["v"] = z[f"r_{ex}"] * z.stop_atr
                a, c = draw(x, b, f"r_{ex}"), draw(x, b, "v")
                out.append(f"| {name} | {per} | {len(x):,} | {a[0]:+.2f} | {a[1]:+.2f} | {a[2] * 100:.0f}% | {c[0]:+.2f} | {c[1]:+.2f} | {c[2] * 100:.0f}% |")
        out.append("")
    A = pd.concat([d.assign(row=k) for k, (_, d) in enumerate(rows)] + [uar.assign(row=99)], ignore_index=True)
    for ex, lab in EXITS.items():
        out += table(f"Payoff shape, {lab}", A, [(nm, A.row == k, ex) for k, (nm, _) in enumerate(rows)] + [("On the Top 30 today: U&R of the 21EMA", A.row == 99, ex)], "Trades")
        k = one[one.days <= 10].groupby("year")[f"r_{ex}"].agg(["mean", "count"]).join(base.groupby("year")[f"r_{ex}"].mean().rename("b"))
        out += ["", "| Year | 1-10 day reclaims | Any other close off the list |", "|---|---|---|", *(f"| {y} | {v['mean']:+.2f} ({v['count']:.0f}) | {v.b:+.2f} |" for y, v in k.iterrows())]
    # the 11+ day row's own shuffle: the worst of the four day-count bins
    d = e9.sort_values(["date", "sym"], kind="stable")
    bins = [(d.days > lo).to_numpy() & (d.days <= hi).to_numpy() for lo, hi in ((0, 1), (1, 3), (3, 10), (10, 20))]
    for ex, lab in EXITS.items():
        for per, m in (("all years", d.year > 0), (f"{MAIN_FROM}-26", d.year >= MAIN_FROM)):
            m = m.to_numpy()
            g, p = luck(-d[f"r_{ex}"].to_numpy()[m], d.year.to_numpy()[m], 3, [b[m] for b in bins], [np.ones(m.sum(), bool)], slide)
            out += ["", f"11-20 closes under the 9EMA against the rest, {lab}, {per}: {-g:+.2f}R; the worst of the four day-count groups does as badly in {p * 100:.0f}% of shuffled runs."]
    return out


def watch_checks(paths: dict[int, Path]) -> list[str]:
    """The 1-10 day row against its same-day baseline: all years, list sizes, biggest trades off, years ahead."""
    out = ["", "### 1-10 day reclaims against the same day's baseline, by list size", "",
           "| List they left | Exit | Period | Trades | R/trade | Baseline | Luck matches | ATR/trade | Baseline | Luck matches | Minus top 3 / top 5 | Years ahead |", "|---|" + "---|" * 11]
    for size, p in paths.items():
        one, base = split_watch(pd.read_pickle(p))
        one = one[one.days <= 10]
        for ex, lab in EXITS.items():
            ya, yb = (z.groupby("year")[f"r_{ex}"].mean() for z in (one, base))
            for per, lo, hi in (("all", 0, 9999), (f"{MAIN_FROM}-26", MAIN_FROM, 9999), ("before", 0, MAIN_FROM - 1)):
                x, b = (z[z.year.between(lo, hi)].copy() for z in (one, base))
                for z in (x, b):
                    z["v"] = z[f"r_{ex}"] * z.stop_atr
                a, c, r = draw(x, b, f"r_{ex}"), draw(x, b, "v"), np.sort(x[f"r_{ex}"])
                out.append(f"| Top {size} | {lab} | {per} | {len(x):,} | {a[0]:+.2f} | {a[1]:+.2f} | {a[2] * 100:.0f}% | {c[0]:+.2f} | {c[1]:+.2f} | {c[2] * 100:.0f}% | "
                           f"{r[:-3].mean():+.2f} / {r[:-5].mean():+.2f} | {(ya > yb).sum()}/{len(ya)} |")
    return out


def at_next_open(t: pd.DataFrame, col: str = "r_eng_no2c") -> pd.Series:
    """PURE. The same trades bought at the next session's open, same stop and exit day; NaN when it opens at or under the
    stop. Close, not exact: rules set in R (break-even, trims) were run from the close's price."""
    risk = t.entry + SLIPPAGE_ATR * t.atr - t.stop
    return ((t[col] * risk - t.next_gap) / (risk + t.next_gap)).where(t.entry + t.next_gap > t.stop)


def next_open(T: pd.DataFrame) -> list[str]:
    """The card is read in the evening, after the tested close: is the next open still worth it?"""
    one, base = split_watch(T)
    one = one[one.days <= 10]
    out = ["", "## Bought at the next open instead of the close, the app's exit rules", "",
           "| Period | Trades | At the close | Same-day baseline | Next open | Same-day baseline |", "|---|---|---|---|---|---|"]
    for lab, y0, y1 in (("all", 0, 9999), ("2022-26", MAIN_FROM, 9999), ("before", 0, MAIN_FROM - 1)):
        a, b = one[one.year.between(y0, y1)], base[base.year.between(y0, y1)]
        line = f"| {lab} | {len(a):,} |"
        for ra, rb in ((a.r_eng_no2c, b.r_eng_no2c), (at_next_open(a), at_next_open(b))):
            m = a.date.map(rb.groupby(b.date).mean())[ra.notna()]
            line += f" {ra.mean():+.2f} ({ra.notna().sum():,}) | {m.mean():+.2f} |"
        out.append(line)
    return out


def parity(T: pd.DataFrame, cache: Path, sessions: int = 30) -> list[str]:
    """theme_radar.reclaims (the nightly card) against these trades on `sessions` recent sessions. --app-list trades only."""
    import theme_radar as tr
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    F = {k: v.iloc[-504:] for k, v in load_bars(cache, [s for s in symbols() if s not in ("SPY", "QQQ")], "10y").items()}
    C, flags, ind = F["close"], tr.name_flags(F["close"], F["volume"]), tr.load_baskets()["industry"]
    one = split_watch(T)[0]
    one = one[one.days <= 10]
    want = {d: set(g.sym) for d, g in one.groupby("date")}
    days = [d for d in C.index if d <= T.date.max()][-2 * sessions - 1:-1:2]
    n = hit = extra = nxt = seen = watch = 0
    for d in days:
        r = tr.reclaims(C, F["high"], F["low"], flags, ind, d)
        a, w, tomorrow = want.get(d, set()), set(r["watch"]), want.get(C.index[C.index.get_loc(d) + 1], set())
        n, hit, extra = n + len(a), hit + len(a & set(r["items"])), extra + len(set(r["items"]) - a)
        nxt, seen, watch = nxt + len(tomorrow), seen + len(tomorrow & w), watch + len(w)
    return [f"Parity on {len(days)} sessions to {days[-1].date()}: {hit} of {n} study trades listed, {extra} extra; "
            f"{seen} of {nxt} next-day reclaims were on the evening's watch list, {watch / len(days):.0f} names a night."]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="folder holding trades.pkl (Top 30)")
    ap.add_argument("--part", choices=("noise", "watch", "sizes", "all", "next-open", "parity"), default="all")
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    T = pd.read_pickle(a.out / "trades.pkl")
    out: list[str] = []
    if a.part in ("noise", "all"):
        U = T[(T.setup == "uar_e21") & T.e21_up & (T.stop_atr <= 1)].copy()
        U = up.with_readings(U, a.cache, {})
        chk = U[U.now & (U.under9 >= 1) & (U.year >= MAIN_FROM)]
        out += [f"Check figure: {chk.r_s50a.mean():+.2f}R on {len(chk):,}.", "", *noise_audit(U)]
    if a.part in ("watch", "all"):
        out += watch(T)
    if a.part in ("next-open", "watch", "all"):
        out += next_open(T)
    if a.part == "parity":
        out += parity(T, a.cache)
    if a.part in ("sizes", "all"):      # the size builds sit beside --out as top10, top20, top50
        out += watch_checks({n: p for n in (10, 20, 30, 50) if (p := a.out.parent / f"top{n}" / "trades.pkl").exists()})
    text = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
