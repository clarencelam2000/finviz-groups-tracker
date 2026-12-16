"""analyze_radar_tails.py — do the theme-radar scans catch the big runs? (research only)

Follow-up to scripts/analyze_theme_radar.py (THEME-RADAR-TAILS, 2026-12-14). That study scored
each scan by its AVERAGE 10-session basket return. A swing trader is paid by the few big runs,
with losers cut at a stop, so this script asks the two questions that matter for that:

1. Trades (stock level, what the owner would actually buy). Every name a scan points at on day t
   is a trade: entry at the close of t+1 (signal is seen after the close), stop at the low of the
   entry session (STOP_MODE "lod", the main read, unclamped) or ENTRY - STOP_ATR x ATR ("atr"), exit at the stop
   (at the open if the session gaps through it) or the first close below the 21-day EMA, or at
   the close after MAX_HOLD sessions. R = (exit - entry) / (entry - stop) after SLIPPAGE_ATR per
   side (same convention as analyze_r_expectancy.py). Reported: expectancy, the per-date
   expectancy (row-pooling check), win rate, the share of trades at 5R+ and TAIL_R+, and how many
   distinct dates the TAIL_R+ trades came from. Winners are never capped or trimmed.
2. Tail capture (basket level). Every run where a basket outperformed the average basket by
   RUN_MIN_GAIN or more (trough to peak of its relative index) — did the scan fire before
   EARLY_SHARE of the move was done (recall)? And the reverse: what share of the scan's fires
   land early in such a run (precision), against the share of all basket-days that do (lift).

Selections are compared against a single-variable baseline (top-K liquid names by 10-session
return, K = the scan's median names per date) and a random control (K random liquid names).
Everything is split by regime (SPY above its 50-day SMA). Same survivorship caveat as the parent
study: members are today's lists for every past date.

Usage:
    python scripts/analyze_radar_tails.py --bars-cache DIR [--since YYYY-MM-DD] [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402
from theme_breadth import _et_dates  # noqa: E402
from theme_radar import fetch_one, load_baskets, name_flags  # noqa: E402
from analyze_theme_radar import MIN_NAMES, QUIET, WARMUP, basket_returns  # noqa: E402

# ── Trade management (research constants; see module doc) ──────────────────
MAX_HOLD = 60          # sessions; a trade still open then is closed at that close
EXIT_EMA_SPAN = 21     # exit on the first close below this EMA (after the entry session)
ATR_PERIOD = 14        # ATR for slippage and the "atr" stop
SLIPPAGE_ATR = 0.02    # per side, in ATR (matches analyze_r_expectancy.SLIPPAGE_ATR)
STOP_ATR = 1.0         # STOP_MODE "atr": stop = entry - STOP_ATR x ATR
TAIL_R = 10.0          # the tail line (matches search_r_criteria.TAIL_R)
BIG_R = 5.0
TINY_STOP_ATR = 0.25   # stops tighter than this (in ATR) are counted (tiny_pct), never dropped or
                       # floored: a tight stop is a real trade (owner 2026-12-14); R rides on SLIPPAGE_ATR
NEW_WAVE_SESSIONS = 5  # "new wave": a fresh burst day within the last N sessions
RANDOM_SEED = 11
# ── Tail capture ───────────────────────────────────────────────────────────
RUN_MIN_GAIN = 0.25    # a "big run": basket beats the average basket by 25%+ trough to peak
EARLY_SHARE = 0.25     # "caught early": scan fired before 25% of the run was done


# ── Bars ───────────────────────────────────────────────────────────────────
def ohlc_from_chart(payload: dict) -> pd.DataFrame | None:
    """PURE. v8 chart payload → DataFrame[open, high, low, close, volume] by ET session date."""
    try:
        res = payload["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        ts = res["timestamp"]
    except (KeyError, IndexError, TypeError):
        return None
    cols = {}
    for k in ("open", "high", "low", "close", "volume"):
        v = q.get(k)
        if not v or len(v) != len(ts):
            if k == "volume":
                v = [None] * len(ts)
            else:
                return None
        cols[k] = [np.nan if x is None else float(x) for x in v]
    df = pd.DataFrame(cols, index=_et_dates(ts))
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["close", "high", "low"])
    return df if len(df) else None


def atr(H: pd.DataFrame, L: pd.DataFrame, C: pd.DataFrame, n=ATR_PERIOD) -> pd.DataFrame:
    pc = C.shift(1)
    tr = pd.concat([(H - L), (H - pc).abs(), (L - pc).abs()]).groupby(level=0).max()
    return tr.reindex(C.index).rolling(n, min_periods=n).mean()


# ── Trades ─────────────────────────────────────────────────────────────────
def simulate(i: int, o, h, l, c, e21, a, stop_mode="lod", max_hold=MAX_HOLD) -> dict | None:
    """PURE. One trade on arrays of one symbol; signal at index i, entry at the close of i+1.

    Returns {"r", "hold", "tiny", "open"} or None when the bars can't support the trade.
    """
    j = i + 1
    if j >= len(c) or np.isnan(c[j]) or np.isnan(a[j]) or a[j] <= 0:
        return None
    slip = SLIPPAGE_ATR * a[j]
    entry = c[j] + slip
    stop = l[j] if stop_mode == "lod" else c[j] - STOP_ATR * a[j]
    risk = entry - stop
    if not (risk > 0):
        return None
    tiny = (c[j] - stop) < TINY_STOP_ATR * a[j]
    end = min(len(c) - 1, j + max_hold)
    exit_px, k = None, j
    for k in range(j + 1, end + 1):
        if np.isnan(c[k]):
            continue
        if l[k] <= stop:
            exit_px = min(o[k], stop) if not np.isnan(o[k]) else stop
            break
        if not np.isnan(e21[k]) and c[k] < e21[k]:
            exit_px = c[k]
            break
    still_open = exit_px is None
    if still_open:
        if end == j:
            return None
        k = end
        exit_px = c[k]
    return {"r": (exit_px - slip - entry) / risk, "hold": k - j, "tiny": bool(tiny),
            "open": bool(still_open and k < j + max_hold)}


def trade_stats(t: pd.DataFrame, regime: pd.Series | None = None) -> dict:
    """PURE. Trades (columns date, r) → expectancy, per-date expectancy, win%, tail shares."""
    if t.empty:
        return {"trades": 0}
    r = t.r.to_numpy()
    per_date = t.groupby("date").r.mean()
    tail = t[t.r >= TAIL_R]
    out = {"trades": int(len(t)), "dates": int(t.date.nunique()),
           "exp_r": round(float(r.mean()), 3), "exp_r_per_date": round(float(per_date.mean()), 3),
           "median_r": round(float(np.median(r)), 2), "win_pct": round(float((r > 0).mean() * 100), 1),
           "big_pct": round(float((r >= BIG_R).mean() * 100), 2),
           "tail_pct": round(float((r >= TAIL_R).mean() * 100), 2),
           "tail_n": int(len(tail)), "tail_dates": int(tail.date.nunique()),
           "max_r": round(float(r.max()), 1),
           "tiny_pct": round(float(t.tiny.mean() * 100), 1) if "tiny" in t else None}
    if regime is not None:
        up = regime.reindex(t.date).fillna(False).to_numpy().astype(bool)
        for lab, m in (("up", up), ("down", ~up)):
            out[f"{lab}_exp_r"] = round(float(r[m].mean()), 3) if m.any() else None
            out[f"{lab}_trades"] = int(m.sum())
    return out


def selections(flags, cnt, mem_of, liquid, R10, rng) -> dict[str, pd.DataFrame]:
    """Boolean dates x symbols per selection (a stock is picked when its rule fires that day).

    cnt: per-industry counts (dates x industries) for burst/surge/lead; mem_of: sym → industry.
    """
    syms = list(flags["burst"].columns)
    ind_of = pd.Series({s: mem_of.get(s) for s in syms})

    def by_group(G: pd.DataFrame) -> pd.DataFrame:
        cols = {s: (G[ind_of[s]] if ind_of[s] in G.columns else pd.Series(False, index=G.index))
                for s in syms}
        return pd.DataFrame(cols, index=G.index).fillna(False).astype(bool)

    bd = cnt["burst"] >= MIN_NAMES
    prior = bd.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    fresh = bd & ~prior
    wave = fresh.rolling(NEW_WAVE_SESSIONS, min_periods=1).max().fillna(0).astype(bool)
    share = cnt["lead"] / cnt["lead_n"].where(cnt["lead_n"] >= 5) * 100
    above = share >= 50
    slow = above & ~above.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    burst, surge, lead = flags["burst"], flags["surge"], flags["lead"]
    out = {
        "burst names, group burst day": burst & by_group(bd),
        "burst names, group fresh burst": burst & by_group(fresh),
        "burst names, group new wave (5d)": burst & by_group(wave),
        "burst names, group NOT bursting": burst & ~by_group(bd),
        "leading names, group slow trigger": lead & by_group(slow),
        "surge names, group surge 5+": surge & by_group(cnt["surge"] >= 5),
        "surge names, group surge 3+": surge & by_group(cnt["surge"] >= MIN_NAMES),
    }
    k = max(1, int(np.median(out["burst names, group burst day"].sum(axis=1).replace(0, np.nan).dropna())))
    rk = R10.where(liquid).rank(axis=1, ascending=False)
    out[f"baseline: top {k} liquid by 10d return"] = rk <= k
    rnd = pd.DataFrame(rng.random(liquid.shape), index=liquid.index, columns=liquid.columns).where(liquid)
    out[f"control: {k} random liquid names"] = rnd.rank(axis=1) <= k
    return out


def run_trades(sel: pd.DataFrame, arrays: dict, dates, stop_mode: str) -> pd.DataFrame:
    rows = []
    pos = {d: i for i, d in enumerate(arrays["index"])}
    S = sel.loc[sel.index.isin(dates)]
    for sym in S.columns:
        hits = S.index[S[sym].to_numpy()]
        if not len(hits):
            continue
        o, h, l, c, e, a = (arrays[k][sym] for k in ("o", "h", "l", "c", "e21", "atr"))
        for d in hits:
            tr = simulate(pos[d], o, h, l, c, e, a, stop_mode)
            if tr:
                rows.append({"date": d, "sym": sym, **tr})
    return pd.DataFrame(rows, columns=["date", "sym", "r", "hold", "tiny", "open"])


# ── Tail capture ───────────────────────────────────────────────────────────
def big_runs(idx: pd.Series, min_gain=RUN_MIN_GAIN, min_len=5) -> list[tuple]:
    """PURE. Non-overlapping trough→peak runs of a relative index with gain >= min_gain.

    Greedy: take the biggest trough→peak rise, cut that window out, repeat on what is left.
    Returns [(trough_date, peak_date, gain)] sorted by trough date.
    """
    runs, segs = [], [idx.dropna()]
    while segs:
        s = segs.pop()
        if len(s) < min_len:
            continue
        v = s.to_numpy()
        best, bi, bj, lo, lo_i = 0.0, None, None, np.inf, 0
        for j, x in enumerate(v):
            if x <= lo:   # ties: the LAST low starts the run
                lo, lo_i = x, j
            g = x / lo - 1
            if g > best:
                best, bi, bj = g, lo_i, j
        if bi is None or best < min_gain:
            continue
        runs.append((s.index[bi], s.index[bj], round(float(best), 3)))
        segs += [s.iloc[:bi], s.iloc[bj + 1:]]
    return sorted(runs)


def capture(idx: pd.DataFrame, fires: pd.DataFrame, dates) -> dict:
    """Recall: share of big runs the scan fired on early. Precision: share of fires that land
    early in a big run. Lift: precision over the share of all basket-days that do.

    "Early in a run" = from QUIET sessions before the run's trough until the run is EARLY_SHARE
    done. (A run's trough comes BEFORE the burst that marks it, so "a run starts after the fire"
    would score a scan that fires right off the bottom as a miss.)
    """
    caught, n_runs, gains_c, gains_m = 0, 0, [], []
    early = pd.DataFrame(False, index=idx.index, columns=idx.columns)
    F = fires.reindex(index=idx.index, columns=idx.columns).fillna(False).astype(bool)
    lo_d, hi_d = dates[0], dates[-1]
    pos = {d: i for i, d in enumerate(idx.index)}
    for b in idx.columns:
        s = idx[b]
        for tr, pk, g in big_runs(s):
            if tr < lo_d or tr > hi_d:
                continue
            n_runs += 1
            w = s.loc[tr:pk]
            early_end = w[w >= s[tr] * (1 + g * EARLY_SHARE)].index.min()
            a, z = max(0, pos[tr] - QUIET), pos[early_end]
            early.iloc[a:z + 1, early.columns.get_loc(b)] = True
            hit = bool(F[b].iloc[a:z + 1].any())
            caught += hit
            (gains_c if hit else gains_m).append(g)
    Fd, Ed = F.loc[dates].to_numpy(), early.loc[dates].to_numpy()
    valid = idx.loc[dates].notna().to_numpy()
    n_f = int(Fd.sum())
    prec = float(Ed[Fd].mean()) if n_f else np.nan
    base = float(Ed[valid].mean())
    return {"runs": n_runs, "caught_early": caught,
            "recall_pct": round(caught / n_runs * 100, 1) if n_runs else None,
            "median_gain_caught": round(float(np.median(gains_c)) * 100, 1) if gains_c else None,
            "median_gain_missed": round(float(np.median(gains_m)) * 100, 1) if gains_m else None,
            "fires": n_f, "fires_per_session": round(n_f / len(dates), 2),
            "precision_pct": round(prec * 100, 1) if n_f else None,
            "base_rate_pct": round(base * 100, 1),
            "lift": round(prec / base, 2) if n_f and base else None}


def basket_fires(cnt, R) -> dict[str, pd.DataFrame]:
    bd = cnt["burst"] >= MIN_NAMES
    fresh = bd & ~bd.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    share = cnt["lead"] / cnt["lead_n"].where(cnt["lead_n"] >= 5) * 100
    above = share >= 50
    slow = above & ~above.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    trail = np.log1p(R).rolling(10).sum().rank(axis=1, ascending=False) <= 5
    return {"burst day": bd, "fresh burst": fresh, "slow trigger": slow,
            "surge 3+": cnt["surge"] >= MIN_NAMES, "surge 5+": cnt["surge"] >= 5,
            "bonde 3+": cnt["bonde"] >= MIN_NAMES, "baseline: top 5 by 10d return": trail}


def picks_trades(sym_dates: pd.DataFrame, arrays: dict, flags, cnt, stop_mode: str) -> pd.DataFrame:
    """Our picks as trades (same management), tagged with their industry's radar state that day.

    sym_dates: columns date, sym, group. Tags: g_burst / g_fresh_wave (fresh burst day in the
    last NEW_WAVE_SESSIONS) / g_surge, and the stock's own burst/surge flags.
    """
    bd = cnt["burst"] >= MIN_NAMES
    fresh = bd & ~bd.shift(1).rolling(QUIET, min_periods=1).max().fillna(0).astype(bool)
    wave = fresh.rolling(NEW_WAVE_SESSIONS, min_periods=1).max().fillna(0).astype(bool)
    pos = {d: i for i, d in enumerate(arrays["index"])}
    rows = []
    for d, sym, g in zip(sym_dates.date, sym_dates.sym, sym_dates.group):
        if sym not in arrays["c"] or d not in pos or g not in cnt["burst"].columns:
            continue
        o, h, l, c, e, a = (arrays[k][sym] for k in ("o", "h", "l", "c", "e21", "atr"))
        tr = simulate(pos[d], o, h, l, c, e, a, stop_mode)
        if not tr:
            continue
        rows.append({"date": d, "sym": sym, **tr,
                     "g_burst": bool(bd.at[d, g]), "g_wave": bool(wave.at[d, g]),
                     "g_surge": int(cnt["surge"].at[d, g]),
                     "s_burst": bool(flags["burst"].at[d, sym]) if sym in flags["burst"] else False})
    return pd.DataFrame(rows)


def picks_buckets(t: pd.DataFrame) -> dict:
    if t.empty:
        return {}
    return {"all picks": t, "group new wave (5d)": t[t.g_wave],
            "group NOT in a new wave": t[~t.g_wave],
            "group burst day": t[t.g_burst], "group no burst day": t[~t.g_burst],
            "group surge 3+": t[t.g_surge >= MIN_NAMES], "group surge 5+": t[t.g_surge >= 5],
            "stock's own burst": t[t.s_burst]}


# ── Main ───────────────────────────────────────────────────────────────────
def load(cache: Path, syms: list[str]):
    bars = {}
    for s in syms:
        p = fetch_one(s, cache_dir=cache)
        b = ohlc_from_chart(p) if p else None
        if b is not None:
            bars[s] = b
    idx = sorted(set().union(*(b.index for b in bars.values())))
    F = {k: pd.DataFrame({s: b[k] for s, b in bars.items()}).reindex(idx) for k in
         ("open", "high", "low", "close", "volume")}
    return F


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, required=True)
    ap.add_argument("--since", default=None)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--picks", action="store_true", help="also score our picks history as trades")
    args = ap.parse_args(argv)

    baskets = load_baskets()
    syms = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v} | {"SPY"})
    picks = None
    if args.picks:
        import picks_store
        picks = picks_store.load_history_df(Path(__file__).resolve().parent.parent / "data/picks/history",
                                            usecols=["date", "ticker", "group"])
        picks = picks.drop_duplicates(["date", "ticker"])
        picks["sym"] = picks.ticker.map(yahoo_symbol)
        picks["date"] = pd.to_datetime(picks.date)
        syms = sorted(set(syms) | set(picks.sym))
    F = load(args.bars_cache, syms)
    spy = F["close"].pop("SPY")
    for k in ("open", "high", "low", "volume"):
        F[k] = F[k].drop(columns="SPY")
    C, V = F["close"], F["volume"]
    regime = spy > spy.rolling(50).mean()
    flags = name_flags(C, V)
    e21 = C.ewm(span=EXIT_EMA_SPAN, adjust=False, min_periods=EXIT_EMA_SPAN).mean()
    A = atr(F["high"], F["low"], C)
    dates = C.index[WARMUP:-1]
    if args.since:
        dates = dates[dates >= pd.Timestamp(args.since)]
    arrays = {"index": C.index, "o": {s: F["open"][s].to_numpy() for s in C.columns},
              "h": {s: F["high"][s].to_numpy() for s in C.columns},
              "l": {s: F["low"][s].to_numpy() for s in C.columns},
              "c": {s: C[s].to_numpy() for s in C.columns},
              "e21": {s: e21[s].to_numpy() for s in C.columns},
              "atr": {s: A[s].to_numpy() for s in C.columns}}

    ind = baskets["industry"]
    mem = {b: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for b, v in ind.items()}
    mem = {b: c for b, c in mem.items() if len(c) >= MIN_NAMES}
    mem_of = {s: b for b, cs in mem.items() for s in cs}
    cnt = {k: pd.DataFrame({b: flags[k][c].sum(axis=1) for b, c in mem.items()})
           for k in ("burst", "surge", "lead", "lead_ok", "bonde")}
    cnt["lead_n"] = cnt.pop("lead_ok")
    liquid = flags["_dv"] >= 100
    R10 = flags["_r10"]
    sels = selections(flags, cnt, mem_of, liquid, R10, np.random.default_rng(RANDOM_SEED))

    out = {"span": [str(dates[0].date()), str(dates[-1].date())], "trades": {}, "capture": {}}
    for mode in ("lod", "atr"):
        out["trades"][mode] = {}
        for name, sel in sels.items():
            t = run_trades(sel, arrays, dates, mode)
            out["trades"][mode][name] = trade_stats(t, regime)
    for btype, members in baskets.items():
        m = {b: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for b, v in members.items()}
        m = {b: c for b, c in m.items() if len(c) >= MIN_NAMES}
        bc = {k: pd.DataFrame({b: flags[k][c].sum(axis=1) for b, c in m.items()})
              for k in ("burst", "surge", "lead", "lead_ok", "bonde")}
        bc["lead_n"] = bc.pop("lead_ok")
        R = basket_returns(C, m).iloc[1:]
        Lr = np.log1p(R.fillna(0))
        rel = np.exp(Lr.sub(Lr.mean(axis=1), axis=0).cumsum())
        out["capture"][btype] = {k: capture(rel, f.reindex(rel.index), dates)
                                 for k, f in basket_fires(bc, R).items()}

    if picks is not None:
        out["picks"] = {}
        for mode in ("atr", "lod"):
            t = picks_trades(picks, arrays, flags, cnt, mode)
            out["picks"][mode] = {k: trade_stats(v, regime) for k, v in picks_buckets(t).items()}
            print(f"\n== our picks as trades, stop {mode}")
            for k, r in out["picks"][mode].items():
                print(f"  {k:30s} {json.dumps(r)}")

    if args.json:
        args.json.write_text(json.dumps(out, indent=1, default=str))
    print(f"span {out['span']}")
    for mode, res in out["trades"].items():
        print(f"\n== trades, stop {mode}, exit close < {EXIT_EMA_SPAN}EMA or {MAX_HOLD} sessions")
        for k, r in res.items():
            print(f"  {k:42s} {json.dumps(r)}")
    for btype, res in out["capture"].items():
        print(f"\n== tail capture, {btype} (runs >= {RUN_MIN_GAIN:.0%} vs average basket)")
        for k, r in res.items():
            print(f"  {k:32s} {json.dumps(r)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
