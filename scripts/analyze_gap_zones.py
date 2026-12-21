"""Gap-zone study (DRENDEL-GAPS, 2026-12-18): are Drendel's unfilled gaps worth trading?

Research only. Gap rules: scripts/drendel_gaps.py, rewritten 2026-12-18 to the owner's spec
(DRENDEL-SPEC, Nick Drendel's "Mastering Unfilled Gaps"): only daily closes shrink or close a gap.
`--model wick` reruns the first version (intraday fills, the TradingView-text port) for comparison.
Question: does a gap zone give a better ENTRY or context than the setups in
knowledge/setup-ledger.md, on the same lists, markets and exits; and does every idea in the two
spec files (pattern tags, regime, base-gap decay, stacking, fast fill, $ volume) show up at all?

Universe and lists = the setup ledger's (knowledge/picks-sources/exits.py): ~2,300 radar-universe
stocks, 10 years of Yahoo daily bars; gate = analyze_picks_sources.build_sets "base"; Top N RS =
N highest radar RS ratings from the session before the prior close (= the live top_rs bucket for
N = 20). Control = a random 3% of gated stock-days (seed 7), same as the ledger's base3pct row.

Entries (bought at the trigger day's close, stop = that day's low unless named; slippage
SLIPPAGE_ATR (0.02 ATR) per side):
  gap_day / gap_day_bot  the up-gap day; stop = day low / the zone bottom (prior close).
  sg_test     low into an up-gap zone alive at the prior close, close at/above its top.
  sg_inside   low into the zone, close inside it (shrinks the zone).
  sg_ur       low under the zone bottom, close back inside the zone.
  sg_ur_above low under the zone bottom, close back above the zone.
  uar_*       the ledger's U&R entries (prior low, 9EMA, 21EMA, 50SMA); each U&R day gets a gap
              class (gcls: ur_above/ur/test/inside/lost/near/none, same rule as the live
              drendel_gaps.gap_context), earlier tests (gtests), res_atr (ATRs up to the nearest
              unfilled down-gap zone), gap counts and the gap-day pattern tags.
Exits: close < 50SMA (ledger default), close < 21EMA, and 21EMA until +5R then 50SMA (ledger row 76).
Stop at the entry-day low (filled at the open on a gap through). Max hold MAX_HOLD (120).
Markets (decided at the prior close, copied from knowledge/picks-sources/tune.py): `both` = my_up AND
(SPY or QQQ uptrend or FTD window); definitions in knowledge/setup-ledger.md § Definitions.
Look-ahead: gap zones at bar j use only bars < j (zone state at the prior close); the trigger bar's
own low/close decide the entry, as in every ledger entry.

Rerun:
  python3 knowledge/picks-sources/fetch10y.py <CACHE>               # ~8 min, 2,308 symbols, cached
  python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR> --model close  # ~90 s, 4 cores
  python3 scripts/analyze_gap_zones.py report --out <DIR> > <DIR>/report.txt
Check figure: section E, top30 market=both, class test = n 751, R +1.13 (halves +1.23/+1.05).
`--model wick`: same cell n 532, +1.21; sg_test n 656, +1.02 (= the first version's gz_hold).
Findings and definitions: knowledge/gap-zones-study-2026-12.md.
Survivorship: today's radar member lists, as in every ledger row.
"""

from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import drendel_gaps as dg  # noqa: E402

GAP_NEAR_ATR = dg.GAP_NEAR_ATR  # confluence: U&R low within this many ATR (0.25) of an unfilled up-gap zone
SWITCH_R = 5.0           # e21->s50 exit: trail the 21EMA until the high reaches this many R
CONTROL_SHARE = 0.03     # random share of gated stock-days used as the control list (ledger base3pct)
TOPN = (20, 30, 50)
MAX_HOLD = 120
SLIPPAGE_ATR = 0.02
EXITS = ("s50", "e21", "sw")
NOISE_SHUFFLES = 500     # section G: random same-size subsets drawn for the noise band

# ── market tape (copy of knowledge/picks-sources/tune.py; constants must match) ──
FTD_DD, FTD_MIN_DAY, FTD_UP_PCT, FTD_WINDOW = 0.08, 4, 1.25, 40


def own_up(c):
    e21 = c.ewm(span=21, adjust=False).mean(); s50 = c.rolling(50).mean()
    return (c > e21) & (e21 > e21.shift(5)) & (e21 > s50) & (s50 > s50.shift(5))


def ftd(c, v):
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


def rebound(c):
    e21 = c.ewm(span=21, adjust=False).mean()
    dd = c / c.rolling(252, min_periods=60).max() - 1
    return (dd.rolling(60).min() <= -0.08) & (c > e21) & (e21 > e21.shift(5))


# ── pure trade helpers (tested in tests/test_drendel_gaps.py) ──
def manage(j, en, sp, o, h, l, c, e21, s50, mode, max_hold=MAX_HOLD):
    """Exit price and hold for a long bought at c[j] with stop sp. mode: 's50' / 'e21' = sell at
    the first close below that line; 'sw' = 21EMA until the high reaches SWITCH_R R, then 50SMA."""
    n = len(c); risk = en - sp; switched = False
    end = min(n - 1, j + max_hold)
    for i in range(j + 1, end + 1):
        if l[i] <= sp:
            return (o[i] if o[i] < sp else sp), i - j
        if mode == "sw" and not switched and risk > 0 and h[i] >= en + SWITCH_R * risk:
            switched = True
        line = s50 if mode == "s50" or (mode == "sw" and switched) else e21
        v = line[i]
        if v == v and c[i] < v:
            return c[i], i - j
    return c[end], end - j


def r_of(px, en, sp, slip):
    risk = en + slip - sp
    return (px - slip - (en + slip)) / risk if risk > 0 else np.nan


def touch_events(g, l, c):
    """For an up gap from dg.gap_zones: (j, kind, top_prev, touch_no) for each touch that held
    and closed back above the zone's prior top ('hold'), and the fill bar if it closed back above
    the gap's bottom ('ur'). touch_no counts touches before this one (0 = first)."""
    out = []; top = g["top0"]
    for k, j in enumerate(g["touches"]):
        if c[j] > top:
            out.append((j, "hold", top, k))
        top = l[j]
    f = g["filled"]
    if f is not None and c[f] > g["bottom0"]:
        out.append((f, "ur", top, len(g["touches"])))
    return out


def spec_events(g, l, c):
    """Close model (spec): one event per test bar of an up gap, as (j, kind, top_prev, test_no).
    top_prev = the zone top at the prior close (it only moves on closes inside the zone).
      'ur'     low < the anchor (bottom0) and close >= the anchor: intraday undercut, gap kept
               (the secondary spec's undercut & reclaim; 'ur_above' when the close is also
               >= top_prev)
      'test'   low inside the zone, close >= top_prev (wick test)
      'inside' low inside the zone, close inside it (the zone shrinks)
    The close bar of the gap (close < anchor) is not an event (no long there)."""
    out, top = [], g["top0"]
    for k, j in enumerate(g["touches"]):
        if l[j] < g["bottom0"]:
            kind = "ur_above" if c[j] >= top else "ur"
        elif c[j] >= top:
            kind = "test"
        else:
            kind = "inside"
        out.append((j, kind, top, k))
        if c[j] < top:
            top = c[j]
    return out


# Legacy: use scripts/eval_harness.py:distribution() for new studies
def ev(r, years, dates=None):
    r = np.asarray(r, float); ok = np.isfinite(r); r = r[ok]; y = np.asarray(years)[ok]
    if len(r) == 0:
        return {"n": 0}
    win = r > 0
    ys = pd.Series(r).groupby(y).mean()
    h1 = y <= 2021
    f = lambda m: r[m].mean() if m.sum() >= 20 else np.nan  # noqa: E731
    return {"n": int(len(r)), "exp": r.mean(), "win": win.mean() * 100,
            "avgW": r[win].mean() if win.any() else np.nan, "avgL": r[~win].mean() if (~win).any() else np.nan,
            "ge10": (r >= 10).mean() * 100, "h1": f(h1), "h2": f(~h1),
            "yrs": f"{int((ys > 0).sum())}/{len(ys)}", "worst": ys.min()}


def fmt(e):
    if not e or e.get("n", 0) == 0:
        return "n     0"
    return (f"n {e['n']:6d} R {e['exp']:+.2f} win {e['win']:4.1f} avgW {e['avgW']:5.1f} avgL {e['avgL']:+.2f} "
            f"10R+ {e['ge10']:4.1f}% halves {e['h1']:+.2f}/{e['h2']:+.2f} yrs+ {e['yrs']} worst {e['worst']:+.2f}")


# ── build ──
G = {}

# Pattern tags (spec §5) and filters (secondary spec §2–§3). Our readings; the specs give words only.
WEDGE_LOOKBACK = 20       # wedge pop: EMA20 below its value this many sessions back, or close < 50SMA (downtrend)
WEDGE_HL_RECENT = 5       # higher low: min low of the last 5 sessions > min low of the 25 before
WEDGE_HL_PRIOR = 25
WEDGE_HIGH_BARS = 15      # clears the prior rally high: gap-day close > max high of the prior 15 sessions
SHAKEOUT_DROP_ATR = 2.0   # shakeout: a close down >= 2 ATR in one session (or 3 ATR over 3) ...
SHAKEOUT_DROP3_ATR = 3.0
SHAKEOUT_WITHIN = 5       # ... within the 5 sessions before the gap, closing at a 20-session low
EARN_VOL_X = 3.0          # earnings/news proxy: gap-day volume >= 3x its 50-day average (no earnings dates)
EARN_BASE_PCT = 15.0      # ... out of a base: prior 20 closes within 15% high-to-low, close > prior 20-day high
OPEN_LOW_ATR = 0.02       # open-on-low: open - low <= 0.02 ATR (prices are rounded; "==" is too strict)
LIQ_DVOL_M = 300.0        # secondary spec §2: $300M daily dollar volume
FAST_FILL_LOOK = 10       # U&R day "fast fill" fact: a down gap closed within GAP_FAST_FILL sessions in the last 10


def prepare(cache: Path):
    import analyze_picks_sources as aps
    from analyze_radar_stages import load_bars
    from analyze_radar_tails import ohlc_from_chart
    from price_history import yahoo_symbol
    from theme_radar import fetch_one, load_baskets, trend_template
    b = load_baskets(); ind = b["industry"]
    syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
    F = load_bars(cache, syms, "10y"); C = F["close"]
    mem = {g: [x for x in dict.fromkeys(yahoo_symbol(t) for t in v) if x in C.columns] for g, v in ind.items()}
    mem = {g: x for g, x in mem.items() if len(x) >= aps.MIN_GROUP_NAMES}
    mem_of = {s: g for g, ss in mem.items() for s in ss}

    def bench(sym):
        return ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=cache) or {}).reindex(C.index).ffill()
    SPY, QQQ = bench("SPY"), bench("QQQ")
    sel = aps.proxy_selection(aps.basket_returns(C, mem))
    S, A = aps.build_sets(F, mem_of, sel, SPY["close"])
    gate = S["base"]
    s50 = C.rolling(50, min_periods=50).mean()
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    tt = trend_template(C)
    pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False).astype(bool)
    rs_lag = tt["rs"].shift(1)
    L = {f"top{n}": (aps.top_n_per_row(rs_lag, pre, n) & gate) for n in TOPN}
    rng = np.random.default_rng(7)
    L["ctrl"] = gate & pd.DataFrame(rng.random(gate.shape) < CONTROL_SHARE, index=gate.index, columns=gate.columns)
    L["gate"] = gate
    up = own_up(SPY["close"]).to_numpy() | own_up(QQQ["close"]).to_numpy()
    ftd_any = ftd(SPY["close"], SPY["volume"]) | ftd(QQQ["close"], QQQ["volume"])
    my_up = (((SPY["close"] > SPY["close"].rolling(50).mean()) & (QQQ["close"] > QQQ["close"].rolling(50).mean()))
             | rebound(SPY["close"]) | rebound(QQQ["close"])).to_numpy()
    sc = SPY["close"]
    spy_acc = ((sc > sc.rolling(50).mean()) & (sc > sc.rolling(200).mean())).to_numpy()
    G.update(F=F, C=C, A=A, cols=list(C.columns), dates=C.index, warm=aps.WARMUP,
             L={k: v.fillna(False).astype(bool).to_numpy() for k, v in L.items()},
             E9=C.ewm(span=9, adjust=False, min_periods=9).mean(), E10=C.ewm(span=10, adjust=False, min_periods=10).mean(),
             E20=C.ewm(span=20, adjust=False, min_periods=20).mean(),
             E21=C.ewm(span=21, adjust=False, min_periods=21).mean(), S50=s50,
             S200=C.rolling(200, min_periods=200).mean(), DV=dv,
             V50=F["volume"].rolling(50, min_periods=20).mean(), both=my_up & (up | ftd_any), up_or_ftd=up | ftd_any,
             spy_acc=spy_acc)


def gap_day_tags(i, o, h, l, c, v, a, e20, s50, v50):
    """Spec §5 pattern tags + open-on-low for the up gap on bar i (our readings, see constants)."""
    p = i - 1
    t = {}
    down = (e20[p] < e20[max(0, p - WEDGE_LOOKBACK)]) or (c[p] < s50[p])
    lo_recent = np.nanmin(l[max(0, i - WEDGE_HL_RECENT):i])
    lo_prior = np.nanmin(l[max(0, i - WEDGE_HL_RECENT - WEDGE_HL_PRIOR):max(1, i - WEDGE_HL_RECENT)])
    hi_prior = np.nanmax(h[max(0, i - WEDGE_HIGH_BARS):i])
    t["wedge_pop"] = bool(down and lo_recent > lo_prior and l[i] > e20[p] and c[i] > hi_prior)
    so = False
    for k in range(max(2, i - SHAKEOUT_WITHIN), i):
        ak = a[k - 1]
        if not (ak > 0):
            continue
        d1 = (c[k - 1] - c[k]) / ak
        d3 = (c[max(0, k - 3)] - c[k]) / ak
        low20 = c[k] <= np.nanmin(c[max(0, k - 19):k + 1])
        if (d1 >= SHAKEOUT_DROP_ATR or d3 >= SHAKEOUT_DROP3_ATR) and low20:
            so = True
            break
    t["shakeout"] = so
    vx = v[i] / v50[p] if v50[p] > 0 else np.nan
    base = c[max(0, i - 20):i]
    tight = len(base) == 20 and np.nanmax(base) / np.nanmin(base) - 1 <= EARN_BASE_PCT / 100
    t["earn_proxy"] = bool(vx >= EARN_VOL_X)
    t["earn_base"] = bool(vx >= EARN_VOL_X and tight and c[i] > np.nanmax(h[max(0, i - 20):i]))
    t["open_low"] = bool(a[p] > 0 and o[i] - l[i] <= OPEN_LOW_ATR * a[p])
    t["vol_x"] = vx
    return t


def work(sym):
    F, cols = G["F"], G["cols"]; ci = cols.index(sym)
    o, h, l, c, v = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close", "volume"))
    a = G["A"][sym].to_numpy(); e9 = G["E9"][sym].to_numpy(); e10 = G["E10"][sym].to_numpy()
    e20 = G["E20"][sym].to_numpy(); e21 = G["E21"][sym].to_numpy(); s50 = G["S50"][sym].to_numpy()
    s200 = G["S200"][sym].to_numpy(); v50 = G["V50"][sym].to_numpy(); dvl = G["DV"][sym].to_numpy()
    mem = {k: m[:, ci] for k, m in G["L"].items()}
    if not mem["gate"].any():
        return [], []
    ok = np.isfinite(c)
    first = int(np.argmax(ok)); last = len(c) - 1 - int(np.argmax(ok[::-1]))
    sl = slice(first, last + 1)
    model = G["model"]
    gaps = dg.gap_zones(h[sl], l[sl], c[sl], lookback=dg.GAP_LOOKBACK_SESSIONS, atr=a[sl], model=model)
    for g in gaps:  # back to full-index positions
        g["i"] += first
        g["touches"] = [t + first for t in g["touches"]]
        g["shrinks"] = [t + first for t in g["shrinks"]]
        if g["filled"] is not None:
            g["filled"] += first
    n = len(c)
    # active gaps per bar (at the close of bar k): up/down counts and signed newest-first stack
    end_of = [(g["filled"] if g["filled"] is not None else min(n, g["i"] + dg.GAP_LOOKBACK_SESSIONS + 1)) for g in gaps]
    n_up = np.zeros(n, int); n_dn = np.zeros(n, int)
    for g, e in zip(gaps, end_of):
        (n_up if g["dir"] == "up" else n_dn)[g["i"]:e] += 1
    dgap_day = np.zeros(n, bool)          # a down gap was created on this bar
    for g in gaps:
        if g["dir"] == "down":
            dgap_day[g["i"]] = True
    # last fast-closed down gap (close within GAP_FAST_FILL) per bar
    fast_dn_close = np.full(n, -10_000)
    for g in gaps:
        if g["dir"] == "down" and g["filled"] is not None and g["days_to_close"] <= dg.GAP_FAST_FILL:
            fast_dn_close[g["filled"]] = g["filled"]
    fast_dn_close = np.maximum.accumulate(fast_dn_close)
    facts, trades = [], []
    warm = G["warm"]

    def stack_at(k):   # signed run of same-direction newest active gaps at the close of bar k
        act = [g for g, e in zip(gaps, end_of) if g["i"] <= k < e]
        if not act:
            return 0
        act.sort(key=lambda g: -g["i"]); d0 = act[0]["dir"]; r = 0
        for g in act:
            if g["dir"] != d0:
                break
            r += 1
        return r if d0 == "up" else -r

    def add(j, setup, en, sp, extra):
        p = j - 1
        if j < warm or p < 5 or not (a[p] > 0):
            return
        lf = {k: bool(m[p]) for k, m in mem.items() if k != "gate"}
        gated = bool(mem["gate"][p])
        if not (gated or any(lf.values())):
            return
        slip = SLIPPAGE_ATR * a[p]
        if not (en + slip - sp > 0):
            return
        row = {"sym": sym, "j": int(j), "setup": setup, "gated": gated, **lf,
               "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
               "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]),
               "acc": bool(c[p] > s50[p] and c[p] > s200[p]), "dv20": dvl[p],
               "n_up": int(n_up[p]), "n_dn": int(n_dn[p]), "fast_dn": bool(j - fast_dn_close[p] <= FAST_FILL_LOOK), **extra}
        for m in EXITS:
            px, hold = manage(j, en, sp, o, h, l, c, e21, s50, m)
            row[f"r_{m}"] = r_of(px, en, sp, slip); row[f"hold_{m}"] = hold
        px, hold = manage_dgap(j, en, sp, o, h, l, c, s50, dgap_day)
        row["r_dg"] = r_of(px, en, sp, slip); row["hold_dg"] = hold
        row["move_atr"] = (row["r_s50"] * (en + slip - sp)) / a[p] if row["r_s50"] == row["r_s50"] else np.nan
        trades.append(row)

    ups = [g for g in gaps if g["dir"] == "up"]
    downs = [g for g in gaps if g["dir"] == "down"]
    for g in gaps:
        i = g["i"]; p = i - 1
        if i < warm or not (a[p] > 0):
            continue
        tags = gap_day_tags(i, o, h, l, c, v, a, e20, s50, v50) if g["dir"] == "up" else {}
        ft = g["touches"][0] if g["touches"] else None
        # tests that end in a close within 20 sessions (base-gap decay: does each test raise the odds?)
        tk = []
        for k_, tj in enumerate(g["touches"][:6]):
            tk.append(bool(g["filled"] is not None and g["filled"] - tj <= 20))
        facts.append({"sym": sym, "i": i, "dir": g["dir"], "size_atr": g["size_atr"],
                      "full": bool(l[i] > h[i - 1]) if g["dir"] == "up" else bool(h[i] < l[i - 1]),
                      "vol_x": v[i] / v50[p] if v50[p] > 0 else np.nan, "gated": bool(mem["gate"][p]),
                      "top20": bool(mem["top20"][p]), "acc": bool(c[p] > s50[p] and c[p] > s200[p]),
                      "spy_acc": bool(G["spy_acc"][p]),
                      "filled_k": g["days_to_close"] if g["days_to_close"] is not None else np.nan,
                      "touch_k": (ft - i) if ft is not None else np.nan,
                      "t1_closed_same_bar": None, "n_touch": len(g["touches"]), "n_shrink": len(g["shrinks"]),
                      "closed_20_after_test": tk,
                      "lookback_end": i + dg.GAP_LOOKBACK_SESSIONS >= n - 1, **{k: tags.get(k) for k in ("wedge_pop", "shakeout", "earn_proxy", "earn_base", "open_low")}})
        if g["dir"] != "up":
            continue
        sz = {"size_atr": g["size_atr"], "full": facts[-1]["full"], "vol_x": facts[-1]["vol_x"],
              "stack_gap": stack_at(i), **{k: tags[k] for k in ("wedge_pop", "shakeout", "earn_proxy", "earn_base", "open_low")}}
        add(i, "gap_day", c[i], l[i], {"age": 0, "touch_no": -1, **sz})
        add(i, "gap_day_bot", c[i], g["bottom0"], {"age": 0, "touch_no": -1, **sz})
        evs = spec_events(g, l, c) if model == "close" else [
            (j, "test" if kind == "hold" else "ur", top_prev, k) for j, kind, top_prev, k in touch_events(g, l, c)]
        for j, kind, top_prev, k in evs:
            add(j, "sg_" + kind, c[j], l[j],
                {"age": j - i, "touch_no": k, "zone_top": top_prev, "zone_bot": g["bottom0"], **sz})

    # ledger U&R entries, classed by how the low met the up-gap zones alive at the prior close
    def top_at(g, j):
        if model == "close":
            xs = [c[k] for k in g["shrinks"] if k < j]
        else:
            xs = [l[k] for k in g["touches"] if k < j]
        return min([g["top0"]] + xs)

    def alive(g, j):
        return g["i"] < j and (g["filled"] is None or g["filled"] >= j) and j <= g["i"] + dg.GAP_LOOKBACK_SESSIONS
    with np.errstate(invalid="ignore"):
        for name, lev in (("uar_pdl", np.r_[np.nan, l[:-1]]), ("uar_ema9", np.r_[np.nan, e9[:-1]]),
                          ("uar_ema10", np.r_[np.nan, e10[:-1]]), ("uar_ema21", np.r_[np.nan, e21[:-1]]),
                          ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            for j in np.nonzero((l < lev) & (c > lev) & ~np.isnan(lev))[0]:
                p = j - 1
                if j < warm or not any(mem[k][p] for k in ("top20", "top30", "top50", "ctrl")) or not (a[p] > 0):
                    continue
                cls, tests = "none", np.nan
                cand = [g for g in ups if alive(g, j)]

                def dist(g, j=j):
                    t_ = top_at(g, j)
                    return 0.0 if g["bottom0"] <= l[j] <= t_ else min(abs(l[j] - g["bottom0"]), abs(l[j] - t_))
                for g in sorted(cand, key=dist):
                    zb, zt = g["bottom0"], top_at(g, j)
                    if c[j] < zb and l[j] <= zt:
                        k_ = "lost"
                    elif l[j] < zb and c[j] >= zb:
                        k_ = "ur_above" if c[j] >= zt else "ur"
                    elif zb <= c[j] < zt and l[j] <= zt:
                        k_ = "inside"
                    elif zb <= l[j] <= zt and c[j] >= zt:
                        k_ = "test"
                    elif zb - GAP_NEAR_ATR * a[p] <= l[j] <= zt + GAP_NEAR_ATR * a[p]:
                        k_ = "near"
                    else:
                        continue
                    cls = k_; tests = sum(1 for t_ in g["touches"] if t_ < j); break
                res = np.nan
                for g in downs:
                    if alive(g, j):
                        bot = (max([g["bottom0"]] + [c[k] for k in g["shrinks"] if k < j]) if model == "close"
                               else max([g["bottom0"]] + [h[k] for k in g["touches"] if k < j]))
                        if bot > c[j]:
                            d = (bot - c[j]) / a[p]
                            res = d if not (res == res) or d < res else res
                add(j, name, c[j], l[j], {"gcls": cls, "gtests": tests, "res_atr": res, "age": np.nan,
                                          "touch_no": np.nan, "stack_gap": stack_at(p)})
    return facts, trades


def manage_dgap(j, en, sp, o, h, l, c, s50, dgap_day, max_hold=MAX_HOLD):
    """close < 50SMA exit, or sell at the close of the first bar that prints a new down gap
    (spec §1/§6: the first opposing unfilled gap is the earliest warning)."""
    n = len(c); end = min(n - 1, j + max_hold)
    for i in range(j + 1, end + 1):
        if l[i] <= sp:
            return (o[i] if o[i] < sp else sp), i - j
        if dgap_day[i] or (s50[i] == s50[i] and c[i] < s50[i]):
            return c[i], i - j
    return c[end], end - j


def build(cache: Path, out: Path, model: str = "close"):
    prepare(cache)
    G["model"] = model
    todo = [s for s in G["cols"] if G["L"]["gate"][:, G["cols"].index(s)].any()]
    print("symbols", len(todo), "model", model, flush=True)
    facts, trades = [], []
    with Pool(4) as pool:
        for fa, tr in pool.imap_unordered(work, todo, chunksize=8):
            facts += fa; trades += tr
    dates = G["dates"]
    T = pd.DataFrame(trades); T["date"] = dates[T["j"].to_numpy()]; T["year"] = T["date"].dt.year
    p = T["j"].to_numpy() - 1
    T["both"] = G["both"][p]; T["up_or_ftd"] = G["up_or_ftd"][p]; T["spy_acc"] = G["spy_acc"][p]
    Fc = pd.DataFrame(facts); Fc["date"] = dates[Fc["i"].to_numpy()]; Fc["year"] = Fc["date"].dt.year
    out.mkdir(parents=True, exist_ok=True)
    T.to_pickle(out / "gap_trades.pkl"); Fc.to_pickle(out / "gap_facts.pkl")
    print("trades", len(T), "gaps", len(Fc), flush=True)


# ── report ──
UAR = ["uar_pdl", "uar_ema9", "uar_ema21", "uar_sma50"]


def report(out: Path):
    T = pd.read_pickle(out / "gap_trades.pkl"); Fc = pd.read_pickle(out / "gap_facts.pkl")
    pr = print
    base = T.e9_up & T.e21_up & (T.stop_atr <= 1)

    def line(lab, d, col="r_s50"):
        pr(f"  {lab:46s} {fmt(ev(d[col], d['year']))}")
    pr("=" * 100); pr("A. GAP FACTS (gated universe)")
    g = Fc[Fc.gated]
    for d in ("up", "down"):
        x = g[g.dir == d]
        pr(f"\n{d} gaps: {len(x):,}  full: {x.full.mean() * 100:.0f}%")
        for k in (1, 2, 5, 20, 60, 126, 500):
            pr(f"  closed within {k:3d} sessions: {(x.filled_k <= k).mean() * 100:5.1f}%   tested within {k:3d}: {(x.touch_k <= k).mean() * 100:5.1f}%")
        bins = [0, 0.1, 0.25, 0.5, 1, 2, 99]
        x = x.assign(sz=pd.cut(x.size_atr, bins))
        pr("  by size (ATR): n, closed<=20, tested<=20, tested and still open after 20")
        for b, y in x.groupby("sz", observed=True):
            tt = y[y.touch_k <= 20]
            pr(f"    {str(b):12s} {len(y):7,d}  {(y.filled_k <= 20).mean() * 100:5.1f}%  {(y.touch_k <= 20).mean() * 100:5.1f}%  "
               f"{(~(tt.filled_k <= 20)).mean() * 100:5.1f}%")
        if d == "up":
            pr("  regime (secondary spec §3): closed within 20 sessions by stock / SPY above 50 & 200 SMA")
            for a_ in (True, False):
                for s_ in (True, False):
                    y = x[(x.acc == a_) & (x.spy_acc == s_)]
                    pr(f"    stock acc {a_!s:5s} SPY acc {s_!s:5s} n {len(y):7,d} closed<=20 {(y.filled_k <= 20).mean() * 100:5.1f}%")
            pr("  base-gap decay (secondary §3): P(gap closes within 20 sessions of its k-th test)")
            for k in range(6):
                vals = [r[k] for r in x.closed_20_after_test if len(r) > k]
                if vals:
                    pr(f"    test #{k + 1}: n {len(vals):7,d} closed<=20 after it {np.mean(vals) * 100:5.1f}%")

    pr("\n" + "=" * 100); pr("B. ENTRIES IN R (base = 9&21 rising, stop <= 1 ATR, exit close < 50SMA)")
    setups = ["gap_day", "gap_day_bot", "sg_ur", "sg_ur_above", "sg_test", "sg_inside", "uar_any"]
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            pr(f"\n  {lst} market={mk}")
            for su in setups:
                m = T[lst] & base & (T.both if mk == "both" else True)
                m &= T.setup.isin(UAR) if su == "uar_any" else T.setup.eq(su)
                d = T[m]
                if su == "uar_any":
                    d = d.drop_duplicates(["sym", "j"])
                line(su, d)

    pr("\n" + "=" * 100); pr("C. PATTERN TAGS ON THE GAP DAY (spec §5) + open-on-low (secondary §3); gap_day, base filter")
    GD = T[(T.setup == "gap_day") & base]
    for lst in ("top30", "top50", "ctrl", "gated"):
        for mk in ("any", "both"):
            d0 = GD[GD[lst] & (GD.both if mk == "both" else True)]
            pr(f"\n  {lst} market={mk}")
            line("all gap days", d0)
            for t_ in ("wedge_pop", "shakeout", "earn_proxy", "earn_base", "open_low"):
                line(f"{t_}", d0[d0[t_].astype(bool)])
            line("stack >= 2 up gaps at the gap", d0[d0.stack_gap >= 2])
            line("size >= 1 ATR (large / runaway)", d0[d0.size_atr >= 1])
            line("size < 0.5 ATR (small)", d0[d0.size_atr < 0.5])
    pr("\n  tag counts (gated, all markets): " + ", ".join(
        f"{t_} {int(GD[GD.gated][t_].astype(bool).sum())}" for t_ in ("wedge_pop", "shakeout", "earn_proxy", "earn_base", "open_low")))

    pr("\n" + "=" * 100); pr("D. SUPPORT-GAP U&R (sg_ur + sg_ur_above) CUTS: secondary spec filters")
    SG = T[T.setup.isin(["sg_ur", "sg_ur_above"]) & base]
    for lst in ("top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            d0 = SG[SG[lst] & (SG.both if mk == "both" else True)]
            pr(f"\n  {lst} market={mk}")
            cuts = [("all", d0), ("first test", d0[d0.touch_no == 0]), ("2nd test", d0[d0.touch_no == 1]),
                    ("3rd+ test", d0[d0.touch_no >= 2]), ("parent gap earnings proxy", d0[d0.earn_proxy.astype(bool)]),
                    ("parent gap NOT earnings proxy", d0[~d0.earn_proxy.astype(bool)]),
                    ("parent gap < 3% of price... size < 0.5 ATR", d0[d0.size_atr < 0.5]),
                    ("size >= 1 ATR", d0[d0.size_atr >= 1]), ("$ vol >= 300M", d0[d0.dv20 >= LIQ_DVOL_M]),
                    ("$ vol < 300M", d0[d0.dv20 < LIQ_DVOL_M]), ("stock above 50&200 and SPY too", d0[d0.acc & d0.spy_acc]),
                    ("stock or SPY below 50/200", d0[~(d0.acc & d0.spy_acc)]),
                    ("no unfilled down gaps", d0[d0.n_dn == 0]), ("1+ unfilled down gap", d0[d0.n_dn > 0]),
                    ("stop >= 0.1 ATR (check run)", d0[d0.stop_atr >= 0.1])]
            for lab, d in cuts:
                line(lab, d)
            line("exit: also sell a new down-gap day", d0, "r_dg")
            line("exit: close < 21EMA", d0, "r_e21")

    pr("\n" + "=" * 100); pr("E. LEDGER U&R DAYS BY GAP CONTEXT (base filter, one trade per stock-day)")
    U = T[base & T.setup.isin(UAR)].drop_duplicates(["sym", "j"]).copy()
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            d = U[U[lst] & (U.both if mk == "both" else True)]
            pr(f"\n  {lst} market={mk}")
            line("all U&R", d)
            for c_ in ("ur_above", "ur", "test", "inside", "lost", "near", "none"):
                line(f"class {c_}", d[d.gcls == c_])
            noh = d.res_atr.isna() | (d.res_atr > 3)
            line("down gap <= 3 ATR above", d[~noh])
            line("no down gap <= 3 ATR above", d[noh])
            line("gap stack: newest 2+ active gaps are up", d[d.stack_gap >= 2])
            line("gap stack: newest active gap is down", d[d.stack_gap < 0])
            line("zero unfilled down gaps", d[d.n_dn == 0])
            line("down gap closed fast (<=2d) in last 10", d[d.fast_dn])
            line("exit: also sell a new down-gap day", d, "r_dg")
    d = U[U.top30 & U.both].sort_values(["sym", "j"]).reset_index(drop=True)
    rng = np.random.default_rng(7)
    pr("\n  top30 both: noise band (5th-95th pct of random same-size subsets of these U&R days)")
    groups = {c_: d[d.gcls == c_] for c_ in ("ur_above", "ur", "test", "inside", "lost", "near")}
    groups.update({"no down gap <= 3 ATR": d[d.res_atr.isna() | (d.res_atr > 3)], "zero unfilled down gaps": d[d.n_dn == 0],
                   "stack up 2+": d[d.stack_gap >= 2], "fast down-gap close": d[d.fast_dn]})
    for lab, x in groups.items():
        if len(x) < 20:
            continue
        sims = [d.r_s50.to_numpy()[rng.choice(len(d), len(x), replace=False)].mean() for _ in range(NOISE_SHUFFLES)]
        lo_, hi_ = np.percentile(sims, [5, 95])
        x20 = x[x.year != 2020]
        pr(f"    {lab:26s} n {len(x):5d} R {x.r_s50.mean():+.2f} band {lo_:+.2f}..{hi_:+.2f} ex-2020 {x20.r_s50.mean():+.2f} "
           f"yrs+ {int((x.groupby('year').r_s50.mean() > 0).sum())}/{x.year.nunique()}")
    pr(f"    all U&R ex-2020 {d[d.year != 2020].r_s50.mean():+.2f}")
    pr("\n  top30 both: R by year and class")
    pr(d.groupby(["year", "gcls"]).r_s50.mean().unstack().round(2).to_string())
    return T, Fc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "report"])
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", choices=["close", "wick"], default="close")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.cache, a.out, a.model)
    else:
        report(a.out)


if __name__ == "__main__":
    main()
