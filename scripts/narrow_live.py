"""The narrow-the-net rules for the nightly radar (NARROW-NET-ZONE, 2026-12-30; study knowledge/narrow-net-2026-12.md, scripts/narrow_net/).
The owner asked to build them ("Build into the app", 2026-12-30). Every rule, line and threshold here is OURS, picked in the study, not his.

Read the way the dated study read them (scripts/narrow_net/dated_lists.py, r3_features.py, r4_features.py, r3_eval.four_cuts):
  universe   $1B+ (cap on that session; dollar volume when no cap) trading $20M+ a day over 50 sessions at $5+.
  list       tonight's Top 30: universe names over their 50-day, $15M+ a day over 20 sessions, within 20% of the 252-session
             closing high, ranked by unrounded RS score. Tomorrow's breaks and undercuts come off this list.
  four cuts  ret63 (63-session move) 27% or less (missing passes); 5 or fewer of the stock's industry on the list; 2 or fewer
             same-industry Top 30 triggers (prior-day-high breaks + undercut-and-closes-back-over) on the session, read tonight for
             tomorrow; RSI(21) 65 or less, for breaks only.
  #1         highest RS score among the industry's universe members tonight (no minimum industry size, as tested).
  group      63%+ of the industry's universe members over their 50-day (missing, under 4 members with a 200-day, passes).
  zone       net new 252-session closing highs: (at a closing high - at a closing low) / universe names with a 200-day, x100, averaged
             over 10 sessions; inside NN_ZONE (the middle 60% of 2003-14 days).
  off-high   10%+ under its 252-session closing high on the session of QQQ's lowest close of the last 63.
Undercuts are bought at the close, so their reads (zone, crowding, RSI) are tested on the undercut's own day; tonight's are a session early
for them. The same-industry count for undercuts was tested on the same day's undercuts, which nobody knows until that close.
Run inside theme_radar.py -> top-level `narrow` (radar_recent.json, copied to waves)."""
import numpy as np
import pandas as pd

NN_UNI_CAP_M = 1000          # $1B+, in $M
NN_UNI_DV = 20e6             # 50-session average dollar volume
NN_UNI_PRICE = 5.0
NN_LIST_N = 30
NN_LIST_DV_M = 15.0          # 20-session average, $M
NN_LIST_NEAR_HIGH = 0.8      # close at least 80% of the 252-session closing high
NN_RET63_MAX = 27.0          # % over 63 sessions
NN_IND_TOP_MAX = 5           # industry names on the list
NN_IND_TRIG_MAX = 2          # same-industry triggers on the session
NN_RSI_LEN = 21
NN_RSI_MAX = 65.0            # breaks only
NN_GROUP_MIN = 63.0          # % of the industry over its 50-day
NN_GROUP_MIN_N = 4           # members with a 200-day before the group read counts
NN_ZONE = (0.32, 10.45)      # 10-session net new highs, % of names
NN_ZONE_SESSIONS = 10
NN_OFF_HIGH = -10.0          # % under the closing high at QQQ's low
NN_QLOW_SESSIONS = 63
NN_HIST = 130                # zone readings kept for the Billboard's run and last-on
FIELDS = ["k", "ind", "ret63", "top", "trig", "rsi", "rank", "members", "br50", "offq", "mc"]   # mc = cap tonight, $M (the app picks its floor)


def _roll(X: pd.DataFrame, n: int, how: str, minp: int) -> pd.DataFrame:
    return getattr(X.rolling(n, min_periods=minp), how)()


def universe(C: pd.DataFrame, V: pd.DataFrame, mc: dict, d, px: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """PURE. (universe mask, 50-session dollar volume) per session; a name needs a real close that session. Cap on an earlier session =
    tonight's cap x that close / tonight's (share counts held). px: the prices the $5 gate reads (default the closes; the study read
    unadjusted ones, which only differ before a later split)."""
    Cf = C.ffill(limit=5)                       # the study's closes: a missing day carries the last close (5 at most), volume 0
    dv50 = _roll(Cf * V.fillna(0), 50, "mean", 20)
    cap = pd.Series(mc or {}, dtype=float).reindex(C.columns)
    capm = Cf.div(Cf.loc[d]).mul(cap, axis=1)
    big = capm.ge(NN_UNI_CAP_M).where(capm.notna(), dv50 >= NN_UNI_DV)
    return big.astype(bool) & (dv50 >= NN_UNI_DV) & ((Cf if px is None else px.ffill(limit=5)) >= NN_UNI_PRICE) & C.notna(), dv50


def rsi(C: pd.DataFrame, n: int = NN_RSI_LEN) -> pd.DataFrame:
    """PURE. Wilder RSI (ewm alpha 1/n, as the study's)."""
    dlt = C.diff()
    up = dlt.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-dlt).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.where(dn > 0))


def top_list(score: pd.Series, pre: pd.Series, n: int = NN_LIST_N) -> list[str]:
    """PURE. The n best by unrounded RS score among `pre` (ties: ticker); [] when under n qualify (the study skipped those days)."""
    s = score[pre.reindex(score.index).fillna(False).astype(bool)].dropna()
    if len(s) < n:
        return []
    return list(s.to_frame("s").assign(t=s.index).sort_values(["s", "t"], ascending=[False, True]).index[:n])


def triggers(C, H, L, e9, e21, s50, names, i) -> dict[str, int]:
    """PURE. {ticker: triggers} on session i for names on the list read at session i-1: a prior-day-high break counts 1, an undercut
    (low under the prior low, 9EMA, 21EMA or 50-day of the prior close, close back over it) counts 1 more."""
    out = {}
    for t in names:
        h, h1 = H[t].iloc[i], H[t].iloc[i - 1]
        n = int(bool(np.isfinite(h) and np.isfinite(h1) and h > h1))
        lo, c = L[t].iloc[i], C[t].iloc[i]
        for lv in (L[t].iloc[i - 1], e9[t].iloc[i - 1], e21[t].iloc[i - 1], s50[t].iloc[i - 1]):
            if np.isfinite(lv) and lo < lv and c > lv:
                n += 1
                break
        out[t] = n
    return out


def zone_series(C: pd.DataFrame, uni: pd.DataFrame) -> pd.Series:
    """PURE. Net new 252-session closing highs, % of universe names with a 200-day, 10-session average (5 needed)."""
    hc, lc = _roll(C, 252, "max", 200), _roll(C, 252, "min", 200)
    mem = uni & _roll(C, 200, "mean", 150).notna()
    nh = ((C >= 0.999 * hc) & mem).sum(axis=1)
    nl = ((C <= 1.001 * lc) & mem).sum(axis=1)
    raw = (nh - nl) / mem.sum(axis=1).clip(lower=1) * 100
    return raw.rolling(NN_ZONE_SESSIONS, min_periods=5).mean()


def qqq_low_day(q: pd.Series, d):
    """PURE. The session of QQQ's lowest close in the NN_QLOW_SESSIONS ending on d (the first, on a tie), or None."""
    w = q.loc[:d].dropna().iloc[-NN_QLOW_SESSIONS:]
    return None if len(w) < 40 or w.index[-1] != d else w.idxmin()


def block(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, V: pd.DataFrame, score: pd.DataFrame, mc: dict,
          ind_of: dict[str, str], qqq: pd.Series | None, d, px: pd.DataFrame | None = None) -> dict | None:
    """PURE. {date, zone: {now, lo, hi, on, run, hist, dates, n}, qlow, names: {ticker: FIELDS row}, fields, rules} for session d, or
    None with under 260 sessions. names is empty when under 30 names qualify (the study had no list those days). qqq: QQQ closes (None
    leaves `offq` null and `qlow` out)."""
    k = C.index.get_loc(d)
    if k < 260:
        return None
    C0, H, L, V = (X.iloc[:k + 1] for X in (C, H, L, V))
    uni, _ = universe(C0, V, mc, d, None if px is None else px.iloc[:k + 1])
    C = C0.ffill(limit=5)
    s50 = _roll(C, 50, "mean", 40)
    hc = _roll(C, 252, "max", 200)
    dv20 = _roll(C * V.fillna(0), 20, "mean", 15) / 1e6
    pre = uni & (C > s50) & (dv20 >= NN_LIST_DV_M) & (C >= NN_LIST_NEAR_HIGH * hc)
    now, prev = top_list(score.loc[d], pre.loc[d]), top_list(score.iloc[k - 1], pre.iloc[k - 1])
    e9, e21 = C.ewm(span=9, adjust=False, min_periods=9).mean(), C.ewm(span=21, adjust=False, min_periods=21).mean()
    trig = triggers(C, H, L, e9, e21, s50, prev, k)
    ind_trig, ind_top = {}, {}
    for t, n in trig.items():
        g = ind_of.get(t)
        if g:
            ind_trig[g] = ind_trig.get(g, 0) + n
    for t in now:
        g = ind_of.get(t)
        if g:
            ind_top[g] = ind_top.get(g, 0) + 1
    members = {}
    for t, g in ind_of.items():
        if t in C.columns:
            members.setdefault(g, []).append(t)
    r21 = rsi(C).loc[d]
    ret63 = (C.loc[d] / C.iloc[k - 63] - 1) * 100
    s200 = _roll(C, 200, "mean", 150).loc[d]
    sc, u = score.loc[d], uni.loc[d]
    ql = qqq_low_day(qqq.reindex(C.index), d) if qqq is not None else None
    names = {}
    for rank, t in enumerate(now, start=1):
        g = ind_of.get(t)
        mem = [x for x in members.get(g, []) if u.get(x, False)] if g else []
        place = int(sum(1 for x in mem if sc.get(x, np.nan) > sc[t])) + 1 if g else None
        with200 = [x for x in mem if np.isfinite(s200.get(x, np.nan))]
        br = round(100 * float(np.mean([C.at[d, x] > s50.at[d, x] for x in mem])), 1) if len(with200) >= NN_GROUP_MIN_N else None
        offq = None
        if ql is not None and np.isfinite(C.at[ql, t]) and np.isfinite(hc.at[ql, t]):
            offq = round(float(C.at[ql, t] / hc.at[ql, t] - 1) * 100, 1)
        r63, rv = ret63.get(t, np.nan), r21.get(t, np.nan)
        names[t] = [rank, g, None if not np.isfinite(r63) else round(float(r63), 1), ind_top.get(g, 1) if g else 1,
                    ind_trig.get(g, 0) if g else 0, None if not np.isfinite(rv) else round(float(rv), 1), place, len(mem), br, offq,
                    None if mc is None or t not in mc else round(float(mc[t]))]
    z = zone_series(C, uni).iloc[-NN_HIST:]
    zv = [None if not np.isfinite(x) else round(float(x), 2) for x in z]
    inside = [x is not None and NN_ZONE[0] <= x <= NN_ZONE[1] for x in zv]
    run = 0
    for x in reversed(inside):
        if x != inside[-1]:
            break
        run += 1
    out = {"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "fields": FIELDS, "names": names,
           "zone": {"now": zv[-1], "lo": NN_ZONE[0], "hi": NN_ZONE[1], "on": bool(inside[-1]), "run": run, "hist": zv,
                    "dates": [x.strftime("%Y-%m-%d") for x in z.index], "n": int((uni.loc[d] & s200.notna()).sum())},
           "rules": {"ret63_max": NN_RET63_MAX, "ind_top_max": NN_IND_TOP_MAX, "ind_trig_max": NN_IND_TRIG_MAX, "rsi_len": NN_RSI_LEN,
                     "rsi_max": NN_RSI_MAX, "group_min": NN_GROUP_MIN, "off_high": NN_OFF_HIGH, "qlow_sessions": NN_QLOW_SESSIONS,
                     "list_n": NN_LIST_N}}
    if ql is not None:
        out["qlow"] = pd.Timestamp(ql).strftime("%Y-%m-%d")
    return out
