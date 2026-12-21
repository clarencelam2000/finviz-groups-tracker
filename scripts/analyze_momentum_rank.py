"""analyze_momentum_rank.py — Stockbee's momentum ranking as a list, head to head with Top N RS.

Research only (STOCKBEE-MOMRANK, 2026-12-19). Nothing here goes into app copy (root CLAUDE.md
§ The app shows facts). Study doc: knowledge/stockbee-momentum-rank-2026-12.md.

Owner ask (2026-12-19): a handoff zip (made by another AI from Pradeep Bonde's / Stockbee's video
"How to setup and use momentum ranking", 2025-08-12) describes a TC2000 scan: US common stocks,
close >= $3, min volume of the 3 prior sessions >= 100k shares, ranked by C / AVGC_n (close over
its own n-day simple average, bar t included) for n = 10, 20, 40, 120 (30 and 60 on the
whiteboard), and the top 20-50 reviewed for setups (short n: high tight flags / pullbacks; 120:
cup & handle / VCP). The video says C / C_n (point to point) is worse because one-day spikes
dominate it. "Read, experiment, implement; how similar is it to our process; can it work into the
app."

Our closest list is Top 20 RS (selector v7 `top_rs`, setup ledger rows 1-79): the radar RS rating
(weighted 3/6/9/12-month return percentile). This script keeps everything about the trade fixed
(universe, gate, entries, stops, exits, slippage, market states) and swaps only the RANKING KEY,
which is the working agreement's single-variable comparison.

Definitions (look-ahead: every list and condition is read at the PRIOR close p = j - 1; the trade
is entered on bar j):
- universe: the radar's industry + theme members (~2,300 $1B+ names, today's lists = survivorship),
  10 years of Yahoo daily bars (analyze_radar_stages.load_bars).
- pre (the live top_rs pre-filter): close > SMA50, 20-day $ volume >= MIN_DOLLAR_VOL_M, within
  NEAR_HIGH_PCT of the 52-week closing high. Ranking happens inside `pre`.
- gate (analyze_picks_sources.build_sets "base"): 0 < (close - SMA50) / ATR14 <= EXT_MAX_ATR, $ volume,
  near-high, stock in an industry with 5+ priced members. Every list is ANDed with the gate.
- sbpre (Stockbee's own pre-filter): close >= SB_MIN_CLOSE and min(volume[p-1..p-3]) >= SB_MIN_VOL.
- mom_avg_n = C / SMA_n(C) (SMA includes bar p). mom_raw_n = C / C.shift(n).
- lists: rs{N} = top N by RS rating inside pre; sb{n}_{N} = top N by mom_avg_n inside pre;
  sbraw{n}_{N} = same on mom_raw_n; sbshort_{N} = union of sb10/sb20/sb40 top N (the handoff's
  short_term_longs view); sbpure{n}_{N} = top N by mom_avg_n inside sbpre only (Stockbee's own
  universe filter), then the gate; rs20_live = top 20 by the PREVIOUS session's RS inside the
  previous session's pre (what selector v7 does; ledger check row). Controls: base (every gated
  name), rand20 (a random 20 gated names a day).
- entries (levels from the bar before j): U&R of the prior low / EMA9 / EMA10 / EMA21 / SMA50
  (low under the level, close above it; buy the close, stop = that day's low) and prior-day-high
  break (buy max(open, prior high), stop = prior low; a same-day stop-out counts).
- stock condition (ledger "9 & 21 rising"): EMA9 and EMA21 at p above their values 5 sessions
  earlier; stop cap: (entry - stop) / ATR14 at p <= STOP_CAP_ATR.
- exits: close < SMA50 (main, ledger default) and close < EMA21; stop stays at the entry-day low;
  MAX_HOLD 120 sessions; SLIPPAGE_ATR 0.02 ATR per side, uncapped R.
- markets (copied from knowledge/picks-sources/tune.py, read at p): my_up = (SPY > SMA50 and QQQ >
  SMA50) or either index rebounding (8%+ drawdown in 60 sessions, now above a rising EMA21);
  up_or_ftd = SPY or QQQ in the owner's uptrend (close > EMA21 rising, EMA21 > SMA50 rising) or in a
  40-session follow-through-day window; both = my_up AND up_or_ftd (ledger "both").
- trade counting: one row per (stock, entry day); when several U&R levels trigger the same day it
  is one trade (r4lib convention). Re-entries on later days are their own trades (rule 6).

Rerun (from the repo root):
    python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee
    # first run fetches ~2,300 Yahoo 10y charts into --bars-cache (~5-10 min, 4 threads with
    # --prefetch); builds the trade table (~5 min on 4 cores) -> OUT/momrank_trades.pkl, then
    # prints the tables and writes OUT/momrank_results.json.
    python3 scripts/analyze_momentum_rank.py --bars-cache /tmp/bars10y --out knowledge/stockbee --trades-in knowledge/stockbee/momrank_trades.pkl
Check figure: see the study doc § Rerun (rs20 "any U&R, 9&21 rising, <=1 ATR, close<SMA50, any
market" row).
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_picks_sources as aps  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, load_bars, next_below  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_radar import Throttle, fetch_one, load_baskets, trend_template  # noqa: E402

# ── Research constants (study doc § Definitions; change and re-run) ────────
HORIZONS = (10, 20, 30, 40, 60, 120)   # handoff: whiteboard 10/20/30/60/120, live demo 10/20/40/120
LIST_NS = (10, 20, 30, 50)              # handoff: "top 20, 25, 30 or 50"
GATED_NS = (5, 10, 20, 30)              # equal-size lists ranked after the gate (ours, for a fair compare)
SB_MIN_CLOSE = 3.0                      # handoff: c >= 3
SB_MIN_VOL = 100_000                    # handoff: minv3.1 >= 100000 (prior 3 sessions)
STOP_CAP_ATR = 1.0                      # ledger: stop <= 1 ATR
BUYOUT_MIN_MOM20 = 1.25                 # handoff's (Gemini's) buyout-pin flag: mom_avg_20 >= 1.25 ...
BUYOUT_MAX_RANGE5 = 0.015               # ... and 5-day range < 1.5% of close
SPIKE_MIN_RATIO = 1.25                  # handoff's (Gemini's) spike flag: raw10/avg10 >= 1.25 ...
SPIKE_MIN_RET = 0.25                    # ... and the day's return >= 25%
SEED = 7
UAR = ("uar_pdl", "uar_ema9", "uar_ema10", "uar_ema21", "uar_sma50")
FTD_DD, FTD_MIN_DAY, FTD_UP_PCT, FTD_WINDOW = 0.08, 4, 1.25, 40  # tune.py's FTD constants

G: dict = {}  # shared state for the worker processes (filled by build(), inherited by fork)


# ── Market states (copied from knowledge/picks-sources/tune.py so the study is self-contained) ──
def own_up(c: pd.Series) -> pd.Series:
    e21 = c.ewm(span=21, adjust=False).mean(); s50 = c.rolling(50).mean()
    return (c > e21) & (e21 > e21.shift(5)) & (e21 > s50) & (s50 > s50.shift(5))


def ftd(c: pd.Series, v: pd.Series) -> np.ndarray:
    c, v = c.to_numpy(), v.to_numpy()
    n = len(c); out = np.zeros(n, bool)
    peak = pd.Series(c).rolling(252, min_periods=60).max().to_numpy()
    state, low_i, rally_low, until = "none", None, None, -1
    for k in range(1, n):
        if state in ("ftd", "post") and c[k] < rally_low:
            state, low_i = "corr", k
        elif state == "post" and c[k] >= peak[k]:
            state = "none"
        elif state == "ftd" and k > until:
            state = "post"
        if state == "none" and peak[k] == peak[k] and c[k] / peak[k] - 1 <= -FTD_DD:
            state, low_i = "corr", k
        if state == "corr":
            if c[k] <= c[low_i]:
                low_i = k
            if k - low_i + 1 >= FTD_MIN_DAY and (c[k] / c[k - 1] - 1) * 100 >= FTD_UP_PCT and v[k] > v[k - 1]:
                rally_low = c[low_i]; state, until = "ftd", k + FTD_WINDOW - 1
        out[k] = state == "ftd"
    return out


def rebound(c: pd.Series) -> pd.Series:
    e21 = c.ewm(span=21, adjust=False).mean()
    dd = c / c.rolling(252, min_periods=60).max() - 1
    return (dd.rolling(60).min() <= -0.08) & (c > e21) & (e21 > e21.shift(5))


def market_states(spy: pd.DataFrame, qqq: pd.DataFrame) -> dict[str, np.ndarray]:
    sc, qc = spy["close"], qqq["close"]
    my_up = (((sc > sc.rolling(50).mean()) & (qc > qc.rolling(50).mean())) | rebound(sc) | rebound(qc)).to_numpy()
    up_or_ftd = (own_up(sc) | own_up(qc)).to_numpy() | ftd(sc, spy["volume"]) | ftd(qc, qqq["volume"])
    return {"my_up": my_up, "up_or_ftd": up_or_ftd, "both": my_up & up_or_ftd}


# ── Pure pieces ────────────────────────────────────────────────────────────
def mom_avg(C: pd.DataFrame, n: int) -> pd.DataFrame:
    """PURE. C / SMA_n(C), SMA window includes the current bar (TC2000 C/AVGC_n)."""
    m = C.rolling(n, min_periods=n).mean()
    return C / m.where(m > 0)


def mom_raw(C: pd.DataFrame, n: int) -> pd.DataFrame:
    """PURE. C / C.shift(n) (TC2000 C/C_n: bar t over bar t-n)."""
    b = C.shift(n)
    return C / b.where(b > 0)


def sb_prefilter(C: pd.DataFrame, V: pd.DataFrame) -> pd.DataFrame:
    """PURE. Stockbee's c >= 3 and minv3.1 >= 100000 (min of the 3 sessions before the bar)."""
    return (C >= SB_MIN_CLOSE) & (V.shift(1).rolling(3, min_periods=3).min() >= SB_MIN_VOL)


# Legacy: use scripts/eval_harness.py:distribution() for new studies
def ev(r: np.ndarray, years: np.ndarray) -> dict:
    """PURE. EV notes (knowledge/picks-sources/evlib.py shape): n, R/trade, win %, avg win/loss,
    5R+/10R+ %, share of profit from 5R+ trades, halves 2017-21 / 2022-26, years positive, worst year."""
    ok = np.isfinite(r); r = r[ok]; y = years[ok]
    if not len(r):
        return {"n": 0}
    W, L = r[r > 0], r[r <= 0]
    ys = pd.Series(r).groupby(y).mean()
    h1 = y <= 2021
    half = lambda m: round(float(r[m].mean()), 2) if m.sum() >= 30 else None  # noqa: E731
    return {"n": int(len(r)), "exp": round(float(r.mean()), 3), "win": round(float((r > 0).mean() * 100), 1),
            "avgW": round(float(W.mean()), 2) if len(W) else None, "avgL": round(float(L.mean()), 2) if len(L) else None,
            "ge5": round(float((r >= 5).mean() * 100), 2), "ge10": round(float((r >= 10).mean() * 100), 2),
            "big_share": round(float(r[r >= 5].sum() / W.sum() * 100), 1) if W.sum() > 0 else None,
            "h1": half(h1), "h2": half(~h1), "yrs_pos": f"{int((ys > 0).sum())}/{len(ys)}",
            "worst_yr": round(float(ys.min()), 2), "by_year": {int(k): round(float(v), 2) for k, v in ys.items()}}


def fmt(lab: str, e: dict) -> str:
    if not e.get("n"):
        return f"{lab:44s} n 0"
    h = f"{e['h1'] if e['h1'] is not None else float('nan'):+.2f}/{e['h2'] if e['h2'] is not None else float('nan'):+.2f}"
    return (f"{lab:44s} n {e['n']:6d} exp {e['exp']:+.3f} win {e['win']:4.1f} avgW {e['avgW'] or 0:5.1f} "
            f"avgL {e['avgL'] or 0:+.2f} 5R+ {e['ge5']:4.1f}% 10R+ {e['ge10']:4.1f}% big {e['big_share'] or 0:3.0f}% "
            f"h {h} yrs+ {e['yrs_pos']} worst {e['worst_yr']:+.2f}")


# ── Build ──────────────────────────────────────────────────────────────────
def prefetch(cache: Path, syms: list[str], rng: str) -> None:
    th = Throttle()
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda s: fetch_one(s, rng=rng, cache_dir=cache, throttle=th), syms))


def build(cache: Path, rng: str = "10y", do_prefetch: bool = False) -> None:
    b = load_baskets()
    ind = b["industry"]
    syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
    if do_prefetch:
        prefetch(cache, syms + ["SPY", "QQQ"], rng)
    F = load_bars(cache, syms, rng)
    C, V = F["close"], F["volume"]
    mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
    mem = {g: c for g, c in mem.items() if len(c) >= aps.MIN_GROUP_NAMES}
    mem_of = {s: g for g, ss in mem.items() for s in ss}

    def bench(sym):
        return ohlc_from_chart(fetch_one(sym, rng=rng, cache_dir=cache) or {}).reindex(C.index).ffill()

    spy, qqq = bench("SPY"), bench("QQQ")
    sel = aps.proxy_selection(aps.basket_returns(C, mem))
    S, A = aps.build_sets(F, mem_of, sel, spy["close"])
    gate = S["base"]
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * V).rolling(20, min_periods=20).mean() / 1e6
    tt = trend_template(C)
    rs = tt["rs"]
    pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).fillna(False).astype(bool)
    sbpre = sb_prefilter(C, V).fillna(False).astype(bool)
    MA = {n: mom_avg(C, n) for n in HORIZONS}
    MR = {n: mom_raw(C, n) for n in (10, 20, 40, 120)}
    top = aps.top_n_per_row
    L: dict[str, pd.DataFrame] = {"base": gate}
    for N in LIST_NS:
        L[f"rs{N}"] = top(rs, pre, N) & gate
        for n in HORIZONS:
            L[f"sb{n}_{N}"] = top(MA[n], pre, N) & gate
        L[f"sbshort_{N}"] = L[f"sb10_{N}"] | L[f"sb20_{N}"] | L[f"sb40_{N}"]
    for n in (10, 20, 40, 120):
        L[f"sbraw{n}_20"] = top(MR[n], pre, 20) & gate
        L[f"sbpure{n}_20"] = top(MA[n], sbpre, 20) & gate
        L[f"sbpure{n}_50"] = top(MA[n], sbpre, 50) & gate
    L["rs20_live"] = top(rs.shift(1), pre.shift(1, fill_value=False).astype(bool), 20) & gate
    # control for sbpure*: RS ranked inside Stockbee's own pre-filter, then gated (review of #616)
    L["rspure_20"] = top(rs, sbpre, 20) & gate
    # Equal-size lists: rank INSIDE pre & gate, so every list has exactly N names a day (the lists
    # above shrink by different amounts when the gate drops extended names). g_mix = OUR composite
    # (not in the video): mean cross-sectional percentile of mom_avg 30/40/60; g_rsmix = mean of the
    # RS rating's and mom_avg_40's percentiles.
    pg = (pre & gate).astype(bool)
    pct = lambda X: X.where(pg).rank(axis=1, pct=True)  # noqa: E731
    mix = (pct(MA[30]) + pct(MA[40]) + pct(MA[60])) / 3
    rsmix = (pct(rs) + pct(MA[40])) / 2
    for N in GATED_NS:
        L[f"g_rs{N}"] = top(rs, pg, N)
        for n in HORIZONS:
            L[f"g_sb{n}_{N}"] = top(MA[n], pg, N)
        for n in (20, 40, 120):
            L[f"g_raw{n}_{N}"] = top(MR[n], pg, N)
        L[f"g_mix_{N}"] = top(mix, pg, N)
        L[f"g_rsmix_{N}"] = top(rsmix, pg, N)
    # the same list one session old (if the app read yesterday's ranking)
    L["g_sb40_20_lag1"] = top(MA[40].shift(1), pg.shift(1, fill_value=False).astype(bool), 20) & gate
    L["g_rs20_lag1"] = top(rs.shift(1), pg.shift(1, fill_value=False).astype(bool), 20) & gate
    rng_ = np.random.default_rng(SEED)
    noise = pd.DataFrame(rng_.random(gate.shape), index=gate.index, columns=gate.columns)
    L["rand20"] = top(noise, gate, 20)
    L = {k: v.fillna(False).astype(bool) for k, v in L.items()}
    # cross-sectional ranks inside pre, for features
    rank_rs = rs.where(pre).rank(axis=1, ascending=False, method="first")
    rank_sb = {n: MA[n].where(pre).rank(axis=1, ascending=False, method="first") for n in HORIZONS}
    pre_lag = pre.shift(1, fill_value=False).astype(bool)
    rank_lag = {"rank_rs_lag1": rs.shift(1).where(pre_lag).rank(axis=1, ascending=False, method="first"),
                "rank_sb40_lag1": MA[40].shift(1).where(pre_lag).rank(axis=1, ascending=False, method="first")}
    adr = ((F["high"] - F["low"]) / C).rolling(20, min_periods=20).mean() * 100
    H, Lo = F["high"], F["low"]
    range5 = (H.rolling(5).max() - Lo.rolling(5).min()) / C
    ret1 = C / C.shift(1) - 1
    G.update(sbpre=sbpre, F=F, C=C, A=A, L={k: v.to_numpy() for k, v in L.items()}, Lframes=L, cols=list(C.columns),
             E9=C.ewm(span=9, adjust=False, min_periods=9).mean(), E10=C.ewm(span=10, adjust=False, min_periods=10).mean(),
             E21=C.ewm(span=21, adjust=False, min_periods=21).mean(), S50=s50, rs=rs, MA=MA, MR=MR,
             rank_rs=rank_rs, rank_sb=rank_sb, rank_lag=rank_lag, adr=adr, range5=range5, ret1=ret1, dv=dv, h52=tt["h52"], met=tt["met"],
             mkt=market_states(spy, qqq), mem_of=mem_of, pre=pre,
             flags={"buyout_pin": (MA[20] >= BUYOUT_MIN_MOM20) & (range5 < BUYOUT_MAX_RANGE5),
                    "one_day_spike": ((MR[10] / MA[10]) >= SPIKE_MIN_RATIO) & (ret1 >= SPIKE_MIN_RET)})


def work(sym: str) -> list[dict]:
    """All entry triggers of one symbol whose prior close is in at least one list."""
    F, C, A, Lm, cols = G["F"], G["C"], G["A"], G["L"], G["cols"]
    ci = cols.index(sym)
    anyl = np.zeros(len(C), bool)
    for k, v in Lm.items():
        if k != "base":
            anyl |= v[:, ci]
    if not anyl.any():
        return []
    o, h, l, c = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close"))
    a = A[sym].to_numpy()
    e9, e10, e21, s50 = (G[k][sym].to_numpy() for k in ("E9", "E10", "E21", "S50"))
    nb = {"s50": next_below(c, s50), "e21": next_below(c, e21)}
    ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
    trig = {}
    with np.errstate(invalid="ignore"):
        m = (h > ph) & ~np.isnan(ph) & ~np.isnan(o); idx = np.nonzero(m)[0]
        trig["pdh"] = (idx, np.maximum(o[idx], ph[idx]), pl[idx])
        for name, lev in (("uar_pdl", pl), ("uar_ema9", np.r_[np.nan, e9[:-1]]), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev); idx = np.nonzero(m)[0]
            trig[name] = (idx, c[idx], l[idx])
    feat = {"rs": G["rs"][sym].to_numpy(), "rank_rs": G["rank_rs"][sym].to_numpy(),
            "range5": G["range5"][sym].to_numpy(), "ret1": G["ret1"][sym].to_numpy(), "dv": G["dv"][sym].to_numpy(),
            "h52": G["h52"][sym].to_numpy(), "tt_met": G["met"][sym].to_numpy()}
    for n, M in G["MA"].items():
        feat[f"ma{n}"] = M[sym].to_numpy()
    for n, M in G["MR"].items():
        feat[f"mr{n}"] = M[sym].to_numpy()
    for n, R in G["rank_sb"].items():
        feat[f"rank_sb{n}"] = R[sym].to_numpy()
    for k, R in G["rank_lag"].items():
        feat[k] = R[sym].to_numpy()
    feat["adr"] = G["adr"][sym].to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        feat["ext21_atr"] = (c - e21) / a
        feat["ext9_atr"] = (c - e9) / a
        feat["ext50_atr"] = (c - s50) / a
    out = []
    for setup, (idx, ent, stp) in trig.items():
        for j, en, sp in zip(idx, ent, stp):
            p = j - 1
            if j < aps.WARMUP or p < 5 or not anyl[p] or not (a[p] > 0):
                continue
            slip = SLIPPAGE_ATR * a[p]; risk = en + slip - sp
            if not (risk > 0):
                continue
            row = {"sym": sym, "j": int(j), "setup": setup, "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
                   "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5])}
            for ex in ("s50", "e21"):
                px, k = exit_trade(j, en, sp, o, l, c, nb[ex], check_entry_day=(setup == "pdh"))
                row[f"r_{ex}"] = (px - slip - (en + slip)) / risk if not np.isnan(px) else np.nan
                row[f"hold_{ex}"] = int(k - j)
                nbj = nb[ex][j + 1] if j + 1 < len(c) else len(c)
                row[f"why_{ex}"] = "stop" if px <= sp else ("ma_close" if k == nbj else "max_hold")
            row["move_atr"] = row["r_s50"] * risk / a[p] if np.isfinite(row["r_s50"]) else np.nan
            for k, v in feat.items():
                row[k] = v[p]
            for k, v in Lm.items():
                row[f"in_{k}"] = bool(v[p, ci])
            out.append(row)
    return out


def trade_table(procs: int = 4) -> pd.DataFrame:
    Lm, cols = G["L"], G["cols"]
    anyl = np.zeros(Lm["base"].shape, bool)
    for k, v in Lm.items():
        if k != "base":
            anyl |= v
    todo = [s for i, s in enumerate(cols) if anyl[:, i].any()]
    print("symbols with a list day", len(todo), flush=True)
    with Pool(procs) as pool:
        res = [r for part in pool.imap_unordered(work, todo, chunksize=8) for r in part]
    T = pd.DataFrame(res)
    T["date"] = G["C"].index[T["j"].to_numpy()]
    T["year"] = T["date"].dt.year
    pj = T["j"].to_numpy() - 1
    for k, v in G["mkt"].items():
        T[f"t_{k}"] = v[pj]
    return T


# ── Report ─────────────────────────────────────────────────────────────────
def uar_trades(T: pd.DataFrame, cond: bool = True) -> pd.DataFrame:
    """Any-U&R trades, one per (stock, day); cond = ledger stock condition + stop cap."""
    d = T[T["setup"].isin(UAR)]
    if cond:
        d = d[d["e9_up"] & d["e21_up"] & (d["stop_atr"] <= STOP_CAP_ATR)]
    return d.sort_values(["sym", "j", "setup"]).drop_duplicates(["sym", "j"])


def report(T: pd.DataFrame, lists: list[str]) -> dict:
    out: dict = {}
    U = uar_trades(T)
    yrs = U["year"].to_numpy()
    for mk in ("all", "both", "my_up", "up_or_ftd"):
        m = np.ones(len(U), bool) if mk == "all" else U[f"t_{mk}"].to_numpy()
        out[f"uar_{mk}"] = {}
        for k in lists:
            sel = U[f"in_{k}"].to_numpy() & m
            out[f"uar_{mk}"][k] = ev(U["r_s50"].to_numpy()[sel], yrs[sel])
    out["uar_all_e21"] = {k: ev(U["r_e21"].to_numpy()[U[f"in_{k}"].to_numpy()], yrs[U[f"in_{k}"].to_numpy()]) for k in lists}
    # every trigger, no stock condition (ledger row 32 shape), close < SMA50
    out["every_trigger_all"] = {k: ev(T["r_s50"].to_numpy()[T[f"in_{k}"].to_numpy()], T["year"].to_numpy()[T[f"in_{k}"].to_numpy()])
                                for k in lists}
    # by setup, ledger condition, any market
    out["by_setup"] = {}
    D = T[T["e9_up"] & T["e21_up"] & (T["stop_atr"] <= STOP_CAP_ATR)]
    for s, g in D.groupby("setup"):
        out["by_setup"][s] = {k: ev(g["r_s50"].to_numpy()[g[f"in_{k}"].to_numpy()], g["year"].to_numpy()[g[f"in_{k}"].to_numpy()])
                              for k in ("base", "rs20", "sb10_20", "sb20_20", "sb40_20", "sb120_20", "sbshort_20")}
    return out


def overlap(Lf: dict[str, pd.DataFrame], start: int) -> dict:
    """Per list: median names a day after the gate and the share of its name-days also in rs20 / rs50."""
    rs20, rs50 = Lf["rs20"].iloc[start:], Lf["rs50"].iloc[start:]
    out = {}
    for k, v in Lf.items():
        v = v.iloc[start:]
        tot = v.to_numpy().sum()
        out[k] = {"median_per_day": float(v.sum(axis=1).median()),
                  "in_rs20_pct": round(float((v & rs20).to_numpy().sum() / tot * 100), 1) if tot else None,
                  "in_rs50_pct": round(float((v & rs50).to_numpy().sum() / tot * 100), 1) if tot else None}
    return out


def print_today() -> int:
    """Newest session: Top 20 RS (inside pre, before the gate) with C/SMA_n ranks, gate and the stack."""
    d = G["C"].index[-1]
    rr = G["rank_rs"].loc[d]
    names = rr[rr <= 20].sort_values().index
    gate = G["Lframes"]["base"].loc[d]
    print(f"session {d.date()}: Top 20 RS inside the pre-filter")
    print(f"{'sym':6s} {'RSrank':>6s} {'RS':>3s} {'C/SMA40':>7s} {'rank40':>6s} {'rank30':>6s} {'rank60':>6s} {'gate':>4s} stack")
    for s in names:
        r40 = G["rank_sb"][40].loc[d, s]
        print(f"{s:6s} {rr[s]:6.0f} {G['rs'].loc[d, s]:3.0f} {G['MA'][40].loc[d, s]:7.3f} {r40:6.0f} "
              f"{G['rank_sb'][30].loc[d, s]:6.0f} {G['rank_sb'][60].loc[d, s]:6.0f} {'yes' if gate[s] else 'no':>4s} "
              f"{'STACK' if (r40 <= 20 and gate[s]) else ''}")
    top40 = G["rank_sb"][40].loc[d]
    print("top 20 by C/SMA40 inside the pre-filter:", ", ".join(f"{s}({top40[s]:.0f})" for s in top40[top40 <= 20].sort_values().index))
    return 0


def flag_counts(start: int) -> dict:
    """The handoff's two triage flags on list DAYS (not trades): how often they fire and on what."""
    out = {}
    for f, Fr in G["flags"].items():
        fr = Fr.fillna(False).astype(bool).iloc[start:]
        out[f] = {"universe_days": int(fr.to_numpy().sum())}
        for k in ("sb10_20", "sb20_20", "sb40_20", "sbpure10_20", "sbpure20_20", "rs20"):
            lst = G["Lframes"][k].iloc[start:]
            hit = (fr & lst)
            out[f][k] = {"list_days": int(lst.to_numpy().sum()), "flagged": int(hit.to_numpy().sum()),
                         "examples": [f"{c} {d.date()}" for d, c in hit.stack().loc[lambda x: x].index[:6]]}
        # Stockbee's universe before any of our gates: top 20 by C/SMA20 inside his own pre-filter
        sbp = aps.top_n_per_row(G["MA"][20], G["sbpre"], 20).iloc[start:]
        hit = fr & sbp
        out[f]["sb20_top20_his_filter_only"] = {"list_days": int(sbp.to_numpy().sum()), "flagged": int(hit.to_numpy().sum()),
                                                "examples": [f"{c} {d.date()}" for d, c in hit.stack().loc[lambda x: x].index[:8]]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--range", default="10y")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--trades-in", type=Path)
    ap.add_argument("--prefetch", action="store_true", help="fill the bar cache with 4 threads first")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--today", action="store_true", help="print the newest session's Top 20 RS with C/SMA40 ranks and exit")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    build(args.bars_cache, args.range, args.prefetch)
    if args.today:
        return print_today()
    if args.trades_in:
        T = pd.read_pickle(args.trades_in)
    else:
        T = trade_table(args.procs)
        T.to_pickle(args.out / "momrank_trades.pkl")
    print("trades", len(T), flush=True)
    # "base" is NOT a universe control here: work() only scores trigger days on which the stock is in
    # some list, so base rows are list names only. The control is rand20 (and ledger row 34).
    lists = [k for k in G["L"] if f"in_{k}" in T.columns and k != "base"]
    res = {"span": [str(G["C"].index[aps.WARMUP].date()), str(G["C"].index[-1].date())],
           "names": len(G["cols"]), "overlap": overlap(G["Lframes"], aps.WARMUP), "flags": flag_counts(aps.WARMUP)}
    print(json.dumps(res["flags"], indent=1))
    res.update(report(T, lists))
    (args.out / "momrank_results.json").write_text(json.dumps(res, indent=1, default=str))
    for sec in ("uar_all", "uar_both"):
        print(f"\n== {sec}: any U&R, 9&21 rising, stop <= {STOP_CAP_ATR} ATR, exit close < SMA50")
        for k in lists:
            print(fmt(k, res[sec][k]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
