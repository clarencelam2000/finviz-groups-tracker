"""analyze_feature_split.py — which features separate winners from losers? (WINNERS-LOSERS, 2026-12-23)

Runs every feature in feature_library.py against a set of trades. Research only.

TRADES (analyze_entries_exits.py's table, one per stock-day):
  off     off-list reclaims: left the Top 30 within 25 sessions, first close back above the 9 or 21EMA after 1-10 closes under
  on      the same reclaim by a stock still on the Top 30
  uar21   Top 30 undercut and rally of the 21EMA, 21EMA rising, stop <= 1 ATR
RESULT  managed R, the app's exits (main) and the 50-day close exit.
FIFTHS  each feature is cut into fifths inside each year, so a drifting level (price, volume) can't stand in for the year.
        gap = R/trade of the top fifth minus the bottom fifth. A yes/no feature compares yes with no.
LUCK    results slid round inside each year, all features moved together; a feature's gap is ranked against its own
        shuffles and the best rank of ALL features counts (analyze_reclaim_watch.luck, fair). Bar 5%. "own" = that feature alone.
PASS    written before the run: luck over all features <= 5%, the same sign before 2022 and since, AND the blind test
        (features picked on earlier years only) beats taking every trade.
BLIND   for each test year from 2020: rank features on earlier years by gap / its standard error, keep the best one of each
        family, top BLIND_K; score = average signed percentile against the earlier years; take the top third by their cut.

Rerun (trades.pkl from analyze_entries_exits.py build --top 30; ~3 min on 4 cores):
    python3 scripts/analyze_feature_split.py read   --cache /tmp/bars10y --out /tmp/ee/top30
    python3 scripts/analyze_feature_split.py report --out /tmp/ee/top30 --md knowledge/entries_exits/feature_split.md
    add --log to report: writes knowledge/features/results.csv rows and the tables in knowledge/feature-library.md
Study: knowledge/winners-losers-2026-12.md.
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import feature_library as fl  # noqa: E402
from analyze_reclaim_watch import slide  # noqa: E402

RUNS = 20000         # the lowest luck over all features this can show is about features / RUNS: 165 / 20,000 = 0.8%
BIG_R = 5.0          # a big winner
STOPPED_R = -0.8     # a stop-out (gaps make some worse)
BLIND_K, BLIND_FROM, BLIND_TOP = 5, 2020, 1 / 3
MAIN_FROM = 2022
EXITS = {"eng_no2c": "the app's exits", "s50a": "50-day close exit"}
SETS = {"off": "Off-list reclaims", "on": "Top 30 reclaims", "uar21": "Top 30 21EMA U&R"}
REPO = Path(__file__).resolve().parent.parent
RESULTS, LIBRARY = REPO / "knowledge/features/results.csv", REPO / "knowledge/feature-library.md"
STUDY = "WINNERS-LOSERS 2026-12-23"
TRADE_FACTS = {"stop_atr": "Stop width, ATR", "stop_pct": "Stop width, % of price", "days_under": "Closes under the average before the reclaim",
               "is_e21": "Reclaimed the 21EMA, not only the 9EMA (1/0)", "same_day": "Trades of this set that day"}
_X = None


def pick_sets(T: pd.DataFrame) -> pd.DataFrame:
    """PURE. The three trade sets stacked, one row per set and stock-day."""
    rec = T[T.setup.isin(["rec_e9_lod", "rec_e21_lod"])].sort_values("setup").drop_duplicates(["sym", "date"])
    rec = rec[rec.days <= 10]
    u = T[(T.setup == "uar_e21") & T.now & T.e21_up & (T.stop_atr <= 1)]
    A = pd.concat([rec[rec.recent & ~rec.now].assign(set="off"), rec[rec.now].assign(set="on"), u.assign(set="uar21")])
    return A.sort_values(["set", "date", "sym"], kind="stable").reset_index(drop=True)


def _family(fam):
    return fam, *fl.read(*_X[:1], fam, *_X[1:])


def read(cache: Path, out: Path) -> None:
    global _X
    import analyze_picks_sources as aps
    from analyze_entries_exits import symbols
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from price_history import yahoo_symbol
    from theme_radar import fetch_one, load_baskets
    A = pick_sets(pd.read_pickle(out / "trades.pkl"))
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache)) for s in ("SPY", "QQQ")}
    F = load_bars(cache, [s for s in symbols() if s not in ix], "10y")
    F = {k: v.reindex(ix["SPY"].index) for k, v in F.items()}
    C = F["close"]
    row = C.index.get_indexer(A.date)
    assert (row == A.j).all(), "trades.pkl was built on other bars"
    B = {k: {g: list(dict.fromkeys(yahoo_symbol(t) for t in v)) for g, v in b.items()} for k, b in load_baskets().items()}
    splits = {}
    for s in C.columns:
        ev = fetch_one(s, rng="10y", cache_dir=cache)["chart"]["result"][0].get("events", {}).get("splits", {})
        splits[s] = [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"]) for v in ev.values()]
    x = fl.context(F, ix["SPY"], ix["QQQ"], B["industry"], B.get("theme", {}), splits=splits)
    # the study's own Top 30 (gates included), not a plain RS sort
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    pre = ((C > x.s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (x.tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False).astype(bool)
    x.on = aps.top_n_per_row(x.tt["rs"].shift(1), pre, 30).fillna(False).astype(bool)
    _X = (x, row, C.columns.get_indexer(A.sym))
    with Pool(4) as pool:
        got = list(pool.imap_unordered(_family, sorted(fl.FAMILIES, key=lambda f: f != "group")))
    meta = [(fam, n, t) for fam in fl.FAMILIES for f, v, tx in got if f == fam for n, t in tx.items()]
    vals = {n: a for _, v, _ in got for n, a in v.items()}
    # facts about the trade itself
    extra = {"stop_atr": (A.stop_atr), "stop_pct": (A.stop_pct),
             "days_under": (A.days.where(A.set != "uar21")),
             "is_e21": ((A.setup == "rec_e21_lod").astype(float).where(A.set != "uar21")),
             "same_day": (A.groupby(["set", "date"]).sym.transform("size"))}
    for n, v in extra.items():
        meta.append(("trade", n, TRADE_FACTS[n]))
        vals[n] = v.to_numpy(float)
    X = pd.DataFrame({n: vals[n] for _, n, _ in meta}).replace([np.inf, -np.inf], np.nan)
    pd.to_pickle({"A": A, "X": X, "meta": pd.DataFrame(meta, columns=["family", "name", "text"])}, out / "features.pkl")
    print(f"{X.shape[1]} features on {len(A):,} trades; share missing, worst five: {X.isna().groupby(A.set).mean().max().nlargest(5).round(2).to_dict()}")


def sides(x: np.ndarray, year: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """PURE. (top fifth, bottom fifth) inside each year; for a feature with few values the split sits between them."""
    hi, lo = np.zeros(len(x), bool), np.zeros(len(x), bool)
    for y in np.unique(year):
        m = (year == y) & np.isfinite(x)
        if m.sum() < 10:
            continue
        a, b = np.quantile(x[m], [.2, .8])
        if a == b:
            a, b = (a, np.nextafter(a, np.inf)) if (x[m] > a).any() else (np.nextafter(a, -np.inf), a)
        hi |= m & (x >= b)
        lo |= m & (x <= a)
    return hi, lo


def mean_gap(R: np.ndarray, hi: np.ndarray, lo: np.ndarray) -> np.ndarray:
    """PURE. R = (trades, runs), hi/lo = (features, trades): mean over the top side minus mean over the bottom."""
    H, B = hi.astype("float32"), lo.astype("float32")
    return H @ R / np.maximum(H.sum(1), 1)[:, None] - B @ R / np.maximum(B.sum(1), 1)[:, None]


def split_all(r, year, hi, lo, runs=RUNS, seed=5):
    """PURE. (gap, own luck, luck over all features), two-sided, per feature. Trades in date order."""
    g0 = np.abs(mean_gap(r[:, None].astype("float32"), hi, lo))[:, 0]
    groups, rng = [np.nonzero(year == y)[0] for y in np.unique(year)], np.random.default_rng(seed)
    G = np.abs(np.concatenate([mean_gap(np.stack([r[slide(groups, rng)] for _ in range(250)], 1).astype("float32"), hi, lo)
                               for _ in range(max(1, runs // 250))], 1))
    runs = G.shape[1]
    best = np.stack([np.searchsorted(np.sort(-x), -x, side="right") for x in G]).min(0)
    own = (G >= g0[:, None]).sum(1)
    return mean_gap(r[:, None].astype("float32"), hi, lo)[:, 0], (own + 1) / (runs + 1), np.array([((best <= k + 1).sum() + 1) / (runs + 1) for k in own])


def auc(x, pos, neg) -> float:
    """PURE. Chance a random `pos` trade sits higher on x than a random `neg` one (0.5 = no difference)."""
    m = np.isfinite(x) & (pos | neg)
    k = pd.Series(x[m]).rank().to_numpy()
    p = pos[m]
    n1, n0 = p.sum(), (~p).sum()
    return float((k[p].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else np.nan


def fifths(x, r, year) -> list[float]:
    q = pd.Series(x).groupby(year).rank(pct=True)
    return [float(np.mean(r[(q > k / 5) & (q <= (k + 1) / 5)])) if ((q > k / 5) & (q <= (k + 1) / 5)).any() else np.nan for k in range(5)]


def blind(X: np.ndarray, r, year, fam, names, k=BLIND_K) -> tuple[list[tuple], np.ndarray, np.ndarray]:
    """PURE. ((year, picked names, n kept, R kept, R of all), kept mask, tested mask); every choice made on earlier years."""
    kept, tested, rows = np.zeros(len(r), bool), year >= BLIND_FROM, []
    for y in range(BLIND_FROM, int(year.max()) + 1):
        tr, te = year < y, year == y
        z = np.zeros(X.shape[1])
        for i in range(X.shape[1]):
            hi, lo = sides(X[tr, i], year[tr])
            if min(hi.sum(), lo.sum()) >= 100:
                a, b = r[tr][hi], r[tr][lo]
                z[i] = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
        chosen, seen = [], set()
        for i in np.argsort(-np.abs(z)):
            if fam[i] not in seen and len(chosen) < k:
                chosen.append(i)
                seen.add(fam[i])

        def pct(col, rows_, tr=tr):
            s = np.sort(X[tr, col][np.isfinite(X[tr, col])])
            p = np.searchsorted(s, X[rows_, col], side="right") / len(s)
            return np.where(np.isfinite(X[rows_, col]), p, .5)
        score = {m: np.mean([pct(i, w) if z[i] > 0 else 1 - pct(i, w) for i in chosen], axis=0) for m, w in (("tr", tr), ("te", te))}
        take = score["te"] >= np.quantile(score["tr"], 1 - BLIND_TOP)
        kept[np.nonzero(te)[0][take]] = True
        rows.append((y, ", ".join(("+" if z[i] > 0 else "-") + names[i] for i in chosen), int(take.sum()), float(r[te][take].mean()) if take.any() else np.nan, float(r[te].mean())))
    return rows, kept, tested


def _one(job):
    key, ex, r, year, hi, lo = job
    return key, ex, split_all(r, year, hi, lo)


def report(out: Path) -> tuple[str, pd.DataFrame, pd.DataFrame]:
    D = pd.read_pickle(out / "features.pkl")
    A, X, meta = D["A"], D["X"], D["meta"]
    names, fam, text = meta.name.tolist(), meta.family.to_numpy(), dict(zip(meta.name, meta.text))
    jobs, S = [], {}
    for s in SETS:
        m = (A.set == s).to_numpy()
        a, x, year = A[m], X[m].to_numpy(float), A.year[m].to_numpy()
        HL = [sides(x[:, i], year) for i in range(x.shape[1])]
        S[s] = (a, x, year, np.stack([h for h, _ in HL]), np.stack([l for _, l in HL]))
        jobs += [(s, ex, a[f"r_{ex}"].to_numpy(), year, S[s][3], S[s][4]) for ex in EXITS]
    with Pool(3) as pool:
        res = {(k, ex): v for k, ex, v in pool.imap_unordered(_one, jobs)}
    rows = []
    for s, (a, x, year, hi, lo) in S.items():
        for ex in EXITS:
            r = a[f"r_{ex}"].to_numpy()
            g, own, al = res[s, ex]
            for i, n in enumerate(names):
                h = [float(r[hi[i] & p].mean() - r[lo[i] & p].mean()) if min((hi[i] & p).sum(), (lo[i] & p).sum()) >= 20 else np.nan for p in (year < MAIN_FROM, year >= MAIN_FROM)]
                rows.append({"study": STUDY, "trades": s, "exit": ex, "family": fam[i], "feature": n, "n": int(hi[i].sum() + lo[i].sum()), "gap": g[i], "gap_before": h[0], "gap_since": h[1],
                             "luck_own": own[i], "luck_all": al[i], "auc_big": auc(x[:, i], r >= BIG_R, r <= STOPPED_R), "auc_win": auc(x[:, i], r > 0, r <= 0)})
    Q = pd.DataFrame(rows)
    out_ = [f"{len(names)} features, {RUNS} shuffles. Gap = R/trade, top fifth minus bottom fifth.", "", "| Trades | Exit | Trades | R/trade | Win % | 5R+ % | Stopped % |", "|---|---|---|---|---|---|---|"]
    for s, (a, *_r) in S.items():
        out_ += [f"| {SETS[s]} | {lab} | {len(a):,} | {a[f'r_{ex}'].mean():+.2f} | {(a[f'r_{ex}'] > 0).mean() * 100:.0f} | {(a[f'r_{ex}'] >= BIG_R).mean() * 100:.1f} | {(a[f'r_{ex}'] <= STOPPED_R).mean() * 100:.0f} |" for ex, lab in EXITS.items()]
    f = "{:+.2f}".format
    W = Q.set_index(["trades", "exit", "feature"])
    for s, (a, x, year, *_r) in S.items():
        for ex, lab in EXITS.items():
            r = a[f"r_{ex}"].to_numpy()
            q = Q[(Q.trades == s) & (Q.exit == ex)].sort_values("luck_own", kind="stable")
            out_ += ["", f"## {SETS[s]}, {lab}: the 15 widest splits against their own luck", "",
                     "| Feature | Fifths, low to high (R) | Gap | Before 2022 / since | Own luck | Luck over all | Same gap on the other two sets | Big winners sit higher |", "|---|" + "---|" * 7]
            for t in q.head(15).itertuples():
                i = names.index(t.feature)
                oth = " / ".join(f(W.loc[(o, ex, t.feature), "gap"]) for o in SETS if o != s)
                out_.append(f"| {text[t.feature]} (`{t.feature}`) | {' '.join(f(v) for v in fifths(x[:, i], r, year))} | {f(t.gap)} | {f(t.gap_before)} / {f(t.gap_since)} | {t.luck_own * 100:.1f}% | {t.luck_all * 100:.0f}% | {oth} | {t.auc_big:.2f} |")
    # second reading: does a feature work on both kinds of trade? off-list and Top 30 trades share no stock-day
    out_ += ["", "## Features that split the off-list trades AND the Top 30 trades the same way", "",
             "Own luck <= 5% and the same sign on the off-list reclaims and on at least one Top 30 set, same exit. Read after the first tables were seen.", "",
             "| Feature | Exit | Off-list gap (own luck) | Top 30 reclaims | Top 30 U&R | Before 2022 / since, off-list |", "|---|---|---|---|---|---|"]
    for ex, lab in EXITS.items():
        for n in names:
            o, p, u = (W.loc[(k, ex, n)] for k in ("off", "on", "uar21"))
            if o.luck_own <= .05 and any(z.luck_own <= .05 and z.gap * o.gap > 0 for z in (p, u)):
                out_.append(f"| {text[n]} (`{n}`) | {lab} | " + " | ".join(f"{f(z.gap)} ({z.luck_own * 100:.1f}%)" for z in (o, p, u)) + f" | {f(o.gap_before)} / {f(o.gap_since)} |")
    out_ += ["", "How many features reach own luck <= 5% (chance alone: about " + f"{len(names) * .05:.0f}): " + "; ".join(f"{SETS[k]}, {lab} {int((Q[(Q.trades == k) & (Q.exit == ex)].luck_own <= .05).sum())}" for k in SETS for ex, lab in EXITS.items()) + "."]
    out_ += ["", "## Winners next to losers (median; off-list reclaims, the app's exits)", "", f"Big winner = {BIG_R:.0f}R or more, stopped = {STOPPED_R}R or worse. Sorted by how far apart they sit (0.50 = no difference).", "",
             "| Feature | Big winners | All winners | Stopped out | Big winners sit higher |", "|---|---|---|---|---|"]
    a, x, year, *_r = S["off"]
    r = a.r_eng_no2c.to_numpy()
    q = Q[(Q.trades == "off") & (Q.exit == "eng_no2c")]
    for t in q.reindex((q.auc_big - .5).abs().sort_values(ascending=False).index).head(20).itertuples():
        v = x[:, names.index(t.feature)]
        out_.append(f"| {text[t.feature]} (`{t.feature}`) | " + " | ".join(f"{np.nanmedian(v[m]):.4g}" for m in (r >= BIG_R, r > 0, r <= STOPPED_R)) + f" | {t.auc_big:.2f} |")
    out_ += ["", "## Blind test: features picked on earlier years only", ""]
    for s, (a, x, year, *_r) in S.items():
        for ex, lab in EXITS.items():
            r = a[f"r_{ex}"].to_numpy()
            br, kept, tested = blind(x, r, year, fam, names)
            rest = tested & ~kept
            rng = np.random.default_rng(9)
            groups = [np.nonzero(year == y)[0] for y in np.unique(year)]
            sims = np.array([(lambda z: z[kept].mean() - z[rest].mean())(r[slide(groups, rng)]) for _ in range(2000)])
            real = r[kept].mean() - r[rest].mean()
            out_ += ["", f"### {SETS[s]}, {lab}: kept {r[kept].mean():+.2f}R on {kept.sum():,}, the rest {r[rest].mean():+.2f}R on {rest.sum():,}; luck matches {((sims >= real).sum() + 1) / 2001 * 100:.0f}%", "",
                     "| Year | Picked on earlier years | Kept | R kept | R of every trade |", "|---|---|---|---|---|"]
            out_ += [f"| {y} | {p} | {n} | {a_:+.2f} | {b_:+.2f} |" for y, p, n, a_, b_ in br]
    return "\n".join(out_) + "\n", Q, meta


def log(Q: pd.DataFrame, meta: pd.DataFrame, results: Path = RESULTS, library: Path = LIBRARY) -> None:
    """Add this study's rows to the results file (a rerun replaces its own) and redraw the table in the library page."""
    new = Q.round(4)
    if results.exists():
        old = pd.read_csv(results)
        new = pd.concat([old[~old.study.isin(Q.study.unique())], new], ignore_index=True)
    new = new.round(4)              # after the join: float32 leftovers would rewrite every old row
    results.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(results, index=False)
    s = library.read_text()
    a, b = "<!-- table:start -->", "<!-- table:end -->"
    library.write_text(s[:s.index(a) + len(a)] + "\n" + library_table(new, meta) + "\n" + s[s.index(b):])


def library_table(res: pd.DataFrame, meta: pd.DataFrame) -> str:
    """PURE. One row per feature: what it is, how many trade sets it was tested on, and its best showing."""
    out = []
    m = res[res.exit == "eng_no2c"]
    for fam, g in meta.groupby("family", sort=False):
        out += ["", f"### {fam.capitalize()} ({len(g)})", "", "| Feature | What it is | Sets tested | Best showing: gap in R (own luck) | Same sign on every set |", "|---|---|---|---|---|"]
        for t in g.itertuples():
            q = m[(m.feature == t.name) & (m.n > 0)].sort_values("luck_own")
            if q.empty:         # only run on trades with another exit (e.g. the gap trade's 50-day close)
                q = res[(res.feature == t.name) & (res.n > 0)].sort_values("luck_own")
            if q.empty:
                out.append(f"| `{t.name}` | {t.text} | 0 | not tested | |")
                continue
            b = q.iloc[0]
            out.append(f"| `{t.name}` | {t.text} | {len(q)} | {b.trades} {b.gap:+.2f} ({b.luck_own * 100:.1f}%) | {'yes' if len(q) > 1 and len(set(np.sign(q.gap))) == 1 else 'no'} |")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("read", "report"))
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)
    if a.mode == "read":
        read(a.cache, a.out)
        return 0
    text, Q, meta = report(a.out)
    Q.to_pickle(a.out / "feature_split.pkl")
    if a.md:
        a.md.write_text(text)
    if a.log:
        log(Q, meta)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
