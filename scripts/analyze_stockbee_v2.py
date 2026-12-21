"""analyze_stockbee_v2.py — Gemini's v2 addendum and the eval metrics harness, run on our data.

Research only (STOCKBEE-V2, 2026-12-20). Study doc: knowledge/stockbee-v2-harness-2026-12.md.
Harness: scripts/eval_harness.py, methodology knowledge/eval-metrics-harness.md.

Owner ask (2026-12-20): "I have two new files - please take a look - test, evaluate, apply, put into motion,
do everything from these two files please." The files are a v2 Stockbee addendum and a strategy-agnostic
"evaluation metrics harness". Both are quoted material: their tests are run, their claims are not taken as
findings until our data says so.

Sections (all reads at the close of row t; nothing uses a later bar except the forward windows):
  A. Baseline lists through the full harness (v2 Part 4): top 30 by C/AVGC_n (n 10/20/40/120) and top 30 by
     the radar RS rating, inside the v2 universe ($100M+ median 20-day dollar volume, close >= $3), plus the
     whole universe as the control. Entry at C[t] + ENTRY_BPS (the v2 3:55 PM / MOC fill), exit C[t+h] − bps.
     Horizons 1/3/5/10/20/40. Excess vs SPY / QQQ / the stock's industry, beta-adjusted alpha, MFE / MAE,
     E-ratio by day, ATR races, squat rate, Sharpe / Sortino, a 10-day-hold equal-weight portfolio's drawdown
     and Ulcer index, operations, Newey–West t of the daily mean excess, by half and by market regime.
     Execution cuts: O[t+1] and the breakout buy-stop max(O[t+1], H[t]).
  B. Feature quintiles inside the v2 cohort (top 50 by C/AVGC_20 in the universe): every OHLCV feature in the
     v2 Part 3 list, per-day quintiles, all 5 buckets (mean / median 10-day excess, 20-day excess, E-ratio at
     10 days, +2 ATR before −1 ATR), daily rank IC with IC_IR and Newey–West t, both halves.
  C. 2D grid ContractionRatio × VolDryUp (v2: only after 1D), plus the best pair that passed 1D.
  D. The v2 horizon-to-consolidation map and its two filter traps, measured.
  E. Buyout pins (range collapse) and the parabolic "don't chase" read (v2 Part 1 item 1), long side only.
  F. The rested-leg setup (rows 111 / 122 / 126) through the harness, plus the v2 entry cuts and universe.

Definitions (constants below):
- industry benchmark: the median h-session return of the stock's industry members (median, so one bad print
  can't swing it).
- universe U: median 20-day C×V >= V2_MIN_DV_M ($M) and close >= V2_MIN_CLOSE; today's radar member lists
  (survivorship: the v2 file accepts this for a $100M+ universe; noted once).
- ATR: simple 14-session mean true range (analyze_radar_tails.atr), as in every ledger row.
- features (at t): contr = mean TR 5 ÷ mean TR 20; vdu = mean V[t−4..t] ÷ mean V[t−19..t−5]; er_n = Kaufman
  efficiency |C − C[−n]| ÷ Σ|ΔC| over n; clv, clv5; vnm20 = (C − SMA20) ÷ ATR; retvol20 = ln(C/C[−20]) ÷
  (std of daily log returns over 20 × √20); updn20 = volume on up closes ÷ on down closes, 20; rvol = V ÷
  SMA20(V); off_hi20 = C ÷ max(H, 20) − 1; base_hold = (min L 5 − min L 20) ÷ (max H 20 − min L 20);
  atr5_pct = mean TR 5 ÷ C (the pin read); avg10 = C / SMA10; ext10 = (C − SMA10) ÷ ATR.
- regimes at t: bull = QQQ > SMA200 and SMA200 above its value 20 sessions earlier; bear = below and falling;
  chop = the rest. Halves: 2017–2021 / 2022–2026 (the repo's standard halves).
- barrier windows: 20 sessions (timeout after 20). A bar touching both barriers counts as the stop.

Rerun (from the repo root; bars from the cache, nothing fetched):
    tar -xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp     # -> /tmp/bars10y (2,308 files)
    python3 scripts/analyze_stockbee_v2.py --bars-cache /tmp/bars10y --label knowledge/rested_leg/rl_trades.pkl \
        --json knowledge/stockbee_v2/v2_results.json > knowledge/stockbee_v2/v2_out.txt
    (~6 min on 4 cores; rl_trades.pkl from analyze_rested_leg_features.py, see the robustness doc § Rerun)
Check figure: section F's "rested leg + dry-up + QQQ > 200SMA" row reads n 228 and +6.47R at the study fill.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_picks_sources as aps  # noqa: E402
import eval_harness as eh  # noqa: E402
from analyze_radar_stages import load_bars  # noqa: E402
from analyze_radar_tails import atr, ohlc_from_chart  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import fetch_one, load_baskets, trend_template  # noqa: E402

# ── Research constants (study doc § Definitions) ────────────────────────
V2_MIN_DV_M = 100.0        # v2 Part 1 item 2: $100M+ daily dollar volume
V2_MIN_CLOSE = 3.0         # the handoff's price floor
LIST_N = 30                # v2: "Top 20–30"; the top of that range
COHORT_N = 50              # v2 Part 3: "Top 50 by C / AVGC_20"
ENTRY_BPS = 10             # v2: 5–15 bps for $100M+ names at the 3:55 PM / MOC fill; the middle
HORIZONS = (1, 3, 5, 10, 20, 40)
RACE_WINDOW = 20
PORT_HOLD = 10
HALF_SPLIT_YEAR = 2022
BETA_WIN = 120
SEED = 7


def bench(cache: Path, sym: str, idx) -> pd.DataFrame:
    return ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=cache) or {}).reindex(idx).ffill()


def build(cache: Path) -> dict:
    b = load_baskets()
    syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
    F = load_bars(cache, syms, "10y")
    C, H, L, O, V = F["close"], F["high"], F["low"], F["open"], F["volume"]
    idx = C.index
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in b["industry"].items()}
    mem = {g: c for g, c in mem.items() if len(c) >= aps.MIN_GROUP_NAMES}
    mem_of = {s: g for g, ss in mem.items() for s in ss}
    spy, qqq = bench(cache, "SPY", idx), bench(cache, "QQQ", idx)
    A = atr(H, L, C)
    with np.errstate(invalid="ignore", divide="ignore"):
        tr = pd.concat([H - L, (H - C.shift(1)).abs(), (L - C.shift(1)).abs()]).groupby(level=0).max().reindex(idx)
        X = {
            "contr": tr.rolling(5).mean() / tr.rolling(20).mean(),
            "vdu": V.rolling(5).mean() / V.shift(5).rolling(15).mean(),
            "clv": ((C - L) - (H - C)) / (H - L).where(H > L),
            "vnm20": (C - C.rolling(20).mean()) / A,
            "rvol": V / V.rolling(20).mean(),
            "off_hi20": C / H.rolling(20).max() - 1,
            "atr5_pct": tr.rolling(5).mean() / C,
            "avg10": C / C.rolling(10).mean(),
            "ext10": (C - C.rolling(10).mean()) / A,
        }
        X["clv5"] = X["clv"].rolling(5, min_periods=3).mean()
        dC = C.diff().abs()
        for n in (10, 20):
            X[f"er{n}"] = (C - C.shift(n)).abs() / dC.rolling(n).sum()
        lr = np.log(C / C.shift(1))
        X["retvol20"] = np.log(C / C.shift(20)) / (lr.rolling(20).std() * math.sqrt(20))
        up_v = V.where(C > C.shift(1), 0.0).rolling(20).sum()
        dn_v = V.where(C < C.shift(1), 0.0).rolling(20).sum()
        X["updn20"] = up_v / dn_v.where(dn_v > 0)
        lo20, hi20 = L.rolling(20).min(), H.rolling(20).max()
        X["base_hold"] = (L.rolling(5).min() - lo20) / (hi20 - lo20).where(hi20 > lo20)
        MA = {n: C / C.rolling(n).mean() for n in (10, 20, 40, 120)}
        mdv = (C * V).rolling(20).median() / 1e6
        # beta to SPY over the prior BETA_WIN sessions
        r = C.pct_change(fill_method=None)
        m = spy["close"].pct_change(fill_method=None)
        # SPY's moments are taken over the stock's own days, so a stock with missing bars isn't biased
        mb = pd.DataFrame(np.where(r.notna(), m.to_numpy()[:, None], np.nan), index=idx, columns=C.columns)
        roll = lambda X: X.rolling(BETA_WIN, min_periods=60).mean()  # noqa: E731
        mr, rm, mm, m2 = roll(r * mb), roll(r), roll(mb), roll(mb * mb)
        beta = (mr - rm * mm) / (m2 - mm * mm)
    U = ((mdv >= V2_MIN_DV_M) & (C >= V2_MIN_CLOSE)).fillna(False)
    tt = trend_template(C)
    top = aps.top_n_per_row
    lists = {f"sb{n}": top(MA[n], U, LIST_N).fillna(False) for n in (10, 20, 40, 120)}
    lists["rs"] = top(tt["rs"], U, LIST_N).fillna(False)
    lists["universe"] = U
    cohort = top(MA[20], U, COHORT_N).fillna(False)
    q = qqq["close"]
    s200 = q.rolling(200).mean()
    reg = np.where((q > s200) & (s200 > s200.shift(20)), "bull", np.where((q < s200) & (s200 < s200.shift(20)), "bear", "chop"))
    reg = pd.Series(reg, index=idx).where(s200.shift(20).notna())
    # industry equal-weight forward returns (for excess vs the stock's group)
    return {"F": F, "C": C, "H": H, "L": L, "O": O, "V": V, "A": A, "X": X, "MA": MA, "U": U, "lists": lists, "cohort": cohort,
            "spy": spy, "qqq": qqq, "reg": reg, "beta": beta, "mem": mem, "mem_of": mem_of, "rs": tt["rs"], "mdv": mdv}


def events(mask: pd.DataFrame, start: int, end: int) -> tuple[np.ndarray, np.ndarray]:
    M = mask.to_numpy(dtype=bool).copy()
    M[:start] = False
    M[end:] = False
    return np.nonzero(M)


def fwd_ret(Cn: np.ndarray, rows, cols, h: int, bps: float = ENTRY_BPS) -> np.ndarray:
    out = np.full(len(rows), np.nan)
    ok = rows + h < Cn.shape[0]
    e = Cn[rows[ok], cols[ok]] * (1 + bps / 1e4)
    x = Cn[rows[ok] + h, cols[ok]] * (1 - bps / 1e4)
    out[ok] = x / e - 1
    return out


def bench_fwd(s: pd.Series, rows, h: int) -> np.ndarray:
    a = s.to_numpy(float)
    out = np.full(len(rows), np.nan)
    ok = rows + h < len(a)
    out[ok] = a[rows[ok] + h] / a[rows[ok]] - 1
    return out


def group_fwd(G: dict, h: int) -> pd.DataFrame:
    """The stock's industry return over the same h sessions: median of its members (our choice)."""
    C = G["C"]
    R = C.shift(-h) / C - 1
    out = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for g, ss in G["mem"].items():
        out[ss] = np.repeat(R[ss].median(axis=1).to_numpy()[:, None], len(ss), axis=1)   # median: one bad print can't swing it
    return out


def r2(x, k=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return x
    return round(float(x), k)


def dist_line(lab: str, d: dict, pct: bool = True) -> str:
    if not d or d.get("n", 0) == 0:
        return f"  {lab:<34} n 0"
    f = (lambda v: f"{v * 100:+.2f}%") if pct else (lambda v: f"{v:+.2f}")
    return (f"  {lab:<34} n {d['n']:>7,}  mean {f(d['mean'])}  median {f(d['median'])}  p10 {f(d['p10'])}  "
            f"p90 {f(d['p90'])}  p95 {f(d['p95'])}  win {d['win'] * 100:.0f}%  payoff {d['payoff']:.2f}  "
            f"PF {d['profit_factor']:.2f}  tail {d['tail_ratio']:.2f}  max {f(d['max'])}  min {f(d['min'])}")


def daily_mean(rows, vals) -> pd.Series:
    return pd.Series(vals).groupby(rows).mean().dropna()


def dist_pct(x) -> dict:
    """Pillar 1 on % returns: no R tail fields (harness § 2, tail_r=())."""
    return eh.distribution(x, tail_r=())


# ── A ────────────────────────────────────────────────────────────────────
def section_a(G: dict, out: list[str], res: dict, start: int) -> None:
    C, H, L, O, A = (G[k].to_numpy(float) for k in ("C", "H", "L", "O", "A"))
    n = C.shape[0]
    years = G["C"].index.year.to_numpy()
    reg = G["reg"].to_numpy()
    spy, qqq = G["spy"]["close"], G["qqq"]["close"]
    beta = G["beta"].to_numpy(float)
    grp = {h: group_fwd(G, h).to_numpy(float) for h in (10, 20)}
    out.append("== A. Baseline lists through the full harness (v2 universe: $100M+ median $ volume, close >= $3) ==")
    out.append(f"   entry C[t] + {ENTRY_BPS} bps, exit C[t+h] − {ENTRY_BPS} bps; lists of {LIST_N} a day; excess vs SPY unless named")
    res["A"] = {}
    for nm, mask in G["lists"].items():
        rows, cols = events(mask, start, n - 1)
        if nm == "universe":       # the control is big: a fixed random 40% keeps it fast and representative
            keep = np.random.default_rng(SEED).random(len(rows)) < 0.4
            rows, cols = rows[keep], cols[keep]
        R = {}
        out.append(f"-- {nm} ({len(rows):,} name-days) --")
        for h in HORIZONS:
            fr = fwd_ret(C, rows, cols, h)
            ex = fr - bench_fwd(spy, rows, h)
            R[h] = {"raw": dist_pct(fr), "x_spy": dist_pct(ex),
                    "x_qqq": dist_pct(fr - bench_fwd(qqq, rows, h)),
                    "nw_t_x_spy": eh.newey_west_t(daily_mean(rows, ex).to_numpy(), h - 1)}
            if h in grp:
                R[h]["x_group"] = dist_pct(fr - grp[h][rows, cols])
                R[h]["alpha_beta"] = eh.relative(fr, bench_fwd(spy, rows, h), beta=beta[rows, cols], atr_pct=A[rows, cols] / C[rows, cols])
            out.append(dist_line(f"{h}d excess vs SPY", R[h]["x_spy"]) + f"  NW t {R[h]['nw_t_x_spy']:.2f}")
        for h in (10, 20):
            out.append(dist_line(f"{h}d raw", R[h]["raw"]))
            out.append(dist_line(f"{h}d excess vs QQQ", R[h]["x_qqq"]))
            out.append(dist_line(f"{h}d excess vs industry", R[h]["x_group"]))
            ab = R[h]["alpha_beta"]
            out.append(dist_line(f"{h}d beta-adjusted alpha", ab["alpha_beta_adj"]))
            out.append(dist_line(f"{h}d return ÷ ATR%", ab["vol_adj"], pct=False))
        Hw, Lw, Cw = (eh.fwd_window(X, rows, cols, RACE_WINDOW) for X in (H, L, C))
        e, a = C[rows, cols], A[rows, cols]
        ok = np.isfinite(a) & (a > 0)
        exc = eh.excursions(Hw[ok], Lw[ok], e[ok], a[ok])
        races = eh.barrier_races(Hw[ok], Lw[ok], e[ok], a[ok])
        sq = eh.squat(Cw, L[rows, cols], e)
        R["exc"], R["races"], R["squat"] = exc, races, sq
        out.append("  MFE / MAE (ATR, mean) and E-ratio by day: " + "  ".join(
            f"d{d}: +{v['mfe_atr']:.2f}/{v['mae_atr']:.2f} E {v['e_ratio']:.2f}" for d, v in exc["by_day"].items()))
        out.append(f"  time to MFE (20d window) median {exc['time_to_mfe']['median']:.0f}, to MAE {exc['time_to_mae']['median']:.0f}")
        out.append("  ATR races (20 sessions): " + "  ".join(
            f"{k}: hit {v['hit'] * 100:.0f}% stop {v['stop'] * 100:.0f}% timeout {v['timeout'] * 100:.0f}% (bracket R, timeout 0R: {v['bracket_r_timeout_0']:+.2f}R)" for k, v in races.items()))
        out.append(f"  squat: below entry-day low within 3d {sq['below_low_3d'] * 100:.0f}%, within 5d {sq['below_low_5d'] * 100:.0f}%; green day+1 {sq['green_d1'] * 100:.0f}%")
        fr10 = fwd_ret(C, rows, cols, 10)
        R["risk10"] = eh.risk_ratios(fr10)
        # entry cuts: next open, breakout buy-stop over the signal day's high
        ok1 = rows + 11 < n
        rr, cc = rows[ok1], cols[ok1]
        o1 = O[rr + 1, cc] * (1 + ENTRY_BPS / 1e4)
        x10 = C[rr + 11, cc] * (1 - ENTRY_BPS / 1e4)
        fill = (H[rr + 1, cc] >= H[rr, cc])
        bs = np.maximum(O[rr + 1, cc], H[rr, cc]) * (1 + ENTRY_BPS / 1e4)
        R["cuts10"] = {"close": dist_pct(fwd_ret(C, rr, cc, 10)), "next_open": dist_pct(x10 / o1 - 1),
                       "buy_stop": dist_pct((x10 / bs - 1)[fill]), "buy_stop_fill_rate": float(fill.mean())}
        out.append(f"  10d by entry: close {R['cuts10']['close']['mean'] * 100:+.2f}%  next open {R['cuts10']['next_open']['mean'] * 100:+.2f}%  "
                   f"buy-stop over day's high {R['cuts10']['buy_stop']['mean'] * 100:+.2f}% (fills {R['cuts10']['buy_stop_fill_rate'] * 100:.0f}%)")
        out.append(f"  10d per-trade Sharpe {R['risk10']['sharpe']:.3f}  Sortino {R['risk10']['sortino']:.3f}")
        # equal-weight portfolio, each name held PORT_HOLD sessions
        Sm = np.zeros(G["C"].shape, bool)
        Sm[rows, cols] = True
        S = pd.DataFrame(Sm, index=G["C"].index, columns=G["C"].columns)
        held = S.astype(float).rolling(PORT_HOLD, min_periods=1).sum().clip(upper=1)   # held or not: equal weight
        w = held.div(held.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
        r1 = G["C"].pct_change(fill_method=None).shift(-1)
        traded = (w - w.shift(1).fillna(0)).abs().sum(axis=1)                            # buys + sells, share of capital
        pr = ((w * r1).sum(axis=1, min_count=1) - traded * ENTRY_BPS / 1e4).shift(1).iloc[start:].fillna(0)
        eq = (1 + pr).cumprod()
        qeq = (1 + G["qqq"]["close"].pct_change(fill_method=None).iloc[start:].fillna(0)).cumprod()
        yrs = len(pr) / 252
        R["portfolio"] = {"cagr": float(eq.iloc[-1] ** (1 / yrs) - 1), "sharpe_ann": float(pr.mean() / pr.std() * math.sqrt(252)),
                          "sortino_ann": float(pr.mean() / np.sqrt((np.minimum(pr, 0) ** 2).mean()) * math.sqrt(252)),
                          **eh.ulcer(eq.to_numpy(), kind="price"),
                          "qqq_cagr": float(qeq.iloc[-1] ** (1 / yrs) - 1), "qqq": eh.ulcer(qeq.to_numpy(), kind="price")}
        p = R["portfolio"]
        out.append(f"  {PORT_HOLD}-day-hold equal-weight portfolio: CAGR {p['cagr'] * 100:+.1f}%/yr  Sharpe {p['sharpe_ann']:.2f}  "
                   f"Sortino {p['sortino_ann']:.2f}  max DD {p['max_dd']:.0f}%  Ulcer {p['ulcer']:.1f}  longest underwater {p['longest_underwater']} sessions "
                   f"(QQQ: {p['qqq_cagr'] * 100:+.1f}%/yr, max DD {p['qqq']['max_dd']:.0f}%, Ulcer {p['qqq']['ulcer']:.1f})")
        R["ops"] = eh.operations(S.iloc[start:], G["mem_of"], hold=PORT_HOLD) if nm != "universe" else {}
        if R["ops"]:
            o = R["ops"]
            out.append(f"  operations: {o['per_day_mean']:.1f} a day, zero-signal days {o['zero_days'] * 100:.1f}%, turnover {o['turnover'] * 100:.0f}% a day, "
                       f"biggest one-industry share {o['max_group_share_mean'] * 100:.0f}% (worst day {o['max_group_share_max'] * 100:.0f}%), held at once ~{o['concurrent_mean']:.0f}")
        # halves and regimes, 10-day excess
        ex10 = fwd_ret(C, rows, cols, 10) - bench_fwd(spy, rows, 10)
        cut = {}
        for lab, m in (("2017–21", years[rows] < HALF_SPLIT_YEAR), ("2022–26", years[rows] >= HALF_SPLIT_YEAR),
                       *((f"QQQ {g}", reg[rows] == g) for g in ("bull", "chop", "bear"))):
            dd = dist_pct(ex10[m])
            cut[lab] = {"n": dd["n"], "mean": dd.get("mean"), "median": dd.get("median"),
                        "nw_t": eh.newey_west_t(daily_mean(rows[m], ex10[m]).to_numpy(), 9)}
        R["cuts"] = cut
        out.append("  10d excess by half / regime: " + "  ".join(
            f"{k}: {v['mean'] * 100:+.2f}% (med {v['median'] * 100:+.2f}%, n {v['n']:,}, NW t {v['nw_t']:.1f})" for k, v in cut.items() if v["n"]))
        res["A"][nm] = R


# ── B / C / D / E ────────────────────────────────────────────────────────
FEATS = ("contr", "vdu", "er10", "er20", "clv", "clv5", "vnm20", "retvol20", "updn20", "rvol", "off_hi20", "base_hold", "atr5_pct", "avg10", "ext10", "ma20")


def cohort_frame(G: dict, mask: pd.DataFrame, start: int) -> pd.DataFrame:
    C, H, L, A = (G[k].to_numpy(float) for k in ("C", "H", "L", "A"))
    n = C.shape[0]
    rows, cols = events(mask, start, n - 1)
    spy = G["spy"]["close"]
    d = {"row": rows, "col": cols, "date": G["C"].index[rows], "year": G["C"].index.year.to_numpy()[rows], "reg": G["reg"].to_numpy()[rows]}
    for k in FEATS:
        src = G["MA"][20] if k == "ma20" else G["X"][k]
        d[k] = src.to_numpy(float)[rows, cols]
    for h in (5, 10, 20):
        d[f"x{h}"] = fwd_ret(C, rows, cols, h) - bench_fwd(spy, rows, h)
    Hw, Lw = eh.fwd_window(H, rows, cols, RACE_WINDOW), eh.fwd_window(L, rows, cols, RACE_WINDOW)
    e, a = C[rows, cols], A[rows, cols]
    with np.errstate(invalid="ignore", divide="ignore"):
        d["mfe10"] = (np.fmax.reduce(np.nan_to_num(Hw[:, :10], nan=-np.inf), axis=1) - e) / a
        d["mae10"] = (np.fmin.reduce(np.nan_to_num(Lw[:, :10], nan=np.inf), axis=1) - e) / a
        full = ~np.isnan(Hw[:, :10]).any(axis=1)
        d["mfe10"][~full] = np.nan
        d["mae10"][~full] = np.nan
        race = eh.barrier_race(Hw, Lw, e, a, 2, 1).astype(float)
        race[np.isnan(Hw).any(axis=1) | ~(a > 0)] = np.nan
    d["race21"] = race
    d["sym"] = np.asarray(G["C"].columns)[cols]
    return pd.DataFrame(d)


def e10(d: pd.DataFrame) -> float:
    m = d[["mfe10", "mae10"]].dropna()
    den = m["mae10"].abs().clip(lower=0).mean()
    return float(m["mfe10"].clip(lower=0).mean() / den) if den > 0 else math.nan


QCOLS = {"x10_mean": lambda d: d["x10"].mean(), "x10_med": lambda d: d["x10"].median(), "x20_mean": lambda d: d["x20"].mean(),
         "e_ratio10": e10, "hit_2_1": lambda d: (d["race21"] == 1).sum() / d["race21"].notna().sum() if d["race21"].notna().any() else math.nan,
         "x10_h1": lambda d: d.loc[d["year"] < HALF_SPLIT_YEAR, "x10"].mean(), "x10_h2": lambda d: d.loc[d["year"] >= HALF_SPLIT_YEAR, "x10"].mean()}


def qline(qt: pd.DataFrame) -> list[str]:
    o = []
    for _, r in qt.iterrows():
        o.append(f"    {r['bucket']}  n {r['n']:>6,}  10d {r['x10_mean'] * 100:+.2f}% (med {r['x10_med'] * 100:+.2f}%)  20d {r['x20_mean'] * 100:+.2f}%  "
                 f"E10 {r['e_ratio10']:.2f}  +2/-1 {r['hit_2_1'] * 100:.0f}%  halves {r['x10_h1'] * 100:+.2f}% / {r['x10_h2'] * 100:+.2f}%")
    return o


def section_b(D: pd.DataFrame, out: list[str], res: dict) -> list[str]:
    out.append("")
    out.append(f"== B. Feature quintiles inside the v2 cohort (top {COHORT_N} by C/AVGC_20 in the universe each day) ==")
    out.append("   Q1 = lowest values that day. 10d / 20d = forward excess vs SPY; E10 = E-ratio at 10 days; +2/-1 = +2 ATR before −1 ATR in 20 sessions.")
    out.append(f"   Cohort: {len(D):,} name-days; whole cohort 10d {D['x10'].mean() * 100:+.2f}% (med {D['x10'].median() * 100:+.2f}%), E10 {e10(D):.2f}, "
               f"+2/-1 {(D['race21'] == 1).sum() / D['race21'].notna().sum() * 100:.0f}%")
    res["B"] = {}
    passed = []
    for f in FEATS:
        qt = eh.quintile_table(D, f, QCOLS)
        ic = {h: eh.ic_summary(eh.rank_ic(D, f, f"x{h}"), h - 1) for h in (5, 10, 20)}
        h1 = eh.ic_summary(eh.rank_ic(D[D["year"] < HALF_SPLIT_YEAR], f, "x10"), 9)
        h2 = eh.ic_summary(eh.rank_ic(D[D["year"] >= HALF_SPLIT_YEAR], f, "x10"), 9)
        shape = eh.monotonic(qt["x10_mean"].tolist())
        spread = qt["x10_mean"].iloc[-1] - qt["x10_mean"].iloc[0]
        both = np.sign(qt["x10_h1"].iloc[-1] - qt["x10_h1"].iloc[0]) == np.sign(qt["x10_h2"].iloc[-1] - qt["x10_h2"].iloc[0])
        # harness § 5 / rule 4: the NW t is shown, never a gate; a feature goes on to § C when its IC and
        # its Q5−Q1 spread keep the same sign in both halves
        ok = np.sign(h1["mean_ic"]) == np.sign(h2["mean_ic"]) and both
        if ok:
            passed.append(f)
        res["B"][f] = {"quintiles": qt.round(5).to_dict("records"), "ic": ic, "ic_h1": h1, "ic_h2": h2, "shape10": shape,
                       "q5_minus_q1_10d": float(spread), "passes": bool(ok)}
        out.append(f"-- {f}: 10d shape {shape}, Q5−Q1 {spread * 100:+.2f}%; rank IC 5/10/20d "
                   f"{ic[5]['mean_ic']:+.3f} / {ic[10]['mean_ic']:+.3f} / {ic[20]['mean_ic']:+.3f}, IC_IR(10d) {ic[10]['ic_ir']:.2f}, "
                   f"NW t(10d) {ic[10]['nw_t']:.1f}; halves IC {h1['mean_ic']:+.3f} / {h2['mean_ic']:+.3f}  -> {'PASSES' if ok else 'no'}")
        out.extend(qline(qt))
    out.append(f"   Passed the 1D bar (10d IC and Q5−Q1 same sign in both halves; NW t shown, not a gate): {', '.join(passed) or 'none'}")
    return passed


def section_c(D: pd.DataFrame, passed: list[str], out: list[str], res: dict) -> None:
    out.append("")
    out.append("== C. 2D double sorts (per-day terciles; cell = mean 10d excess, n) ==")
    pairs = [("contr", "vdu")]
    extra = [f for f in passed if f not in ("contr", "vdu")]
    if len(extra) >= 2:
        pairs.append((extra[0], extra[1]))
    elif extra:
        pairs.append((extra[0], "vdu"))
    res["C"] = {}
    for a, b in pairs:
        g = eh.double_sort(D, a, b, lambda d: (round(d["x10"].mean() * 100, 2), len(d)))
        res["C"][f"{a}x{b}"] = g.astype(str).to_dict()
        out.append(f"-- {a} (rows, T1 low) × {b} (columns, T1 low) --")
        out.append(g.to_string())


def section_d(G: dict, D: pd.DataFrame, out: list[str], res: dict, start: int) -> None:
    """v2 Part 3 §1 map and Part 2 §4 traps, defined by per-day cohort terciles (no fixed cut-offs)."""
    out.append("")
    out.append("== D. The v2 horizon-to-consolidation map and its two filter traps ==")
    pct = lambda col: D.groupby("date")[col].rank(pct=True)  # noqa: E731
    D = D.assign(p_avg10=pct("avg10"), p_contr=pct("contr"), p_off=pct("off_hi20"), p_range=pct("atr5_pct"))
    groups = {
        "3–5 day tight flag (avg10 top half, 5-day range bottom third)": (D["p_avg10"] > 0.5) & (D["p_range"] <= 1 / 3),
        "2–4 week flag (avg10 bottom third, close top half vs 20-day high)": (D["p_avg10"] <= 1 / 3) & (D["p_off"] > 0.5),
        "trap 1: low avg10 alone (misses fast flags)": D["p_avg10"] <= 1 / 3,
        "trap 2: avg10 < 1.0 (cooled below its 10-day mean)": D["avg10"] < 1.0,
        "trap 2 fixed: avg10 < 1.0 but within 5% of 20-day high": (D["avg10"] < 1.0) & (D["off_hi20"] >= -0.05),
        "trap 2 broken: avg10 < 1.0 and > 15% off 20-day high": (D["avg10"] < 1.0) & (D["off_hi20"] < -0.15),
    }
    res["D"] = {}
    base = D
    out.append(f"   cohort: n {len(base):,}, 10d {base['x10'].mean() * 100:+.2f}% (med {base['x10'].median() * 100:+.2f}%), E10 {e10(base):.2f}")
    for lab, m in groups.items():
        d = D[m]
        r = {nm: fn(d) for nm, fn in QCOLS.items()}
        res["D"][lab] = {"n": len(d), **{k: r2(v, 5) for k, v in r.items()}}
        out.append(f"   {lab}: n {len(d):,}, 10d {r['x10_mean'] * 100:+.2f}% (med {r['x10_med'] * 100:+.2f}%), 20d {r['x20_mean'] * 100:+.2f}%, "
                   f"E10 {r['e_ratio10']:.2f}, +2/-1 {r['hit_2_1'] * 100:.0f}%, halves {r['x10_h1'] * 100:+.2f}% / {r['x10_h2'] * 100:+.2f}%")
    # 1–3 month base: the avg120 list, avg10 and avg20 cooled, range contracting
    B = cohort_frame(G, aps.top_n_per_row(G["MA"][120], G["U"], COHORT_N).fillna(False), start)
    pb = lambda col: B.groupby("date")[col].rank(pct=True)  # noqa: E731
    mb = (pb("avg10") <= 1 / 3) & (pb("ma20") <= 1 / 3) & (pb("contr") <= 1 / 3)
    for lab, d in (("avg120 top 50 (all)", B), ("1–3 month base (avg10, avg20, contr bottom third in the avg120 list)", B[mb])):
        r = {nm: fn(d) for nm, fn in QCOLS.items()}
        res["D"][lab] = {"n": len(d), **{k: r2(v, 5) for k, v in r.items()}}
        out.append(f"   {lab}: n {len(d):,}, 10d {r['x10_mean'] * 100:+.2f}% (med {r['x10_med'] * 100:+.2f}%), 20d {r['x20_mean'] * 100:+.2f}%, "
                   f"E10 {r['e_ratio10']:.2f}, +2/-1 {r['hit_2_1'] * 100:.0f}%, halves {r['x10_h1'] * 100:+.2f}% / {r['x10_h2'] * 100:+.2f}%")


def section_e(G: dict, D: pd.DataFrame, out: list[str], res: dict, start: int) -> None:
    out.append("")
    out.append("== E. Buyout pins and the parabolic 'don't chase' read (long side only) ==")
    res["E"] = {}
    p = D.groupby("date")["atr5_pct"].rank(pct=True)
    for lab, m in (("pin read: 5-day range in the cohort's bottom 5%", p <= 0.05), ("rest of the cohort", p > 0.05)):
        d = D[m]
        sd = d["x10"].std()
        res["E"][lab] = {"n": len(d), "x10": r2(d["x10"].mean(), 5), "x10_sd": r2(sd, 5), "atr5_pct_med": r2(d["atr5_pct"].median(), 5)}
        out.append(f"   {lab}: n {len(d):,}, 10d {d['x10'].mean() * 100:+.2f}%, spread of 10d results (sd) {sd * 100:.1f}%, median 5-day range {d['atr5_pct'].median() * 100:.1f}% of price")
    pin_names = D[p <= 0.05].sort_values("atr5_pct").drop_duplicates("sym").head(8)
    out.append("   tightest examples: " + ", ".join(f"{r.sym} {str(r.date)[:10]} ({r.atr5_pct * 100:.2f}%)" for r in pin_names.itertuples()))
    # parabolic read on the avg10 list
    P = cohort_frame(G, G["lists"]["sb10"], start)
    pe = P.groupby("date")["ext10"].rank(pct=True)
    pr = P.groupby("date")["rvol"].rank(pct=True)
    cases = {"top 30 by C/AVGC_10 (all)": pe.notna(),
             "most extended fifth (ext10)": pe > 0.8, "the other four fifths": pe <= 0.8,
             "exhaustion bar: CLV < 0 on the list's top-fifth volume": (P["clv"] < 0) & (pr > 0.8),
             "extended fifth AND exhaustion bar": (pe > 0.8) & (P["clv"] < 0) & (pr > 0.8)}
    for lab, m in cases.items():
        d = P[m]
        r = {nm: fn(d) for nm, fn in QCOLS.items()}
        mae = d["mae10"].mean()
        res["E"][lab] = {"n": len(d), **{k: r2(v, 5) for k, v in r.items()}, "mae10_atr": r2(mae, 3), "x5": r2(d["x5"].mean(), 5)}
        out.append(f"   {lab}: n {len(d):,}, 5d {d['x5'].mean() * 100:+.2f}%, 10d {r['x10_mean'] * 100:+.2f}% (med {r['x10_med'] * 100:+.2f}%), "
                   f"20d {r['x20_mean'] * 100:+.2f}%, MAE10 {mae:.2f} ATR, E10 {r['e_ratio10']:.2f}, halves {r['x10_h1'] * 100:+.2f}% / {r['x10_h2'] * 100:+.2f}%")


# ── F ────────────────────────────────────────────────────────────────────
def section_f(G: dict, T: pd.DataFrame, out: list[str], res: dict) -> None:
    out.append("")
    out.append("== F. The rested-leg setup through the harness ==")
    C, H, L, O, A = (G[k].to_numpy(float) for k in ("C", "H", "L", "O", "A"))
    n = C.shape[0]
    cols_of = {s: i for i, s in enumerate(G["C"].columns)}
    idx = G["C"].index
    T = T[(T["rank_rs"] <= 20) & T["r_s50"].notna()].copy()
    T = T[T["sym"].isin(cols_of)]
    T["col"] = T["sym"].map(cols_of)
    chk = (idx[T["j"].to_numpy()] == pd.to_datetime(T["date"]).to_numpy()).mean()
    out.append(f"   trades matched to the bar panel: {len(T)} (dates agree on {chk * 100:.0f}%)")
    j, c = T["j"].to_numpy(), T["col"].to_numpy()
    e, stop, a = C[j, c], L[j, c], A[j - 1, c]
    slip = 0.02 * a
    R = T["r_s50"].to_numpy()
    hold = T["hold_s50"].to_numpy().astype(int)
    exitp = R * (e + slip - stop) + e + 2 * slip            # the study's exit price, back out of its R
    xi = np.minimum(j + hold, n - 1)
    dry = (T["vdu_add"] <= 0.8).to_numpy()
    q200 = (T["qqq_s200"] >= 1).to_numpy()
    big = (T["mdv20"] >= V2_MIN_DV_M).to_numpy()
    spy, qqq = G["spy"]["close"].to_numpy(float), G["qqq"]["close"].to_numpy(float)
    beta = G["beta"].to_numpy(float)[j - 1, c]
    combos = {"rested leg (row 111)": np.ones(len(T), bool), "+ dry-up (row 122)": dry, "+ dry-up + QQQ > 200SMA (row 126)": dry & q200,
              "row 126 inside the v2 $100M+ universe": dry & q200 & big, "row 126 below $100M": dry & q200 & ~big,
              "rested leg, volume heavy (no dry-up)": ~dry, "dry-up, QQQ below its 200SMA": dry & ~q200}
    Hw, Lw, Cw = (eh.fwd_window(X, j, c, RACE_WINDOW) for X in (H, L, C))
    dates = pd.to_datetime(T["date"]).to_numpy()
    res["F"] = {}
    for lab, m in combos.items():
        if not m.any():
            continue
        d = {}
        yrs_ev = pd.to_datetime(T["date"]).dt.year.to_numpy()
        d["R"] = eh.distribution(R[m], years=yrs_ev[m], dates=dates[m])
        ret_hold = exitp[m] / e[m] - 1
        d["x_qqq_hold"] = eh.distribution(ret_hold - (qqq[xi[m]] / qqq[j[m]] - 1), tail_r=())
        d["x_spy_hold"] = eh.distribution(ret_hold - (spy[xi[m]] / spy[j[m]] - 1), tail_r=())
        d["alpha_beta_hold"] = eh.distribution(ret_hold - beta[m] * (spy[xi[m]] / spy[j[m]] - 1), tail_r=())
        ok = m & np.isfinite(a) & (a > 0)
        d["exc"] = eh.excursions(Hw[ok], Lw[ok], e[ok], a[ok])
        d["races"] = eh.barrier_races(Hw[ok], Lw[ok], e[ok], a[ok])
        d["squat"] = eh.squat(Cw[m], stop[m], e[m])
        d["risk"] = eh.risk_ratios(R[m])
        order = np.argsort(dates[m], kind="stable")
        d["equity"] = eh.ulcer(np.cumsum(R[m][order]))
        # entry cuts: the study fill (0.02 ATR a side), C + 10 bps, next open, buy-stop over the trigger day's high
        b = ENTRY_BPS / 1e4
        r_bps = (exitp[m] * (1 - b) - e[m] * (1 + b)) / (e[m] * (1 + b) - stop[m])
        jj, cc = j[m], c[m]
        nxt = jj + 1 < n
        bsf = nxt & (H[np.minimum(jj + 1, n - 1), cc] >= H[jj, cc])
        bsp = np.maximum(O[np.minimum(jj + 1, n - 1), cc], H[jj, cc]) * (1 + b)
        # same exit as the close trade; a next-day stop-out already ends that trade on j+1 (hold 1) at the study's
        # stop fill, so it carries over (review of PR #628: a separate same-day branch never fired)
        r_bs = (exitp[m] * (1 - b) - bsp) / (bsp - stop[m])
        d["entry_cuts"] = {"study_fill": eh.distribution(R[m], years=yrs_ev[m], dates=dates[m]),
                           "close_10bps": eh.distribution(r_bps, years=yrs_ev[m], dates=dates[m]),
                           "next_open": eh.distribution(T["r_open"].to_numpy()[m]), "buy_stop": eh.distribution(r_bs[bsf]),
                           "buy_stop_fill_rate": float(bsf.mean())}
        # operations: triggers per session and positions open at once
        sig = pd.Series(1, index=pd.DatetimeIndex(dates[m])).groupby(level=0).sum().reindex(idx[idx >= dates.min()], fill_value=0)
        openpos = np.zeros(n)
        for s_, h_ in zip(jj, hold[m]):
            openpos[s_:s_ + max(h_, 1)] += 1
        inds = pd.Series([G["mem_of"].get(s) for s in T["sym"].to_numpy()[m]]).value_counts()
        d["ops"] = {"sessions": int(len(sig)), "trigger_days": float((sig > 0).mean()), "zero_days": float((sig == 0).mean()),
                    "per_month": float(len(R[m]) / (len(sig) / 21)), "max_open": int(openpos.max()),
                    "mean_open": float(openpos[openpos > 0].mean()) if (openpos > 0).any() else 0.0,
                    "top_industry_share": float(inds.iloc[0] / inds.sum()) if len(inds) else math.nan,
                    "top_industry": inds.index[0] if len(inds) else None}
        res["F"][lab] = d
        dr, ex = d["R"], d["exc"]
        out.append(f"-- {lab} --")
        out.append(dist_line("R per trade (study fill)", dr, pct=False))
        out.append(dist_line("return over the hold − QQQ", d["x_qqq_hold"]))
        out.append(dist_line("return over the hold − SPY", d["x_spy_hold"]))
        out.append(dist_line("beta-adjusted alpha over the hold", d["alpha_beta_hold"]))
        out.append("  MFE / MAE (ATR, mean) and E-ratio by day: " + "  ".join(
            f"d{k}: +{v['mfe_atr']:.2f}/{v['mae_atr']:.2f} E {v['e_ratio']:.2f}" for k, v in ex["by_day"].items()))
        if "time_to_mfe" in ex:
            out.append(f"  time to MFE (20d) median {ex['time_to_mfe']['median']:.0f}, to MAE {ex['time_to_mae']['median']:.0f}")
        out.append("  ATR races (20 sessions): " + "  ".join(f"{k}: hit {v['hit'] * 100:.0f}% stop {v['stop'] * 100:.0f}% timeout {v['timeout'] * 100:.0f}%"
                                                         for k, v in d["races"].items()))
        sq = d["squat"]
        out.append(f"  squat: closed below the trigger day's low within 3d {sq['below_low_3d'] * 100:.0f}%, 5d {sq['below_low_5d'] * 100:.0f}%; green day+1 {sq['green_d1'] * 100:.0f}%")
        out.append(f"  per-trade Sharpe {d['risk']['sharpe']:.2f}  Sortino {d['risk']['sortino']:.2f}  summed-R max drawdown {d['equity']['max_dd']:.1f}R  "
                   f"Ulcer {d['equity']['ulcer']:.1f}R  longest underwater {d['equity']['longest_underwater']} trades")
        ec = d["entry_cuts"]
        out.append(f"  entry: study fill {ec['study_fill']['mean']:+.2f}R (n {ec['study_fill']['n']})  C+10bps {ec['close_10bps']['mean']:+.2f}R  "
                   f"next open {ec['next_open']['mean']:+.2f}R (n {ec['next_open']['n']})  buy-stop over trigger-day high {ec['buy_stop']['mean']:+.2f}R "
                   f"(fills {ec['buy_stop_fill_rate'] * 100:.0f}%, median {ec['buy_stop']['median']:+.2f}R)")
        yrs_m = pd.to_datetime(T["date"]).dt.year.to_numpy()[m]
        for cut_lab, rr_, keep in (("study fill", R[m], np.ones(m.sum(), bool)), ("C+10bps", r_bps, np.ones(m.sum(), bool)),
                                   ("next open", T["r_open"].to_numpy()[m], np.isfinite(T["r_open"].to_numpy()[m])),
                                   ("buy-stop", r_bs, bsf)):
            x, yy = rr_[keep], yrs_m[keep]
            w, lo = x[x > 0], x[x <= 0]
            d.setdefault("ledger", {})[cut_lab] = row = {
                "n": int(len(x)), "r": float(x.mean()), "win": float((x > 0).mean() * 100), "avg_win": float(w.mean()) if len(w) else math.nan,
                "avg_loss": float(lo.mean()) if len(lo) else math.nan, "r10": float((x >= 10).mean() * 100),
                "h1": float(x[yy < HALF_SPLIT_YEAR].mean()), "h2": float(x[yy >= HALF_SPLIT_YEAR].mean())}
            out.append(f"  ledger ({cut_lab}): n {row['n']}  {row['r']:+.2f}R  win {row['win']:.1f}%  avg win {row['avg_win']:.1f}  "
                       f"avg loss {row['avg_loss']:+.2f}  10R+ {row['r10']:.1f}%  halves {row['h1']:+.2f} / {row['h2']:+.2f}")
        # the day after: did the next session trade above the trigger day's high? (look-ahead for the close entry,
        # so it can only be used as a management rule: sell at the next close when it doesn't)
        ft = bsf
        st1 = L[np.minimum(jj + 1, n - 1), cc] <= stop[m]
        a_m = a[m]
        r_early = (C[np.minimum(jj + 1, n - 1), cc] - 0.02 * a_m - (e[m] + 0.02 * a_m)) / (e[m] + 0.02 * a_m - stop[m])
        r_early = np.where(st1 | (hold[m] <= 1), R[m], r_early)
        r_rule = np.where(ft, R[m], r_early)
        d["day_after"] = {"follow_n": int(ft.sum()), "follow_r": float(R[m][ft].mean()) if ft.any() else math.nan,
                          "no_follow_n": int((~ft).sum()), "no_follow_r": float(R[m][~ft].mean()) if (~ft).any() else math.nan,
                          "no_follow_win": float((R[m][~ft] > 0).mean()) if (~ft).any() else math.nan,
                          "no_follow_sold_next_close_r": float(r_early[~ft].mean()) if (~ft).any() else math.nan,
                          "rule_r": float(r_rule.mean()), "rule_win": float((r_rule > 0).mean()),
                          "rule_h1": float(r_rule[yrs_m < HALF_SPLIT_YEAR].mean()), "rule_h2": float(r_rule[yrs_m >= HALF_SPLIT_YEAR].mean())}
        da = d["day_after"]
        out.append(f"  day after the trigger: traded above the trigger day's high {da['follow_n']} trades {da['follow_r']:+.2f}R; "
                   f"didn't {da['no_follow_n']} trades {da['no_follow_r']:+.2f}R (won {da['no_follow_win'] * 100:.0f}%); selling those at the next close "
                   f"{da['no_follow_sold_next_close_r']:+.2f}R each, so the whole setup {da['rule_r']:+.2f}R vs {dr['mean']:+.2f}R holding "
                   f"(rule: win {da['rule_win'] * 100:.0f}%, halves {da['rule_h1']:+.2f} / {da['rule_h2']:+.2f})")
        o = d["ops"]
        out.append(f"  operations: {o['per_month']:.1f} trades a month, sessions with a trigger {o['trigger_days'] * 100:.1f}% (zero-signal {o['zero_days'] * 100:.1f}%), "
                   f"open at once max {o['max_open']} / mean {o['mean_open']:.1f}, biggest industry {o['top_industry']} {o['top_industry_share'] * 100:.0f}%")


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else round(v, 5)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    ap.add_argument("--label", type=Path, default=Path("knowledge/rested_leg/rl_trades.pkl"))
    ap.add_argument("--json", type=Path)
    ap.add_argument("--sections", default="ABCDEF")
    a = ap.parse_args(argv)
    G = build(a.bars_cache)
    start = int(np.argmax(G["reg"].notna().to_numpy()))
    out: list[str] = [f"STOCKBEE-V2 harness run: {G['C'].shape[1]} symbols, {G['C'].index[start].date()} to {G['C'].index[-1].date()}"]
    res: dict = {}
    if "A" in a.sections:
        section_a(G, out, res, start)
    if set("BCDE") & set(a.sections):
        D = cohort_frame(G, G["cohort"], start)
        passed = section_b(D, out, res) if "B" in a.sections else []
        if "C" in a.sections:
            section_c(D, passed, out, res)
        if "D" in a.sections:
            section_d(G, D, out, res, start)
        if "E" in a.sections:
            section_e(G, D, out, res, start)
    if "F" in a.sections and a.label.exists():
        section_f(G, pd.read_pickle(a.label), out, res)
    print("\n".join(out))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(jsonable(res), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
