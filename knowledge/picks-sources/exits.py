"""Owner round 2026-12-17: entries (U&R prior low / 9EMA / 21EMA ...) x exits (owner trim+BE+9EMA,
engine variants, MA closes) x stop caps (ATR, % of price) x market tape, on RS sets over 10 years.
Writes exits_trades.pkl (one row per trigger, R per exit variant) for cutting."""
import sys, math, itertools
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
import analyze_picks_sources as aps
from analyze_radar_stages import load_bars, SLIPPAGE_ATR, MAX_HOLD
from theme_radar import fetch_one, load_baskets, trend_template
from analyze_radar_tails import ohlc_from_chart
from price_history import yahoo_symbol

OUT = Path("/tmp/claude-0/s/157379002292/scratchpad"); CACHE = OUT / "bars10y"
b = load_baskets(); ind = b["industry"]
syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
F = load_bars(CACHE, syms, "10y"); C = F["close"]
mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
mem = {g: c for g, c in mem.items() if len(c) >= aps.MIN_GROUP_NAMES}
mem_of = {s: g for g, ss in mem.items() for s in ss}


def bench(sym):
    return ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=CACHE) or {}).reindex(C.index).ffill()


SPY, QQQ = bench("SPY"), bench("QQQ")
sel = aps.proxy_selection(aps.basket_returns(C, mem))
S, A = aps.build_sets(F, mem_of, sel, SPY["close"])
gate = S["base"]
s50 = C.rolling(50, min_periods=50).mean()
dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
tt = trend_template(C)
pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False).astype(bool)
rs_lag = tt["rs"].shift(1)
SETS = {"top20": (aps.top_n_per_row(rs_lag, pre, 20) & gate), "top50": (aps.top_n_per_row(rs_lag, pre, 50) & gate),
        "rsnh": S["rsl"], "rsnhbp": S["rsl_before_price"]}
rng = np.random.default_rng(7)
SETS["base3pct"] = gate & pd.DataFrame(rng.random(gate.shape) < 0.03, index=gate.index, columns=gate.columns)
SETS = {k: v.fillna(False).astype(bool).to_numpy() for k, v in SETS.items()}
S20 = C.rolling(20, min_periods=20).mean(); S50 = s50
E9 = C.ewm(span=9, adjust=False, min_periods=9).mean(); E10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
E21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
cols = list(C.columns)

# ── exit variants ──────────────────────────────────────────────────────────
# owner: before the trim exit on `pre` line close (None = stop only), trim `pct` at +k R (high),
# then stop to breakeven, sell the rest on the first close below `post` line.
OWNER = {f"own_{k}R_{int(p*100)}_{pre or 'stop'}_{post}": dict(k=k, pct=p, pre=pre, post=post)
         for k, p, pre, post in itertools.product((3, 4, 5), (0.1, 0.2), (None, "s50", "e21", "e9"), ("e9", "e21", "s50"))}
SIMPLE = {"close_e9": dict(k=None, pre="e9"), "close_e21": dict(k=None, pre="e21"), "close_s50": dict(k=None, pre="s50"),
          "be1R_close_e9": dict(k=None, pre="e9", be=1.0), "be1R_close_e21": dict(k=None, pre="e21", be=1.0)}
ENG = {"engine": {}, "eng_no20": dict(two=False, trail20=False), "eng_no_two": dict(two=False),
       "eng_no_trail20": dict(trail20=False), "eng_no_be": dict(be=0), "eng_no20_no_be": dict(two=False, trail20=False, be=0)}


def owner_exit(j, en, sp, o, h, l, c, lines, k=None, pct=0.0, pre=None, post=None, be=None, pdh=False):
    """Returns (avg exit price per unit, hold, reason, trimmed)."""
    n = len(c); risk = en - sp
    if pdh and l[j] <= sp:
        return sp, 0, "stop_entry_day", False
    stop = sp; qty = 1.0; proc = 0.0; trimmed = False
    end = min(n - 1, j + MAX_HOLD)
    for i in range(j + 1, end + 1):
        if l[i] <= stop:
            px = o[i] if o[i] < stop else stop
            return proc + qty * px, i - j, ("breakeven" if trimmed or stop >= en else "stop"), trimmed
        if k is not None and not trimmed:
            tgt = en + k * risk
            if h[i] >= tgt:
                px = o[i] if o[i] > tgt else tgt
                proc += pct * px; qty -= pct; trimmed = True; stop = max(stop, en)
        if be is not None and (h[i] - en) / risk >= be:
            stop = max(stop, en)
        line = post if trimmed else pre
        if line is not None:
            v = lines[line][i]
            if v == v and c[i] < v:
                return proc + qty * c[i], i - j, f"close<{line}", trimmed
    return proc + qty * c[end], end - j, "max_hold", trimmed


def engine_exit(j, fill, stop0, o, h, l, c, s20, s50, a, pdh, be=1.0, two=True, trims=True, sev=True, trail20=True):
    n = len(c); risk = fill - stop0
    if pdh and l[j] <= stop0:
        return stop0, 0, "stop_entry_day", False
    cur = floor = stop0; basis = "20ma"; caution = 0; top = 0; qty = 1.0; proceeds = 0.0; end = min(n - 1, j + MAX_HOLD)
    for k in range(j + 1, end + 1):
        if l[k] <= cur:
            px = o[k] if o[k] < cur else cur
            why = "stop" if cur <= stop0 else ("breakeven" if cur <= fill * 1.0000001 else ("trail_20sma" if basis == "20ma" else "trail_50sma"))
            return proceeds + qty * px, k - j, why, top > 0
        if s50[k] == s50[k] and c[k] < s50[k]:
            return proceeds + qty * c[k], k - j, "close<s50", top > 0
        if sev and a[k] == a[k] and a[k] > 0 and (c[k - 1] - c[k]) / a[k] >= 3:
            return proceeds + qty * c[k], k - j, "3atr_drop", top > 0
        if two and s20[k] == s20[k]:
            if c[k] < s20[k]:
                caution += 1
                if caution >= 2:
                    return proceeds + qty * c[k], k - j, "two_closes<s20", top > 0
            else:
                caution = 0
        if be and (h[k] - fill) / risk >= be:
            floor = max(floor, fill)
        if trail20:
            want = "50ma" if (s50[k] == s50[k] and s50[k] > fill) else "20ma"
            trail = s50[k] if want == "50ma" else s20[k]
        else:
            want = "50ma"; trail = s50[k] if (s50[k] == s50[k] and s50[k] > fill) else float("nan")
        if trail == trail:
            if want != basis:
                cur, basis = max(floor, trail), want
            else:
                cur = max(cur, trail, floor)
        else:
            cur = max(cur, floor)
        if trims and s50[k] == s50[k] and a[k] == a[k] and a[k] > 0:
            ext = (c[k] - s50[k]) / a[k]
            for m in range(7, int(math.floor(ext)) + 1):
                if m > top:
                    piece = qty * 0.1; qty -= piece; proceeds += piece * c[k]; top = m
    return proceeds + qty * c[end], end - j, "max_hold", top > 0


SETN = list(SETS)


def work(sym):
    ci = cols.index(sym)
    o, h, l, c = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close"))
    a = A[sym].to_numpy(); s20, s50v = S20[sym].to_numpy(), S50[sym].to_numpy()
    e9, e10, e21 = E9[sym].to_numpy(), E10[sym].to_numpy(), E21[sym].to_numpy()
    lines = {"e9": e9, "e21": e21, "s50": s50v}
    mem_sets = {k: v[:, ci] for k, v in SETS.items()}
    anyset = np.zeros(len(c), bool)
    for v in mem_sets.values():
        anyset |= v
    if not anyset.any():
        return []
    ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]
    trig = {}
    with np.errstate(invalid="ignore"):
        m = (h > ph) & ~np.isnan(ph) & ~np.isnan(o); idx = np.nonzero(m)[0]
        trig["pdh"] = (idx, np.maximum(o[idx], ph[idx]), pl[idx])
        for name, lev in (("uar_pdl", pl), ("uar_ema9", np.r_[np.nan, e9[:-1]]), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50v[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev); idx = np.nonzero(m)[0]
            trig[name] = (idx, c[idx], l[idx])
    out = []
    for setup, (idx, ent, stp) in trig.items():
        for j, en, sp in zip(idx, ent, stp):
            p = j - 1
            if j < aps.WARMUP or p < 5 or not anyset[p] or not (a[p] > 0):
                continue
            slip = SLIPPAGE_ATR * a[p]; risk = en + slip - sp
            if not (risk > 0):
                continue
            row = {"sym": sym, "j": int(j), "setup": setup, "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
                   "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]),
                   **{f"in_{k}": bool(v[p]) for k, v in mem_sets.items()}}
            pdh = setup == "pdh"
            full = row["in_top20"] or row["in_top50"]
            for name, kw in {**SIMPLE, **(OWNER if full else {})}.items():
                px, hold, why, tr = owner_exit(j, en, sp, o, h, l, c, lines, pdh=pdh, **kw)
                row[f"r_{name}"] = (px - slip - (en + slip)) / risk
                if name in ("close_s50", "own_3R_20_stop_e9", "own_3R_20_s50_e9", "own_3R_10_s50_e9", "own_5R_20_s50_e9"):
                    row[f"h_{name}"] = hold; row[f"w_{name}"] = why
            for name, kw in ENG.items():
                px, hold, why, tr = engine_exit(j, en, sp, o, h, l, c, s20, s50v, a, pdh, **kw)
                row[f"r_{name}"] = (px - slip - (en + slip)) / risk
                row[f"h_{name}"] = hold; row[f"w_{name}"] = why
            out.append(row)
    return out


if __name__ == "__main__":
    todo = [s for s in cols if SETS["top20"][:, cols.index(s)].any() or SETS["top50"][:, cols.index(s)].any()
            or SETS["rsnh"][:, cols.index(s)].any() or SETS["rsnhbp"][:, cols.index(s)].any() or SETS["base3pct"][:, cols.index(s)].any()]
    print("symbols", len(todo), flush=True)
    with Pool(4) as pool:
        res = [r for part in pool.imap_unordered(work, todo, chunksize=10) for r in part]
    T = pd.DataFrame(res)
    T["date"] = C.index[T["j"].to_numpy()]
    T.to_pickle(OUT / "exits_trades.pkl")
    print("trades", len(T), flush=True)
