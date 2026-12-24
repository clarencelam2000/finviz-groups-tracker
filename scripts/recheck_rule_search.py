"""recheck_rule_search.py — were the older rule searches judged against too high a noise line? (NOISE-LINE-FAIR, 2026-12-23)

Research only. search_r_criteria.py and analyze_radar_stages.search_cuts score thousands of one- and two-feature rules and
keep those whose worse half beats the best worse half a shuffled run reaches. That line is set by the smallest rules, whose
averages swing most, so a big rule with a real edge can't pass. Here every rule is measured in units of its OWN shuffles.

  stat    per chronological half: (rule's R/trade - R/trade of all trades of that half) / spread of that gap over the shuffles;
          a rule's score is its WORSE half
  luck    share of shuffled runs in which ANY rule scores as high (max-T, Westfall-Young): all rules tried are paid for
  shuffle signs flipped for whole clusters, one way at a time: by stock and quarter, by stock, by month, by quarter (picks: by
          stock, day, week); the worst luck counts. Blocks must be as long as the trades: with weeks, 50-day-exit rules passed
          that months and quarters throw out (review of PR 702)
R is uncapped, per trade (search_r_criteria averages per date first). `--cap 10` is the second reading.

Rerun:
    python3 scripts/analyze_radar_stages.py --bars-cache /tmp/bars10y --trades-out /tmp/stages.pkl
    python3 scripts/recheck_rule_search.py stages --trades /tmp/stages.pkl --md knowledge/entries_exits/rule_search_stages.md
    python3 scripts/analyze_r_expectancy.py && python3 scripts/recheck_rule_search.py picks --runs 200 --md knowledge/entries_exits/rule_search_picks.md
    python3 scripts/recheck_rule_search.py shipped --cache /tmp/bars10y --trades /tmp/ee_app/top30/trades.pkl --md knowledge/entries_exits/rule_search_shipped.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

RUNS = 400           # shuffled runs: luck is read to about 0.25%
MIN_PICKS = 60       # picks: smallest rule scored (search_r_criteria.MIN_TRADES)
SHOW = 8


def pair_sums(M: np.ndarray, r: np.ndarray, block: int = 200_000) -> np.ndarray:
    """PURE. M = (trades, conditions) 0/1 float32. Entry [i, k] = sum of r where conditions i and k both hold ([i, i] = one rule)."""
    out = np.zeros((M.shape[1],) * 2)
    for a in range(0, len(M), block):
        m = M[a:a + block]
        out += (m * r[a:a + block, None]).T @ m
    return out


def flip(e: np.ndarray, cluster: np.ndarray, rng) -> np.ndarray:
    """PURE. Results (their half's average taken off) with the sign of each whole cluster flipped at random: a stock traded ten days running
    still counts once, not ten times (wild cluster bootstrap)."""
    return e * rng.choice(np.array([-1.0, 1.0]), int(cluster.max()) + 1)[cluster]


def fair_search(M: np.ndarray, feats: list[str], r: np.ndarray, clusters: list[np.ndarray], half: np.ndarray, least: int, runs=RUNS, seed=5):
    """PURE. clusters: one id array per way results hang together (by stock, by calendar); luck is the worst of them. → (table of rules [i, k, n, exp, h1, h2, floor, score, luck], share of rules ahead of all trades in
    both halves). half: 0/1 per trade. Rules: every condition and every pair on different features with `least`+ trades."""
    M = M.astype(np.float32)
    H = [np.nonzero(half == h)[0] for h in (0, 1)]
    N = [pair_sums(M[ix], np.ones(len(ix), np.float32)) for ix in H]
    iu, ku = np.triu_indices(M.shape[1])
    ok = ((N[0] + N[1])[iu, ku] >= least) & (np.minimum(*N)[iu, ku] >= least / 4)
    ok &= np.array([i == k or feats[i] != feats[k] for i, k in zip(iu, ku)])
    iu, ku = iu[ok], ku[ok]
    n = [x[iu, ku] for x in N]

    MH = [M[ix] for ix in H]

    def fast(v):
        v = v.astype(np.float32)
        return np.stack([pair_sums(MH[h], v[ix])[iu, ku] / n[h] - v[ix].mean() for h, ix in enumerate(H)])
    real, rng = fast(r), np.random.default_rng(seed)
    pool = [r[ix].mean() for ix in H]
    e = r - np.where(half == 1, pool[1], pool[0])
    score, luck = np.full(len(iu), np.inf), np.zeros(len(iu))
    for cl in clusters:
        sh = np.stack([fast(flip(e, cl, rng)) for _ in range(runs)])        # runs, 2, rules
        sd = np.maximum(sh.std(0), 1e-9)
        s, best = (real / sd).min(0), np.sort((sh / sd).min(1).max(1))
        score = np.minimum(score, s)
        luck = np.maximum(luck, 1 - np.searchsorted(best, s, side="left") / runs)
    t = pd.DataFrame({"i": iu, "k": ku, "n": (n[0] + n[1]).astype(int), "h1": real[0] + pool[0], "h2": real[1] + pool[1], "score": score})
    t["exp"] = (t.h1 * n[0] + t.h2 * n[1]) / t.n
    t["floor"] = t[["h1", "h2"]].min(axis=1)
    t["luck"] = luck
    return t.sort_values("score", ascending=False)


def ids(x) -> np.ndarray:
    return np.unique(np.asarray(x), return_inverse=True)[1]


def same_day(r: np.ndarray, day: np.ndarray, m: np.ndarray) -> tuple[float, float]:
    """PURE. (rule's R/trade, the same days' other trades), on days that have both, weighted by the rule's trades."""
    k = int(day.max()) + 1
    a, b = np.bincount(day[m], minlength=k), np.bincount(day[~m], minlength=k)
    ra, rb = np.bincount(day[m], r[m], k), np.bincount(day[~m], r[~m], k)
    d = (a > 0) & (b > 0)
    return (float(ra[d].sum() / a[d].sum()), float((rb[d] / b[d] * a[d]).sum() / a[d].sum())) if d.any() else (np.nan, np.nan)


def pct(p: float, runs: int) -> str:
    """PURE. A luck share; none of the runs reads as under one run, not zero."""
    return f"{p * 100:.1f}%" if p > 0 else f"<{100 / runs:g}%"


def report(name: str, labels: list[str], T, base: tuple[float, float, int], M, r, day, runs, show=SHOW) -> list[str]:
    lab = lambda x: labels[x.i] if x.i == x.k else f"{labels[x.i]} & {labels[x.k]}"  # noqa: E731
    good = T[(T.luck <= .05) & (T.floor > 0)]
    out = [f"### {name}", "", f"All trades: {base[0]:+.2f} / {base[1]:+.2f}R by half, {base[2]:,}. {len(T):,} rules. "
           f"Luck ≤ 5% and both halves above zero: **{len(good)} pass**.", ""]
    for title, rows in (("Surest first", T[T.floor > 0].head(show)), ("Biggest R/trade among those that pass", good.sort_values("exp", ascending=False).head(show))):
        if not len(rows):
            continue
        out += [f"{title}:", "", "| Rule | Trades | R/trade | By half | Luck | Same day: rule / others |", "|---|---|---|---|---|---|"]
        for x in rows.itertuples():
            sd = same_day(r, day, M[:, x.i] & M[:, x.k])
            out.append(f"| {lab(x)} | {x.n:,} | {x.exp:+.2f} | {x.h1:+.2f} / {x.h2:+.2f} | {pct(x.luck, runs)} | {sd[0]:+.2f} / {sd[1]:+.2f} |")
        out.append("")
    return out


def stages(path: Path, cap: float | None, runs: int) -> list[str]:
    from analyze_radar_stages import CUT_MIN_TRADES, cut_conditions
    A = pd.read_pickle(path)
    out = []
    for name, P in (("Every burst-window trade", A[A.since_burst_day > 0]), *((f"Burst window, {s}", A[(A.since_burst_day > 0) & (A.setup == s)]) for s in ("uar_ema21", "uar_sma50"))):
        for ex in ("r_ema21", "r_sma50"):
            if ex not in P or not len(P):
                continue
            T = P[P[ex].notna()].sort_values("j", kind="stable").reset_index(drop=True)
            r = T[ex].to_numpy(float) if cap is None else np.minimum(T[ex].to_numpy(float), cap)
            C = cut_conditions(T)
            half = (T.j.to_numpy() > np.median(T.j)).astype(int)
            M = np.stack([c[2] for c in C], 1)
            t = fair_search(M, [c[0] for c in C], r, [ids(T.sym + (T.j // 63).astype(str)), ids(T.sym), ids(T.j // 21), ids(T.j // 63)], half, CUT_MIN_TRADES, runs)
            out += report(f"{name}, {'21EMA' if ex == 'r_ema21' else '50-day'} close exit", [c[1] for c in C], t, (r[half == 0].mean(), r[half == 1].mean(), len(T)), M, r, T.j.to_numpy(), runs)
    return out


def picks(cap: float | None, runs: int) -> list[str]:
    import search_r_criteria as s
    t = pd.read_csv(s.TRADES_CSV, dtype={"fill_time": str})
    t = s.add_flags(t, s.tape_labels(), s.focus_members(t["date"].unique()))
    cuts, out = s.feature_cuts(t), []
    for (setup, ex), g in t[t.r.notna()].groupby(["setup", "exit"]):
        g = g.sort_values(["date", "ticker"], kind="stable").reset_index(drop=True)
        if len(g) < 4 * MIN_PICKS:
            continue
        C = [c for c in s.conditions(g, cuts) if MIN_PICKS <= c[2].sum() < len(g)]
        r = g.r.to_numpy(float) if cap is None else np.minimum(g.r.to_numpy(float), cap)
        d = np.unique(g.date, return_inverse=True)[1]
        half = (d >= (d.max() + 1) // 2).astype(int)
        M = np.stack([c[2] for c in C], 1)
        T = fair_search(M, [c[0] for c in C], r, [ids(g.ticker), d, d // 5], half, MIN_PICKS, runs)
        out.append((T.luck[T.floor > 0].min() if (T.floor > 0).any() else 1.0, report(f"{setup}, exit {ex}", [c[1] for c in C], T, (r[half == 0].mean(), r[half == 1].mean(), len(g)), M, r, d, runs, 4)))
    out.sort(key=lambda x: x[0])
    n = sum(a <= .05 for a, _ in out)
    return [f"{len(out)} setup and exit pairs searched; {n} have a rule that makes money in both halves at luck ≤ 5% (chance alone: up to about {len(out) * .05:.0f}).", "", *(x for _, b in out for x in b)]


def flip_luck(gap, e: np.ndarray, real: float, clusters: dict[str, np.ndarray], runs: int) -> dict[str, float]:
    """PURE. Share of sign-flipped runs whose gap(e) reaches the real one, per way of clustering. One comparison: no payment for others tried."""
    out = {}
    for k, c in clusters.items():
        rng = np.random.default_rng(1)
        out[k] = float(np.mean([gap(flip(e, c, rng)) >= real for _ in range(runs)]))
    return out


def shipped(path: Path, cache: Path, runs: int) -> list[str]:
    """The two results the app shows (off-list reclaims, #1 in its industry) with repeats of one stock counted once."""
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_reclaim_watch import at_next_open, split_watch
    from price_history import yahoo_symbol
    from theme_radar import load_baskets, rs_score
    T = pd.read_pickle(path)
    T["date"] = pd.to_datetime(T.date)
    C = load_bars(cache, sorted({*symbols(), "SPY", "QQQ"}), "10y")["close"]
    C = C.reindex(C["SPY"].dropna().index).ffill().drop(columns=["SPY", "QQQ"])
    rs = rs_score(C)
    top = pd.DataFrame(np.nan, index=rs.index, columns=rs.columns)
    for v in load_baskets()["industry"].values():
        c = [x for x in dict.fromkeys(map(yahoo_symbol, v)) if x in rs.columns]
        if len(c) >= 5:
            top[c] = rs[c].rank(axis=1, ascending=False, method="min").where(rs[c].notna())
    out = ["| Result | Period | Trades | Gap (R) | Luck: by stock | by stock and quarter | by week | by month |", "|---|---|---|---|---|---|---|---|"]

    def add(name, d, e, gap, real, per):
        cl = {k: ids(d.sym + x) for k, x in (("s", ""), ("q", d.date.dt.to_period("Q").astype(str)))} | {k: ids(d.date.dt.to_period(k).astype(str)) for k in "WM"}
        out.append(f"| {name} | {per} | {len(d):,} | {real:+.2f} | " + " | ".join(pct(v, runs) for v in flip_luck(gap, e, real, cl, runs).values()) + " |")
    rec, base = split_watch(T)
    rec = rec[rec.days <= 10]
    u = T[(T.setup == "uar_e21") & T.now & T.e21_up & (T.stop_atr <= 1)]
    u = u.assign(k=top.to_numpy()[rs.index.get_indexer(u.date) - 1, rs.columns.get_indexer(u.sym)])
    for since in (2018, 2022):
        per = f"{since}-26"
        for lab, f in (("bought at the close", lambda t: t.r_eng_no2c), ("bought at the next open", at_next_open)):
            x = (f(rec) - rec.date.map(f(base).groupby(base.date).mean())).dropna()
            d = rec.loc[x.index]
            m = (d.date.dt.year >= since).to_numpy()
            v = x.to_numpy()[m]
            add(f"Off-list reclaim minus the same day's other off-list stocks, {lab}", d[m], v - v.mean(), np.mean, v.mean(), per)
        d = u[(u.k >= 1) & (u.date.dt.year >= since)]
        r, h = d.r_eng_no2c.to_numpy(), (d.k == 1).to_numpy()
        gap = lambda z, h=h: z[h].mean() - z[~h].mean()  # noqa: E731
        add("Top 30 21EMA U&R, #1 in its industry minus the rest", d, r - np.where(h, r[h].mean(), r[~h].mean()), gap, gap(r), per)
    return [*out, ""]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("stages", "picks", "shipped"))
    ap.add_argument("--trades", type=Path)
    ap.add_argument("--cache", type=Path, help="shipped: the daily chart cache")
    ap.add_argument("--cap", type=float)
    ap.add_argument("--runs", type=int, help="shuffles; default 100 stages, 200 picks, 2000 shipped")
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    a.runs = a.runs or {"stages": 100, "picks": 200, "shipped": 2000}[a.what]
    if a.cap and a.what == "shipped":
        ap.error("--cap works with stages and picks")
    body = {"stages": lambda: stages(a.trades, a.cap, a.runs), "picks": lambda: picks(a.cap, a.runs), "shipped": lambda: shipped(a.trades, a.cache, a.runs)}[a.what]()
    text = "\n".join([f"# Older rule search, each rule against its own shuffles: {a.what}" + (f" (winners capped at {a.cap:g}R)" if a.cap else ""), "",
                      f"Generated by `scripts/recheck_rule_search.py`, {a.runs} shuffles. See `noise-line-recheck-2026-12.md`.", "", *body])
    if a.md:
        a.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
