"""Drendel Gaps (DRENDEL-GAPS, 2026-12-18): overnight price gaps as support/resistance zones.

Source: Nick Drendel's TradingView indicator "Drendel Gaps"
(https://www.tradingview.com/script/2rEofxO7-Drendel-Gaps/). The Pine source is protected, so
this is a port of the published DESCRIPTION, not of the code. What the page says:
  - a gap forms when a day's whole range is above (or below) the prior day's close;
  - every unfilled gap is drawn as a box; the box shrinks as price partly fills it;
  - when price comes back and touches the zone it is recoloured: an up gap becomes support
    (green), a down gap resistance (red);
  - a gap is removed once it fully fills or is older than the look-back window;
  - the current day's gap shows live, before the close, in a dotted style;
  - settings: Lookback Days, Gap Limit (max gaps kept), per-symbol visibility, styling.
The page gives no default for Lookback Days or Gap Limit and no size threshold.

Rules here (JS twin `gapZones()` in docs/index.html; parity: tests/test_drendel_gaps.py):
  up gap on bar i   : low[i]  > ref_up   (ref_up = close[i-1]; rule="high": high[i-1])
                      zone = [ref_up, low[i]]          (bottom = the prior close)
  down gap on bar i : high[i] < ref_dn   (ref_dn = close[i-1]; rule="high": low[i-1])
                      zone = [high[i], ref_dn]
  From bar i+1 on, for an up gap: low <= bottom -> filled (gone that bar); else low < top ->
  a touch, top = that low (the box shrinks). Down gaps mirror it with the high.
  A gap with no fill is dropped once more than `lookback` sessions old.
  role: 'support' (up gap touched at least once), 'resistance' (down gap touched), else
  'untested'. size_atr = zone height / ATR(14) on bar i-1 (Wilder).

Choices made here that the source does not state (owner may change them):
  GAP_RULE "close" (the page's wording). "high" = the classic full gap (low above the prior HIGH).
  GAP_LOOKBACK_SESSIONS 126 (~6 months) and GAP_MAX_SHOWN 8: unpublished on the page.
  GAP_MIN_ATR 0: no size floor (the page has none); the study (scripts/analyze_gap_zones.py)
  reports results by size so a floor can be set from data.
"""

from __future__ import annotations

import numpy as np

import rmvp

GAP_RULE = "close"            # "close" (Drendel's wording) or "high" (classic: range clears the prior high/low)
GAP_LOOKBACK_SESSIONS = 126   # a gap not filled within this many sessions is dropped ("Lookback Days")
GAP_MAX_SHOWN = 8             # chart draws at most this many active gaps, nearest to price first ("Gap Limit")
GAP_MIN_ATR = 0.0             # smallest gap kept, as zone height / ATR(14) of the prior bar (0 = all)
GAP_NEAR_ATR = 0.25           # gap_context "near": the last low within this many ATR of an unfilled up-gap zone


def _arr(x):
    return np.asarray(x, dtype=float)


def gap_zones(h, l, c, rule: str = GAP_RULE, min_atr: float = GAP_MIN_ATR,
              lookback: int = GAP_LOOKBACK_SESSIONS, atr=None) -> list[dict]:
    """Every gap in bar order, with its state as of the LAST bar:
    {i, dir: 'up'|'down', bottom0, top0, bottom, top, size_atr, touches: [bar idx], filled: idx|None,
     expired: bool, active: bool, role: 'support'|'resistance'|'untested'}.
    bottom/top are the zone after partial fills (only the side price approaches from moves)."""
    if rule not in ("close", "high"):
        raise ValueError(rule)
    h, l, c = _arr(h), _arr(l), _arr(c)
    n = len(c)
    a = rmvp.wilder_atr(h, l, c) if atr is None else _arr(atr)
    out = []
    for i in range(1, n):
        ref_up = c[i - 1] if rule == "close" else h[i - 1]
        ref_dn = c[i - 1] if rule == "close" else l[i - 1]
        if not (np.isfinite(l[i]) and np.isfinite(h[i]) and np.isfinite(ref_up)):
            continue
        if l[i] > ref_up:
            d, bot, top = "up", ref_up, l[i]
        elif h[i] < ref_dn:
            d, bot, top = "down", h[i], ref_dn
        else:
            continue
        ai = a[i - 1] if i - 1 < len(a) else np.nan
        size = float((top - bot) / ai) if np.isfinite(ai) and ai > 0 else None
        if min_atr > 0 and (size is None or size < min_atr):
            continue
        end = min(n - 1, i + lookback)
        g = {"i": i, "dir": d, "bottom0": float(bot), "top0": float(top), "size_atr": size,
             "touches": [], "filled": None}
        if d == "up":
            seg = l[i + 1:end + 1]
            hit = np.nonzero(seg <= bot)[0]
            k = int(hit[0]) if len(hit) else len(seg)
            pre = seg[:k]
            prev = np.minimum.accumulate(np.r_[top, pre[:-1]]) if len(pre) else pre
            tch = np.nonzero(pre < prev)[0]
            g["bottom"], g["top"] = float(bot), float(min(top, pre.min())) if len(pre) else float(top)
        else:
            seg = h[i + 1:end + 1]
            hit = np.nonzero(seg >= top)[0]
            k = int(hit[0]) if len(hit) else len(seg)
            pre = seg[:k]
            prev = np.maximum.accumulate(np.r_[bot, pre[:-1]]) if len(pre) else pre
            tch = np.nonzero(pre > prev)[0]
            g["bottom"], g["top"] = float(max(bot, pre.max())) if len(pre) else float(bot), float(top)
        g["touches"] = [int(i + 1 + t) for t in tch]
        if len(hit):
            g["filled"] = int(i + 1 + k)
        g["expired"] = g["filled"] is None and (n - 1) > i + lookback
        g["active"] = g["filled"] is None and not g["expired"]
        g["role"] = ("support" if d == "up" else "resistance") if g["touches"] else "untested"
        out.append(g)
    return out


def active_gaps(gaps: list[dict], price: float, max_shown: int | None = GAP_MAX_SHOWN) -> list[dict]:
    """Active gaps, nearest to `price` first (distance to the zone's near edge), at most max_shown."""
    act = [g for g in gaps if g["active"]]

    def dist(g):
        if g["bottom"] <= price <= g["top"]:
            return 0.0
        return min(abs(price - g["bottom"]), abs(price - g["top"]))
    act.sort(key=dist)
    return act if max_shown is None else act[:max_shown]


def gap_context(h, l, c, atr_prev: float, near_atr: float = GAP_NEAR_ATR,
                lookback: int = GAP_LOOKBACK_SESSIONS) -> dict:
    """PURE. How the LAST bar met the unfilled gaps that were alive at the prior close (the gap
    study's section G classes, knowledge/gap-zones-study-2026-12.md). Zones come from every bar
    but the last; a zone counts while (last index) <= its gap bar + lookback.

    Returns {ctx, zone_bot, zone_top, res_atr}:
      ctx 'reclaim'  the low went into an up-gap zone (below its top, above its bottom) and the
                     close is back above that top (class A)
          'fill_ur'  the low reached a zone's bottom (filled it) and the close is back above that
                     bottom (class B)
          'near'     neither, but the low is within near_atr ATR of an up-gap zone (class C)
          None       no unfilled up gap near the low (class D)
      zone_bot/zone_top = the zone involved (None for ctx None)
      res_atr = ATRs from the close up to the nearest unfilled DOWN-gap zone's bottom above it
                (None if none or no ATR). ATR = the prior bar's ATR (atr_prev)."""
    h, l, c = _arr(h), _arr(l), _arr(c)
    out = {"ctx": None, "zone_bot": None, "zone_top": None, "res_atr": None}
    n = len(c)
    if n < 3:
        return out
    j = n - 1
    zones = [g for g in gap_zones(h[:j], l[:j], c[:j], lookback=lookback)
             if g["filled"] is None and j <= g["i"] + lookback]
    ups = [g for g in zones if g["dir"] == "up" and g["top"] > g["bottom"]]
    lo, cl = l[j], c[j]
    ok_atr = atr_prev is not None and np.isfinite(atr_prev) and atr_prev > 0
    # nearest zone first, so one bar touching two zones reports the closer one
    ups.sort(key=lambda g: 0.0 if g["bottom"] <= lo <= g["top"] else min(abs(lo - g["bottom"]), abs(lo - g["top"])))
    for kind in ("reclaim", "fill_ur", "near"):
        for g in ups:
            if kind == "reclaim":
                hit = g["bottom"] < lo < g["top"] and cl > g["top"]
            elif kind == "fill_ur":
                hit = lo <= g["bottom"] and cl > g["bottom"]
            else:
                hit = ok_atr and g["bottom"] - near_atr * atr_prev <= lo <= g["top"] + near_atr * atr_prev
            if hit:
                out.update(ctx=kind, zone_bot=g["bottom"], zone_top=g["top"])
                break
        if out["ctx"]:
            break
    if ok_atr:
        above = [g["bottom"] for g in zones if g["dir"] == "down" and g["bottom"] > cl]
        if above:
            out["res_atr"] = float((min(above) - cl) / atr_prev)
    return out
