"""Gap-zone study (DRENDEL-GAPS, 2026-12-18): are Drendel's unfilled gaps worth trading?

Research only. Gap rules: scripts/drendel_gaps.py (port of the published description of Nick
Drendel's "Drendel Gaps" TradingView indicator). Question, in the owner's terms: does an
unfilled-gap zone give a better ENTRY or a better STOP than the setups already in
knowledge/setup-ledger.md, on the same lists (Top 20 / Top 50 RS), the same markets and the same
exits; and do the claimed "magnet" and support/resistance behaviours show up at all?

Universe and lists = the setup ledger's (knowledge/picks-sources/exits.py): ~2,300 radar-universe
stocks, 10 years of Yahoo daily bars; gate = analyze_picks_sources.build_sets "base"; Top N RS =
N highest radar RS ratings from the session before the prior close, pre-filtered on close > 50SMA,
$ volume and near-high, then the gate (= the live top_rs bucket for N = 20). Control = a random 3%
of gated stock-days (seed 7), same as the ledger's base3pct row.

Entries (all bought at the trigger day's close, stop = that day's low unless named; list
membership at the prior close; slippage SLIPPAGE_ATR (0.02 ATR) per side on the prior bar's ATR):
  gap_day     the up-gap day itself (low > prior close): buy the close, stop = the day's low (= the
              zone top). gap_day_bot: same, stop = the zone bottom (the prior close), a wider stop.
  gz_hold     a later bar trades INTO an unfilled up-gap zone (low < the zone's current top), does
              not fill it (low > bottom) and closes back above that top. First touch or later.
  gz_ur       a bar fills the gap (low <= bottom = the gap's prior close) and closes back above
              the bottom: undercut & rally of the gap base.
  uar_*       the ledger's U&R entries (prior low, 9EMA, 21EMA, 50SMA), for the baseline and the
              confluence read: `gap_sup` = that day's low sits within GAP_NEAR_ATR of an unfilled
              up-gap zone (support under the entry); `res_atr` = ATRs from the close up to the
              nearest unfilled down-gap zone (overhead resistance, NaN if none).
Exits: close < 50SMA (ledger default), close < 21EMA, and 21EMA until +5R then 50SMA (ledger row 76).
Stop at the entry-day low (filled at the open on a gap through). Max hold MAX_HOLD (120).
Markets (decided at the prior close, copied from knowledge/picks-sources/tune.py): `both` = my_up AND
(SPY or QQQ uptrend or FTD window); definitions in knowledge/setup-ledger.md § Definitions.
Look-ahead: gap zones at bar j use only bars < j (zone state at the prior close); the trigger bar's
own low/close decide the entry, as in every ledger entry.

Rerun:
  python3 knowledge/picks-sources/fetch10y.py <CACHE>               # ~8 min, 2,308 symbols, cached
  python3 scripts/analyze_gap_zones.py build --cache <CACHE> --out <DIR>   # ~90 s, 4 cores
  python3 scripts/analyze_gap_zones.py report --out <DIR> > <DIR>/report.txt
Check figure: section G, top30 market=both, class A = n 502, R +1.31 (halves +1.87/+0.92).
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
    G.update(F=F, C=C, A=A, cols=list(C.columns), dates=C.index, warm=aps.WARMUP,
             L={k: v.fillna(False).astype(bool).to_numpy() for k, v in L.items()},
             E9=C.ewm(span=9, adjust=False, min_periods=9).mean(), E10=C.ewm(span=10, adjust=False, min_periods=10).mean(),
             E21=C.ewm(span=21, adjust=False, min_periods=21).mean(), S50=s50,
             V50=F["volume"].rolling(50, min_periods=20).mean(), both=my_up & (up | ftd_any), up_or_ftd=up | ftd_any)


def work(sym):
    F, cols = G["F"], G["cols"]; ci = cols.index(sym)
    o, h, l, c, v = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close", "volume"))
    a = G["A"][sym].to_numpy(); e9 = G["E9"][sym].to_numpy(); e10 = G["E10"][sym].to_numpy()
    e21 = G["E21"][sym].to_numpy(); s50 = G["S50"][sym].to_numpy(); v50 = G["V50"][sym].to_numpy()
    mem = {k: m[:, ci] for k, m in G["L"].items()}
    if not mem["gate"].any():
        return [], []
    ok = np.isfinite(c)
    first = int(np.argmax(ok)); last = len(c) - 1 - int(np.argmax(ok[::-1]))
    sl = slice(first, last + 1)
    gaps = dg.gap_zones(h[sl], l[sl], c[sl], lookback=dg.GAP_LOOKBACK_SESSIONS, atr=a[sl])
    for g in gaps:  # back to full-index positions
        g["i"] += first
        g["touches"] = [t + first for t in g["touches"]]
        if g["filled"] is not None:
            g["filled"] += first
    facts, trades = [], []
    warm = G["warm"]

    def lists_at(p):
        return {k: bool(m[p]) for k, m in mem.items() if k != "gate"}, bool(mem["gate"][p])

    def add(j, setup, en, sp, extra):
        p = j - 1
        if j < warm or p < 5 or not (a[p] > 0):
            return
        lf, gated = lists_at(p)
        if not (gated or any(lf.values())):
            return
        slip = SLIPPAGE_ATR * a[p]
        if not (en + slip - sp > 0):
            return
        row = {"sym": sym, "j": int(j), "setup": setup, "gated": gated, **lf,
               "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
               "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]), **extra}
        for m in EXITS:
            px, hold = manage(j, en, sp, o, h, l, c, e21, s50, m)
            row[f"r_{m}"] = r_of(px, en, sp, slip); row[f"hold_{m}"] = hold
        row["move_atr"] = (row["r_s50"] * (en + slip - sp)) / a[p] if row["r_s50"] == row["r_s50"] else np.nan
        trades.append(row)

    ups = [g for g in gaps if g["dir"] == "up"]
    downs = [g for g in gaps if g["dir"] == "down"]
    for g in gaps:
        i = g["i"]; p = i - 1
        if i < warm or not (a[p] > 0):
            continue
        ft = g["touches"][0] if g["touches"] else None
        fl = g["filled"]
        contact = min(x for x in (ft, fl) if x is not None) if (ft is not None or fl is not None) else None
        facts.append({"sym": sym, "i": i, "dir": g["dir"], "size_atr": g["size_atr"],
                      "full": bool(l[i] > h[i - 1]) if g["dir"] == "up" else bool(h[i] < l[i - 1]),
                      "vol_x": v[i] / v50[p] if v50[p] > 0 else np.nan, "gated": bool(mem["gate"][p]),
                      "top20": bool(mem["top20"][p]), "filled_k": (g["filled"] - i) if g["filled"] is not None else np.nan,
                      # first contact = the first later bar that trades into the zone (touch or fill)
                      "touch_k": (contact - i) if contact is not None else np.nan,
                      "t1_held": (contact == ft) if contact is not None else None,
                      "t1_reject": ((bool(c[contact] > g["top0"]) if g["dir"] == "up" else bool(c[contact] < g["bottom0"]))
                                    if contact is not None else None),
                      "n_touch": len(g["touches"]), "lookback_end": i + dg.GAP_LOOKBACK_SESSIONS >= len(c) - 1})
        if g["dir"] != "up":
            continue
        sz = {"size_atr": g["size_atr"], "full": facts[-1]["full"], "vol_x": facts[-1]["vol_x"]}
        add(i, "gap_day", c[i], l[i], {"age": 0, "touch_no": -1, **sz})
        add(i, "gap_day_bot", c[i], g["bottom0"], {"age": 0, "touch_no": -1, **sz})
        for j, kind, top_prev, k in touch_events(g, l, c):
            add(j, "gz_hold" if kind == "hold" else "gz_ur", c[j], l[j],
                {"age": j - i, "touch_no": k, "zone_top": top_prev, "zone_bot": g["bottom0"], **sz})
    # ledger U&R entries with gap confluence facts
    up_i = np.array([g["i"] for g in ups]); up_end = np.array([(g["filled"] if g["filled"] is not None else g["i"] + dg.GAP_LOOKBACK_SESSIONS) for g in ups])
    dn_i = np.array([g["i"] for g in downs]); dn_end = np.array([(g["filled"] if g["filled"] is not None else g["i"] + dg.GAP_LOOKBACK_SESSIONS) for g in downs])

    def zone_up(g, j):   # zone top as of the prior close (bars < j)
        seg = l[g["i"] + 1:j]
        return min(g["top0"], seg.min()) if len(seg) else g["top0"]

    def zone_dn(g, j):
        seg = h[g["i"] + 1:j]
        return max(g["bottom0"], seg.max()) if len(seg) else g["bottom0"]
    with np.errstate(invalid="ignore"):
        for name, lev in (("uar_pdl", np.r_[np.nan, l[:-1]]), ("uar_ema9", np.r_[np.nan, e9[:-1]]),
                          ("uar_ema10", np.r_[np.nan, e10[:-1]]), ("uar_ema21", np.r_[np.nan, e21[:-1]]),
                          ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            for j in np.nonzero((l < lev) & (c > lev) & ~np.isnan(lev))[0]:
                p = j - 1
                if j < warm or not any(mem[k][p] for k in ("top20", "top30", "top50", "ctrl")) or not (a[p] > 0):
                    continue
                sup = False; sup_size = np.nan
                for k in np.nonzero((up_i < j) & (up_end >= j))[0]:
                    g = ups[k]; top = zone_up(g, j)
                    if top <= g["bottom0"]:
                        continue
                    if g["bottom0"] - GAP_NEAR_ATR * a[p] <= l[j] <= top + GAP_NEAR_ATR * a[p]:
                        sup = True; sup_size = g["size_atr"]; break
                res = np.nan
                for k in np.nonzero((dn_i < j) & (dn_end >= j))[0]:
                    g = downs[k]; bot = zone_dn(g, j)
                    if bot > c[j]:
                        d = (bot - c[j]) / a[p]
                        res = d if not (res == res) or d < res else res
                add(j, name, c[j], l[j], {"gap_sup": sup, "gap_sup_size": sup_size, "res_atr": res, "age": np.nan, "touch_no": np.nan})
    return facts, trades


def build(cache: Path, out: Path):
    prepare(cache)
    todo = [s for s in G["cols"] if G["L"]["gate"][:, G["cols"].index(s)].any()]
    print("symbols", len(todo), flush=True)
    facts, trades = [], []
    with Pool(4) as pool:
        for fa, tr in pool.imap_unordered(work, todo, chunksize=8):
            facts += fa; trades += tr
    dates = G["dates"]
    T = pd.DataFrame(trades); T["date"] = dates[T["j"].to_numpy()]; T["year"] = T["date"].dt.year
    p = T["j"].to_numpy() - 1
    T["both"] = G["both"][p]; T["up_or_ftd"] = G["up_or_ftd"][p]
    Fc = pd.DataFrame(facts); Fc["date"] = dates[Fc["i"].to_numpy()]; Fc["year"] = Fc["date"].dt.year
    out.mkdir(parents=True, exist_ok=True)
    T.to_pickle(out / "gap_trades.pkl"); Fc.to_pickle(out / "gap_facts.pkl")
    print("trades", len(T), "gaps", len(Fc), flush=True)


# ── report ──
def report(out: Path):
    T = pd.read_pickle(out / "gap_trades.pkl"); Fc = pd.read_pickle(out / "gap_facts.pkl")
    pr = print
    pr("=" * 100); pr("A. GAP FACTS (gated universe, gap day's prior close in the gate)")
    g = Fc[Fc.gated]
    for d in ("up", "down"):
        x = g[g.dir == d]
        pr(f"\n{d} gaps: {len(x):,}  ({len(x) / max(1, len(g)) * 100:.0f}% of gated gaps)   full (clears prior {'high' if d == 'up' else 'low'}): {x.full.mean() * 100:.0f}%")
        for k in (1, 5, 20, 60, 126):
            pr(f"  filled within {k:3d} sessions: {(x.filled_k <= k).mean() * 100:5.1f}%   contact within {k:3d}: {(x.touch_k <= k).mean() * 100:5.1f}%")
        t = x[x.touch_k.notna()]
        pr(f"  first contact: held (touch, not a fill) {t.t1_held.astype(float).mean() * 100:.1f}%   closed back {'above top' if d == 'up' else 'below bottom'} {t.t1_reject.astype(float).mean() * 100:.1f}%")
        bins = [0, 0.1, 0.25, 0.5, 1, 2, 99]
        x = x.assign(sz=pd.cut(x.size_atr, bins))
        pr("  by size (ATR): n, filled<=20, contact<=20, first contact held")
        for b, y in x.groupby("sz", observed=True):
            tt = y[y.touch_k.notna()]
            pr(f"    {str(b):12s} {len(y):7,d}  {(y.filled_k <= 20).mean() * 100:5.1f}%  {(y.touch_k <= 20).mean() * 100:5.1f}%  {tt.t1_held.astype(float).mean() * 100:5.1f}%")

    def tab(title, d, cols=("r_s50", "r_e21", "r_sw")):
        pr(f"\n{title}")
        for rc in cols:
            pr(f"  {rc:6s} {fmt(ev(d[rc], d['year']))}")
    base = T.e9_up & T.e21_up & (T.stop_atr <= 1)
    pr("\n" + "=" * 100); pr("B. ENTRIES IN R (list at prior close; base = 9&21 rising, stop <= 1 ATR)")
    for lst in ("top20", "top30", "top50", "ctrl"):
        for setup in ("gap_day", "gap_day_bot", "gz_hold", "gz_ur", "uar_any"):
            m = T[lst] & (T.setup.str.startswith("uar_") if setup == "uar_any" else (T.setup == setup))
            if setup == "uar_any":
                m &= ~T.setup.eq("uar_ema10")  # ledger "any U&R" = prior low, 9, 21, 50
            for mk in ("any", "both"):
                mm = m & (T.both if mk == "both" else True)
                pr(f"{lst:5s} {setup:11s} {mk:4s} all   {fmt(ev(T.loc[mm, 'r_s50'], T.loc[mm, 'year']))}")
                mb = mm & base
                pr(f"{lst:5s} {setup:11s} {mk:4s} base  {fmt(ev(T.loc[mb, 'r_s50'], T.loc[mb, 'year']))}")
    pr("\n" + "=" * 100); pr("C. CONFLUENCE: ledger U&R entries with an unfilled up-gap zone under the low (gap_sup)")
    U = T[T.setup.isin(["uar_pdl", "uar_ema9", "uar_ema21", "uar_sma50"])].copy()
    U["gap_sup"] = U.gap_sup.fillna(False).astype(bool)
    ub = U.e9_up & U.e21_up & (U.stop_atr <= 1)
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            m = U[lst] & ub & (U.both if mk == "both" else True)
            for lab, mm in (("gap support", m & U.gap_sup), ("no gap", m & ~U.gap_sup)):
                pr(f"{lst:5s} {mk:4s} {lab:12s} {fmt(ev(U.loc[mm, 'r_s50'], U.loc[mm, 'year']))}")
    pr("\n" + "=" * 100); pr("D. OVERHEAD: ledger U&R entries by distance to the nearest unfilled DOWN gap above (res_atr)")
    for lst in ("top20", "top30", "top50", "ctrl"):
        m = U[lst] & ub
        bins = [(-1, 1, "<= 1 ATR"), (1, 3, "1-3 ATR"), (3, 1e9, "> 3 ATR"), (None, None, "none above")]
        for lo, hi, lab in bins:
            mm = m & (U.res_atr.isna() if lo is None else ((U.res_atr > lo) & (U.res_atr <= hi)))
            pr(f"{lst:5s} {lab:11s} {fmt(ev(U.loc[mm, 'r_s50'], U.loc[mm, 'year']))}")
    pr("\n" + "=" * 100); pr("E. GZ_HOLD DEEP DIVE (base filter: 9&21 rising, stop <= 1 ATR; exit close < 50SMA unless named)")
    uk = set(zip(U.sym, U.j))
    H = T[(T.setup == "gz_hold") & base].copy()
    H["also_uar"] = [(s_, j_) in uk for s_, j_ in zip(H.sym, H.j)]
    cuts = [("all", None), ("first touch", H.touch_no == 0), ("later touch", H.touch_no > 0),
            ("size <0.1 ATR", H.size_atr < 0.1), ("size 0.1-0.25", (H.size_atr >= 0.1) & (H.size_atr < 0.25)),
            ("size 0.25-0.5", (H.size_atr >= 0.25) & (H.size_atr < 0.5)), ("size 0.5-1", (H.size_atr >= 0.5) & (H.size_atr < 1)),
            ("size >=1", H.size_atr >= 1), ("age 1-5", H.age <= 5), ("age 6-20", (H.age > 5) & (H.age <= 20)),
            ("age 21-60", (H.age > 20) & (H.age <= 60)), ("age >60", H.age > 60), ("full gap (low > prior high)", H.full),
            ("partial gap", ~H.full.astype(bool)), ("same day also a ledger U&R", H.also_uar),
            ("NOT a ledger U&R (new trades)", ~H.also_uar), ("stop >= 0.1 ATR (check run)", H.stop_atr >= 0.1),
            ("gap-day volume >= 1.5x", H.vol_x >= 1.5), ("gap-day volume < 1.5x", H.vol_x < 1.5)]
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            d0 = H[H[lst] & (H.both if mk == "both" else True)]
            pr(f"\n  {lst} market={mk}")
            for lab, m in cuts:
                d = d0 if m is None else d0[m.loc[d0.index].fillna(False).astype(bool)]
                pr(f"    {lab:32s} {fmt(ev(d.r_s50, d.year))}")
            pr(f"    {'exit close<21EMA':32s} {fmt(ev(d0.r_e21, d0.year))}")
            pr(f"    {'exit 21EMA, 50SMA after +5R':32s} {fmt(ev(d0.r_sw, d0.year))}")
    d0 = H[H.top30 & H.both]
    pr("\n  top30 both: stop-width table (R close<50SMA)")
    for lo, hi in ((0, .05), (.05, .1), (.1, .25), (.25, .5), (.5, 1.01)):
        d = d0[(d0.stop_atr >= lo) & (d0.stop_atr < hi)]
        pr(f"    stop {lo:.2f}-{hi:.2f} ATR {fmt(ev(d.r_s50, d.year))}")
    pr("\n  top30 both: by year")
    for y, d in d0.groupby("year"):
        pr(f"    {y} n {len(d):4d} R {d.r_s50.mean():+.2f} win {(d.r_s50 > 0).mean() * 100:4.1f}% 10R+ {(d.r_s50 >= 10).sum()}")
    pr("\n  top30 both: biggest winners (R, move captured in ATR, stop in ATR)")
    for _, r in d0.nlargest(10, "r_s50").iterrows():
        pr(f"    {r.sym:6s} {r.date.date()} R {r.r_s50:+6.1f} move {r.move_atr:5.1f} ATR stop {r.stop_atr:.2f} ATR "
           f"gap {r.size_atr:.2f} ATR age {int(r.age)} touch#{int(r.touch_no) + 1} hold {int(r.hold_s50)}d")
    pr("\n" + "=" * 100); pr("F. ADD GAP HOLDS TO THE LEDGER'S ANY-U&R (same base filter, one trade per stock-day)")
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            m = T[lst] & base & (T.both if mk == "both" else True)
            ua = T[m & T.setup.isin(["uar_pdl", "uar_ema9", "uar_ema21", "uar_sma50"])]
            ua1 = ua.drop_duplicates(["sym", "j"])
            both_ = T[m & T.setup.isin(["uar_pdl", "uar_ema9", "uar_ema21", "uar_sma50", "gz_hold"])]
            # a gz_hold day that is also a U&R keeps the U&R row (same close entry, same stop = day low)
            both1 = both_.sort_values("setup", key=lambda x: x.eq("gz_hold")).drop_duplicates(["sym", "j"])
            pr(f"{lst:5s} {mk:4s} U&R only        {fmt(ev(ua1.r_s50, ua1.year))}")
            pr(f"{lst:5s} {mk:4s} U&R + gap holds {fmt(ev(both1.r_s50, both1.year))}")
    pr("\n" + "=" * 100)
    pr("G. LEDGER U&R DAYS BY GAP CONTEXT (base filter, one trade per stock-day, exit close < 50SMA)")
    pr("   A = closed back over a touched unfilled up-gap zone (gz_hold the same day)")
    pr("   B = filled a gap and closed back over its base (gz_ur), C = low within GAP_NEAR_ATR of a zone, no reclaim")
    pr("   D = no unfilled up gap near the low; overhead = nearest unfilled down gap <= 3 ATR above the close")
    U2 = classify_uar(T)
    for lst in ("top20", "top30", "top50", "ctrl"):
        for mk in ("any", "both"):
            d = U2[U2[lst] & (U2.both if mk == "both" else True)].drop_duplicates(["sym", "j"])
            pr(f"\n  {lst} market={mk}  all {fmt(ev(d.r_s50, d.year))}")
            for c_, x in d.groupby("cls"):
                pr(f"    {c_:44s} {fmt(ev(x.r_s50, x.year))}")
            for c_, x in d.groupby("res"):
                pr(f"    {c_:44s} {fmt(ev(x.r_s50, x.year))}")
            x = d[d.hold & (d.res_atr.isna() | (d.res_atr > 3))]
            pr(f"    {'A and no overhead gap <= 3 ATR':44s} {fmt(ev(x.r_s50, x.year))}")
            x = d[d.hold & (d.stop_atr >= 0.1)]
            pr(f"    {'A, stop >= 0.1 ATR (check run)':44s} {fmt(ev(x.r_s50, x.year))}")
    d = U2[U2.top30 & U2.both].drop_duplicates(["sym", "j"]).sort_values(["sym", "j"]).reset_index(drop=True)  # fixed order: noise draws repeat
    pr("\n  top30 both: R by year and class")
    pr(d.groupby(["year", "cls"]).r_s50.mean().unstack().round(2).to_string())
    pr("\n  top30 both: trades by year and class")
    pr(d.groupby(["year", "cls"]).size().unstack().to_string())
    for c_, x in d.groupby("cls"):
        big = x[x.r_s50 >= 10]
        pr(f"  {c_[:1]}: 10R+ trades {len(big)} on {big.date.nunique()} dates, {big.sym.nunique()} symbols; "
           f"median stop {x.stop_atr.median():.2f} ATR / {x.stop_pct.median():.2f}%; "
           f"exits s50 {x.r_s50.mean():+.2f} e21 {x.r_e21.mean():+.2f} sw {x.r_sw.mean():+.2f}")
    rng = np.random.default_rng(7)
    noh = d.res_atr.isna() | (d.res_atr > 3)
    for c_, x in (("A", d[d.cls.str.startswith("A")]), ("C", d[d.cls.str.startswith("C")]),
                  ("A, no overhead gap", d[d.hold & noh]), ("overhead gap <= 3 ATR", d[~noh])):
        sims = [d.r_s50.to_numpy()[rng.choice(len(d), len(x), replace=False)].mean() for _ in range(NOISE_SHUFFLES)]
        lo_, hi_ = np.percentile(sims, [5, 95])
        x20 = x[x.year != 2020]; d20 = d[d.year != 2020]
        pr(f"  {c_}: R {x.r_s50.mean():+.2f} vs random same-size subsets of these U&R days 5th-95th pct "
           f"{lo_:+.2f}..{hi_:+.2f} ({NOISE_SHUFFLES} draws); ex-2020 {c_} {x20.r_s50.mean():+.2f} vs all U&R {d20.r_s50.mean():+.2f}")
    pr("  A setups: " + ", ".join(f"{k} {v}" for k, v in d[d.cls.str.startswith("A")].setup.value_counts().items()))
    return T, Fc


def classify_uar(T):
    """Ledger U&R rows (base filter) tagged A/B/C/D by gap context + overhead bucket (section G)."""
    base = T.e9_up & T.e21_up & (T.stop_atr <= 1)
    hold = set(zip(T.sym[T.setup == "gz_hold"], T.j[T.setup == "gz_hold"]))
    ur = set(zip(T.sym[T.setup == "gz_ur"], T.j[T.setup == "gz_ur"]))
    U = T[base & T.setup.isin(["uar_pdl", "uar_ema9", "uar_ema21", "uar_sma50"])].copy()
    U["gap_sup"] = U.gap_sup.fillna(False).astype(bool)
    k = list(zip(U.sym, U.j))
    U["hold"] = [x in hold for x in k]
    U["fill_ur"] = [x in ur for x in k]
    U["cls"] = np.where(U.hold, "A reclaimed zone (gz_hold)",
                        np.where(U.fill_ur, "B filled gap, closed back over its base",
                                 np.where(U.gap_sup, "C near a zone, no reclaim", "D no unfilled up gap near")))
    U["res"] = np.where(U.res_atr <= 3, "overhead down gap <= 3 ATR", "no down gap within 3 ATR")
    return U


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "report"])
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.cache, a.out)
    else:
        report(a.out)


if __name__ == "__main__":
    main()
