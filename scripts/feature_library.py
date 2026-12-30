"""feature_library.py — one shared list of features for every trade study (FEATURE-LIBRARY, owner ask 2026-12-23)

"I wonder if we can keep a long running features list and each session that does studies can work off it and keep adding
to it - sometimes I feel like we don't test or evaluate enough features."

TO ADD A FEATURE: add one `yield name, "plain definition", value` line to the family it belongs to. Nothing else: the
study (scripts/analyze_feature_split.py) tests it on every trade set and the list in knowledge/feature-library.md picks
it up. `value` is a sessions x tickers frame, or a Series by session for a market fact.

NO LOOK-AHEAD: every family except `entry day` is read at the close BEFORE the entry day. `entry day` facts are read at
the entry day's own close, so they suit only trades bought at that close. A frame may use rows up to its own session only.
Known limits: groups are today's Finviz members (survivorship); no fundamentals, float, earnings dates or news, because
Yahoo's daily bars carry none (the IDEAS list in the .md says what each would need).
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import char_read as cr  # noqa: E402
import radar_measures as rm  # noqa: E402
from theme_radar import rs_line_flags, rs_score, trend_template  # noqa: E402

RS_LIST_N = 30      # the Top RS list the `list` family refers to
MIN_GROUP = 5       # a group needs this many members with bars


def _sma(x, n):
    return x.rolling(n, min_periods=n).mean()


def _ema(x, n):
    return x.ewm(span=n, adjust=False, min_periods=n).mean()


def _ret(x, n):
    return (x / x.shift(n) - 1) * 100


def _rsi(C, n):
    d = C.diff()
    up, dn = (z.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() for z in (d.clip(lower=0), -d.clip(upper=0)))
    return 100 * up / (up + dn).where(up + dn > 0)


def since(hit) -> pd.DataFrame:
    """PURE. Sessions since `hit` was last true (0 = that day), NaN before the first."""
    a = hit.to_numpy(bool)
    row = np.arange(len(a))[:, None]
    last = np.maximum.accumulate(np.where(a, row, -1), axis=0)
    return pd.DataFrame(np.where(last >= 0, row - last, np.nan), index=hit.index, columns=hit.columns)


def streak(on) -> pd.DataFrame:
    """PURE. Sessions in a row `on` has been true, counting today."""
    a = on.to_numpy(bool)
    row = np.arange(len(a))[:, None]
    last_off = np.maximum.accumulate(np.where(~a, row, -1), axis=0)
    return pd.DataFrame((row - last_off).astype(float), index=on.index, columns=on.columns)


def unsplit(C: pd.DataFrame, splits: dict) -> pd.DataFrame:
    """PURE. Product of the split ratios that came AFTER each session: adjusted close x this = the price traded that day."""
    f = pd.DataFrame(1.0, index=C.index, columns=C.columns)
    for s, evs in splits.items():
        for day, q in evs if s in f.columns else ():
            f.loc[f.index < day, s] *= q
    return f


def context(F: dict, spy: pd.DataFrame, qqq: pd.DataFrame, industry: dict, theme: dict, on_list=None, splits=None, member=None) -> SimpleNamespace:
    """Shared inputs. F = open/high/low/close/volume frames; industry and theme = {group: [tickers]}; on_list = bool frame;
    splits = {ticker: [(date, ratio)]}, needed for the price as it stood that day.
    member = bool frame of the stocks that belonged to the universe that evening (dated studies): only they are rated, counted in a group or in the breadth."""
    C = F["close"].ffill()
    O, H, L = (F[k].fillna(C) for k in ("open", "high", "low"))
    V = F["volume"]
    tr = rm.true_range(H, L, C)
    x = SimpleNamespace(O=O, H=H, L=L, C=C, V=V, tr=tr, A=tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean(),
                        e9=_ema(C, 9), e10=_ema(C, 10), e21=_ema(C, 21), s20=_sma(C, 20), s50=_sma(C, 50), s200=_sma(C, 200),
                        spy=spy.reindex(C.index).ffill(), qqq=qqq.reindex(C.index).ffill(), tt=trend_template(C))
    keep = {k: {g: [s for s in v if s in C.columns] for g, v in m.items()} for k, m in (("i", industry), ("t", theme))}
    x.industry, x.theme = ({g: v for g, v in keep[k].items() if len(v) >= MIN_GROUP} for k in "it")
    x.unsplit = unsplit(C, splits or {})
    x.member = member.reindex(index=C.index, columns=C.columns).fillna(False).astype(bool) if member is not None else None
    if member is not None:
        x.tt["rs"] = (rs_score(C).where(x.member).rank(axis=1, pct=True) * 99).clip(lower=1).round()
    x.on = on_list if on_list is not None else x.tt["rs"].rank(axis=1, ascending=False, method="first") <= RS_LIST_N
    return x


def _in(x, d):
    """PURE. A frame with the stocks that weren't members that evening blanked (no change without a member list)."""
    return d if x.member is None else d.where(x.member)


def _slope(m, n):
    return (m / m.shift(n) - 1) * 100


# ── families ───────────────────────────────────────────────────────────────
def strength(x):
    C, rs, spy = x.C, x.tt["rs"], x.spy["close"]
    yield "rs", "RS rating, 1-99", rs
    yield "rs_chg5", "RS rating now minus 5 sessions ago", rs - rs.shift(5)
    yield "rs_chg20", "RS rating now minus 20 sessions ago", rs - rs.shift(20)
    yield "rs_max60", "Highest RS rating in 60 sessions", rs.rolling(60, min_periods=20).max()
    for n, w in ((5, "1-week"), (21, "1-month"), (63, "3-month"), (126, "6-month"), (252, "12-month")):
        yield f"ret{n}", f"{w} return, %", _ret(C, n)
    yield "ret_12_1", "12-month return leaving out the last month, %", (C.shift(21) / C.shift(252) - 1) * 100
    yield "accel", "1-month return minus a third of the 3-month return", _ret(C, 21) - _ret(C, 63) / 3
    yield "m40", "Close / 40-day average (Stockbee momentum)", C / _sma(C, 40)
    fl = rs_line_flags(C, spy)
    yield "rsl_off", "RS line vs SPY, % below its 252-session high", fl["_rsl"]
    line = C.div(spy, axis=0)
    yield "rsl_slope20", "RS line vs SPY, % change over 20 sessions", _ret(line, 20)
    yield "rsl_above21", "RS line above its own 21EMA (1/0)", (line > _ema(line, 21)).astype(float)
    r, m = C.pct_change(fill_method=None), spy.pct_change(fill_method=None)
    mm, mr = _sma(m, 60), _sma(r, 60)
    cov = _sma(r.mul(m, axis=0), 60) - mr.mul(mm, axis=0)
    vm, vr = _sma(m * m, 60) - mm * mm, _sma(r * r, 60) - mr * mr
    yield "beta60", "Beta to SPY over 60 sessions", cov.div(vm, axis=0)
    yield "corr60", "Correlation with SPY over 60 sessions", cov.div(np.sqrt(vm), axis=0) / np.sqrt(vr.where(vr > 0))
    down = (m < 0).astype(float)
    yield "rs_downdays", "Mean daily gain over SPY on SPY's down days, last 40 sessions, %", (r.sub(m, axis=0).mul(down, axis=0)).rolling(40).sum().div(down.rolling(40).sum(), axis=0) * 100
    yield "up_share60", "Share of the last 60 sessions that closed up", _sma((r > 0).astype(float), 60)


def trend(x):
    C, A, tt = x.C, x.A, x.tt
    for k, w in (("e9", "9EMA"), ("e21", "21EMA"), ("s50", "50-day"), ("s200", "200-day")):
        yield f"ext_{k}", f"Close above the {w}, ATR", (C - getattr(x, k)) / A
        m = getattr(x, k)
        n = {"e9": 5, "e21": 5, "s50": 10, "s200": 20}[k]
        yield f"slope_{k}", f"{w} change over {n} sessions, ATR", (m - m.shift(n)) / A
    yield "e9_e21", "9EMA above the 21EMA, ATR", (x.e9 - x.e21) / A
    yield "e21_s50", "21EMA above the 50-day, ATR", (x.e21 - x.s50) / A
    yield "s50_s200", "50-day above the 200-day, %", (x.s50 / x.s200 - 1) * 100
    lines = (x.e9, x.e21, x.s50, x.s200)
    up = sum((m > m.shift(5)).astype(float) for m in lines).where(x.s200.notna())
    order = sum((a > b).astype(float) for a, b in zip(lines, lines[1:])).where(x.s200.notna())
    yield "mas_up", "How many of the 9, 21, 50 and 200-day averages rose over 5 sessions, 0-4", up
    yield "mas_order", "Averages in order, 9 over 21, 21 over 50, 50 over 200, 0-3", order
    yield "mas_order_up", "All four averages in order and all rising (1/0)", ((up == 4) & (order == 3)).astype(float).where(x.s200.notna())
    yield "tt_met", "Trend template checks passed, 0-8", tt["met"]
    yield "off_high", "% below the 52-week closing high", tt["h52"]
    yield "since_high", "Sessions since a 52-week closing high", since(tt["nh"])
    yield "above50_run", "Sessions in a row above the 50-day", streak(C > x.s50)
    yield "above200_run", "Sessions in a row above the 200-day", streak(C > x.s200)
    yield "off_low", "% above the 52-week closing low", (C / C.rolling(252, min_periods=120).min() - 1) * 100
    yield "age", "Sessions since the stock's first bar (10-year data)", (C.notna().cumsum()).astype(float)


def volatility(x):
    H, L, C, A = x.H, x.L, x.C, x.A
    pct = A / C * 100
    yield "atr_pct", "ATR, % of price", pct
    yield "atr_ratio50", "ATR % vs its own 50-session average", pct / _sma(pct, 50)
    yield "contr5_20", "Average true range, last 5 sessions / last 20", _sma(x.tr, 5) / _sma(x.tr, 20)
    for n in (3, 5, 10, 20):
        yield f"range{n}", f"{n}-session high-low range, ATR", (H.rolling(n).max() - L.rolling(n).min()) / A
    sd = C.rolling(20).std() / x.s20
    yield "bbw_pct", "Bollinger width, rank within its last 120 sessions (0-1)", sd.rolling(120, min_periods=60).rank(pct=True)
    rng = H - L
    yield "bar_atr", "Prior day's high-low range, ATR", rng / A
    yield "bar_pct", "Prior day's high-low range, % of price", rng / C * 100
    yield "nr7", "Prior day had the narrowest range of 7 (1/0)", (rng <= rng.rolling(7).min()).astype(float)
    yield "inside", "Prior day was an inside day (1/0)", ((H <= H.shift(1)) & (L >= L.shift(1))).astype(float)
    yield "close_tight3", "Spread of the last 3 closes, ATR", (C.rolling(3).max() - C.rolling(3).min()) / A
    names = {"chop14": "Choppiness Index, 14 sessions", "line_slope": "Slope of a 20-session trend line, ATR a day",
             "line_dev": "Scatter of closes around that line, ATR", "tr_cv": "Unevenness of daily ranges, 20 sessions",
             "big_bar": "Largest daily range of 20 sessions, ATR", "gappiness": "Average overnight gap size, ATR",
             "ema_cross40": "Times it crossed the 21EMA in 40 sessions", "above10_share": "Share of 20 closes above the 10EMA",
             "ll_breaks": "Share of 20 sessions that broke a 5-day low", "pullback_atr": "Deepest pullback in 40 sessions, ATR",
             "down_up_range": "Range on down days / up days, 20 sessions", "down_up_vol": "Volume on down days / up days, 20 sessions",
             "orderly": "Orderliness score, 0-1 (radar_measures)"}
    for k, v in rm.orderly_features(x.O, H, L, C, x.V, A).items():
        yield k, names[k], v


def volume(x):
    C, V, H, L = x.C, x.V, x.H, x.L
    v50 = _sma(V, 50)
    yield "dvol", "20-session average dollar volume, $M", _sma(C * V, 20) / 1e6
    yield "dvol_rank", "Dollar volume against all stocks that day, 0 to 1 (1 = most traded)", _sma(C * V, 20).rank(axis=1, pct=True)
    yield "dvol_growth", "Dollar volume, 20 sessions / 120 sessions", _sma(C * V, 20) / _sma(C * V, 120)
    yield "dvol_yr", "Dollar volume, 20 sessions / the 20 a year (252 sessions) earlier", _sma(C * V, 20) / _sma(C * V, 20).shift(252)
    yield "dvol_rank_chg60", "Change in dollar volume rank over 60 sessions, 0 to 1 scale (+ = climbing)", (lambda q: q - q.shift(60))(_sma(C * V, 20).rank(axis=1, pct=True))
    yield "dvol_new1b", "Sessions of the last 252 at $1B or more a day (20-session average)", (_sma(C * V, 20) >= 1e9).astype(float).rolling(252, min_periods=60).sum()
    # NOT the chart's price: Yahoo rewrites old prices for later splits, so a stock that soared and split looks cheap years
    # before. That alone made "cheap stocks win" (stocks that split later: +0.71R against +0.16R).
    yield "price", "Share price on the screen that day, $ (later splits undone)", C * x.unsplit
    yield "vdry3", "3-day volume / 50-day average", _sma(V, 3) / v50
    yield "vol10_50", "10-day volume / 50-day average", _sma(V, 10) / v50
    yield "rvol_prior", "Prior day's volume / 50-day average", V / v50
    r = C.diff()
    big = V > V.shift(1)
    yield "distribution25", "Distribution days (down on higher volume) in 25 sessions", ((r < 0) & big).astype(float).rolling(25).sum()
    yield "accumulation25", "Up days on higher volume in 25 sessions", ((r > 0) & big).astype(float).rolling(25).sum()
    clv = ((C - L) - (H - C)) / (H - L).where(H > L)
    yield "clv5", "Where the last 5 closes sat in their ranges, -1 to +1", clv.rolling(5, min_periods=3).mean()
    yield "clv20", "Same over 20 sessions", clv.rolling(20, min_periods=10).mean()
    yield "money_flow20", "Chaikin money flow, 20 sessions", (clv * V).rolling(20, min_periods=10).sum() / V.rolling(20, min_periods=10).sum()
    yield "bigvol_up", "The heaviest day of the last 40 closed up (1/0)", at_heaviest((r > 0).astype(float), V)


def at_heaviest(flag, V, n=40, least=20):
    """PURE. `flag` read on the heaviest-volume session of the last n, per session and stock."""
    v = np.vstack([np.full((n - 1, V.shape[1]), -1.0), V.fillna(-1).to_numpy(float)])
    top = np.lib.stride_tricks.sliding_window_view(v, n, axis=0).argmax(-1) + np.arange(len(V))[:, None] - (n - 1)
    out = np.take_along_axis(flag.to_numpy(float), np.maximum(top, 0), 0)
    return pd.DataFrame(out, V.index, V.columns).where(V.rolling(n, min_periods=1).count() >= least)


def pullback(x):
    H, L, C, V, A = x.H, x.L, x.C, x.V, x.A
    hi20 = H.rolling(20).max()
    yield "depth20", "Prior close below the 20-session high, ATR", (hi20 - C) / A
    yield "low_depth10", "10-session low below the 40-session high, ATR", (H.rolling(40).max() - L.rolling(10).min()) / A
    yield "since_hi20", "Sessions since the 20-session high", since(H >= hi20).clip(upper=20)
    yield "since_hi60", "Sessions since the 60-session high", since(H >= H.rolling(60).max()).clip(upper=60)
    yield "down_days10", "Down closes in the last 10 sessions", (C.diff() < 0).astype(float).rolling(10).sum()
    yield "down_run", "Down closes in a row", streak(C.diff() < 0)
    yield "rsi14", "RSI(14)", _rsi(C, 14)
    yield "rsi2", "RSI(2)", _rsi(C, 2)
    yield "leg40", "40-session high / low", H.rolling(40).max() / L.rolling(40).min()
    yield "leg_retraced", "Share of the 40-session range given back at the 10-session low", (H.rolling(40).max() - L.rolling(10).min()) / (H.rolling(40).max() - L.rolling(40).min())
    yield "low10_vs50", "10-session low above the 50-day, ATR", (L.rolling(10).min() - x.s50) / A
    yield "worst_day10", "Worst one-day drop in 10 sessions, ATR", -(C.diff() / A.shift(1)).rolling(10).min()
    yield "spike40", "Largest one-day gain in 40 sessions, ATR", (C.diff() / A.shift(1)).rolling(40).max()
    gap_up, gap_dn = L - C.shift(1), C.shift(1) - H
    yield "gaps_up60", "Up gaps of 0.5 ATR or more left open that day, 60 sessions", (gap_up >= .5 * A).astype(float).rolling(60).sum()
    yield "gaps_dn60", "Down gaps of 0.5 ATR or more left open that day, 60 sessions", (gap_dn >= .5 * A).astype(float).rolling(60).sum()
    yield "bursts60", "Days up 4%+ on higher volume in 60 sessions", ((C.pct_change(fill_method=None) >= .04) & (V > V.shift(1))).astype(float).rolling(60).sum()
    yield "higher_low", "10-session low above the 10 sessions before it (1/0)", (L.rolling(10).min() > L.shift(10).rolling(10).min()).astype(float)
    yield "tests50", "Days whose low came within 0.25 ATR of the 50-day, 40 sessions", ((L - x.s50).abs() <= .25 * A).astype(float).rolling(40).sum()


def entry_day(x):
    """Read at the ENTRY day's close."""
    O, H, L, C, V, A = x.O, x.H, x.L, x.C, x.V, x.A.shift(1)
    pc = C.shift(1)
    yield "d_change", "Entry day's change, ATR", (C - pc) / A
    yield "d_gap", "Entry day's opening gap, ATR", (O - pc) / A
    yield "d_range", "Entry day's range, ATR", (H - L) / A
    yield "d_close_pos", "Where it closed in the day's range, 0-1", (C - L) / (H - L).where(H > L)
    yield "d_body", "Close minus open, ATR", (C - O) / A
    yield "d_rvol", "Entry day's volume / 50-day average", V / _sma(V, 50).shift(1)
    yield "d_vol_vs_prior", "Entry day's volume / the day before's", V / V.shift(1).where(V.shift(1) > 0)
    yield "d_over_pdh", "Closed over the prior day's high (1/0)", (C > H.shift(1)).astype(float)
    yield "d_over_hi5", "Closed over the 5-day high (1/0)", (C > H.shift(1).rolling(5).max()).astype(float)
    yield "d_under_pdl", "Went under the prior day's low (1/0)", (L < L.shift(1)).astype(float)
    yield "d_vs_spy", "Entry day's % change minus SPY's", (C / pc - 1).sub(x.spy["close"].pct_change(), axis=0) * 100
    n = sum((C > getattr(x, k)).astype(float) for k in ("e9", "e21", "s50", "s200"))
    yield "d_mas_above", "Averages it closed above (9, 21, 50, 200)", n
    yield "d_mas_won", "Averages it closed above that it was under the day before", sum(((C > getattr(x, k)) & (pc <= getattr(x, k).shift(1))).astype(float) for k in ("e9", "e21", "s50", "s200"))
    yield "d_ext21", "Entry close above the 21EMA, ATR", (C - x.e21) / A
    yield "d_ext50", "Entry close above the 50-day, ATR", (C - x.s50) / A
    yield "d_spy", "SPY's change that day, %", x.spy["close"].pct_change() * 100
    yield "d_breadth", "Share of all stocks up that day", (C > pc).astype(float).where(pc.notna()).mean(axis=1)
    yield "d_weekday", "Day of the week, Monday 0", pd.Series(C.index.dayofweek.astype(float), index=C.index)


def _per_group(f, mem, how):
    """PURE. Each group's median / mean across its members, handed back to every member (a stock in two groups gets the later one)."""
    out = pd.DataFrame(np.nan, index=f.index, columns=f.columns)
    for v in mem.values():
        out[v] = np.repeat(getattr(f[v], how)(axis=1).to_numpy(float)[:, None], len(v), 1)
    return out


def group(x):
    C = _in(x, x.C)
    rs20, score = x.tt["rs"], _in(x, rs_score(x.C))
    for tag, word, mem in (("ind", "Industry", x.industry), ("th", "Best theme", x.theme)):
        if not mem:
            continue
        M = rm.group_measures(C, x.V, mem, x.spy["close"])
        rank = M["g_ret20"].rank(axis=1, pct=True)
        R = {"ret20": (f"{word}'s 20-session return, %", M["g_ret20"]), "rank20": (f"{word}'s rank by that return, 1 = best", rank),
             "p21": (f"{word}: % of stocks above the 21EMA", M["p21"]), "p21_chg10": (f"{word}: change in that share over 10 sessions", M["p21_chg10"]),
             "p50": (f"{word}: % of stocks above the 50-day", M["p50"]), "hi20": (f"{word}: % of stocks at a 20-session high", M["p_hi20"]),
             "ext21": (f"{word} basket above its 21EMA, %", M["g_ext21"]), "flow": (f"{word}: share of dollar volume on up days", M["flow_up20"]),
             "dvol": (f"{word}: dollar volume, 10 / 50 sessions", M["dvol_ratio"])}
        of: dict = {}
        for g, v in mem.items():
            for s in v:
                of.setdefault(s, []).append(g)
        cols = list(rank.columns)
        rk = rank.fillna(-1).to_numpy()
        best = {s: rk[:, [cols.index(g) for g in gs]].argmax(1) for s, gs in of.items()}
        row = np.arange(len(C))
        for k, (text, X) in R.items():
            a, out = X[cols].to_numpy(float), np.full(C.shape, np.nan)
            for i, s in enumerate(C.columns):
                if s in of:
                    out[:, i] = a[row, np.array([cols.index(g) for g in of[s]])[best[s]]]
            yield f"{tag}_{k}", text, pd.DataFrame(out, index=C.index, columns=C.columns)
        if tag == "ind":
            out = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
            cnt = pd.DataFrame(0.0, index=C.index, columns=C.columns)
            first = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
            for v in mem.values():
                out[v] = rs20[v].rank(axis=1, pct=True)
                first[v] = (score[v].rank(axis=1, ascending=False, method="min") == 1).astype(float).where(score[v].notna())
                cnt[v] = np.repeat(x.on[v].sum(axis=1).to_numpy(float)[:, None], len(v), 1)
            yield "ind_leader", "Stock's RS rank inside its industry, 1 = best", out
            yield "ind_first", "Highest RS score in its industry, ties broken by the unrounded score (1/0)", first
            yield "ind_on_list", "Stocks from its industry on the Top 30", cnt
            # the industry's typical stock (median), not its basket: one runaway name can't stand in for the group
            own = lambda v: _in(x, v)  # noqa: E731
            med = {"ind_med5": ("5-session return, %", own(_ret(x.C, 5))), "ind_med20": ("20-session return, %", own(_ret(x.C, 20))), "ind_med60": ("60-session return, %", own(_ret(x.C, 60))),
                   "ind_med_ext50": ("distance above its 50-day, ATR", own((x.C - x.s50) / x.A)), "ind_med_slope50": ("50-day change over 10 sessions, %", own(_slope(x.s50, 10))),
                   "ind_med_rs": ("RS rating", rs20)}
            for k, (what, f) in med.items():
                out = _per_group(f, mem, "median")
                yield k, f"Industry's median stock: {what}", out
                if k == "ind_med20":
                    yield "vs_ind_med20", "Stock's 20-session return minus its industry's median stock's, points", f - out
            share = {"ind_p200": ("above the 200-day", (x.C > x.s200).where(x.s200.notna())), "ind_order": ("with 21 over 50 over 200-day", ((x.e21 > x.s50) & (x.s50 > x.s200)).where(x.s200.notna())),
                     "ind_up50": ("whose 50-day is rising", (x.s50 > x.s50.shift(10)).where(x.s50.shift(10).notna())), "ind_up1": ("that closed up the day before", (x.C > x.C.shift(1)).where(x.C.shift(1).notna()))}
            for k, (what, f) in share.items():
                yield k, f"Industry: % of stocks {what}", _per_group(own(f.astype(float)), mem, "mean") * 100


def market(x):
    C = _in(x, x.C)
    for k, d in (("spy", x.spy), ("qqq", x.qqq)):
        c, up = d["close"], k.upper()
        yield f"{k}_ext21", f"{up} above its 21EMA, %", (c / _ema(c, 21) - 1) * 100
        yield f"{k}_ext50", f"{up} above its 50-day, %", (c / _sma(c, 50) - 1) * 100
        yield f"{k}_ext200", f"{up} above its 200-day, %", (c / _sma(c, 200) - 1) * 100
        yield f"{k}_ret20", f"{up} 20-session return, %", _ret(c, 20)
        yield f"{k}_dd", f"{up} below its 52-week closing high, %", (c / c.rolling(252, min_periods=60).max() - 1) * 100
        m = {n: _ema(c, n) if n < 50 else _sma(c, n) for n in (21, 50, 200)}
        for n, back in ((21, 5), (50, 10), (200, 20)):
            yield f"{k}_slope{n}", f"{up}'s {n}-day average, % change over {back} sessions", _slope(m[n], back)
        yield f"{k}_order", f"{up}: price over 21, 21 over 50, 50 over 200-day, 0-3", ((c > m[21]).astype(float) + (m[21] > m[50]) + (m[50] > m[200])).where(m[200].notna())
        up_ = {n: m[n] > m[n].shift(back) for n, back in ((21, 5), (50, 10), (200, 20))}
        known = m[200].shift(20).notna()
        yield f"{k}_turn50", f"{up} back over a 50-day average that still falls (1/0)", ((c > m[50]) & ~up_[50]).astype(float).where(known)
        yield f"{k}_trend", f"{up}: 1 = price, 21, 50, 200-day in order and all rising, -1 = the reverse, all falling, else 0", (
            ((c > m[21]) & (m[21] > m[50]) & (m[50] > m[200]) & up_[21] & up_[50] & up_[200]).astype(float)
            - ((c < m[21]) & (m[21] < m[50]) & (m[50] < m[200]) & ~up_[21] & ~up_[50] & ~up_[200]).astype(float)).where(known)
        yield f"{k}_off_low60", f"{up} above its 60-session closing low, %", (c / c.rolling(60).min() - 1) * 100
        yield f"{k}_worst60", f"{up}'s deepest drop from a 52-week high within the last 60 sessions, %", ((c / c.rolling(252, min_periods=60).max() - 1) * 100).rolling(60).min()
        r = c.pct_change()
        yield f"{k}_vol20", f"{up} daily volatility, 20 sessions, %", r.rolling(20).std() * 100
    yield "qqq_rsi", "QQQ RSI(14)", _rsi(x.qqq[["close"]], 14)["close"]
    yield "qqq_vs_spy20", "QQQ minus SPY, 20-session return", _ret(x.qqq["close"], 20) - _ret(x.spy["close"], 20)
    for n, m in ((21, x.e21), (50, x.s50), (200, x.s200)):
        b = (C > m).astype(float).where(m.notna() & C.notna()).mean(axis=1) * 100
        yield f"breadth{n}", f"% of all stocks above the {n}-day", b
        yield f"breadth{n}_chg10", "Change in that share over 10 sessions", b - b.shift(10)
    lo = _in(x, (x.C <= x.C.rolling(252, min_periods=120).min()).astype(float)).mean(axis=1)
    yield "nh_nl", "% of all stocks at a 52-week high minus % at a low", (_in(x, x.tt["nh"].astype(float)).mean(axis=1) - lo) * 100
    on = x.on.where(x.on)
    yield "list_ret20", "Top 30 list: median 20-session return, %", _ret(x.C, 20).where(x.on).median(axis=1)
    yield "list_under21", "Top 30 list: share under the 21EMA", (x.C < x.e21).astype(float).where(x.on).mean(axis=1)
    f5 = (x.C / x.C.shift(5) - 1).where(x.on.shift(5, fill_value=False).astype(bool))
    yield "list_follow5", "How the Top 30 of 5 sessions ago has done since, median %", f5.median(axis=1) * 100
    del on


def listing(x):
    on, rs = x.on, x.tt["rs"]
    yield "since_list", "Sessions since it was on the Top 30 (0 = on it)", since(on)
    yield "list_days20", "Days on the Top 30 in the last 20", on.astype(float).rolling(20, min_periods=1).sum()
    yield "list_days120", "Days on the Top 30 in the last 120", on.astype(float).rolling(120, min_periods=1).sum()
    yield "list_first", "Sessions since it first joined within the last 250", (on.astype(float).rolling(250, min_periods=1).apply(lambda a: len(a) - 1 - a.argmax() if a.any() else np.nan, raw=True))
    yield "rs_off_best25", "RS rating below its best of 25 sessions", rs.rolling(25, min_periods=5).max() - rs
    was = x.C.where(on).ffill(limit=60)
    yield "vs_last_list", "Price vs its last close on the Top 30, ATR", (x.C - was) / x.A


def weekly(x):
    """Read on finished weeks only (the last session of each calendar week), so a value stands until the next week closes.
    The two `wtd_` facts are the running week up to the close before the entry."""
    C, V = x.C, x.V
    wk = C.index.to_period("W-SUN")
    end = np.r_[wk[1:] != wk[:-1], C.index[-1].dayofweek == 4]        # the newest week counts once it reached Friday
    days = C.index[end]
    W = lambda d, how: getattr(d.groupby(wk), how)().set_axis(C.index[~wk.duplicated(keep="last")]).loc[days]  # noqa: E731
    wc, wh, wl, wo, wv = W(C, "last"), W(x.H, "max"), W(x.L, "min"), W(x.O, "first"), W(V.fillna(0), "mean").where(W(V, "count") > 0)
    daily = lambda w: w.astype(float).reindex(C.index).ffill()        # noqa: E731
    up, rng = wc > wc.shift(1), wh - wl
    tr = np.maximum(wh, wc.shift(1)) - np.minimum(wl, wc.shift(1))
    atr, s10, s40, v10 = _sma(tr, 10), _sma(wc, 10), _sma(wc, 40), _sma(wv, 10)
    big = wv > v10
    yield "w_vol10", "Last week's volume / its 10-week average (per session)", daily(wv / v10.shift(1))
    yield "w_vol3_10", "Last 3 weeks' volume / 10-week average", daily(_sma(wv, 3) / v10)
    yield "w_vol_low10", "Last week's volume was the lowest of 10 weeks (1/0)", daily((wv <= wv.rolling(10).min()).where(v10.notna()))
    yield "w_updown_vol10", "Share of 10 weeks' volume traded in up weeks", daily(_sma(wv.where(up, 0), 10) / v10)
    yield "w_accum10", "Up weeks minus down weeks on above-average volume, last 10", daily(((up & big).astype(float) - (~up & big).astype(float)).rolling(10).sum())
    yield "w_heaviest_up", "The heaviest week of the last 26 closed up (1/0)", daily(at_heaviest(up.astype(float), wv, 26, 20))
    yield "w_since_heaviest", "Weeks since the heaviest week of the last 26", daily(wv.rolling(26).apply(lambda a: len(a) - 1 - a.argmax(), raw=True))
    yield "w_dvol4_26", "Dollar volume, last 4 weeks / 26 weeks", daily(_sma(wc * wv, 4) / _sma(wc * wv, 26))
    yield "w_down_vol", "Volume in the last down week / the last up week", daily(wv.where(~up).ffill() / wv.where(up).ffill())
    yield "wtd_vol", "This week so far: volume per session / 10-week average", V.groupby(wk).cumsum() / V.notna().groupby(wk).cumsum() / daily(v10)
    yield "wtd_ret", "This week so far, % (for a Monday entry, the full week before)", (C / daily(wc).shift(1) - 1) * 100
    yield "w_run_up", "Weeks up in a row", daily(streak(up))
    yield "w_run_down", "Weeks down in a row", daily(streak(wc < wc.shift(1)))
    yield "w_up13", "Up weeks in the last 13", daily(up.astype(float).rolling(13).sum())
    yield "w_ext10", "Close vs the 10-week average, weekly ATRs", daily((wc - s10) / atr)
    yield "w_slope10", "10-week average, % change over 4 weeks", daily(_ret(s10, 4))
    yield "w_ext40", "Close vs the 40-week average, %", daily((wc / s40 - 1) * 100)
    yield "w_above10_run", "Weeks in a row closing above the 10-week average", daily(streak(wc > s10))
    yield "w_test10", "Weeks of the last 10 that touched the 10-week average and closed above it", daily(((wl <= s10) & (wc > s10)).astype(float).rolling(10).sum())
    yield "w_inside", "Last week traded inside the week before (1/0)", daily((wh <= wh.shift(1)) & (wl >= wl.shift(1)))
    yield "w_tight3", "Spread of the last 3 weekly closes, weekly ATRs", daily((wc.rolling(3).max() - wc.rolling(3).min()) / atr)
    yield "w_range", "Last week's range / its 10-week average", daily(rng / _sma(rng, 10))
    yield "w_close_pos", "Where last week closed in its range, 0 low to 1 high", daily((wc - wl) / rng.where(rng > 0))
    yield "w_body", "Last week's close vs its open, weekly ATRs", daily((wc - wo) / atr)
    yield "w_since_hi52", "Weeks since the highest weekly close of 52", daily(wc.rolling(52, min_periods=40).apply(lambda a: len(a) - 1 - a.argmax(), raw=True))
    yield "w_rsi14", "Weekly RSI(14)", daily(_rsi(wc, 14))
    line = wc.div(x.spy["close"].loc[days], axis=0)
    yield "w_rsl_hi26", "RS line vs SPY at a 26-week weekly high (1/0)", daily(line >= line.rolling(26).max())


def character(x):
    """The change-of-character read (scripts/char_read.py), as of each close."""
    held, turn = ({ma: np.zeros(x.C.shape) for ma in ("e21", "s50")} for _ in range(2))
    for j, s in enumerate(x.C.columns):
        ok = np.nonzero(x.C[s].notna().to_numpy())[0]
        if len(ok) < 70:
            continue
        h, l, c = (f[s].to_numpy(float)[ok[0]:] for f in (x.H, x.L, x.C))
        ln = cr.lines(h, l, c)
        for ma in held:
            t: list = []
            cr.read(h, l, c, ln[ma], ln["atr"], track=t)
            held[ma][ok[0]:, j], turn[ma][ok[0]:, j] = zip(*t)
    df = lambda a: pd.DataFrame(a, index=x.C.index, columns=x.C.columns)  # noqa: E731
    yield "cc50_res", "Times the 50-day has held the stock down in this stretch under it", df(np.maximum(-held["s50"], 0))
    yield "cc50_sup", "Times the 50-day has held the stock up in this stretch over it", df(np.maximum(held["s50"], 0))
    yield "cc21_res", "Times the 21EMA has held the stock down in this stretch under it", df(np.maximum(-held["e21"], 0))
    yield "cc21_turn", "21EMA's last change of character still stands: 1 now support, -1 now resistance", df(turn["e21"])
    ext, run, before = (np.full(x.C.shape, np.nan) for _ in range(3))
    for j, s in enumerate(x.C.columns):         # CC-WEEK: the 30-week average, as of the last finished week
        ok = np.nonzero(x.C[s].notna().to_numpy())[0]
        if len(ok) < 5 * cr.WEEK_MA + 10:
            continue
        w = cr.weekly(pd.DataFrame({"high": x.H[s], "low": x.L[s], "close": x.C[s]}).iloc[ok[0]:])
        c, line, atr = w["close"].to_numpy(float), w["close"].rolling(cr.WEEK_MA).mean().to_numpy(), cr.lines(w["high"], w["low"], w["close"])["atr"]
        r, b, n = np.full(len(c), np.nan), np.full(len(c), np.nan), 0
        was = np.nan
        for i in range(cr.WEEK_MA - 1, len(c)):
            up = c[i] >= line[i]
            if n and up != (n > 0):
                was, n = (-n if up else np.nan), 0
            n += 1 if up else -1
            r[i], b[i] = n, was
        at = np.searchsorted(w["last"].to_numpy(), np.arange(len(x.C) - ok[0]), side="right") - 1
        for out, v in ((ext, (c - line) / atr), (run, r), (before, b)):
            out[ok[0]:, j] = np.where(at >= 0, v[np.maximum(at, 0)], np.nan)
    yield "w30_ext", "Last week's close vs the 30-week average, weekly ATRs", df(ext)
    yield "w30_run", "Weeks in a row closing above the 30-week average (minus = below)", df(run)
    yield "w30_before", "While above the 30-week average: weeks in a row it had closed below before", df(before)


FAMILIES = {"strength": strength, "trend": trend, "volatility": volatility, "volume": volume, "pullback": pullback,
            "entry day": entry_day, "group": group, "market": market, "list": listing, "weekly": weekly,
            "character": character}


def catalog(x, families=None):
    """Yields (family, name, definition, value)."""
    for fam in families or FAMILIES:
        for name, text, v in FAMILIES[fam](x):
            yield fam, name, text, v


def read(x, family: str, row: np.ndarray, col: np.ndarray) -> tuple[dict, dict]:
    """({name: value per trade}, {name: definition}) for trades entered on session `row` in ticker column `col`."""
    at = row if family == "entry day" else row - 1
    vals, text = {}, {}
    for _, name, t, v in catalog(x, [family]):
        a = v.to_numpy(float)
        vals[name], text[name] = (a[at] if a.ndim == 1 else a[at, col]).astype("float32"), t
    return vals, text
