"""Drendel Gaps (DRENDEL-GAPS, 2026-12-18; DRENDEL-SPEC rewrite same day): unfilled gaps as zones.

Two models live here. The DEFAULT ("close") follows the owner's spec, distilled from Nick
Drendel's own teaching ("The Secret Weapon Traders Ignore: Mastering Unfilled Gaps", 7vH0iWBJVIQ;
spec file: knowledge/gap-zones-study-2026-12.md § Sources). The "wick" model is the first port of
the TradingView page text (zones shrink and fill on intraday lows/highs) and is kept ONLY as a
research variant for the study; the app draws the close model.

Close model (spec §2–§4). Creation uses highs/lows; every later state change uses CLOSES.
  up gap on bar t  : Low[t] > Close[t-1]   zone_low = Close[t-1] (anchor, never moves), zone_high = Low[t]
  down gap on bar t: High[t] < Close[t-1]  zone_low = High[t], zone_high = Close[t-1] (anchor)
  each later bar k, for an up gap (state UNFILLED_GAP_UP or SUPPORT_GAP):
    Close[k] < zone_low                         -> CLOSED (closed=k, days_to_close=k-t)
    zone_low <= Close[k] < zone_high            -> shrink: zone_high = Close[k]; SUPPORT_GAP; tests+1, shrinks+1
    Low[k] <= zone_high and Close[k] >= zone_high -> wick test: SUPPORT_GAP; tests+1 (zone unchanged)
    otherwise (Low[k] > zone_high)              -> hold, nothing changes
  An intraday undercut of zone_low that closes back >= zone_low is a test, never a close (spec §4).
  Down gaps mirror it with zone_low moving up to closes inside, zone_high anchored.
  Choice (spec silent): the FIRST test that closes inside the zone also shrinks it. The spec's
  "lowest closing price since Day 2" reads that way, and the alternative would leave the box wider
  than any close inside it.

A gap older than `lookback` sessions with no close is dropped (expired). Default 500 sessions =
the secondary spec's (Deepvue, IpmL6qei1bE) indicator lookback; the spec itself has no expiry.
role: 'support' (SUPPORT_GAP), 'resistance' (RESISTANCE_GAP), else 'untested'.
size_atr = zone height at creation / ATR(14, Wilder) of bar t-1.
JS twin `gapZones()` in docs/index.html (close model only); parity: tests/test_drendel_gaps.py.
"""

from __future__ import annotations

import numpy as np

import rmvp

GAP_MODEL = "close"           # "close" (spec: closes shrink/close a gap) or "wick" (TradingView-text variant, study only)
GAP_RULE = "close"            # creation ref: "close" (spec: range vs the prior close) or "high" (classic: vs prior high/low)
GAP_LOOKBACK_SESSIONS = 500   # a gap with no close after this many sessions is dropped (secondary spec default)
GAP_MAX_SHOWN = 8             # chart draws at most this many active gaps, nearest to price first
GAP_MIN_ATR = 0.0             # smallest gap kept, zone height / ATR(14) of the prior bar (0 = all; spec: any separation)
GAP_NEAR_ATR = 0.25           # gap_context "near": the last low within this many ATR of an active up-gap zone
GAP_FAST_FILL = 2             # spec §7 fast_fill_threshold: a gap closed within this many sessions is a fast fill
GAP_BASE_TESTS = 2            # spec §7 min_base_tests (Base Gap = support gap with >= this many tests). Reference only:
                              # no flag is computed; consumers read test_count / gap_tests directly

STATE_UP, STATE_SUP, STATE_DN, STATE_RES, STATE_CLOSED = (
    "UNFILLED_GAP_UP", "SUPPORT_GAP", "UNFILLED_GAP_DOWN", "RESISTANCE_GAP", "CLOSED")


def _arr(x):
    return np.asarray(x, dtype=float)


def gap_zones(h, l, c, rule: str = GAP_RULE, min_atr: float = GAP_MIN_ATR,
              lookback: int = GAP_LOOKBACK_SESSIONS, atr=None, model: str = GAP_MODEL) -> list[dict]:
    """Every gap in bar order with its state as of the LAST bar:
    {i, dir 'up'|'down', bottom0, top0, bottom, top, size_atr, state, touches (test bars),
     shrinks (shrink bars), test_count, shrink_count, filled (= closed bar or None), days_to_close,
     expired, active, role}. model="wick" = the TradingView-text variant (see module doc)."""
    if rule not in ("close", "high") or model not in ("close", "wick"):
        raise ValueError((rule, model))
    h, l, c = _arr(h), _arr(l), _arr(c)
    n = len(c)
    a = rmvp.wilder_atr(h, l, c) if atr is None else _arr(atr)
    out = []
    for i in range(1, n):
        ref_up = c[i - 1] if rule == "close" else h[i - 1]
        ref_dn = c[i - 1] if rule == "close" else l[i - 1]
        if not (np.isfinite(l[i]) and np.isfinite(h[i]) and np.isfinite(ref_up) and np.isfinite(ref_dn)):
            continue
        if l[i] > ref_up:
            d, bot, top = "up", float(ref_up), float(l[i])
        elif h[i] < ref_dn:
            d, bot, top = "down", float(h[i]), float(ref_dn)
        else:
            continue
        ai = a[i - 1] if i - 1 < len(a) else np.nan
        size = float((top - bot) / ai) if np.isfinite(ai) and ai > 0 else None
        if min_atr > 0 and (size is None or size < min_atr):
            continue
        end = min(n - 1, i + lookback)
        tests, shrinks, closed = [], [], None
        for k in range(i + 1, end + 1):
            if model == "close":
                ck = c[k]
                if not np.isfinite(ck):
                    continue  # a missing bar is skipped, as in the JS
                if d == "up":
                    if ck < bot:
                        closed = k; break
                    if ck < top:
                        top = float(ck); tests.append(k); shrinks.append(k)
                    elif l[k] <= top:
                        tests.append(k)
                else:
                    if ck > top:
                        closed = k; break
                    if ck > bot:
                        bot = float(ck); tests.append(k); shrinks.append(k)
                    elif h[k] >= bot:
                        tests.append(k)
            else:  # wick: intraday low/high fills and shrinks (first port)
                x = l[k] if d == "up" else h[k]
                if not np.isfinite(x):
                    continue
                if d == "up":
                    if x <= bot:
                        closed = k; break
                    if x < top:
                        top = float(x); tests.append(k)
                else:
                    if x >= top:
                        closed = k; break
                    if x > bot:
                        bot = float(x); tests.append(k)
        g = {"i": i, "dir": d, "bottom0": float(ref_up if d == "up" else h[i]),
             "top0": float(l[i] if d == "up" else ref_dn), "bottom": bot, "top": top, "size_atr": size,
             "touches": tests, "shrinks": shrinks, "test_count": len(tests), "shrink_count": len(shrinks),
             "filled": closed, "days_to_close": (closed - i) if closed is not None else None}
        g["expired"] = closed is None and (n - 1) > i + lookback
        g["active"] = closed is None and not g["expired"]
        g["role"] = ("support" if d == "up" else "resistance") if tests else "untested"
        g["state"] = (STATE_CLOSED if not g["active"] else
                      (STATE_SUP if d == "up" else STATE_RES) if tests else (STATE_UP if d == "up" else STATE_DN))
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
    """PURE. How the LAST bar met the up gaps that were alive at the prior close (close model).
    Zones come from every bar but the last. Nearest zone to the low decides; classes:
      'ur'     low undercut the zone's anchor (low < zone_low) and the close is back >= zone_low:
               the spec's intraday undercut that keeps the gap alive (secondary spec's U&R trigger)
      'test'   low traded into the zone (zone_low <= low <= zone_high), close >= zone_high
      'inside' close inside the zone (zone_low <= close < zone_high): the zone shrinks today
      'lost'   close < zone_low: the gap closed today
      'near'   none of these, low within near_atr ATR of the zone
      None     no active up gap near the low
    Also: zone_bot/zone_top (zone as of the prior close), tests = that zone's test_count before
    today, res_atr = ATRs from the close up to the nearest active down-gap zone_low above it,
    n_up / n_dn = active up / down gaps after today, stack = how many of the most recent active
    gaps (newest first) share the newest one's direction, signed (+ up, - down)."""
    h, l, c = _arr(h), _arr(l), _arr(c)
    out = {"ctx": None, "zone_bot": None, "zone_top": None, "tests": None, "res_atr": None,
           "n_up": 0, "n_dn": 0, "stack": 0}
    n = len(c)
    if n < 3:
        return out
    j = n - 1
    prior = [g for g in gap_zones(h[:j], l[:j], c[:j], lookback=lookback) if g["active"]]
    ups = [g for g in prior if g["dir"] == "up"]
    lo, cl = l[j], c[j]
    ok_atr = atr_prev is not None and np.isfinite(atr_prev) and atr_prev > 0

    def dist(g):
        return 0.0 if g["bottom"] <= lo <= g["top"] else min(abs(lo - g["bottom"]), abs(lo - g["top"]))
    for g in sorted(ups, key=dist):
        zb, zt = g["bottom"], g["top"]
        kind = None
        if cl < zb and lo <= zt:
            kind = "lost"
        elif lo < zb and cl >= zb:
            kind = "ur"
        elif zb <= cl < zt and lo <= zt:
            kind = "inside"
        elif zb <= lo <= zt and cl >= zt:
            kind = "test"
        elif ok_atr and zb - near_atr * atr_prev <= lo <= zt + near_atr * atr_prev:
            kind = "near"
        if kind:
            out.update(ctx=kind, zone_bot=zb, zone_top=zt, tests=g["test_count"])
            break
    now = [g for g in gap_zones(h, l, c, lookback=lookback) if g["active"]]
    out["n_up"] = sum(g["dir"] == "up" for g in now)
    out["n_dn"] = len(now) - out["n_up"]
    if now:
        newest = sorted(now, key=lambda g: -g["i"])
        k = 0
        while k < len(newest) and newest[k]["dir"] == newest[0]["dir"]:
            k += 1
        out["stack"] = k if newest[0]["dir"] == "up" else -k
    if ok_atr:
        above = [g["bottom"] for g in now if g["dir"] == "down" and g["bottom"] > cl]
        if above:
            out["res_atr"] = float((min(above) - cl) / atr_prev)
    return out
