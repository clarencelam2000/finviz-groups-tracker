"""analyze_radar_measures.py — group participation, follow-through and orderly price action, tested (research only).

THEME-RADAR-MEASURES (owner, 2026-12-14): "integrate group participation, defined several ways";
"try other ways to test follow-through: money flow, group strength, group follow-through"; "we need
better ways to tell chart linearity and orderly price action"; "definitions, criteria, methodology
is very important". Every measure is defined once in scripts/radar_measures.py and in
knowledge/theme-radar-study-2026-12.md § Definitions.

Three tests, all on 10 years of daily bars (today's Finviz members for every past date, so
survivorship bias), all reported per year:

1. Where to look (group measures). For every group and date: the share of its liquid members
   (20-day $ volume ≥ MIN_DOLLAR_VOL_M) that give a 3R+ / 5R+ trade (best of the five setups,
   21 EMA exit) entered in the next WINDOW sessions. Groups are put in quintiles of each measure
   that day (cross-section, so a market-wide tide does not move them), and the shares compared
   Q5 vs Q1. Same again on burst days only (does participation add to the radar flag?), and on
   fixed participation bands (p21 < 30 / 30–50 / 50–70 / ≥ 70) because breadth is read as a level.
2. Which stock (per-trade features). Each trade from analyze_radar_stages' table gets the
   orderliness measures and its group's measures as of the session before entry. Reported as
   quintile tables (expectancy, 5R+, 10R+, per year), and as cuts: singles and pairs ranked by the
   worse chronological half against the shuffled noise line (search_cuts).
3. When to add (follow-through gates). The probe → cut → add position (analyze_radar_position) run
   with each follow-through definition in radar_measures.FT_THRESHOLDS / FT_FLAGS as the gate.

Usage:
  python scripts/analyze_radar_measures.py --bars-cache exports/bars_10y \\
      --trades-in exports/bars_10y_trades.pkl --json OUT [--parts 1,2,3]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import fetch_one, load_baskets, name_flags  # noqa: E402
from analyze_radar_tails import atr, ohlc_from_chart  # noqa: E402
from analyze_theme_radar import MIN_NAMES, WARMUP  # noqa: E402
from analyze_radar_stages import (CUT_MIN_YEAR_TRADES, MIN_DOLLAR_VOL_M, OPP_R, SETUPS, WINDOW,  # noqa: E402
                                  group_flags, load_bars, search_cuts)
import analyze_radar_position as pos  # noqa: E402
import radar_measures as rm  # noqa: E402

# ── Research constants (README § Theme radar; change and re-run) ───────────
GROUP_MEASURES = ("p21", "p50", "p_hi20", "p_rs20", "p21_chg10", "g_ret20", "g_rs20", "g_ext21",
                  "flow_up20", "dvol_ratio",
                  "g_rank_chg5", "g_rank_chg10")
ORDERLY_MEASURES = ("chop14", "line_slope", "line_dev", "tr_cv", "big_bar", "gappiness", "ema_cross40",
                    "above10_share", "ll_breaks", "pullback_atr", "down_up_range", "down_up_vol", "orderly")
N_QUINT = 5
P21_BANDS = (30, 50, 70)          # fixed participation bands for the level read
CUT_EXTREMES = (0.2, 0.8)         # new features enter the pair search at q20 / q80 only (runtime)
OLD_KEY_FEATURES = ("x10s", "x21", "range5", "rs20_gap", "lin20", "gbursts20")  # earlier features kept in the pairs
FT_EXITS = ("ema21", "sma50")


def load_all(cache: Path, rng: str):
    ind = load_baskets()["industry"]
    syms = sorted({yahoo_symbol(t) for v in ind.values() for t in v})
    F = load_bars(cache, syms, rng)
    C = F["close"]
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
    mem = {g: c for g, c in mem.items() if len(c) >= MIN_NAMES}
    spy = ohlc_from_chart(fetch_one("SPY", rng=rng, cache_dir=cache) or {})
    spy_close = None if spy is None else spy["close"].reindex(C.index)
    gflags = group_flags(name_flags(C, F["volume"]), mem)
    return F, mem, gflags, spy_close


# ── 1. Where to look ───────────────────────────────────────────────────────
def opportunity(T: pd.DataFrame, cols: pd.Index, n: int, thr: float, rcol="r_ema21") -> np.ndarray:
    """PURE. opp[t, s] = 1 if stock s has a trade with R ≥ thr entered in (t, t + WINDOW], else 0."""
    best = np.full((n, len(cols)), -np.inf)
    bj = T.groupby(["sym", "j"])[rcol].max().dropna()
    ci = cols.get_indexer(bj.index.get_level_values(0))
    ok = ci >= 0
    best[bj.index.get_level_values(1).to_numpy()[ok], ci[ok]] = bj.to_numpy()[ok]
    hit = (best >= thr).astype(float)
    # any hit in rows t+1 .. t+WINDOW: reversed rolling max of the shifted matrix
    sh = np.vstack([hit[1:], np.zeros((1, hit.shape[1]))])
    fwd = pd.DataFrame(sh[::-1]).rolling(WINDOW, min_periods=1).max().to_numpy()[::-1]
    return fwd


def group_share(opp: np.ndarray, elig: np.ndarray, cols: pd.Index, mem: dict, index) -> pd.DataFrame:
    """PURE. Per group and date, the share of eligible members with opp = 1 (NaN if none eligible)."""
    out = {}
    for g, ss in mem.items():
        ix = cols.get_indexer(ss)
        e = elig[:, ix]
        k = e.sum(axis=1)
        out[g] = np.where(k > 0, (opp[:, ix] * e).sum(axis=1) / np.maximum(k, 1), np.nan)
    return pd.DataFrame(out, index=index)


def quintile_share(M: pd.DataFrame, S: pd.DataFrame, mask: pd.DataFrame | None = None, n_q=N_QUINT) -> dict:
    """PURE. Groups in cross-sectional quintiles of M each date (1 = lowest), mean outcome share S
    per quintile (per date first, then averaged over dates), Q5 − Q1 overall and per year.
    `mask` (bool, same shape) keeps only some group-dates (e.g. burst days); quintiles are still
    taken over ALL groups that day, so 'Q5 on a burst day' means a top-fifth group that bursts."""
    q = np.ceil(M.rank(axis=1, pct=True) * n_q).clip(1, n_q)
    valid = S.notna() & q.notna()
    if mask is not None:
        valid &= mask.reindex_like(S).fillna(False).astype(bool)
    per = {}
    for k in range(1, n_q + 1):
        sel = valid & (q == k)
        per[k] = S.where(sel).mean(axis=1)   # per date
    diff = (per[n_q] - per[1])
    d_ok = diff.dropna()
    by_year = d_ok.groupby(d_ok.index.year).mean()
    return {"q_mean_pct": {str(k): round(float(v.mean() * 100), 2) for k, v in per.items()},
            "q_obs": {str(k): int((valid & (q == k)).to_numpy().sum()) for k in per},
            "q5_minus_q1_pp": round(float(d_ok.mean() * 100), 2), "dates": int(len(d_ok)),
            "years_positive": f"{int((by_year > 0).sum())}/{len(by_year)}",
            "by_year": {str(y): round(float(v * 100), 2) for y, v in by_year.items()}}


def band_share(M: pd.DataFrame, S: pd.DataFrame, edges, mask=None) -> dict:
    """PURE. Mean outcome share by fixed bands of M (levels, not cross-sectional ranks)."""
    out = {}
    lo = [-np.inf, *edges]
    hi = [*edges, np.inf]
    valid = S.notna() & M.notna()
    if mask is not None:
        valid &= mask.reindex_like(S).fillna(False).astype(bool)
    for a, b in zip(lo, hi):
        sel = valid & (M >= a) & (M < b)
        per = S.where(sel).mean(axis=1).dropna()
        lab = f"<{b:g}" if a == -np.inf else f">={a:g}" if b == np.inf else f"{a:g}-{b:g}"
        out[lab] = {"mean_pct": round(float(per.mean() * 100), 2), "obs": int(sel.to_numpy().sum()),
                    "by_year": {str(y): round(float(v * 100), 1) for y, v in per.groupby(per.index.year).mean().items()}}
    return out


def part1(T, F, mem, gflags, G, start_pos) -> dict:
    C = F["close"]
    n = len(C)
    dv = ((C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6).to_numpy()
    elig = (dv >= MIN_DOLLAR_VOL_M).astype(float)
    rows = slice(start_pos, n - WINDOW)
    out = {}
    for thr in OPP_R:
        opp = opportunity(T, C.columns, n, thr)
        S = group_share(opp, elig, C.columns, mem, C.index).iloc[rows]
        res = {"base_pct": round(float(S.mean(axis=1).mean() * 100), 2)}
        for m in GROUP_MEASURES:
            M = G[m].reindex(columns=S.columns).iloc[rows]
            res[m] = {"all": quintile_share(M, S),
                      "burst_day": quintile_share(M, S, gflags["burst_day"].iloc[rows])}
        p21 = G["p21"].reindex(columns=S.columns).iloc[rows]
        res["p21_bands"] = {"all": band_share(p21, S, P21_BANDS),
                            "burst_day": band_share(p21, S, P21_BANDS, gflags["burst_day"].iloc[rows])}
        res["burst_day_vs_not"] = {
            "burst_day_pct": round(float(S.where(gflags["burst_day"].iloc[rows]).mean(axis=1).mean() * 100), 2),
            "other_pct": round(float(S.where(~gflags["burst_day"].iloc[rows]).mean(axis=1).mean() * 100), 2)}
        out[f"ge{thr:g}R"] = res
    return out


# ── 2. Which stock ─────────────────────────────────────────────────────────
def attach(T: pd.DataFrame, panels: dict[str, pd.DataFrame], cols: pd.Index, by="sym") -> pd.DataFrame:
    """PURE. Adds each panel's value at (j − 1, the trade's stock or group) as a float32 column."""
    p = T["j"].to_numpy() - 1
    new = {}
    for k, P in panels.items():
        ci = P.columns.get_indexer(T[by].to_numpy())
        arr = P.to_numpy(dtype=np.float32)
        v = np.full(len(T), np.nan, np.float32)
        ok = (ci >= 0) & (p >= 0)
        v[ok] = arr[p[ok], ci[ok]]
        new[k] = v
    return T.assign(**new)


def quintile_table(x: np.ndarray, r: np.ndarray, years: np.ndarray, j: np.ndarray, n_q=N_QUINT) -> dict:
    """PURE. Trades in quintiles of x (edges from this pool): n, expectancy, 5R+ and 10R+ rates and
    the expectancy of each chronological half per quintile; Q5 − Q1 expectancy per year."""
    ok = ~np.isnan(x) & ~np.isnan(r)
    x, r, years, j = x[ok], r[ok], years[ok], j[ok]
    if len(x) < n_q * 10:
        return {}
    edges = np.quantile(x, np.linspace(0, 1, n_q + 1)[1:-1])
    q = np.searchsorted(edges, x, side="right") + 1
    med = np.median(j)
    out = {"edges": [round(float(e), 3) for e in edges], "q": {}}
    for k in range(1, n_q + 1):
        m = q == k
        rr = r[m]
        h = j[m] > med
        out["q"][str(k)] = {"n": int(m.sum()), "exp": round(float(rr.mean()), 3),
                            "halves": [round(float(rr[~h].mean()), 3) if (~h).any() else None,
                                       round(float(rr[h].mean()), 3) if h.any() else None],
                            "ge5": round(float((rr >= 5).mean() * 100), 2), "ge10": round(float((rr >= 10).mean() * 100), 2)}
    by = {}
    for y in np.unique(years):
        a = (years == y) & (q == n_q)
        b = (years == y) & (q == 1)
        if a.sum() >= CUT_MIN_YEAR_TRADES and b.sum() >= CUT_MIN_YEAR_TRADES:
            by[str(y)] = round(float(r[a].mean() - r[b].mean()), 3)
    out["q5_minus_q1_by_year"] = by
    out["years_q5_better"] = f"{sum(v > 0 for v in by.values())}/{len(by)}"
    return out


def new_conditions(T: pd.DataFrame) -> list[tuple[str, str, np.ndarray]]:
    """Conditions for the pair search: new measures at q20 / q80 of the pool, a few fixed
    participation levels, and the earlier key features at q20 / q80."""
    out = []
    for f in (*ORDERLY_MEASURES, *GROUP_MEASURES, *OLD_KEY_FEATURES):
        if f not in T:
            continue
        x = T[f].to_numpy(dtype=float)
        lo, hi = np.nanquantile(x, CUT_EXTREMES)
        lo, hi = float(f"{lo:.3g}"), float(f"{hi:.3g}")
        out.append((f, f"{f}<={lo:g}", x <= lo))
        out.append((f, f"{f}>={hi:g}", x >= hi))
    p21 = T["p21"].to_numpy(dtype=float)
    out += [("p21", "p21>=50", p21 >= 50), ("p21", "p21>=70", p21 >= 70), ("p21", "p21<30", p21 < 30)]
    for st in SETUPS:
        out.append(("setup", f"setup {st}", (T["setup"] == st).to_numpy()))
    return out


def part2(T, F, mem, G, years, noise_runs) -> dict:
    C = F["close"]
    t0 = time.time()
    A = atr(F["high"], F["low"], C)
    of = rm.orderly_features(F["open"], F["high"], F["low"], C, F["volume"], A)
    print(f"orderly features {time.time() - t0:.0f}s", flush=True)
    T = attach(T, of, C.columns)
    T = attach(T, {k: G[k] for k in GROUP_MEASURES}, C.columns, by="group")
    del of
    inb = (T["since_burst_day"] > 0).to_numpy()
    out = {"quintiles": {}, "corr_with_lin20": {}}
    for pool, m in (("all", np.ones(len(T), bool)), ("burst_day", inb)):
        d = T[m]
        out["quintiles"][pool] = {}
        for ex in ("r_ema21", "r_sma50"):
            r = d[ex].to_numpy(dtype=float)
            out["quintiles"][pool][ex] = {f: quintile_table(d[f].to_numpy(dtype=float), r, years[m], d["j"].to_numpy())
                                          for f in (*ORDERLY_MEASURES, *GROUP_MEASURES, "lin20", "er20")}
    sample = T.sample(min(len(T), 300_000), random_state=1)
    for f in ORDERLY_MEASURES:
        out["corr_with_lin20"][f] = round(float(sample[[f, "lin20"]].corr(method="spearman").iloc[0, 1]), 3)
    out["corr_orderly"] = sample[list(ORDERLY_MEASURES)].corr(method="spearman").round(2).to_dict()
    for ex in ("r_ema21", "r_sma50"):
        print(f"cuts burst-day {ex}", flush=True)
        out[f"cuts_burst_day_{ex}"] = search_cuts(T[inb].reset_index(drop=True), years[inb], rcol=ex,
                                                  noise_runs=noise_runs, conds_fn=new_conditions)
    return out


# ── 3. When to add ─────────────────────────────────────────────────────────
def ft_gates(t, gser, own_c, own_a, own_hi_prior, basket, basket_e21):
    """{gate label: bool array} for one wave (group arrays) and one stock."""
    gates = {}
    for kind, ths in rm.FT_THRESHOLDS.items():
        if kind == "own_up":
            for x in ths:
                with np.errstate(invalid="ignore"):
                    gates[f"own_up>={x:g}ATR"] = own_c >= own_c[t] + x * own_a[t]
            continue
        v = gser.get(kind)
        if v is None:
            continue
        for x in ths:
            with np.errstate(invalid="ignore"):
                gates[f"{kind}>={x:g}"] = v >= x
    gates["basket_held_e21"] = rm.held_above(basket, basket_e21, t)
    gates["own_new_high20"] = rm.new_high_since(own_c, own_hi_prior, t)
    gates["always"] = np.ones(len(own_c), bool)
    return gates


def part3(F, mem, gflags, G, spy_close, start_pos) -> pd.DataFrame:
    C = F["close"]
    A = atr(F["high"], F["low"], C)
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = C.rolling(50, min_periods=50).mean()
    hi_prior = C.shift(1).rolling(20, min_periods=20).max()
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    dvol = C * F["volume"]
    updv = dvol.where(C > C.shift(1), 0.0)
    bd = gflags["burst_day"].astype(int).cumsum()
    fresh = gflags["fresh_burst"]
    spy = None if spy_close is None else spy_close.to_numpy()
    base = pos.VARIANTS["playbook"]
    rows = []
    for g, ss in mem.items():
        waves = np.nonzero(fresh[g].to_numpy())[0]
        waves = waves[waves >= start_pos]
        if not len(waves):
            continue
        basket = G["basket"][g].to_numpy()
        be21 = pd.Series(basket).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy()
        p21 = G["p21"][g].to_numpy()
        upc = np.nancumsum(updv[ss].sum(axis=1).to_numpy())
        dvc = np.nancumsum(dvol[ss].sum(axis=1).to_numpy())
        cum = bd[g].to_numpy()
        for s in ss:
            o, h, l, c = (F[k][s].to_numpy() for k in ("open", "high", "low", "close"))
            a = A[s].to_numpy()
            trig = pos.daily_trigger(o, h, l, c, e10[s].to_numpy(), e21[s].to_numpy(), s50[s].to_numpy())
            trails = {"ema21": e21[s].to_numpy(), "sma50": s50[s].to_numpy()}
            dvs = dv[s].to_numpy()
            hp = hi_prior[s].to_numpy()
            for t in waves:
                if not (dvs[t] >= MIN_DOLLAR_VOL_M):
                    continue
                gser = rm.group_ft_series(t, cum, basket, spy, p21, upc, dvc)
                gates = ft_gates(t, gser, c, a, hp, basket, be21)
                for ex, trail in trails.items():
                    single = pos.simulate_position(t, o, l, c, trail, a, *trig, gates["always"], **pos.VARIANTS["single"])
                    if single is None:
                        continue
                    rows.append({"group": g, "sym": s, "t": t, "exit": ex, "gate": "single", **single})
                    for lab, ok in gates.items():
                        if lab == "always":
                            continue
                        res = pos.simulate_position(t, o, l, c, trail, a, *trig, ok, **base)
                        if res:
                            rows.append({"group": g, "sym": s, "t": t, "exit": ex, "gate": lab, **res})
    return pd.DataFrame(rows)


def summarize3(P: pd.DataFrame, dates) -> dict:
    yr = np.array([d.year for d in dates])
    P = P.assign(year=yr[P.t.to_numpy()])
    out = {}
    for ex, d in P.groupby("exit"):
        base_y = d[d.gate == "single"].groupby("year").apply(lambda x: x.r.sum() / x.risk.sum())
        res = {}
        for gate, x in d.groupby("gate"):
            py = x.groupby("year").apply(lambda z: z.r.sum() / z.risk.sum())
            h = x.t > np.median(d.t)
            res[gate] = {"positions": int(len(x)), "r_per_unit": round(float(x.r.sum() / x.risk.sum()), 3),
                         "halves": [round(float(x.r[~h].sum() / x.risk[~h].sum()), 3),
                                    round(float(x.r[h].sum() / x.risk[h].sum()), 3)],
                         "ge10_pct": round(float((x.r >= 10).mean() * 100), 2),
                         "cut_pct": round(float(x.cut.mean() * 100), 1), "avg_lots": round(float(x.lots.mean()), 2),
                         "avg_risk": round(float(x.risk.mean()), 2),
                         "years_beat_single": f"{int((py > base_y.reindex(py.index)).sum())}/{len(py)}",
                         "by_year": {str(k): round(float(v), 3) for k, v in py.items()}}
        out[ex] = dict(sorted(res.items(), key=lambda kv: -kv[1]["r_per_unit"]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--range", default="10y")
    ap.add_argument("--trades-in", type=Path, required=True, help="trade table from analyze_radar_stages --trades-out")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--parts", default="1,2,3")
    ap.add_argument("--noise-runs", type=int, default=10)
    args = ap.parse_args(argv)
    parts = set(args.parts.split(","))
    F, mem, gflags, spy_close = load_all(args.bars_cache, args.range)
    C = F["close"]
    t0 = time.time()
    G = rm.group_measures(C, F["volume"], mem, spy_close)
    print(f"group measures {time.time() - t0:.0f}s", flush=True)
    out = {"span": [str(C.index[WARMUP].date()), str(C.index[-1].date())]}
    T = pd.read_pickle(args.trades_in)
    years = np.array([d.year for d in C.index])[T["j"].to_numpy()]
    if "1" in parts:
        out["part1_where"] = part1(T, F, mem, gflags, G, WARMUP)
        print("part 1 done", flush=True)
    if "2" in parts:
        out["part2_which"] = part2(T, F, mem, G, years, args.noise_runs)
        print("part 2 done", flush=True)
    if "3" in parts:
        P = part3(F, mem, gflags, G, spy_close, WARMUP)
        out["part3_follow_through"] = summarize3(P, C.index)
        print("part 3 done", flush=True)
    txt = json.dumps(out, indent=1, default=str)
    if args.json:
        args.json.write_text(txt)
    print(txt[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
