"""char_read.py — change of character (CHARACTER-CHANGE; owner's idea, stages and names, 2026-12-28), Python twin of the app's
`charRead()` in docs/index.html. An average price respected for a while breaks, and price then respects it from the other side.
Bullish: resistance → broke above → now support. Bearish: support → broke below → now resistance.

One set of rules in two languages: change them in both. `tests/test_char_read.py` runs the app's own function on the same bars.
Pure, arrays in. Constants (the app's PC_CC_*):
  CROSS 2        closes in a row past the average that count as a cross
  TAG 0.25       a visit: within this many ATR of the line
  AWAY 0.5       a visit held once a close is this many ATR off again; also how far price must first get after a cross
  MIN_HELD 3     visits held that make a line respected
  FAIL 20        back across within this many sessions = a failed break; two in a row end the old respect
  FAIL_SHOW 10   sessions a failed break stays named
"""
from __future__ import annotations

import numpy as np

CROSS = 2
TAG = 0.25
AWAY = 0.5
MIN_HELD = 3
FAIL = 20
FAIL_SHOW = 10
ATR_N = 14
EMA_MIN_BARS = 63   # an EMA is read from this bar on, like the app
MAS = ("e9", "e21", "s50")
# The nightly block (radar `character`, CC-SCREEN; study knowledge/character-change-study-2026-12.md).
BROKE_RS = 60           # a break of the 50-day is listed from this RS rating at the break (the study's cut)
BROKE_SESSIONS = 5      # sessions it stays listed: the tested entry has to come within these
TURN_SESSIONS = 10      # a change of character is listed for this many sessions
MIN_PX = 5.0            # study gates, at the signal's close: price, and 20-session dollar volume in $M
MIN_DV_M = 20.0


def lines(h, l, c) -> dict:
    """{"e9", "e21", "s50", "atr"} for one stock, NaN until there is enough history."""
    h, l, c = (np.asarray(x, float) for x in (h, l, c))
    n = len(c)
    out = {}
    for key, span in (("e9", 9), ("e21", 21)):
        a, e, s = 2 / (span + 1), None, np.full(n, np.nan)
        for i, v in enumerate(c.tolist()):
            e = v if e is None else a * v + (1 - a) * e
            if i + 1 >= EMA_MIN_BARS:
                s[i] = e
        out[key] = s
    s = np.full(n, np.nan)
    if n >= 50:
        s[49:] = np.lib.stride_tricks.sliding_window_view(c, 50).mean(axis=1)
    out["s50"] = s
    prev = np.r_[c[:1], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - prev), np.abs(l - prev)))
    if n:
        tr[0] = h[0] - l[0]
    atr = np.full(n, np.nan)
    if n >= ATR_N:
        x = tr[:ATR_N].mean()
        atr[ATR_N - 1] = x
        for i in range(ATR_N, n):
            x = (x * (ATR_N - 1) + tr[i]) / ATR_N
            atr[i] = x
    out["atr"] = atr
    return out


def read(h, l, c, line, atr, visits: list | None = None, track: list | None = None) -> dict | None:
    """The app's charRead: {stage, dir, side, from, days, role, first, held, was, cross, change, events}, or None.
    visits: pass a list to also get every held visit as {i: the bar that touched, at: the close that settled it, side,
    n: held visits on this side before it, kind: "changed" (the first hold after a respected line broke), "first" (the first hold
    after a cross of a line that wasn't respected), "again" (a later hold), "cross" (the cross itself, not a failed break),
    was: visits held on the other side before}.
    track: pass a list to also get, per bar, (side × visits held on this side, 1 / -1 while a change stands else 0)."""
    h, l, c, line, atr = (np.asarray(x, float).tolist() for x in (h, l, c, line, atr))
    ev, n = [], len(c)
    run = was = stage = None
    d = cnt = fails = fresh = 0
    tag = cross = change = -1
    left = False
    for i in range(n):
        if track is not None:
            track.append((run["side"] * len(run["held"]), d if stage == "changed" else 0) if run else (0, 0))   # as of the bar before
        v, a = line[i], atr[i]
        if not (a > 0) or not (v > 0):
            continue
        off = (c[i] - v) / a
        side = 1 if off >= 0 else -1
        if run is None:
            run = {"side": side, "from": i, "base": i, "held": [], "first": True}
            left = abs(off) >= AWAY
            continue
        cnt = 0 if side == run["side"] else cnt + 1
        if cnt >= CROSS:
            old, start, broken = run, i - cnt + 1, stage in ("broke", "changed")
            cnt, tag, left, change, cross, d = 0, -1, abs(off) >= AWAY, -1, start, side
            if broken and start - old["from"] <= FAIL:
                fails, fresh, stage = fails + 1, 0, "failed"
                if fails >= 2:
                    run, fails = {"side": side, "from": start, "base": start, "held": [], "first": False}, 0
                else:
                    run = {"side": side, "from": start, "base": was["base"], "held": was["held"], "first": was["first"]}
                was = None
                ev.append({"k": "failed", "i": start, "at": i, "dir": d})
                continue
            if visits is not None:
                visits.append({"i": start, "at": i, "side": side, "n": 0, "was": len(old["held"]), "kind": "cross"})
            if broken:
                fails = 0
            run = {"side": side, "from": start, "base": start, "held": [], "first": False}
            if len(old["held"]) >= MIN_HELD:
                was = {"side": old["side"], "base": old["base"], "days": start - old["base"], "held": old["held"], "first": old["first"]}
                stage = "broke"
                ev.append({"k": "broke", "i": start, "at": i, "dir": d})
            else:
                was, stage, d, cross, fails = None, None, 0, -1, 0
            continue
        if stage == "failed" and i - cross >= FAIL_SHOW:
            stage, d, cross = None, 0, -1
        rs = run["side"]
        if not left:
            left = off * rs >= AWAY
            continue
        if tag < 0 and (l[i] - v if rs > 0 else v - h[i]) / a <= TAG:
            tag = i
        if tag >= 0 and off * rs >= AWAY:
            if visits is not None:
                visits.append({"i": tag, "at": i, "side": rs, "n": len(run["held"]), "was": len(was["held"]) if was else 0,
                               "kind": "changed" if stage == "broke" else "again" if run["held"] else "first"})
            run["held"] = run["held"] + [tag]
            tag = -1
            if stage == "broke":
                stage, change = "changed", i
                ev.append({"k": "changed", "i": i, "at": i, "dir": rs})
            elif not was:
                fresh += 1
                if fresh >= MIN_HELD:
                    fails = 0
    if track is not None:
        track[:] = track[1:] + ([(run["side"] * len(run["held"]), d if stage == "changed" else 0)] if run else [(0, 0)])[:n]
    if run is None:
        return None
    if not stage and len(run["held"]) >= MIN_HELD:
        stage = "respected"
    return {"stage": stage, "dir": d, "side": run["side"], "from": run["from"], "days": n - run["from"], "role": n - run["base"],
            "first": run["first"], "held": run["held"], "was": was, "cross": cross, "change": change, "events": ev}


def block(C, H, L, V, rs, d) -> dict:
    """PURE. Tonight's changes of character over the radar's frames (sessions × tickers):
    broke: {ticker: {d: the close that settled it, held: times the 50-day had held the stock down before, days: sessions since, c}},
           stocks through a 50-day that had been resistance (MIN_HELD+ holds), RS BROKE_RS+, still above it;
    turn:  {"s50" | "e21": {"up" | "down": {ticker: sessions since the change}}}, "now support" / "now resistance" of the last
           TURN_SESSIONS. Price and dollar-volume gates at the signal's close. A stock with no bar on `d` is left out."""
    dv = (C * V).rolling(20, min_periods=20).mean() / 1e6
    broke, turn = {}, {m: {"up": {}, "down": {}} for m in ("s50", "e21")}
    for t in C.columns:
        c = C[t].dropna()
        if len(c) < EMA_MIN_BARS + 20 or c.index[-1] != d:
            continue
        ix = c.index
        h, l = (f[t].reindex(ix).fillna(c).to_numpy(float) for f in (H, L))
        x, n = c.to_numpy(float), len(c)
        ln = lines(h, l, x)
        ok = lambda i: x[i] >= MIN_PX and dv[t].get(ix[i], 0) >= MIN_DV_M  # noqa: E731, B023
        for ma in turn:
            r = read(h, l, x, ln[ma], ln["atr"])
            if r is None:
                continue
            if r["stage"] == "changed" and n - 1 - r["change"] < TURN_SESSIONS and ok(r["change"]):
                turn[ma]["up" if r["dir"] > 0 else "down"][t] = n - 1 - r["change"]
            if ma == "s50" and r["dir"] > 0 and r["stage"] in ("broke", "changed") and x[-1] >= ln[ma][-1]:
                i = next(e["at"] for e in reversed(r["events"]) if e["k"] == "broke")
                rating = rs[t].get(ix[i])
                if n - 1 - i < BROKE_SESSIONS and ok(i) and rating is not None and rating >= BROKE_RS:
                    broke[t] = {"d": ix[i].strftime("%Y-%m-%d"), "held": len(r["was"]["held"]), "days": n - 1 - i, "c": round(float(x[-1]), 4)}
    return {"date": d.strftime("%Y-%m-%d"), "rules": {"held": MIN_HELD, "rs": BROKE_RS, "sessions": BROKE_SESSIONS, "turn": TURN_SESSIONS},
            "broke": broke, "turn": turn}
