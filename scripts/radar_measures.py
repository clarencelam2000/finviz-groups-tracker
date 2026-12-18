"""radar_measures.py — measures of orderly price action, group participation and group follow-through.

THEME-RADAR-MEASURES (owner, 2026-12-14): "definitions, criteria, methodology is very important".
Every measure here has one written definition (below and in knowledge/theme-radar-study-2026-12.md
§ Definitions). All are PURE functions of daily OHLCV panels (index = session date, columns =
symbols) and read only data up to and including each row's close: nothing looks ahead.

ATR = simple 14-session mean of the true range (as in analyze_radar_tails.atr).

Why new orderliness measures. The first try (`lin20` = signed R² of 20 log closes on time) has two
faults: (1) it uses closes only, so a stock that whips 3 ATR intraday and closes on a line scores
"orderly"; (2) R² mixes speed and noise: for a fixed window it is a function of slope ÷ scatter,
so a fast noisy run and a slow clean drift can score the same. Below, speed and noise are separate
numbers in ATR units, and the bar-level measures look at ranges, gaps, wicks under the averages
and how often support breaks.

Research only; nothing here is read by the app.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

# ── Window constants (README § Theme radar; change and re-run the study) ───
CHOP_N = 14            # Choppiness Index window (Dreiss's standard)
LINE_N = 20            # trend-line fit window for line_slope / line_dev
BAR_N = 20             # window for bar-shape measures (tr_cv, big_bar, gappiness, ll_breaks, ...)
CROSS_N = 40           # window for counting 21 EMA crossings
LL_LOOKBACK = 5        # a "support break" = low under the lowest low of the prior N sessions
PULLBACK_N = 40        # window for the deepest pullback from a running 20-session high
PART_CHG_N = 10        # participation change window (p21 now vs N sessions ago)
RANK_CHG_NS = (5, 10)  # rank-change windows for g_rank_chg5 / g_rank_chg10 (sessions; PWA Ranks "Change vs" 5d/10d)
GROUP_RET_N = 20       # basket / RS windows
FLOW_N = 20            # up-volume share window
DVOL_SHORT, DVOL_LONG = 10, 50   # group dollar-volume ratio windows
# Components of the composite `orderly` score: (measure, sign); +1 = higher is more orderly.
ORDERLY_PARTS = (("chop14", -1), ("line_dev", -1), ("tr_cv", -1), ("big_bar", -1), ("gappiness", -1),
                 ("ema_cross40", -1), ("ll_breaks", -1), ("pullback_atr", -1), ("down_up_range", -1))
ORDERLY_MIN_PARTS = 7  # a name needs this many of the 9 parts that day (a stock with no down days has no down_up_range)


def true_range(H, L, C):
    """max(high − low, |high − prior close|, |low − prior close|); the first bar is high − low."""
    pc = C.shift(1)
    return np.fmax(np.fmax(H - L, (H - pc).abs()), (L - pc).abs())


def _roll_line(y: pd.DataFrame, n: int):
    """Least-squares line of y on time over the last n rows: (slope per row, residual std)."""
    t = pd.DataFrame(np.broadcast_to(np.arange(len(y), dtype=float)[:, None], y.shape).copy(),
                     index=y.index, columns=y.columns)
    r = lambda x: x.rolling(n, min_periods=n).mean()  # noqa: E731
    mt, my = r(t), r(y)
    cov = r(t * y) - mt * my
    vt = (n * n - 1) / 12.0
    slope = cov / vt
    vy = r(y * y) - my * my
    res_var = (vy - cov * cov / vt).clip(lower=0) * n / (n - 2)
    return slope, np.sqrt(res_var)


def orderly_features(O, H, L, C, V, A) -> dict[str, pd.DataFrame]:
    """Stock orderliness / choppiness measures. Definitions:

    chop14        Choppiness Index = 100·log10(Σ TR over 14 / (highest high − lowest low over 14))
                  ÷ log10(14). ~38 or less = trending, ~62 or more = choppy.
    line_slope    slope of a least-squares line through the last 20 log closes, as ATR per session
                  (slope × close ÷ ATR). Trend SPEED.
    line_dev      standard deviation of the closes around that line, in ATR. Trend NOISE: how far
                  closes wander from the line. Small = closes hug a line.
    tr_cv         std ÷ mean of the true range over 20 sessions. Small = even-sized bars.
    big_bar       largest true range of the last 20 sessions ÷ ATR. Large = a shock bar.
    gappiness     mean |open − prior close| ÷ ATR over 20 sessions.
    ema_cross40   times the close crossed the 21 EMA (either way) in the last 40 sessions.
    above10_share share of the last 20 closes above the 10 EMA.
    ll_breaks     share of the last 20 sessions whose low undercut the lowest low of the 5 sessions
                  before: how often recent support breaks.
    pullback_atr  deepest close below its running 20-session closing high in the last 40 sessions,
                  in ATR (as of each day).
    down_up_range mean true range on down-close days ÷ on up-close days, last 20 sessions. Below 1
                  = pullback days are quieter than advance days.
    down_up_vol   mean volume on down-close days ÷ on up-close days, last 20 sessions.
    orderly       composite: the mean, over ORDERLY_PARTS, of each measure's cross-sectional
                  percentile that day (signed so higher = more orderly). 0..1. Equal weights, fixed
                  before any result was seen.
    """
    tr = true_range(H, L, C)
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    hh, ll = H.rolling(CHOP_N, min_periods=CHOP_N).max(), L.rolling(CHOP_N, min_periods=CHOP_N).min()
    chop = 100 * np.log10(tr.rolling(CHOP_N, min_periods=CHOP_N).sum() / (hh - ll).where(hh > ll)) / np.log10(CHOP_N)
    slope, rstd = _roll_line(np.log(C.where(C > 0)), LINE_N)
    up = C > C.shift(1)
    dn = C < C.shift(1)
    side = (C > e21).astype(float).where(e21.notna())
    crosses = (side.diff().abs() == 1).astype(float).where(side.notna()).rolling(CROSS_N, min_periods=CROSS_N).sum()
    prior_low = L.shift(1).rolling(LL_LOOKBACK, min_periods=LL_LOOKBACK).min()
    dd = (C.rolling(20, min_periods=20).max() - C) / A
    m = lambda x: x.rolling(BAR_N, min_periods=BAR_N).mean()  # noqa: E731
    out = {
        "chop14": chop,
        "line_slope": slope * C / A,
        "line_dev": rstd * C / A,
        "tr_cv": tr.rolling(BAR_N, min_periods=BAR_N).std() / tr.rolling(BAR_N, min_periods=BAR_N).mean(),
        "big_bar": tr.rolling(BAR_N, min_periods=BAR_N).max() / A,
        "gappiness": m((O - C.shift(1)).abs()) / A,
        "ema_cross40": crosses,
        "above10_share": m((C > e10).astype(float).where(e10.notna())),
        "ll_breaks": m((L < prior_low).astype(float).where(prior_low.notna())),
        "pullback_atr": dd.rolling(PULLBACK_N, min_periods=PULLBACK_N).max(),
        "down_up_range": _cond_mean(tr, dn) / _cond_mean(tr, up),
        "down_up_vol": _cond_mean(V, dn) / _cond_mean(V, up),
    }
    out["orderly"] = orderly_score(out)
    return out


def _cond_mean(x: pd.DataFrame, cond: pd.DataFrame, n: int = BAR_N) -> pd.DataFrame:
    """Mean of x over the days in the last n where cond is true (NaN when there are none)."""
    s = x.where(cond, 0.0).rolling(n, min_periods=n).sum()
    k = cond.astype(float).rolling(n, min_periods=n).sum()
    return s / k.where(k > 0)


def orderly_score(feat: dict[str, pd.DataFrame], parts=ORDERLY_PARTS, min_parts=ORDERLY_MIN_PARTS) -> pd.DataFrame:
    """PURE. Mean of the signed cross-sectional percentiles (0..1, 1 = most orderly that day) of
    the measures in `parts`; NaN when fewer than `min_parts` of them exist for that name and day."""
    pct = [feat[k].rank(axis=1, pct=True) if s > 0 else 1 - feat[k].rank(axis=1, pct=True) for k, s in parts]
    stack = np.stack([p.to_numpy() for p in pct])
    cnt = np.sum(~np.isnan(stack), axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(stack, axis=0)
    ref = pct[0]
    return pd.DataFrame(np.where(cnt >= min_parts, mean, np.nan), index=ref.index, columns=ref.columns)


def basket_index(C: pd.DataFrame, cols: list[str]) -> pd.Series:
    """Equal-weight basket: cumulative product of the mean daily return of the members that have a
    return that day (members join as their history starts). Starts at 1."""
    r = C[cols].pct_change(fill_method=None).mean(axis=1, skipna=True).fillna(0.0)
    return (1 + r).cumprod()


def group_measures(C, V, mem: dict[str, list[str]], spy_close: pd.Series | None) -> dict[str, pd.DataFrame]:
    """Group participation / strength / money-flow measures, one DataFrame per measure
    (index = date, columns = group). Members = today's Finviz list (survivorship). Definitions:

    p21         % of members closing above their 21 EMA.
    p50         % of members closing above their 50 SMA.
    p_hi20      % of members at a 20-session closing high.
    p_rs20      % of members whose 20-session return beats SPY's.
    p21_chg10   p21 now minus p21 10 sessions ago (participation expanding).
    g_ret20     equal-weight basket return over 20 sessions, %.
    g_rs20      g_ret20 minus SPY's 20-session return, pp.
    g_ext21     basket's % distance above its own 21 EMA.
    flow_up20   up-volume share: dollar volume on up-close days ÷ all dollar volume, all members,
                last 20 sessions. Above 0.5 = more money traded on up days.
    dvol_ratio  group dollar volume, 10-session mean ÷ 50-session mean.
    g_rank_chgN rank of g_ret20 among all groups N sessions ago minus today (+ = climbed), N in RANK_CHG_NS.
    basket      the basket index itself (for follow-through gates).
    """
    e21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    s50 = C.rolling(50, min_periods=50).mean()
    hi20 = C.rolling(20, min_periods=20).max()
    r20 = C / C.shift(GROUP_RET_N) - 1
    spy20 = (spy_close / spy_close.shift(GROUP_RET_N) - 1).reindex(C.index) if spy_close is not None else None
    dv = C * V
    upd = dv.where(C > C.shift(1), 0.0)
    pct = lambda b, ok: (b & ok).sum(axis=1) / ok.sum(axis=1).replace(0, np.nan) * 100  # noqa: E731
    cols = {k: {} for k in ("p21", "p50", "p_hi20", "p_rs20", "g_ret20", "g_rs20", "g_ext21", "flow_up20",
                             "dvol_ratio", "basket")}
    for g, ss in mem.items():
        c = C[ss]
        cols["p21"][g] = pct(c > e21[ss], e21[ss].notna() & c.notna())
        cols["p50"][g] = pct(c > s50[ss], s50[ss].notna() & c.notna())
        cols["p_hi20"][g] = pct(c >= hi20[ss], hi20[ss].notna() & c.notna())
        if spy20 is not None:
            cols["p_rs20"][g] = pct(r20[ss].gt(spy20, axis=0), r20[ss].notna())
        b = basket_index(C, ss)
        cols["basket"][g] = b
        gr = (b / b.shift(GROUP_RET_N) - 1) * 100
        cols["g_ret20"][g] = gr
        if spy20 is not None:
            cols["g_rs20"][g] = gr - spy20 * 100
        be = b.ewm(span=21, adjust=False, min_periods=21).mean()
        cols["g_ext21"][g] = (b / be - 1) * 100
        tot = dv[ss].sum(axis=1, min_count=1)
        cols["flow_up20"][g] = upd[ss].sum(axis=1).rolling(FLOW_N, min_periods=FLOW_N).sum() / \
            tot.rolling(FLOW_N, min_periods=FLOW_N).sum()
        cols["dvol_ratio"][g] = tot.rolling(DVOL_SHORT, min_periods=DVOL_SHORT).mean() / \
            tot.rolling(DVOL_LONG, min_periods=DVOL_LONG).mean()
    out = {k: pd.DataFrame(v, index=C.index) for k, v in cols.items() if v}
    out["p21_chg10"] = out["p21"] - out["p21"].shift(PART_CHG_N)
    # GROUP-DETAIL (2026-12-18): rank climbers, the Themes → Ranks "Climbers" sort. Rank 1 = best
    # g_ret20 that day among all groups; change = rank N sessions ago minus rank now (+ = moved up).
    rk = out["g_ret20"].rank(axis=1, ascending=False, method="min")
    for n in RANK_CHG_NS:
        out[f"g_rank_chg{n}"] = rk.shift(n) - rk
    return out


# ── Follow-through gates for a wave that started on bar t ──────────────────
# Each gate answers, for every bar k > t: "has the group (or the stock) followed through by the
# close of k?" Used by analyze_radar_position: the cut at t + CUT_SESSION sells unless the gate is
# true that day; an add on bar k needs the gate true at k − 1. Thresholds come in threes so a
# result that holds at one value only shows up as a spike, not a plateau.
FT_THRESHOLDS = {
    "bursts": (2, 3, 4),            # burst days in [t, k] (the first definition)
    "basket_up": (2.0, 4.0, 6.0),   # basket % return from close t to close k
    "basket_rs": (1.0, 3.0, 5.0),   # basket return since t minus SPY's, pp
    "part_up": (0.0, 10.0, 20.0),   # p21[k] − p21[t], pp
    "part_level": (50.0, 60.0, 70.0),  # p21[k], %
    "flow": (0.55, 0.60, 0.65),     # up-volume share over (t, k]
    "own_up": (1.0, 2.0, 3.0),      # stock close k ≥ close t + X × ATR(t)
}
FT_FLAGS = ("basket_held", "own_high")   # no threshold


def group_ft_series(t: int, burst_cum, basket, spy, p21, up_dv_cum, dv_cum) -> dict[str, np.ndarray]:
    """PURE. Group-level follow-through values over all bars for a wave on bar t (values before
    t + 1 are meaningless). Arrays are numpy, one per raw measure; thresholds are applied later."""
    out = {"bursts": burst_cum - (burst_cum[t - 1] if t > 0 else 0),
           "basket_up": (basket / basket[t] - 1) * 100,
           "part_up": p21 - p21[t], "part_level": p21}
    if spy is not None:
        out["basket_rs"] = out["basket_up"] - (spy / spy[t] - 1) * 100
    with np.errstate(invalid="ignore", divide="ignore"):
        out["flow"] = (up_dv_cum - up_dv_cum[t]) / (dv_cum - dv_cum[t])
    return out


def held_above(close: np.ndarray, ma: np.ndarray, t: int) -> np.ndarray:
    """PURE. held[k] = no close below the MA in (t, k]."""
    below = (close < ma) & ~np.isnan(ma)
    below[: t + 1] = False
    return np.cumsum(below) == 0


def new_high_since(close: np.ndarray, hi20_prior: np.ndarray, t: int) -> np.ndarray:
    """PURE. hit[k] = a close at or above the prior 20-session closing high happened in (t, k]."""
    hit = (close >= hi20_prior) & ~np.isnan(hi20_prior)
    hit[: t + 1] = False
    return np.cumsum(hit) > 0
