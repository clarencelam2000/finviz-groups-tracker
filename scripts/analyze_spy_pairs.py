"""analyze_spy_pairs.py — a stock holds a higher low while SPY makes a lower one: does that change a trade? (RS-PAIR-STUDY, 2026-12-24)

The chart's Tall RS mark (`rsPairs()` in docs/index.html, twin `spy_pairs.py`) on ten years of trades. Also RS-PAIR-SCREEN: is it a list?

  BREAK    SPY made a lower closing low (swing of 2 bars each side), known within the last WINDOW sessions at the close before the entry.
  HELD     the stock's pair for a break is known within WINDOW sessions and no close is back at its first low.   REST = BREAK, not held.
  LISTS    the app's Top 30 by RS the evening before; 31-100; 101-300 (all within 4 ATR of the 50-day); off = left the Top 30 within 25 evenings.
  ENTRIES  uar = undercut and rally of the prior low / 9EMA / 21EMA / 50-day, 21EMA rising, stop <= 1 ATR, one row per stock-day.
           pdh = prior-day-high break, stop = prior low (a bar that touches both counts as stopped).  rec = off-list 9/21EMA reclaim.
MAIN TEST, written before any result was read: Top 30, uar, HELD against the REST of the same days, the app's exits.
PASS = held ahead of the rest AND of the same day's rest; both halves (to 2021 / from 2022) agree; ahead without its top three stocks; still ahead
inside each side of two simpler rules (RS line up over 20 sessions; fell less than SPY from SPY's first low to its second); more margin does better.
OLD LOW, found in the follow-ups on 2018-26 and written down here BEFORE any earlier bar was downloaded: the low SPY went under is more than OLD_LOW (20) sessions
older than the new one, and the stock holds its pair and closed 6+ ATR above its first low. Against the rest of the trades in the same SPY state, on 2008 to
Feb 2018 (`early-*` commands). PASS = ahead of the rest and of the same day's rest on Top 30 undercuts, Top 30 breaks and both of 31-100 (3 of 4 needed),
both halves (to 2012 / from 2013) ahead on all four pooled by entry, ahead without the top three stocks, and 4+ to 8+ ATR all on the same side.
A "no edge" verdict also needs the path, leadership and list reads flat (working agreement rule 16).
VARIANTS (owner ask): swings of 2 / 3 / 5 / 10 bars, closes or wicks, weekly bars, no 2-session wait, 10 / 40 session windows. Luck pays for all of them.

Rerun (bars ~25 min once, build ~6 min, read, report and follow ~1-2 min each, features ~3 min):
    python3 scripts/analyze_entries_exits.py fetch --cache /tmp/bars10y
    python3 scripts/analyze_spy_pairs.py build    --cache /tmp/bars10y --out /tmp/pairs
    python3 scripts/analyze_spy_pairs.py read     --cache /tmp/bars10y --out /tmp/pairs
    python3 scripts/analyze_spy_pairs.py report   --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs.md
    python3 scripts/analyze_spy_pairs.py follow   --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs_followups.md
    python3 scripts/analyze_spy_pairs.py features --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs_features.md --log
    # the earlier-years check: early-fetch (~20 min) into /tmp/bars20y, then build, read (same flags, --out /tmp/pairs_early), then
    python3 scripts/analyze_spy_pairs.py old-low  --cache /tmp/bars20y --out /tmp/pairs_early --md knowledge/entries_exits/spy_pairs_early.md
    python3 scripts/analyze_spy_pairs.py linked   --cache /tmp/bars20y --out /tmp/pairs_early --md knowledge/entries_exits/spy_linked_early.md
    (follow and linked take either pair of folders)
Study: knowledge/spy-pairs-study-2026-12.md. Research only.
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_entries_exits as aee  # noqa: E402
import eval_harness as eh  # noqa: E402
import spy_pairs as sp  # noqa: E402
from analyze_big_volume import APP, pair  # noqa: E402
from analyze_rank_volume import app_list  # noqa: E402
from analyze_spy_linked import undercuts  # noqa: E402
from recheck_rule_search import flip_luck, ids, pct  # noqa: E402

TOP = 300               # deepest RS rank traded
WINDOW = 20             # sessions a break and its answer stay current
OLD_LOW, FAR = 20, 6    # the follow-up rule: SPY's earlier low is this many sessions older; ATR above the stock's first low
EARLY_END = "2018-02-07"  # first trade of the main table; the earlier-years check stops before it
RUNS = 2000             # block flips per luck number
KEEP = ("uar_pdl", "uar_e9", "uar_e21", "uar_s50", "pdh", "rec_e9_lod", "rec_e21_lod")
WHO = {"top30": "Top 30", "r31": "31-100", "r101": "101-300"}
KIND = {"uar": "Undercuts", "pdh": "Prior-day-high breaks"}
# name: (label, bars, swing, prices, wait for the swing, window in sessions)
VAR = {"main": ("Daily closes, 2 bars each side (the app)", "d", 2, "close", True, 20),
       "c3": ("Daily closes, 3 bars", "d", 3, "close", True, 20), "c5": ("Daily closes, 5 bars", "d", 5, "close", True, 20), "c10": ("Daily closes, 10 bars", "d", 10, "close", True, 20),
       "w2": ("Daily wicks, 2 bars", "d", 2, "wick", True, 20), "w3": ("Daily wicks, 3 bars", "d", 3, "wick", True, 20), "w5": ("Daily wicks, 5 bars", "d", 5, "wick", True, 20), "w10": ("Daily wicks, 10 bars", "d", 10, "wick", True, 20),
       "now": ("Daily closes, no wait", "d", 2, "close", False, 20), "noww": ("Daily wicks, no wait", "d", 2, "wick", False, 20),
       "t10": ("Daily closes, 2 bars, last 10 sessions", "d", 2, "close", True, 10), "t40": ("Daily closes, 2 bars, last 40 sessions", "d", 2, "close", True, 40),
       "wk1c": ("Weekly closes, 1 bar", "w", 1, "close", True, 40), "wk1w": ("Weekly wicks, 1 bar", "w", 1, "wick", True, 40),
       "wk2c": ("Weekly closes, 2 bars", "w", 2, "close", True, 40), "wk2w": ("Weekly wicks, 2 bars", "w", 2, "wick", True, 40)}
G: dict = {}
f = lambda v, p="{:+.2f}": p.format(v) if v is not None and np.isfinite(v) else "–"  # noqa: E731


def load(cache: Path):
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from theme_radar import fetch_one
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache)) for s in ("SPY", "QQQ")}
    F = {k: v.reindex(ix["SPY"].index) for k, v in load_bars(cache, [s for s in aee.symbols() if s not in ix], "10y").items()}
    return F, ix


def early_fetch(cache: Path) -> None:
    """20 years of bars cut at Aug 2018 (exits need the months after the last entry)."""
    import json
    from concurrent.futures import ThreadPoolExecutor
    from theme_radar import Throttle, fetch_one
    th, cut = Throttle(), pd.Timestamp("2018-08-31").timestamp()
    cache.mkdir(parents=True, exist_ok=True)

    def one(s):
        p = cache / f"{s}.json"
        if p.exists():
            return
        z = fetch_one(s, rng="20y", throttle=th)
        if not z:
            return
        r = z["chart"]["result"][0]
        ts = r.get("timestamp") or []
        n = sum(t < cut for t in ts)
        if n < 300:         # never enough history for a list before the cut
            p.with_suffix(".short").write_text("")
            return
        r["timestamp"] = ts[:n]
        for q in r["indicators"]["quote"]:
            for k in q:
                q[k] = q[k][:n] if q[k] else q[k]
        r["indicators"].pop("adjclose", None)
        p.write_text(json.dumps(z))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, [s for s in ["SPY", "QQQ", *aee.symbols()] if not (cache / f"{s}.short").exists()]))
    print(f"{len(list(cache.glob('*.json')))} files, aborted={th.aborted}")


def only_cached(cache: Path) -> None:
    """Trade only the symbols early_fetch kept: load_bars would download the missing ones at 10 years."""
    if any(cache.glob("*.short")):
        have = {p.stem for p in cache.glob("*.json")}
        every = aee.symbols()
        aee.symbols = lambda: [s for s in every if s in have]


def span(ix: dict, days) -> np.ndarray:
    """Per session: how many sessions older the low SPY went under is than the newest known lower low (0 before the first)."""
    q, out = ix["SPY"]["close"].reindex(days).ffill().to_numpy(float), np.zeros(len(days), int)
    for a, y in sp.events(q):
        out[y + sp.SWING:] = y - a
    return out


def build(cache: Path, out: Path) -> None:
    """analyze_entries_exits' own table, only the entries used here (the other 37 would not fit in memory at this list size)."""
    whole = aee.find_entries

    def some(*a):
        E, sig = whole(*a)
        return {k: v for k, v in E.items() if k in KEEP}, sig
    aee.find_entries = some
    only_cached(cache)
    aee.build(cache, out, TOP, True)


# ── readings ─────────────────────────────────────────────────────────────
def week_ends(days: pd.DatetimeIndex) -> np.ndarray:
    """PURE. Position of each finished week's last session (the newest week only once it reached Friday)."""
    wk = days.to_period("W-SUN")
    return np.nonzero(np.r_[wk[1:] != wk[:-1], days[-1].dayofweek == 4])[0]


def series(o: dict, key: tuple, ends: np.ndarray) -> np.ndarray:
    """PURE. The bars a variant reads: (d|w, close|wick, up) from {"close", "low", "high"}, negated for highs."""
    bars, price, up = key
    x = o["close"] if price == "close" else o["low"] if up == 1 else o["high"]
    if bars == "w":
        if price == "close":
            x = x[ends]
        else:
            st = np.r_[0, ends[:-1] + 1]
            x = (np.minimum if up == 1 else np.maximum).reduceat(x[:ends[-1] + 1], st)
    return x * up


def reading(o: dict, var: tuple, up: int, ev: list, ends: np.ndarray, n: int) -> tuple[list[dict], np.ndarray]:
    """PURE. One stock's pairs under a variant with k and end as SESSION numbers, and per session the newest one still holding (-1 none)."""
    _, bars, s, price, wait, _ = var
    ps = sp.pairs(series(o, (bars, price, up), ends), ev, s, up, wait)
    if bars == "w":
        ps = [{**p, **{k: int(ends[p[k]]) if p[k] is not None else None for k in ("a", "y", "sa", "sb", "k", "end")}} for p in ps]
    return ps, sp.held(ps, n)


def stock(i: int):
    """One stock's readings at the closes before its trades, plus the main pair's facts and the later sell signals."""
    o, n = {k: G[k][:, i] for k in ("close", "low", "high")}, G["n"]
    p, out = G["rows"][i], {}
    c, atr = o["close"], G["A"][:, i]
    for up, side in ((1, "lo"), (-1, "hi")):
        for v, var in VAR.items():
            if up == -1 and v not in ("main", "now", "w2", "c5", "wk1c"):
                continue
            ps, h = reading(o, var, up, G["ev"][v, up], G["ends"], n)
            k = np.array([q["k"] for q in ps] + [-10**6])
            out[f"{side}_{v}"] = (h[p] >= 0) & (p - k[h[p]] < var[5])
            if v != "main":
                continue
            if up == 1:
                q = h[p]
                g = lambda key, ps=ps, q=q: np.array([float(z[key]) for z in ps] + [np.nan])[q]  # noqa: E731
                sa = np.array([c[z["sa"]] for z in ps] + [np.nan])[q]
                out["first_low"], out["age"] = sa, p - g("k")
                out["margin"] = (c[p] - sa) / atr[p]
                out["higher"] = np.array([(c[z["sb"]] - c[z["sa"]]) / atr[z["sb"]] for z in ps] + [np.nan])[q]
                out["depth"] = np.array([(G["spy"][z["y"]] / G["spy"][z["a"]] - 1) * 100 for z in ps] + [np.nan])[q]
                ys = np.array([z["y"] for z in ps] or [-1])
                evs = G["ev"]["main", 1]
                ek = np.array([y + sp.SWING for _, y in evs])
                last = np.searchsorted(ek, p, side="right") - 1
                run = np.zeros(len(p), int)
                for t, m in enumerate(last):
                    while m - run[t] >= 0 and evs[m - run[t]][1] in ys:
                        run[t] += 1
                out["run"] = run
            else:
                ks = sorted({z["k"] for z in ps})
                j = np.searchsorted(ks, p + 1, side="right")          # first bearish pair known after the entry session
                out["bear_next"] = np.array([*ks, n + 999])[j]
    return i, out


def read(cache: Path, out: Path) -> None:
    only_cached(cache)
    F, ix = load(cache)
    T = pd.read_pickle(out / "trades.pkl")
    C = F["close"].ffill()
    n, days = len(C), C.index
    u = undercuts(T[T.now]).assign(kind="uar")
    r = T[T.setup.isin(["rec_e9_lod", "rec_e21_lod"]) & (T.days <= 10)].sort_values("setup").drop_duplicates(["sym", "date"])
    D = pd.concat([u, T[T.now & (T.setup == "pdh")].assign(kind="pdh"), r.assign(kind="rec")]).sort_values(["date", "sym", "kind"], kind="stable").reset_index(drop=True)
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    assert (days.get_indexer(D.date) == row).all(), "trades.pkl was built on other bars"
    on30, on100 = (app_list(F, k).fillna(False).astype(bool) for k in (30, 100))
    was30 = on30.rolling(25, min_periods=1).max().astype(bool)
    at = lambda X: X.to_numpy()[row - 1, col]  # noqa: E731
    D["who"] = np.select([at(on30), at(on100)], ["top30", "r31"], "r101")
    D = D[(D.kind != "rec") | (at(was30) & ~at(on30))]
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    S = {k: ix["SPY"][k].reindex(days).ffill().to_numpy(float) for k in ("close", "low", "high")}
    tr = np.maximum(F["high"], C.shift(1)) - np.minimum(F["low"], C.shift(1))
    A = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    ends = week_ends(days)
    ev = {}
    for v, (_, bars, s, price, wait, w) in VAR.items():
        for up in (1, -1):
            ev[v, up] = sp.events(series(S, (bars, price, up), ends), s, up, wait)
            k = [y + (s if wait else 0) for _, y in ev[v, up]]
            k = [int(ends[x]) if bars == "w" else x for x in k if x < (len(ends) if bars == "w" else n)]
            last = sp.last_known(k, n)
            D[f"brk_{'lo' if up == 1 else 'hi'}_{v}"] = ((last >= 0) & (np.arange(n) - last < w))[row - 1]
    G.update({k: F[k].fillna(C).to_numpy(float) for k in ("low", "high")}, close=C.to_numpy(float), A=A.to_numpy(float), spy=S["close"], ends=ends, ev=ev, n=n,
             rows={int(i): row[col == i] - 1 for i in np.unique(col)})
    with Pool(4) as pool:
        got = dict(pool.imap_unordered(stock, sorted(G["rows"]), chunksize=8))
    for k in next(iter(got.values())):
        x = np.full(len(D), np.nan if got[int(col[0])][k].dtype.kind == "f" else 0, dtype=got[int(col[0])][k].dtype)
        for i, z in got.items():
            x[col == i] = z[k]
        D[k] = x
    for v in VAR:       # a pair only counts beside a break that is still current
        for side in ("lo", "hi"):
            if f"{side}_{v}" in D:
                D[f"{side}_{v}"] &= D[f"brk_{side}_{v}"]
    # the two simpler rules
    line = C.div(S["close"], axis=0)
    D["rsl_up"] = at2(line / line.shift(20) - 1, row, col) > 0
    a_, y_ = np.full(n, -1), np.full(n, -1)
    for a, y in ev["main", 1]:
        if y + sp.SWING < n:
            a_[y + sp.SWING:], y_[y + sp.SWING:] = a, y
    c, q = C.to_numpy(float), S["close"]
    a, y = a_[row - 1], y_[row - 1]
    D["fell_less"] = (c[y, col] / c[a, col] - 1) > (q[y] / q[a] - 1)
    R = C.pct_change(fill_method=None)
    D["c60"] = at2(R.rolling(60).corr(pd.Series(q, days).pct_change()), row, col)
    # path and leadership
    H, L = F["high"].to_numpy(float), F["low"].to_numpy(float)
    Hw, Lw = eh.fwd_window(H, row, col, 120), eh.fwd_window(L, row, col, 120)
    hi = F["high"].rolling(252, min_periods=60).max().to_numpy()[row - 1, col]
    for k in (20, 60, 120):
        D[f"newhi{k}"] = np.where(row + k < n, np.nanmax(np.where(np.isfinite(Hw[:, :k]), Hw[:, :k], -np.inf), 1) > hi, np.nan)
    D["to_high"] = (hi - c[row - 1, col]) / D.atr.to_numpy()             # ATR from the prior close to the 252-session high
    D["race31"] = np.where(row + 60 < n, eh.barrier_race(Hw[:, :60], Lw[:, :60], D.entry, D.atr, 3, 1) == 1, np.nan)
    D["race22"] = np.where(row + 20 < n, eh.barrier_race(Hw[:, :20], Lw[:, :20], D.entry, D.atr, 2, 2) == 1, np.nan)
    up = np.fmax.accumulate(Hw[:, :20], 1)[:, 19] - D.entry
    dn = D.entry - np.fmin.accumulate(Lw[:, :20], 1)[:, 19]
    D["mfe20"], D["mae20"] = np.maximum(up, 0) / D.atr, np.maximum(dn, 0) / D.atr
    pad = np.vstack([on30.to_numpy(float), np.full((65, C.shape[1]), np.nan)])
    for k in (20, 40, 65):
        D[f"lead{k}"] = pad[row + k, col]
    cp, qp = np.vstack([c, np.full((60, c.shape[1]), np.nan)]), np.append(q, [np.nan] * 60)
    for k in (20, 60):
        D[f"x{k}"] = (cp[row + k, col] / D.entry - qp[row + k] / qp[row]) * 100
    ind = D.groupby(["date", "industry"]).lo_main
    D["mates"] = (ind.transform("sum") - D.lo_main) / (ind.transform("size") - 1).replace(0, np.nan)
    D.reset_index(drop=True).to_pickle(out / "pairs.pkl")
    print(f"{len(D):,} trades; SPY lower lows {len(ev['main', 1])}, higher highs {len(ev['main', -1])}; " + ", ".join(f"{k} {int(v)}" for k, v in D.groupby("kind").lo_main.sum().items()) + " held")


def at2(X: pd.DataFrame, row, col) -> np.ndarray:
    return X.to_numpy(float)[row - 1, col]


# ── report ───────────────────────────────────────────────────────────────
COLS = "| {} | Held trades | Held | The rest | Gap before 2022 / since | Gap to same day (years ahead) | Without top 3 stocks: held / rest | 50-day exit: held / rest |"


def head(name: str) -> list[str]:
    return ["", COLS.format(name), "|---|" + "---|" * 7]


def row_(name: str, d: pd.DataFrame, m) -> str:
    m = np.asarray(m, bool)
    if not 1 < m.sum() < len(m) - 1:
        return f"| {name} | {int(m.sum())} | – | – | – | – | – | – |"
    g, x = pair(d, m), pair(d, m, "r_s50a")
    return f"| {name} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['gap0'])} / {f(g['gap1'])} | {f(g['same_day'])} ({g['years']}) | {f(g['top3_yes'])} / {f(g['top3_no'])} | {f(x['yes'])} / {f(x['no'])} |"


def variant_luck(d: pd.DataFrame, runs=RUNS) -> dict[str, tuple[float, float, float]]:
    """{variant: (gap to the same day's rest, luck alone, luck paid for every variant)}: worst of flips by stock, month and quarter."""
    names = [v for v in VAR if d[f"lo_{v}"].sum() >= 60]
    E, M = [], []
    for v in names:
        b, h = d[f"brk_lo_{v}"].to_numpy(bool), d[f"lo_{v}"].to_numpy(bool)
        g = d[APP].where(b & ~h).groupby(d.date).transform("mean").to_numpy()
        use = h & np.isfinite(g)
        e = np.where(use, d[APP].to_numpy(float) - np.nan_to_num(g), 0.0)
        E.append(e)
        M.append(use)
    real = np.array([e[m].mean() for e, m in zip(E, M)])
    X = np.stack([np.where(m, e - r, 0) / m.sum() for e, m, r in zip(E, M, real)])
    own, all_ = np.zeros(len(names)), np.zeros(len(names))
    for c in (ids(d.sym), ids(d.date.dt.to_period("M").astype(str)), ids(d.date.dt.to_period("Q").astype(str))):
        S = np.stack([np.bincount(c, x) for x in X])
        rng = np.random.default_rng(3)
        Z = S @ rng.choice([-1.0, 1.0], (S.shape[1], runs))
        sd = Z.std(1)
        best = (Z / sd[:, None]).max(0)
        own = np.maximum(own, (Z >= real[:, None]).mean(1))
        all_ = np.maximum(all_, (best[None] >= (real / sd)[:, None]).mean(1))
    return {v: (real[i], own[i], all_[i]) for i, v in enumerate(names)}


def exit_test(D: pd.DataFrame, F: dict) -> pd.DataFrame:
    """Top 30 trades again with one more way out: a close at or under the first low, or the close a bearish pair is known; and the first low as the stop."""
    C = F["close"]
    out = {}
    for s, g in D.groupby("sym"):
        first = int(np.argmax(np.isfinite(C[s].to_numpy())))
        o, h, l, c = (F[k][s].iloc[first:].ffill().to_numpy(float) for k in ("open", "high", "low", "close"))
        lists = [x.tolist() for x in (o, h, l, c, aee.sma(c, 20), aee.sma(c, 50), aee.rmvp.wilder_atr(h, l, c))]
        for t in g.itertuples():
            j, slip = t.j - first, aee.SLIPPAGE_ATR * t.atr
            risk = t.entry + slip - t.stop
            if t.kind == "pdh" and l[j] <= t.stop:
                out[t.Index] = (np.nan,) * 7
                continue

            def go(stop, cut=None, base=risk, j=j, t=t, slip=slip, lists=lists):
                v, x, _ = aee.engine(j, t.entry, stop, *lists, aee.ENGINES["eng_no2c"], aee.MAX_HOLD if cut is None else max(1, cut - j))
                return (v - t.entry - 2 * slip) / base, x - j
            r0, h0 = go(t.stop)
            low = np.nonzero(c[j + 1:] <= t.first_low)[0] if np.isfinite(t.first_low) else []
            r1, h1 = go(t.stop, j + 1 + int(low[0])) if len(low) and low[0] + 1 < aee.MAX_HOLD else (r0, h0)
            r2, h2 = go(t.stop, t.bear_next - first) if t.bear_next - first - j < aee.MAX_HOLD else (r0, h0)
            fl = t.first_low
            r3 = go(fl, None, t.entry + slip - fl)[0] if np.isfinite(fl) and fl < t.entry - 1e-9 else np.nan
            out[t.Index] = (r0, h0, r1, h1, r2, h2, r3)
    return pd.DataFrame.from_dict(out, orient="index", columns=["r0", "h0", "r_low", "h_low", "r_bear", "h_bear", "r_wide"])


def early(F: dict, ix: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every liquid stock outside the Top 30 on the evening each SPY break is answered (4 sessions after its low): (one row per stock and break, held by day)."""
    from theme_radar import trend_template
    C = F["close"].ffill()
    n, days, cols = len(C), C.index, C.columns
    q = ix["SPY"]["close"].reindex(days).ffill().to_numpy(float)
    c, rs = C.to_numpy(float), trend_template(F["close"])["rs"].to_numpy(float)
    dv = ((F["close"] * F["volume"]).rolling(20, min_periods=20).mean() / 1e6).to_numpy(float)
    on = app_list(F, 30).fillna(False).to_numpy(bool)
    line = (C.div(q, axis=0) / C.div(q, axis=0).shift(20)).to_numpy(float) > 1
    ev = sp.events(q)
    H = np.zeros(c.shape, bool)
    for i in range(len(cols)):
        if np.isfinite(c[:, i]).sum() > 260:
            ps = sp.pairs(c[:, i], ev)
            h = sp.held(ps, n)
            H[:, i] = (h >= 0) & (np.arange(n) - np.array([p["k"] for p in ps] + [-10**6])[h] < WINDOW)
    rows, last = [], -99
    for a, y in ev:
        t = y + 2 * sp.SWING
        if t < aee.aps.WARMUP or t + 65 >= n or t - last < 1:
            continue
        last = t
        ok = np.nonzero((dv[t] >= aee.aps.MIN_DOLLAR_VOL_M) & np.isfinite(rs[t]) & ~on[t])[0]
        fut = on[t + 1:t + 66, ok]
        first = np.where(fut.any(0), fut.argmax(0) + 1, 999)
        rows.append(pd.DataFrame({"t": t, "year": days[t].year, "i": ok, "held": H[t, ok], "rs": rs[t, ok], "up": line[t, ok], "less": c[y, ok] / c[a, ok] > q[y] / q[a], "first": first,
                                  "was": on[max(0, t - 65):t, :][:, ok].any(0), "x20": (c[t + 20, ok] / c[t, ok] - q[t + 20] / q[t]) * 100, "x60": (c[t + 60, ok] / c[t, ok] - q[t + 60] / q[t]) * 100}))
    ok = (dv >= aee.aps.MIN_DOLLAR_VOL_M) & np.isfinite(rs)
    return pd.concat(rows, ignore_index=True), pd.DataFrame(H & ok, days, cols)


def one_luck(d: pd.DataFrame, m) -> str:
    """Worst of flips by stock, month and quarter: the plain gap / the gap to the same day's others."""
    m = np.asarray(m, bool)
    r = d[APP].to_numpy(float)
    ks = {"s": ids(d.sym), "m": ids(d.date.dt.to_period("M").astype(str)), "q": ids(d.date.dt.to_period("Q").astype(str))}
    gap = lambda x: x[m].mean() - x[~m].mean()  # noqa: E731
    s = 1 if gap(r) >= 0 else -1
    a = max(flip_luck(lambda x: s * gap(x), r - np.where(m, r[m].mean(), r[~m].mean()), abs(gap(r)), ks, 1000).values())
    g = r - pd.Series(np.where(m, np.nan, r)).groupby(d.date.to_numpy()).transform("mean").to_numpy()
    use = m & np.isfinite(g)
    if use.sum() < 30:
        return f" {pct(a, 1000)} / – |"
    t = g[use].mean()
    b = max(flip_luck(lambda x: np.sign(t) * x.mean(), g[use] - t, abs(t), {k: ids(v[use]) for k, v in ks.items()}, 1000).values())
    return f" {pct(a, 1000)} / {pct(b, 1000)} |"


def follow(cache: Path, out_dir: Path, md: Path | None) -> None:
    """Cuts chosen AFTER the first read: where held looked different, and what else could explain it."""
    D = pd.read_pickle(out_dir / "pairs.pkl")
    only_cached(cache)
    F, ix = load(cache)
    if any(cache.glob("*.short")):
        D = D[D.date < EARLY_END]
    C = F["close"].ffill()
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    c, q, n = C.to_numpy(float), ix["SPY"]["close"].reindex(C.index).ffill().to_numpy(float), len(C)
    tr = np.maximum(F["high"], C.shift(1)) - np.minimum(F["low"], C.shift(1))
    A = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    a_, span = np.full(n, -1), np.full(n, 0)
    for a, y in sp.events(q):
        a_[y + sp.SWING:], span[y + sp.SWING:] = a, y - a
    D = D.assign(off40=at2((C - C.rolling(40).min()) / A, row, col), span=span[row - 1], gain=(c[row - 1, col] - c[a_[row - 1], col]) / A.to_numpy()[row - 1, col])
    B = D[D.brk_lo_main].copy()
    out = ["# SPY pairs: follow-ups, chosen after reading the main tables", "", "Generated by `scripts/analyze_spy_pairs.py follow`. \"Held\" in the header = the cut named in the first cell. Luck = worst of flips by stock, month, quarter: plain gap / gap to the same day. One comparison each; it does not pay for having looked at about forty cuts."]
    top = lambda t: ["", COLS.format(t) + " Luck |", "|---|" + "---|" * 8]  # noqa: E731
    sets = [(k, w, f"{KIND[k]}, {WHO[w]}") for k in KIND for w in WHO]
    each = lambda X, k, w: X[(X.kind == k) & (X.who == w)]  # noqa: E731

    jobs: list = []

    def block(title, X, m):
        o = top(title)
        for k, w, lab in sets:
            d = each(X, k, w)
            jobs.append((len(out) + len(o), lab, d, np.asarray(m(d), bool)))
            o.append("")
        return o
    for r in (2, 3):
        out += block(f"Held {r}+ SPY lower lows in a row", B, lambda d, r=r: d.lo_main & (d.run >= r))
    for a in (4, 5, 6, 7, 8):
        out += block(f"Held, now {a}+ ATR above its first low", B, lambda d, a=a: d.lo_main & (d.margin >= a))
    out += block("Simpler: 6+ ATR above its 40-session closing low (all trades)", D, lambda d: d.off40 >= 6)
    out += block("Simpler: up 6+ ATR since the day of SPY's first low", B, lambda d: d.gain >= 6)
    out += block("Held by 6+ ATR, among stocks up 6+ ATR since that day", B[B.gain >= 6], lambda d: d.lo_main & (d.margin >= 6))
    out += block("Held by 6+ ATR, SPY's first low 20 sessions old or less", B[B.span <= 20], lambda d: d.lo_main & (d.margin >= 6))
    out += block("Held by 6+ ATR, SPY's first low older than 20 sessions", B[B.span > 20], lambda d: d.lo_main & (d.margin >= 6))
    y_ = np.zeros(n, int)
    for _, y in sp.events(q):
        y_[y + sp.SWING:] = y
    lo5 = C.rolling(5, center=True, min_periods=3).min().to_numpy()
    p_, a, y = B.j.to_numpy() - 1, a_[B.j.to_numpy() - 1], y_[B.j.to_numpy() - 1]
    ci = C.columns.get_indexer(B.sym)
    first = lo5[a, ci]
    since = np.array([np.nanmin(c[i:k + 1, m]) for i, k, m in zip(a + sp.SWING + 1, p_, ci)])
    B["plain"] = (lo5[y, ci] > first) & (since > first)
    out += ["", "What the rest is made of. *Plain* = lowest close within 2 sessions of SPY's second low above the one around its first, and no close under that since:", "",
            "| Trades | Held | Not held, plain higher low | A lower low | Any higher low minus lower low: same month / same day |", "|---|---|---|---|---|"]
    for k, w, lab in sets:
        d = each(B, k, w)
        z = d.lo_main | d.plain
        v = [f"{f(d[APP][m].mean())} ({int(m.sum()):,})" for m in (d.lo_main, ~d.lo_main & d.plain, ~z)]
        out.append(f"| {lab} | " + " | ".join(v) + f" | {f(within(d, z, periods(d)['month']))} / {f(within(d, z, d.date))} |")
    out += ["", "Held minus the rest inside the same period: " + "; ".join(f"{lab} " + ", ".join(f"{g} {f(within(d, d.lo_main, v))}" for g, v in periods(d).items()) for k, w, lab in sets[:1] + sets[3:4] for d in [each(B, k, w)]) + "."]
    out += block("NO SPY lower low in 20 sessions, against after one (all trades)", D, lambda d: ~d.brk_lo_main)
    o = ["", "Held against the rest by RS rating (all ranks 1-300):", ""] + top("RS rating")
    for k in KIND:
        for a, b in ((99, 101), (98, 99), (97, 98), (95, 97), (93, 95), (90, 93), (85, 90), (0, 85)):
            d = B[(B.kind == k) & (B.rs >= a) & (B.rs < b)]
            jobs.append((len(out) + len(o), f"{KIND[k]}, {a}{'-' + str(b) if b < 100 else ''}", d, d.lo_main.to_numpy(bool)))
            o.append("")
    out += o
    small = [(i, lab, d[["sym", "date", "j", "year", APP, "r_s50a"]], z) for i, lab, d, z in jobs]
    with Pool(3) as pool:
        for i, line in pool.starmap(_line, small, chunksize=2):
            out[i] = line
    body = "\n".join(out) + "\n"
    if md:
        md.write_text(body)
    print(body)


def old_low(cache: Path, out_dir: Path, md: Path | None) -> None:
    """The OLD LOW rule of the module docstring on one set of years, every line the pass bar names."""
    only_cached(cache)
    D = pd.read_pickle(out_dir / "pairs.pkl")
    F, ix = load(cache)
    C = F["close"].ffill()
    assert (C.index.get_indexer(D.date) == D.j).all(), "pairs.pkl was built on other bars"
    if any(cache.glob("*.short")):
        D = D[D.date < EARLY_END]
    D["span"] = span(ix, ix["SPY"].index)[D.j.to_numpy() - 1]
    mid = 2013 if D.year.min() < 2015 else 2022
    D["real_year"] = D.year
    row, col = D.j.to_numpy(), C.columns.get_indexer(D.sym)
    A = (np.maximum(F["high"], C.shift(1)) - np.minimum(F["low"], C.shift(1))).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    a_ = np.zeros(len(C), int)
    for a, y in sp.events(ix["SPY"]["close"].to_numpy(float)):
        a_[y + sp.SWING:] = a
    c = C.to_numpy(float)
    atr = A.to_numpy(float)[row - 1, col]
    D["gain"] = (c[row - 1, col] - c[a_[row - 1], col]) / atr                  # since the day of SPY's first low, pair or not
    D["off40"] = at2((C - C.rolling(40).min()), row, col) / atr
    D["ret63"] = at2(C.pct_change(63, fill_method=None), row, col) * 100
    B = D[D.brk_lo_main & (D.span > OLD_LOW)]
    ev = [(a, y) for a, y in sp.events(ix["SPY"]["close"].to_numpy(float)) if y - a > OLD_LOW and D.j.min() <= y <= D.j.max()]
    out = [f"# The old-low rule, {D.date.min():%Y-%m} to {D.date.max():%Y-%m}", "", "Generated by `scripts/analyze_spy_pairs.py old-low`. SPY closed under a low more than 20 sessions old; *far* = the stock holds its pair and is 6+ ATR above its own first low. "
           f"{len(ev)} such SPY lows, {len(B):,} trades within 20 sessions of one.", "",
           "| Trades | Far | R | The rest | Same day (years ahead) | First half / second | Without top 3: far / rest | 50-day exit | Win | 10R+ | Luck: plain / same day |", "|---|" + "---|" * 10]

    def one(lab, d, m):
        m = np.asarray(m, bool)
        if not 30 < m.sum() < len(m) - 30:
            return f"| {lab} | {int(m.sum())} |" + " – |" * 9
        g, x, r, e = pair(d, m), pair(d, m, "r_s50a"), d[APP], (d.real_year >= mid).to_numpy()
        h = [r[m & (e == k)].mean() - r[~m & (e == k)].mean() for k in (False, True)]
        return (f"| {lab} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['same_day'])} ({g['years']}) | {f(h[0])} / {f(h[1])} | {f(g['top3_yes'])} / {f(g['top3_no'])} | {f(x['yes'])} / {f(x['no'])} | "
                f"{(r[m] > 0).mean():.0%} / {(r[~m] > 0).mean():.0%} | {(r[m] >= 10).mean():.1%} / {(r[~m] >= 10).mean():.1%} |" + one_luck(d, m))
    far = lambda d, a=FAR: d.lo_main & (d.margin >= a)  # noqa: E731
    sets = [(f"{KIND[k]}, {WHO[w]}", B[(B.kind == k) & (B.who == w)]) for w in WHO for k in KIND]
    out += [one(lab, d, far(d)) for lab, d in sets]
    for k in KIND:
        d = B[(B.kind == k) & (B.who != "r101")]
        out += [one(f"*{KIND[k]}, 1-100*: {a}+ ATR", d, far(d, a)) for a in (4, 5, 6, 7, 8)]
        out.append(one(f"*{KIND[k]}, 1-100*: holds its pair, any distance", d, d.lo_main))
        z = D[D.brk_lo_main & (D.span <= OLD_LOW) & (D.kind == k) & (D.who != "r101")]
        out.append(one(f"*{KIND[k]}, 1-100*: SPY's low 20 sessions old or less, 6+ ATR", z, far(z)))
    out += ["", "Simpler rules in the same SPY state, ranks 1-100, each at the size of the far group where it has a level to set; then far against the rest inside each:", "", *out[4:6]]
    for k in KIND:
        d = B[(B.kind == k) & (B.who != "r101")]
        m = far(d)
        for lab, x in (("up most since SPY's first low", d.gain), ("furthest above its 40-session low", d.off40), ("best 63 sessions", d.ret63), ("highest RS rating", d.rs), ("highest correlation with SPY", d.c60)):
            z = x >= x.quantile(1 - m.mean())
            out.append(one(f"{KIND[k]}: *{lab}*", d, z))
            out += [one(f"{KIND[k]}: far, {'inside' if w else 'outside'} that group", d[z == w], m[z == w]) for w in (True, False)]
    out += ["", "By year, ranks 1-100: far / the rest (far trades)", "", "| Year | Undercuts | Breaks |", "|---|---|---|"]
    for y in sorted(B.real_year.unique()):
        c = []
        for k in KIND:
            d = B[(B.kind == k) & (B.who != "r101") & (B.real_year == y)]
            c.append(f"{f(d[APP][far(d)].mean())} / {f(d[APP][~far(d)].mean())} ({int(far(d).sum())})")
        out.append(f"| {y} | " + " | ".join(c) + " |")
    out += ["", "All trades by set, any SPY state: " + "; ".join(f"{KIND[k]} {WHO[w]} {D[(D.kind == k) & (D.who == w)][APP].mean():+.2f}R ({int(((D.kind == k) & (D.who == w)).sum()):,})" for w in WHO for k in KIND) + "."]
    m = [one(f"{KIND[k]}, {WHO[w]}: holds its pair (the main test)", d, d.lo_main) for k in KIND for w in WHO for d in [D[D.brk_lo_main & (D.kind == k) & (D.who == w)]]]
    out += ["", "The main test again on these years (any SPY lower low):", "", *out[4:6], *m]
    body = "\n".join(out) + "\n"
    if md:
        md.write_text(body)
    print(body)


def within(d: pd.DataFrame, m, by) -> float:
    """R of the marked trades minus the others of the same period, each period weighted by its marked trades: takes out WHEN they came."""
    m = np.asarray(m, bool)
    r_ = d[APP].to_numpy(float)
    g = r_ - pd.Series(np.where(m, np.nan, r_)).groupby(np.asarray(by)).transform("mean").to_numpy()
    return float(np.nanmean(g[m])) if m.any() else np.nan


def periods(d: pd.DataFrame) -> dict:
    return {"year": d.date.dt.year, "quarter": d.date.dt.to_period("Q").astype(str), "month": d.date.dt.to_period("M").astype(str), "day": d.date}


def linked(out_dir: Path, md: Path | None) -> None:
    """SPY-LINKED's two levels on 2008 to Feb 2018, years that study never saw (the app's "Moves on its own" chip is the low one)."""
    from analyze_spy_linked import DRUG
    D = pd.read_pickle(out_dir / "pairs.pkl")
    late = D.date.min() > pd.Timestamp("2015-01-01")
    D = D[((D.date < EARLY_END) | late) & D.c60.notna() & D.kind.isin(list(KIND))]
    mid = 2022 if late else 2013
    own = D[~D.industry.isin(DRUG)]
    cols = "| Trades | In it | R | The rest | Same day (years ahead) | Before 2013 (2022) / since | Without top 3: in it / rest | 50-day exit | Luck: plain / same day |"
    out = [f"# Correlation with SPY, {D.date.min():%Y-%m} to {D.date.max():%Y-%m}", "", "Generated by `scripts/analyze_spy_pairs.py linked`. 60 sessions, read the evening before, app's exits. Rules and levels from `spy-linked-study-2026-12.md`, unchanged."]
    for title, X, m in (("Moves on its own: under 0.2, drug industries left out (the chip)", own, lambda d: d.c60 < .2), ("Under 0.2, every industry", D, lambda d: d.c60 < .2), ("Linked: 0.5 or more", D, lambda d: d.c60 >= .5)):
        out += ["", f"## {title}", "", cols, "|---|" + "---|" * 8]
        for w in WHO:
            for k in KIND:
                d = X[(X.kind == k) & (X.who == w)]
                z = m(d).to_numpy()
                g, x, r, e = pair(d, z), pair(d, z, "r_s50a"), d[APP], (d.year >= mid).to_numpy()
                h = [r[z & (e == v)].mean() - r[~z & (e == v)].mean() for v in (False, True)]
                out.append(f"| {KIND[k]}, {WHO[w]} | {g['n']:,} | {f(g['yes'])} | {f(g['no'])} | {f(g['same_day'])} ({g['years']}) | {f(h[0])} / {f(h[1])} | {f(g['top3_yes'])} / {f(g['top3_no'])} | {f(x['yes'])} / {f(x['no'])} |" + one_luck(d, z))
    out += ["", "## The chip: its R minus the others', compared inside the same period", "", "The plain gap also holds WHEN the marked trades came. Range = middle 90% of the same-month gap over 1,000 redraws of whole quarters.", "",
            "| Trades | Plain | Same year | Same quarter | Same month | Same day | Same-month range |", "|---|" + "---|" * 6]
    for w in WHO:
        for k in KIND:
            d = own[(own.kind == k) & (own.who == w)].reset_index(drop=True)
            z, r = (d.c60 < .2).to_numpy(), d[APP].to_numpy(float)
            P = periods(d)
            g = r - pd.Series(np.where(z, np.nan, r)).groupby(P["month"].to_numpy()).transform("mean").to_numpy()
            use = z & np.isfinite(g)
            q = ids(P["quarter"])
            a, n = np.bincount(q[use], g[use], q.max() + 1), np.bincount(q[use], minlength=q.max() + 1)
            pick = np.random.default_rng(3).integers(0, len(a), (1000, len(a)))
            lo, hi = np.percentile(a[pick].sum(1) / n[pick].sum(1), [5, 95])
            out.append(f"| {KIND[k]}, {WHO[w]} | {f(r[z].mean() - r[~z].mean())} | " + " | ".join(f(within(d, z, v)) for v in P.values()) + f" | {f(lo)} to {f(hi)} |")
    out += ["", "By year, Top 30, the chip: R in it / the rest (share of trades in it)", "", "| Year | Undercuts | Breaks |", "|---|---|---|"]
    for y in sorted(own.year.unique()):
        c = [(d[APP][d.c60 < .2].mean(), d[APP][d.c60 >= .2].mean(), (d.c60 < .2).mean()) for k in KIND for d in [own[(own.kind == k) & (own.who == "top30") & (own.year == y)]]]
        out.append(f"| {y} | " + " | ".join(f"{f(a)} / {f(b)} ({n:.0%})" for a, b, n in c) + " |")
    body = "\n".join(out) + "\n"
    if md:
        md.write_text(body)
    print(body)


def _line(i, lab, d, z):
    return i, row_(lab, d, z) + (one_luck(d, z) if 30 < z.sum() < len(z) - 30 else " – |")


def report(cache: Path, out_dir: Path, md: Path | None) -> None:
    D = pd.read_pickle(out_dir / "pairs.pkl")
    F, ix = load(cache)
    B = D[D.brk_lo_main].reset_index(drop=True)
    pick = lambda k, w="top30", d=B: d[(d.kind == k) & (d.who == w)] if k != "rec" else d[d.kind == "rec"]  # noqa: E731
    out = ["# Stocks that hold a higher low while SPY makes a lower one", "", "Generated by `scripts/analyze_spy_pairs.py`. Held and the rest are both trades within 20 sessions of a SPY lower closing low, read the evening before. "
           "App's exits unless named. Same day = against that day's trades in the rest.", "", "## A. The main test and the other entries"]
    out += head("Trades")
    sets = [("**Top 30 undercuts (main)**", pick("uar")), ("Top 30 prior-day-high breaks", pick("pdh")), ("Off-list 9/21EMA reclaims", pick("rec"))]
    sets += [(f"{KIND[k]}, {WHO[w]}", pick(k, w)) for w in ("r31", "r101") for k in KIND]
    out += [row_(n, d, d.lo_main) for n, d in sets]
    out += ["", "All trades of each set, SPY break or not: " + "; ".join(f"{n.strip('*')} {pick(k, w, D)[APP].mean():+.2f}R on {len(pick(k, w, D)):,}" for n, k, w in (("Top 30 undercuts", "uar", "top30"), ("Top 30 breaks", "pdh", "top30"), ("off-list reclaims", "rec", ""))) + "."]
    out += ["", "## B. Shape of the trades", "", "| Trades | | n | R | Median | Win | Average win / loss | 5R+ | 10R+ | Longest losing run | Years up | Worst year | Stops 0.1 ATR+ |", "|---|" + "---|" * 12]
    for n, d in sets[:3]:
        for lab, m in (("Held", d.lo_main), ("Rest", ~d.lo_main)):
            z = d[m]
            e = eh.distribution(z[APP], z.year, z.date)
            out.append(f"| {n.strip('*')} | {lab} | {e['n']:,} | {f(e['mean'])} | {f(e['median'])} | {e['win']:.0%} | {f(e['avg_win'], '{:+.1f}')} / {f(e['avg_loss'])} | {e['share_5r']:.1%} | {e['share_10r']:.1%} | {e['streak']} | {e['years_pos']} | {f(e['worst_year'])} ({e['worst_year_at']}) | {f(z[APP][z.stop_atr >= .1].mean())} |")
    out += ["", "## C. By year: held / the rest (held trades)", "", "| Year | " + " | ".join(n.strip("*") for n, _ in sets[:3]) + " |", "|---|---|---|---|"]
    for y in sorted(B.year.unique()):
        out.append(f"| {y} | " + " | ".join(f"{f(d[APP][(d.year == y) & d.lo_main].mean())} / {f(d[APP][(d.year == y) & ~d.lo_main].mean())} ({int(((d.year == y) & d.lo_main).sum())})" for _, d in sets[:3]) + " |")
    out += ["", "## D. Against the simpler rules", "", "The rule named, on the same trades; then held against the rest inside each side of it."]
    for n, d in sets[:3]:
        out += head(n.strip("*"))
        for lab, z in (("RS line up over 20 sessions", d.rsl_up), ("Fell less than SPY", d.fell_less), ("Moves with SPY (0.5+)", d.c60 >= .5)):
            out.append(row_(f"*{lab}* itself", d, z))
            out += [row_(f"Held, where {lab.lower() if k else 'NOT: ' + lab.lower()}", d[z == k], d.lo_main[z == k]) for k in (True, False)]
        for a, b in ((97, 101), (0, 97)):
            z = (d.rs >= a) & (d.rs < b)
            out.append(row_(f"Held, RS rating {'97+' if a else 'under 97'}", d[z], d.lo_main[z]))
        up = d.m_my_up.astype(bool)
        out += [row_("Held, market up (owner's rule)", d[up], d.lo_main[up]), row_("Held, market not up", d[~up], d.lo_main[~up])]
    out += ["", "## E. The dose: R a trade (trades), held ones only, thirds low to high", "", "| Fact | " + " | ".join(n.strip("*") for n, _ in sets[:3]) + " |", "|---|---|---|---|"]
    for lab, k in (("Close above the stock's first low, ATR", "margin"), ("Second low above the first, ATR", "higher"), ("How far SPY broke, % (deepest first)", "depth"), ("Sessions since the pair was known", "age")):
        cell = []
        for _, d in sets[:3]:
            z = d[d.lo_main]
            g = pd.qcut(z[k], 3, labels=False, duplicates="drop")
            cell.append(", ".join(f"{f(z[APP][g == i].mean())} ({z[k][g == i].min():.1f} to {z[k][g == i].max():.1f})" for i in range(3)))
        out.append(f"| {lab} | " + " | ".join(cell) + " |")
    out.append("| SPY lower lows in a row held through: 1 / 2 / 3+ | " + " | ".join(" / ".join(f"{f(d[APP][d.lo_main & m].mean())} ({int((d.lo_main & m).sum())})" for m in (d.run <= 1, d.run == 2, d.run >= 3)) for _, d in sets[:3]) + " |")
    out.append("| Others of its industry trading that day held too: none / some | " + " | ".join(" / ".join(f"{f(d[APP][d.lo_main & m].mean())} ({int((d.lo_main & m).sum())})" for m in (d.mates == 0, d.mates > 0)) for _, d in sets[:3]) + " |")
    out += ["", "## F. Swing size, closes or wicks, daily or weekly", "", "Each version against its own rest (its own SPY breaks). Luck = share of runs with results flipped in blocks (worst of stock, month, quarter) that match the same-day gap, alone / paid for all versions."]
    for k in ("uar", "pdh"):
        d0 = pick(k, d=D).reset_index(drop=True)
        lk = variant_luck(d0)
        out += ["", COLS.format(f"{KIND[k]}, Top 30") + " Luck alone / all |", "|---|" + "---|" * 8]
        for v, var in VAR.items():
            d = d0[d0[f"brk_lo_{v}"]]
            out.append(row_(var[0], d, d[f"lo_{v}"]) + (f" {pct(lk[v][1], RUNS)} / {pct(lk[v][2], RUNS)} |" if v in lk else " – |"))
        out += ["", "Closes against wicks on the same trades (2 bars, both SPY breaks current):", ""]
        d = d0[d0.brk_lo_main & d0.brk_lo_w2]
        out.append("; ".join(f"{n} {f(d[APP][m].mean())}R ({int(m.sum()):,})" for n, m in (("held on both", d.lo_main & d.lo_w2), ("on closes only", d.lo_main & ~d.lo_w2), ("on wicks only", ~d.lo_main & d.lo_w2), ("on neither", ~d.lo_main & ~d.lo_w2))) + ".")
    out += ["", "## G. Beyond R", "", "| Trades | | New 252-day high in 20 / 60 / 120 | +3 ATR before -1 (60 sessions) | +2 before -2 (20) | Best / worst move in 20, ATR | vs SPY after 20 / 60, median | On the Top 30 after 20 / 40 / 65 |", "|---|" + "---|" * 7]
    for n, d in sets[:3]:
        for lab, m in (("Held", d.lo_main), ("Rest", ~d.lo_main), ("Held minus the same day's rest", None)):
            if m is None:
                cs = ["newhi20", "newhi60", "newhi120", "race31", "race22", "mfe20", "mae20", "x20", "x60", "lead20", "lead40", "lead65"]
                v = {}
                for c_ in cs:
                    g = d[c_].where(~d.lo_main).groupby(d.date).transform("mean")
                    v[c_] = (d[c_] - g)[d.lo_main].mean()
                p = lambda x: f"{x * 100:+.0f}"  # noqa: E731
                out.append(f"| {n.strip('*')} | {lab}, points | {p(v['newhi20'])} / {p(v['newhi60'])} / {p(v['newhi120'])} | {p(v['race31'])} | {p(v['race22'])} | {v['mfe20']:+.1f} / {-v['mae20']:+.1f} | mean {v['x20']:+.1f}% / {v['x60']:+.1f}% | {p(v['lead20'])} / {p(v['lead40'])} / {p(v['lead65'])} |")
                continue
            z = d[m]
            s = lambda *k, z=z: " / ".join(f"{z[c_].mean():.0%}" for c_ in k)  # noqa: E731
            out.append(f"| {n.strip('*')} | {lab} | {s('newhi20', 'newhi60', 'newhi120')} | {s('race31')} | {s('race22')} | {z.mfe20.mean():+.1f} / {-z.mae20.mean():+.1f} | {z.x20.median():+.1f}% / {z.x60.median():+.1f}% | {s('lead20', 'lead40', 'lead65')} |")
    out += ["", "New 252-day high within 20 sessions, held / the rest, by how far the high was the evening before (ATR):", "", "| Trades | Under 0.5 | 0.5-1 | 1-2 | 2-4 | 4+ |", "|---|---|---|---|---|---|"]
    for n, d in sets[:3]:
        out.append(f"| {n.strip('*')} | " + " | ".join(f"{d.newhi20[z & d.lo_main].mean():.0%} / {d.newhi20[z & ~d.lo_main].mean():.0%}" for a, b in ((-9, .5), (.5, 1), (1, 2), (2, 4), (4, 99)) for z in [(d.to_high >= a) & (d.to_high < b)]) + " |")
    # exits
    X = pd.concat([pick("uar", d=D), pick("pdh", d=D)])
    parts = [g for _, g in X.groupby(ids(X.sym) % 4)]
    with Pool(4) as pool:
        E = pd.concat(pool.starmap(exit_test, [(p, {k: F[k][sorted(set(p.sym))] for k in ("open", "high", "low", "close")}) for p in parts]))
    X = X.join(E)
    chk = (X.r0 - X[APP]).abs().max()
    out += ["", "## H. As a stop or an exit (Top 30)", "", f"The app's exits rerun here match the table to {chk:.0e}R.", "", "| Trades | Rule | Trades it changes | R without | R with | On the changed trades: without / with | Before 2022 / since, on all |", "|---|---|---|---|---|---|---|"]
    for k in KIND:
        z = X[(X.kind == k) & X.r0.notna()]
        for lab, q, c_ in (("Sell at the first close at or under the stock's first low (held trades)", z[z.lo_main], "r_low"), ("Sell the close a lower high beside a SPY higher high is known (all trades)", z, "r_bear")):
            ch = (q[c_] - q.r0).abs() > 1e-9
            e = q.year >= 2022
            dd = q[c_] - q.r0
            out.append(f"| {KIND[k]} | {lab} | {int(ch.sum()):,} of {len(q):,} | {f(q.r0.mean())} | {f(q[c_].mean())} | {f(q.r0[ch].mean())} / {f(q[c_][ch].mean())} | {f(dd[~e].mean())} / {f(dd[e].mean())} |")
        q = z[z.lo_main & z.r_wide.notna()]
        out.append(f"| {KIND[k]} | Stop at the first low in place of the entry's own ({((q.entry - q.first_low) / q.atr).median():.1f} against {q.stop_atr.median():.2f} ATR wide, medians) | {len(q):,} | {f(q.r0.mean())} | {f(q.r_wide.mean())} | win {(q.r0 > 0).mean():.0%} / {(q.r_wide > 0).mean():.0%} | {f((q.r_wide - q.r0)[q.year < 2022].mean())} / {f((q.r_wide - q.r0)[q.year >= 2022].mean())} |")
    out += ["", "## I. The other side: lower high while SPY makes a higher one"]
    out += head("Trades within 20 sessions of a SPY higher high")
    for n, k, w in (("Top 30 undercuts", "uar", "top30"), ("Top 30 breaks", "pdh", "top30"), ("Off-list reclaims", "rec", ""), ("Undercuts, 31-300", "uar", None), ("Breaks, 31-300", "pdh", None)):
        d = D[(D.kind == k) & D.brk_hi_main]
        d = d[d.who == w] if w else d[d.who != "top30"] if w is None else d
        out.append(row_(n, d, d.hi_main))
        if k != "rec" and w == "top30":
            for v in ("now", "c5", "w2", "wk1c"):
                q = D[(D.kind == k) & (D.who == w) & D[f"brk_hi_{v}"]]
                out.append(row_(f"{n}: {VAR[v][0].lower()}", q, q[f"hi_{v}"]))
    # list
    W, held = early(F, ix)
    out += ["", "## J. As a list (RS-PAIR-SCREEN): stocks outside the Top 30 when SPY breaks", "", f"{W.t.nunique()} SPY lower lows, {len(W):,} stock readings ($15M+ a day). Share that joined the Top 30 within 20 / 40 / 65 sessions; and the return over SPY.", "",
            "| RS rating | Held: stocks | Joined | Rest: stocks | Joined | Held, over SPY after 20 / 60 (mean) | Rest | Breaks where held joined more often (65) |", "|---|" + "---|" * 7]
    j = lambda z: " / ".join(f"{(z['first'] <= k).mean():.1%}" for k in (20, 40, 65))  # noqa: E731

    def lrow(lab, w, m):
        a, b = w[m], w[~m]
        t = pd.concat([a.groupby("t")["first"].apply(lambda s: (s <= 65).mean()), b.groupby("t")["first"].apply(lambda s: (s <= 65).mean())], axis=1).dropna()
        return f"| {lab} | {len(a):,} | {j(a)} | {len(b):,} | {j(b)} | {a.x20.mean():+.1f}% / {a.x60.mean():+.1f}% | {b.x20.mean():+.1f}% / {b.x60.mean():+.1f}% | {(t.iloc[:, 0] > t.iloc[:, 1]).mean():.0%} |"
    out.append(lrow("All", W, W.held))
    for a, b in ((0, 50), (50, 70), (70, 80), (80, 90), (90, 95), (95, 100)):
        w = W[(W.rs >= a) & (W.rs < b)]
        out.append(lrow(f"{a}-{b - 1 if b < 100 else 99}", w, w.held))
    w = W[W.rs >= 80]
    out += [lrow("80+, not on the Top 30 in the 65 sessions before", w[~w.was], w.held[~w.was]), lrow("80+, *RS line up over 20 sessions* in place of held", w, w.up), lrow("80+, *fell less than SPY* in place of held", w, w.less),
            lrow("80+, RS line up: held against not", w[w.up], w.held[w.up]), lrow("80+, to 2021", w[w.year < 2022], w.held[w.year < 2022]), lrow("80+, since 2022", w[w.year >= 2022], w.held[w.year >= 2022])]
    a = W[W.held & (W["first"] <= 65)]
    ind = {aee.yahoo_symbol(t): g for g, v in aee.load_baskets()["industry"].items() for t in v}
    H = held.iloc[aee.aps.WARMUP:]
    ops = eh.operations(H, ind)
    brk = W.groupby("t").held.agg(["sum", "mean"])
    out += ["", f"- Of the held stocks that joined, half did so {a['first'].median():.0f} or more sessions later.",
            f"- Names: {brk['sum'].median():.0f} held on a typical break ({brk['mean'].median():.0%} of the liquid stocks outside the Top 30); {ops['zero_days']:.0%} of evenings have none. Largest industry's share {ops['max_group_share_mean']:.0%} on average.",
            f"- Newest session {held.index[-1]:%Y-%m-%d}: {int(held.iloc[-1].sum())} held."]
    # luck on the main numbers
    out += ["", "## K. Luck on one comparison (held minus the rest)", "", f"{RUNS:,} runs, results flipped in whole blocks. The main test was named beforehand, so no payment for others.", "", "| Set | Gap | By stock | By month | By quarter |", "|---|---|---|---|---|"]
    for n, d in sets:
        L, r = d.lo_main.to_numpy(), d[APP].to_numpy(float)
        e = r - np.where(L, r[L].mean(), r[~L].mean())
        gap = lambda x, L=L: x[L].mean() - x[~L].mean()  # noqa: E731
        s = 1 if gap(r) >= 0 else -1
        lk = flip_luck(lambda x, gap=gap, s=s: s * gap(x), e, abs(gap(r)), {"s": ids(d.sym), "m": ids(d.date.dt.to_period("M").astype(str)), "q": ids(d.date.dt.to_period("Q").astype(str))}, RUNS)
        out.append(f"| {n.strip('*')} | {gap(r):+.2f} | " + " | ".join(pct(lk[k], RUNS) for k in "smq") + " |")
    out += ["", "## L. Stop width, Top 30 undercuts: held / the rest", "", "| Stop, ATR | Held | Rest |", "|---|---|---|"]
    d = pick("uar")
    for a, b in ((0, .05), (.05, .1), (.1, .25), (.25, .5), (.5, 1.01)):
        z = d[(d.stop_atr >= a) & (d.stop_atr < b)]
        out.append(f"| {a:g}-{min(b, 1):g} | " + " | ".join(f"{f(z[APP][m].mean())}R, win {(z[APP][m] > 0).mean():.0%} ({int(m.sum()):,})" for m in (z.lo_main, ~z.lo_main)) + " |")
    out += ["", "Biggest held trades: " + "; ".join(f"{t.sym} {t.date:%Y-%m-%d} {t.r_eng_no2c:+.0f}R ({t.r_eng_no2c * t.stop_atr:.0f} ATR)" for t in d[d.lo_main].nlargest(6, APP).itertuples()) + "."]
    body = "\n".join(out) + "\n"
    if md:
        md.write_text(body)
    print(body)


# ── the shared feature list on these trades ──────────────────────────────
def _family(fam):
    import feature_library as fl
    return fam, *fl.read(G["x"], fam, G["row"], G["col"])


def features(cache: Path, out_dir: Path, md: Path | None, log: bool) -> None:
    import analyze_feature_split as fs
    import feature_library as fl
    from theme_radar import fetch_one
    F, ix = load(cache)
    C = F["close"]
    D = pd.read_pickle(out_dir / "pairs.pkl")
    P = D[D.brk_lo_main]
    A = pd.concat([P[P.lo_main & (P.kind == "uar") & (P.who == "top30")].assign(set="held_uar"), P[P.lo_main & (P.kind == "pdh") & (P.who == "top30")].assign(set="held_pdh"),
                   D[(D.kind == "uar") & (D.who == "top30")].assign(set="top30_uar")]).sort_values(["set", "date", "sym"], kind="stable").reset_index(drop=True)
    splits = {}
    for s in C.columns:
        ev = fetch_one(s, rng="10y", cache_dir=cache)["chart"]["result"][0].get("events", {}).get("splits", {})
        splits[s] = [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"]) for v in ev.values()]
    B = {k: {g: list(dict.fromkeys(aee.yahoo_symbol(t) for t in v)) for g, v in b.items()} for k, b in aee.load_baskets().items()}
    x = fl.context(F, ix["SPY"], ix["QQQ"], B["industry"], B.get("theme", {}), on_list=app_list(F, 30).fillna(False).astype(bool), splits=splits)
    G.update(x=x, row=A.j.to_numpy(), col=C.columns.get_indexer(A.sym))
    with Pool(4) as pool:
        got = list(pool.imap_unordered(_family, sorted(fl.FAMILIES, key=lambda g: g not in ("group", "spy pair"))))
    meta = [(fam, n, t) for fam in fl.FAMILIES for g, _, tx in got if g == fam for n, t in tx.items()]
    vals = {n: a for _, v, _ in got for n, a in v.items()}
    extra = {"stop_atr": A.stop_atr, "stop_pct": A.stop_pct, "days_under": A.days * np.nan, "is_e21": (A.setup == "uar_e21").astype(float).where(A.kind == "uar"), "same_day": A.groupby(["set", "date"]).sym.transform("size")}
    for n, v in extra.items():
        meta.append(("trade", n, fs.TRADE_FACTS[n]))
        vals[n] = v.to_numpy(float)
    M = pd.DataFrame(meta, columns=["family", "name", "text"])
    X = pd.DataFrame({n: vals[n] for _, n, _ in meta}).replace([np.inf, -np.inf], np.nan)
    SETS = {"held_uar": "Top 30 undercuts, held SPY's low", "held_pdh": "Top 30 breaks, held SPY's low", "top30_uar": "Top 30 undercuts, all"}
    jobs, rows, S = [], [], {}
    for s in SETS:
        m = (A.set == s).to_numpy()
        a, z, y = A[m], X[m].to_numpy(float), A.year[m].to_numpy()
        HL = [fs.sides(z[:, i], y) for i in range(z.shape[1])]
        S[s] = (a, y, np.stack([h for h, _ in HL]), np.stack([v for _, v in HL]))
        jobs += [(s, ex, a[f"r_{ex}"].to_numpy(), y, S[s][2], S[s][3]) for ex in fs.EXITS]
    with Pool(3) as pool:
        res = {(k, ex): v for k, ex, v in pool.imap_unordered(fs._one, jobs)}
    for (s, ex), (g, own, al) in res.items():
        a, y, hi, lo = S[s]
        r = a[f"r_{ex}"].to_numpy()
        for i, n in enumerate(M.name):
            h = [float(r[hi[i] & p].mean() - r[lo[i] & p].mean()) if min((hi[i] & p).sum(), (lo[i] & p).sum()) >= 20 else np.nan for p in (y < 2022, y >= 2022)]
            rows.append({"study": "RS-PAIR-STUDY 2026-12-24", "trades": s, "exit": ex, "family": M.family[i], "feature": n, "n": int(hi[i].sum() + lo[i].sum()), "gap": g[i], "gap_before": h[0], "gap_since": h[1],
                         "luck_own": own[i], "luck_all": al[i], "auc_big": np.nan, "auc_win": np.nan})
    Q = pd.DataFrame(rows)
    text = dict(zip(M.name, M.text))
    out = ["# The shared feature list on SPY-pair trades", "", f"{len(M)} features, {fs.RUNS:,} shuffles. Gap = R a trade, top fifth minus bottom fifth (yes minus no). `scripts/analyze_spy_pairs.py features`."]
    for s, lab in SETS.items():
        q = Q[(Q.trades == s) & (Q.exit == "eng_no2c")].sort_values("luck_own")
        out += ["", f"## {lab} ({len(S[s][0]):,} trades, {S[s][0][APP].mean():+.2f}R)", "", "| Feature | Gap | Before 2022 / since | Own luck | Luck over all |", "|---|---|---|---|---|"]
        show = pd.concat([q.head(12), q[q.family == "spy pair"]]).drop_duplicates("feature")
        out += [f"| {text[t.feature]} (`{t.feature}`) | {f(t.gap)} | {f(t.gap_before)} / {f(t.gap_since)} | {t.luck_own:.1%} | {t.luck_all:.0%} |" for t in show.itertuples()]
    body = "\n".join(out) + "\n"
    if md:
        md.write_text(body)
    if log:
        fs.log(Q, M)
    print(body)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("build", "read", "report", "follow", "features", "old-low", "linked", "early-fetch"))
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--log", action="store_true")
    a = ap.parse_args(argv)
    {"linked": lambda: linked(a.out, a.md), "old-low": lambda: old_low(a.cache, a.out, a.md), "early-fetch": lambda: early_fetch(a.cache), "build": lambda: build(a.cache, a.out), "read": lambda: read(a.cache, a.out), "report": lambda: report(a.cache, a.out, a.md), "follow": lambda: follow(a.cache, a.out, a.md), "features": lambda: features(a.cache, a.out, a.md, a.log)}[a.cmd]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
