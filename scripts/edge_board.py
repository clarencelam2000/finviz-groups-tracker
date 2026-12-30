#!/usr/bin/env python3
"""edge_board.py — tonight's tested edges in one list, and their live record beside the backtest (EDGE-BOARD, 2026-12-25).

The owner (2026-12-24): "hidden alpha (that doesn't prompt me to act or help me make better or earlier decisions) is no
alpha". The radar finds these edges each evening on separate cards. This step, right after the radar, puts every name that has one on one list
(name, edge, the price its tested entry hangs on, the tested R), logs it the night it fires, and scores the log with the
backtest's own rules. The app's Today section and the scoreboard read the one file it writes, so what is shown is what is scored.

Every choice here (which edges, the box cut on the RS Top 30 map, one trade per name at a time, the live start) is OURS, not
the owner's. Definitions of the edges are their studies'; EDGES below names each study.

Reads   data/themes/radar_recent.json (tonight's blocks), the radar's cached Yahoo charts (--bars-cache),
        knowledge/edge_board/backtest.json (scripts/edge_board_replay.py)
Writes  data/themes/edge_signals.csv  append-only: one row per signal, the evening it fired, never rewritten
        data/themes/edge_trades.csv   append-only: a signal's result once it is settled (closed, or its window passed)
        data/themes/edge_board.json   DERIVED: tonight's rows + the scoreboard

A signal's trade is worked out from the bars by trade(), the same function the backtest replay runs, from the signal's date
and edge alone, so a later split can't break a logged price. One trade per name and edge at a time: while a signal waits
for its entry or its trade is open, the same name isn't logged again for that edge.

  python3 scripts/edge_board.py --bars-cache /tmp/bars2y            # nightly (theme_breadth.yml)
  python3 scripts/edge_board.py --bars-cache /tmp/bars2y --dry-run  # print, write nothing
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import char_read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "data" / "themes"
RADAR_JSON = THEMES / "radar_recent.json"
SIGNALS_CSV = THEMES / "edge_signals.csv"
TRADES_CSV = THEMES / "edge_trades.csv"
BOARD_JSON = THEMES / "edge_board.json"
BACKTEST_JSON = ROOT / "knowledge" / "edge_board" / "backtest.json"
SCHEMA = 1

# ── Constants (ours) ───────────────────────────────────────────────────────
LIVE_FROM = "2026-12-24"   # first signal date counted live: the first evening the list was made (nothing is back-filled)
CATCHUP = 3                # a dated signal (break, 200-day reclaim, take-off) is logged up to this many sessions late, or back
                           # to the last stored board if that is older (LIVE_FROM when there is none yet)
SLIP_ATR = 0.02            # per side (= SLIPPAGE_ATR)
STOP_ATR = 0.1             # the "0.1 ATR under the low" stop
MAX_HOLD = 250             # sessions; the leader studies' cap (the RS Top 30 studies' was 120: APP_HOLD)
APP_HOLD = 120
SMALL_N = 30               # under this many trades the app says the record is too young to judge
BAND = (10, 90)            # the usual range beside the live average: percentiles of ten-year records of the same length
WINDOWS = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 250, 375, 500)   # record lengths (sessions) the replay measures
LOST_AFTER = 10            # a stock with no new bar for this many sessions (bought out, delisted) is settled at its last close
# RS Top 30 map boxes listed here: #1 in its industry and top 10 by RS, or #1 and moving with SPY. Each made over twice the
# whole list's R on both entries (knowledge/stacked-edges-study-2026-12.md § B).
MAP_BOXES = (("lead10", "with"), ("lead10", "mid"), ("lead", "with"))
LHG_MIN = 3                # leader pullback: green flags needed at the break
EM_POINTS = 5              # early leaders: points needed
EXT_MAX_ATR = 4.0          # RS Top 30 boxes: at most this many ATR over the 50-day (= theme_radar.RL_EXT_MAX_ATR)
GAP_NEAR_ATR = 2.0         # gap trade: up to this many ATR over the 50-day the evening before is tagged "near" (+0.22R), the rest "far" (+0.05R); = GAP_TESTED.atr in the app
TRADES_KEPT = 150          # newest live trades kept in the board file (the CSVs keep all)

# entry: gap = opens over the prior day's high, bought at that open; over = first break of a prior day's high; dip = low under the prior low that trades back up to it (filled there);
# undercut = low under a line, close back above it (filled at the close); close = bought at the signal's close.
# stop: day01 = 0.1 ATR under the entry day's low; day = that low; prior = the day before's low.
# exit: s50 = first close under the 50-day; app = the app's own exit rules (engine()). look = sessions the entry may take.
# quiet: logged and scored, but not listed the evening before (every Top 30 name waits for one: Watchlist → Picks live shows them at the open).
# strict: a day that touches both the entry and the stop counts as stopped, with the 50-day exit too (the app exits always do).
EDGES = {
    "st_u": dict(name="RS Top 30, best boxes: undercut", entry="undercut", look=1, stop="day", exit="app", study="stacked-edges-study-2026-12.md"),
    "st_b": dict(name="RS Top 30, best boxes: break", entry="over", look=1, stop="prior", exit="app", study="stacked-edges-study-2026-12.md"),
    "gp": dict(name="RS Top 30, opens over the prior high", entry="gap", look=1, stop="prior", exit="s50", quiet=True, study="live-labels-2026-12.md"),
    "em": dict(name="Early leaders", entry="over", look=20, stop="day01", exit="s50", study="leader-edges-2026-12.md"),
    "lhg": dict(name="Leader pullback, 3+ green flags", entry="dip", look=40, stop="day01", exit="s50", study="leader-greens-2026-12.md"),
    "lh3": dict(name="Leader pullback, health +3", entry="dip", look=1, stop="day01", exit="s50", study="leader-greens-2026-12.md"),
    "rl": dict(name="Rested leg", entry="close", look=0, stop="day", exit="s50", study="stockbee-momentum-rank-2026-12.md"),
    "gs": dict(name="Industry take-off, top 3", entry="over", look=20, stop="day01", exit="s50", study="leader-edges-2026-12.md"),
    "fl": dict(name="Ex-leader back over the 200-day", entry="over", look=20, stop="prior", exit="s50", strict=True, study="leader-edges-2026-12.md"),
    "cc": dict(name="Broke a 50-day that was resistance", entry="over", look=5, stop="prior", exit="s50", strict=True, study="character-change-study-2026-12.md"),
    "w30": dict(name="Back over the 30-week", entry="over", look=5, stop="prior", exit="s50", strict=True, study="weekly-character-study-2026-12.md"),
    "rc": dict(name="Off the Top 30, coming back", entry="close", look=0, stop="day", exit="app", study="reclaim-study-2026-12.md"),
}
SIGNAL_COLS = ["date", "edge", "ticker", "tag", "close", "level", "logged_at"]
TRADE_COLS = ["date", "edge", "ticker", "tag", "status", "fill_date", "fill", "stop", "exit_date", "r", "why", "settled_at"]


# ── one stock's series ─────────────────────────────────────────────────────
def series(o, h, l, c) -> dict:
    """PURE. One stock's bars (oldest first, gaps carried as the studies did) → the lines trade() needs. aw = Wilder's ATR
    (leader studies), am = the 14-day simple ATR (RS Top 30 studies)."""
    c = pd.Series(np.asarray(c, float)).ffill(limit=5)
    o, h, l = (pd.Series(np.asarray(x, float)).fillna(c) for x in (o, h, l))
    pc = c.shift(1)
    tr = np.maximum(h - l, np.maximum((h - pc).abs(), (l - pc).abs()))
    tr1 = np.fmax(h - l, np.fmax((h - pc).abs(), (l - pc).abs()))
    sma = lambda n: c.rolling(n, min_periods=n).mean().to_numpy()  # noqa: E731
    ema = lambda n: c.ewm(span=n, adjust=False).mean().to_numpy()  # noqa: E731
    return {"o": o.to_numpy(), "h": h.to_numpy(), "l": l.to_numpy(), "c": c.to_numpy(), "s50": sma(50), "e9": ema(9), "e21": ema(21),
            "aw": tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(), "am": tr1.rolling(14, min_periods=14).mean().to_numpy()}


def find_fill(S: dict, rule: dict, t: int, end: int) -> tuple | None:
    """PURE. The tested entry of a signal on session t, read through session `end` → (k, fill, stop, atr, dead) or None.
    dead = a break whose own day also traded at the stop: daily bars can't order the two, so the RS Top 30 study and rules marked `strict` take the loss."""
    o, h, l, c = S["o"], S["h"], S["l"], S["c"]
    app = rule["exit"] == "app"
    if rule["entry"] == "close":
        a = S["am"][t - 1] if app else S["aw"][t]
        return (t, c[t], l[t], a, False) if c[t] > l[t] and a > 0 else None
    for k in range(t + 1, min(end, t + rule["look"]) + 1):
        a = S["am"][k - 1] if app else S["aw"][k]
        if not a > 0:
            continue
        if rule["entry"] == "gap":       # filled at the open, so that day's low always came after it: a touch of the stop is a loss
            if not o[k] > h[k - 1]:
                continue
            e, s = o[k], l[k - 1]
            dead = l[k] <= s
        elif rule["entry"] == "over":
            if not h[k] > h[k - 1]:
                continue
            e = max(o[k], h[k - 1])
            s = l[k] - STOP_ATR * a if rule["stop"] == "day01" else l[k - 1]
            dead = (app or rule.get("strict", False)) and l[k] <= s
        elif rule["entry"] == "dip":
            if not (l[k] < l[k - 1] and h[k] >= l[k - 1]):
                continue
            e, s, dead = l[k - 1], l[k] - STOP_ATR * a, False
        else:       # undercut: any of the study's four lines, 21EMA rising at the prior close, stop within 1 ATR
            p = k - 1
            if p < 5 or not S["e21"][p] > S["e21"][p - 5]:
                continue
            if not any(l[k] < x < c[k] for x in (l[p], S["e9"][p], S["e21"][p], S["s50"][p])) or not 0 < (c[k] - l[k]) / a <= 1:
                continue
            e, s, dead = c[k], l[k], False
        if np.isfinite(e) and np.isfinite(s) and s < e:
            return k, e, s, a, dead
        if rule["entry"] == "over" and rule["stop"] == "prior":
            return None      # the study's first break decides, usable or not
    return None


def walk(S: dict, rule: dict, k: int, e: float, s: float, a: float, dead: bool, end: int) -> tuple[list, int | None, str]:
    """PURE. A filled trade marked at every close from the fill on → ([R at fill day, next day, …], exit index | None while open, why).
    R is after slippage, against the first stop. The last mark of a closed trade is its result."""
    o, h, l, c, s50, aw = (S[x] for x in ("o", "h", "l", "c", "s50", "aw"))
    cost = 2 * SLIP_ATR * a
    app = rule["exit"] == "app"
    risk = e - s + (cost / 2 if app else cost)     # each study's own risk line: one slip a side in the Top 30 studies, both in the leader ones
    R = lambda v: float((v - e - cost) / risk)  # noqa: E731
    if dead:
        return [R(s)], k, "stop"
    marks = [R(c[k])]
    last = min(end, k + (APP_HOLD if app else MAX_HOLD))
    stop, floor, qty, got, peak, top = s, s, 1.0, 0.0, -9e9, 0
    for i in range(k + 1, last + 1):
        if not np.isfinite(c[i]):
            marks.append(marks[-1])
            continue
        if l[i] <= stop:
            px = min(stop, o[i]) if np.isfinite(o[i]) else stop
            return marks + [R(got + qty * px)], i, "stop"
        if np.isfinite(s50[i]) and c[i] < s50[i]:
            return marks + [R(got + qty * c[i])], i, "50-day"
        if app:     # worker-positions advance(): 3-ATR drop, breakeven at +3R, a tenth off at each whole ATR from 7 over the 50-day
            if aw[i] > 0 and (c[i - 1] - c[i]) / aw[i] >= 3:
                return marks + [R(got + qty * c[i])], i, "3-ATR drop"
            peak = max(peak, (h[i] - e) / (e - s))
            if peak >= 3:
                floor = max(floor, e)
            stop = max(stop, floor)
            if aw[i] > 0 and np.isfinite(s50[i]):
                for m in range(7, int((c[i] - s50[i]) // aw[i]) + 1):
                    if m > top:
                        got, qty, top = got + qty * 0.1 * c[i], qty * 0.9, m
        marks.append(R(got + qty * c[i]))
    if last - k >= (APP_HOLD if app else MAX_HOLD):
        return marks, last, "time"
    return marks, None, "open"


def trade(S: dict, edge: str, t: int, end: int) -> dict:
    """PURE. The tested trade of one signal: {"st": "wait" | "none" | "open" | "closed", …}. wait = its entry can still come;
    none = the window passed without one; k / x = fill and exit index, marks = R at each close since the fill."""
    rule = EDGES[edge]
    f = find_fill(S, rule, t, end)
    if f is None:
        return {"st": "wait" if rule["entry"] != "close" and end - t < rule["look"] else "none"}
    k, e, s, a, dead = f
    marks, x, why = walk(S, rule, k, e, s, a, dead, end)
    return {"st": "open" if x is None else "closed", "k": k, "e": e, "s": s, "x": x, "why": why, "marks": marks, "r": marks[-1]}


# ── tonight ────────────────────────────────────────────────────────────────
def log_since(radar: dict, stored: str | None) -> str:
    """PURE. Oldest signal date the log still takes: CATCHUP sessions back, or the last board's date if older, never before LIVE_FROM."""
    days = radar["dates"]
    return max(LIVE_FROM, min(days[-min(len(days), CATCHUP + 1)], stored or LIVE_FROM))


def week_tag(rs: float, both=0) -> str:
    """PURE. The study's group of a stock back over its 30-week: RS 90+ or 75-89, and |50 when a resisting 50-day broke just before."""
    return ("90" if rs >= char_read.WEEK_RS_TOP else "75") + ("|50" if both else "")


def candidates(radar: dict) -> list[tuple]:
    """PURE. (edge, ticker, signal date, tag) for every edge in the radar file. Lists count for its last session; dated
    signals (a leader's break, a 200-day reclaim, a take-off) keep their own date."""
    days = radar.get("dates") or []
    if not days:
        return []
    last = days[-1]
    out = []
    block = lambda k: radar[k] if (radar.get(k) or {}).get("date") == last else {}  # noqa: E731
    for t, v in (block("stack").get("names") or {}).items():
        if (v.get("p"), v.get("l")) in MAP_BOXES and v.get("ext") is not None and v["ext"] <= EXT_MAX_ATR:
            out += [(e, t, last, f"{v['p']}|{v['l']}") for e in ("st_u", "st_b")]
        if v.get("ext") is not None and v["ext"] <= EXT_MAX_ATR:
            out.append(("gp", t, last, "near" if v["ext"] <= GAP_NEAR_ATR else "far"))
    out += [("em", t, last, str(v["p"])) for t, v in (block("emergence").get("items") or {}).items() if (v.get("p") or 0) >= EM_POINTS]
    for t, v in (block("leader_health").get("items") or {}).items():
        if (v.get("n") or 0) >= LHG_MIN and v.get("bd"):
            out.append(("lhg", t, v["bd"], str(v["n"])))
        if v.get("sc") == 3:
            out.append(("lh3", t, last, "3"))
    out += [("rl", t, last, "quiet" if v.get("quiet") else "heavy") for t, v in (block("rested").get("items") or {}).items() if v.get("st") == "triggered"]
    out += [("fl", t, v["ma200"], "ma200") for t, v in (block("fallen").get("items") or {}).items() if v.get("ma200")]
    out += [("cc", t, v["d"], str(v["held"])) for t, v in (block("character").get("broke") or {}).items()]
    out += [("w30", t, v["d"], week_tag(v["rs"], v.get("both"))) for t, v in (block("character").get("w30") or {}).items()]
    out += [("gs", x[0], g["d"], g["g"]) for g in (block("group_slope").get("takeoff") or []) for x in g.get("top") or []]
    out += [("rc", t, last, v.get("ma") or "") for t, v in (block("reclaims").get("items") or {}).items()]
    return out


class Book:
    """The bars of every logged name, cut at `last`, and each signal's trade read from them (worked out once)."""

    def __init__(self, bars: dict[str, pd.DataFrame], last: str):
        self.bars, self.last, self._s, self._t = bars, last, {}, {}
        spy = self.stock("SPY")
        self.cal = spy[0] if spy else []

    def quiet(self, date: str) -> bool:
        """No bar for LOST_AFTER sessions after `date`: the stock stopped trading."""
        return sum(d > date for d in self.cal) >= LOST_AFTER

    def free_from(self, edge: str, ticker: str, date: str, settled: dict) -> str | None:
        """The first evening the name can signal again after the signal of `date`, or None while that one waits or is open:
        the session its trade ended, or the last one of a window that passed with no entry (as the replay's run_symbol)."""
        f = settled.get((edge, ticker, date))
        r = self.trade(edge, ticker, date) if f is None else {"st": f["status"], "xd": f["exit_date"]}
        if r["st"] == "closed":
            return r["xd"]
        got = self.stock(ticker)
        if r["st"] != "none" or got is None or date not in got[0]:
            return "" if f is not None else None      # settled long ago and out of the bars: free
        return got[0][min(len(got[0]) - 1, got[0].index(date) + max(1, EDGES[edge]["look"]))]

    def stock(self, ticker: str) -> tuple[list[str], dict] | None:
        if ticker not in self._s:
            b = self.bars.get(ticker)
            if b is not None and len(b):
                d = [pd.Timestamp(x).strftime("%Y-%m-%d") for x in b.index]
                n = sum(x <= self.last for x in d)
                b, d = b.iloc[:n], d[:n]
            self._s[ticker] = (d, series(b["open"], b["high"], b["low"], b["close"])) if b is not None and len(b) else None
        return self._s[ticker]

    def trade(self, edge: str, ticker: str, date: str) -> dict:
        """trade() plus dates; {"st": "nobars"} when the name or the signal's session isn't in the bars."""
        key = (edge, ticker, date)
        if key not in self._t:
            x = self.stock(ticker)
            if x is None or date not in x[0]:
                self._t[key] = {"st": "nobars"}
            else:
                d, S = x
                r = trade(S, edge, d.index(date), len(d) - 1)
                if r["st"] in ("wait", "open") and self.quiet(d[-1]):
                    r = {"st": "none"} if r["st"] == "wait" else {**r, "st": "closed", "x": len(d) - 1, "why": "stopped trading"}
                if "k" in r:
                    r = {**r, "fd": d[r["k"]], "xd": None if r["x"] is None else d[r["x"]]}
                self._t[key] = r
        return self._t[key]


def new_signals(cands: list[tuple], signals: list[dict], settled: dict, book: Book, stamp: str | None, since: str) -> list[dict]:
    """PURE apart from the book's cache. The candidates to log tonight: names with nothing waiting or open for that edge."""
    latest: dict[tuple, dict] = {}
    for s in signals:
        k = (s["edge"], s["ticker"])
        if k not in latest or s["date"] > latest[k]["date"]:
            latest[k] = s
    out = []
    for e, t, d, tag in sorted(set(cands), key=lambda x: (x[2], x[0], x[1])):
        if not since <= d <= book.last:
            continue
        prev = latest.get((e, t))
        if prev is not None:
            free = None if d <= prev["date"] else book.free_from(e, t, prev["date"], settled)
            if free is None or d < free:
                continue
        got = book.stock(t)
        if got is None or d not in got[0]:
            print(f"::warning::edge_board: no bars for {t} on {d}; {e} signal not logged")
            continue
        i = got[0].index(d)
        S = got[1]
        level = {"over": S["h"][i], "gap": S["h"][i], "dip": S["l"][i], "undercut": undercut_line(S, i), "close": S["c"][i]}[EDGES[e]["entry"]]
        row = {"date": d, "edge": e, "ticker": t, "tag": tag, "close": _px(S["c"][i]), "level": _px(level), "logged_at": stamp or ""}
        latest[(e, t)] = row
        out.append(row)
    return out


def undercut_line(S: dict, i: int) -> float | None:
    """PURE. The first of the undercut's four lines a falling price meets next session, or None while the 21EMA isn't rising."""
    if i < 5 or not S["e21"][i] > S["e21"][i - 5]:
        return None
    c = S["c"][i]
    under = [x for x in (S["l"][i], S["e9"][i], S["e21"][i], S["s50"][i]) if np.isfinite(x) and x <= c]
    return max(under) if under else None


def _px(x) -> float | None:
    return None if x is None or not math.isfinite(x) else float(f"{x:.5g}")


def tonight(cands: list[tuple], signals: list[dict], book: Book) -> list[dict]:
    """PURE. Tonight's rows: every signal whose entry can still come, and the ones whose entry came in the last session. A name
    that is on a list tonight counts even while an earlier live trade of it is open (`on` = that trade's fill date): the studies
    counted every evening, and the entry is just as live for someone who isn't in it."""
    first = {}
    for e, t, d, tag in [(s["edge"], s["ticker"], s["date"], s["tag"]) for s in signals] + sorted(set(cands), key=lambda x: x[2], reverse=True):
        if e in EDGES and (e, t) not in first:
            r = book.trade(e, t, d)
            if r["st"] == "wait" or r.get("fd") == book.last:
                first[(e, t)] = (d, tag, r)
    held = {(s["edge"], s["ticker"]): r["fd"] for s in signals if s["edge"] in EDGES and (r := book.trade(s["edge"], s["ticker"], s["date"]))["st"] == "open"}
    out = []
    for (e, t), (d, tag, r) in first.items():
        got = book.stock(t)
        if got is None or got[0][-1] != book.last:
            print(f"::warning::edge_board: {t} has no bar for {book.last}; left off tonight's list")
            continue
        S, i, rule = got[1], len(got[0]) - 1, EDGES[e]
        a = S["am"][i] if rule["exit"] == "app" else S["aw"][i]
        row = {"t": t, "e": e, "tag": tag, "d": d, "c": _px(S["c"][i])}
        if r["st"] == "wait":
            if rule.get("quiet"):
                continue
            lv = {"over": S["h"][i], "dip": S["l"][i], "undercut": undercut_line(S, i)}[rule["entry"]]
            if lv is None:
                continue
            row |= {"st": "wait", "lv": _px(lv), "left": rule["look"] - (i - got[0].index(d)), "gap": round(float(abs(lv - S["c"][i]) / a), 2) if a > 0 else None}
            if rule["stop"] == "prior":
                row["s"] = _px(S["l"][i])
            if (e, t) in held:
                row["on"] = held[(e, t)]
        else:
            row |= {"st": "in", "lv": _px(r["e"]), "s": _px(r["s"]), "r": round(r["r"], 2), "x": int(r["x"] is not None)}
        out.append(row)
    return sorted(out, key=lambda r: (r["t"], r["e"]))


# ── scoreboard ─────────────────────────────────────────────────────────────
def settle(signals: list[dict], settled: dict, book: Book, stamp: str | None) -> list[dict]:
    """PURE. Result rows for signals that are over and not on file yet: closed trades, and windows that passed with no entry."""
    out = []
    for s in signals:
        if s["edge"] not in EDGES or (s["edge"], s["ticker"], s["date"]) in settled:
            continue
        r = book.trade(s["edge"], s["ticker"], s["date"])
        base = {"date": s["date"], "edge": s["edge"], "ticker": s["ticker"], "tag": s["tag"], "settled_at": stamp or ""}
        if r["st"] == "closed":
            out.append({**base, "status": "closed", "fill_date": r["fd"], "fill": _px(r["e"]), "stop": _px(r["s"]), "exit_date": r["xd"], "r": round(r["r"], 3), "why": r["why"]})
        elif r["st"] == "none":
            out.append({**base, "status": "none", "fill_date": "", "fill": "", "stop": "", "exit_date": "", "r": "", "why": ""})
    return out


def usual(window: dict | None, sessions: int) -> list[float] | None:
    """PURE. [average, low, high] of the ten-year replay's records that were `sessions` long (knowledge/edge_board/backtest.json `window`)."""
    at = [w for w in WINDOWS if str(w) in (window or {})]
    if not at or sessions < at[0]:      # rare edges have no past record that short with enough trades
        return None
    return [round(float(np.interp(sessions, at, [window[str(w)][k] for w in at])), 2) for k in range(3)]


def scoreboard(signals: list[dict], settled: dict, book: Book, backtest: dict) -> tuple[dict, list[dict]]:
    """PURE. ({edge: live counts and average R beside ten-year records of the same length}, the trades behind it, newest first)."""
    bt = backtest.get("edges") or {}
    start = min((s["date"] for s in signals), default=None)
    sessions = sum(d > start for d in book.cal) if start else 0
    board, trades = {}, []
    for e in EDGES:
        n = {"sig": 0, "wait": 0, "none": 0, "open": 0, "closed": 0, "lost": 0}
        rs, wins = [], 0
        for s in signals:
            if s["edge"] != e:
                continue
            n["sig"] += 1
            f = settled.get((e, s["ticker"], s["date"]))
            if f is not None:
                n[f["status"]] += 1
                if f["status"] != "closed":
                    continue
                r = float(f["r"])
                row = {"st": "closed", "fd": f["fill_date"], "p": float(f["fill"]), "s": float(f["stop"]), "xd": f["exit_date"], "why": f["why"]}
                wins += r > 0
            else:
                q = book.trade(e, s["ticker"], s["date"])
                if q["st"] != "open":
                    n["wait" if q["st"] == "wait" else "lost"] += 1     # lost: no bars any more, so no result
                    continue
                n["open"] += 1
                r = q["r"]
                row = {"st": "open", "fd": q["fd"], "p": _px(q["e"]), "s": _px(q["s"]), "xd": None, "why": None}
            rs.append(r)
            trades.append({"e": e, "t": s["ticker"], "d": s["date"], **row, "r": round(r, 2)})
        b = bt.get(e) or {}
        one = b.get("one") or {}
        board[e] = {**n, "n": len(rs), "r": round(float(np.mean(rs)), 2) if rs else None, "win": round(wins / n["closed"], 2) if n["closed"] else None,
                    "usual": usual(b.get("window"), sessions), "bt": {"n": one.get("n"), "r": one.get("r"), "win": one.get("win"), "years": b.get("years")}}
    trades.sort(key=lambda r: (r["fd"], r["t"], r["e"]), reverse=True)
    return board, trades


# ── files ──────────────────────────────────────────────────────────────────
def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def append_csv(path: Path, cols: list[str], rows: list[dict]) -> None:
    """Append rows (header on first write)."""
    new = not path.exists()
    if not rows and not new:
        return
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows([{c: "" if r.get(c) is None else r[c] for c in cols} for r in rows])


def build(radar: dict, bars: dict[str, pd.DataFrame], signals: list[dict], results: list[dict], backtest: dict, stamp: str | None,
          stored: str | None) -> tuple[dict, list[dict], list[dict]]:
    """PURE. (board, new signal rows, new result rows)."""
    last = radar["dates"][-1]
    book = Book(bars, last)
    settled = {(r["edge"], r["ticker"], r["date"]): r for r in results}
    cands = candidates(radar)
    fresh = new_signals(cands, signals, settled, book, stamp, log_since(radar, stored))
    signals = signals + fresh
    done = settle(signals, settled, book, stamp)
    settled |= {(r["edge"], r["ticker"], r["date"]): r for r in done}
    board, trades = scoreboard(signals, settled, book, backtest)
    return {"schema": SCHEMA, "date": last, "generated_at": stamp, "from": min((s["date"] for s in signals), default=None), "small_n": SMALL_N,
            "edges": {e: {"name": v["name"], "entry": v["entry"]} for e, v in EDGES.items()},
            "sessions": sum(d > min(s["date"] for s in signals) for d in book.cal) if signals else 0,
            "rows": tonight(cands, signals, book), "score": board, "trades": trades[:TRADES_KEPT],
            "backtest": {k: backtest.get(k) for k in ("made", "from", "to")}}, fresh, done


def main(argv=None) -> int:
    import theme_radar as tr

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, help="the radar's dir of {SYM}.json chart payloads; anything missing is fetched")
    ap.add_argument("--dry-run", action="store_true", help="compute and print, write nothing")
    args = ap.parse_args(argv)
    radar = json.loads(RADAR_JSON.read_text())
    last = radar["dates"][-1]
    stored = json.loads(BOARD_JSON.read_text()).get("date") if BOARD_JSON.exists() else None
    if stored and stored > last:
        print(f"::warning::edge_board: the radar ends on {last}, before the stored board; keeping the stored files")
        return 0
    signals, results = read_csv(SIGNALS_CSV), read_csv(TRADES_CSV)
    over = {(r["edge"], r["ticker"], r["date"]) for r in results}
    want = {"SPY"} | {c[1] for c in candidates(radar)} | {s["ticker"] for s in signals if (s["edge"], s["ticker"], s["date"]) not in over}
    now = tr._now_et()
    bars = {t: tr.drop_unsettled(b, now) for t, b in tr.fetch_bars(sorted(want), cache_dir=args.bars_cache).items()}
    if "SPY" not in bars:
        print("::error::edge_board: no SPY bars; keeping yesterday's board")
        return 1
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    board, fresh, done = build(radar, bars, signals, results, json.loads(BACKTEST_JSON.read_text()), stamp, stored)
    for e, b in board["score"].items():
        print(f"{e:5s} signals {b['sig']:4d} waiting {b['wait']:3d} open {b['open']:3d} closed {b['closed']:3d} lost {b['lost']} live R {b['r']} usual [avg, low, high] {b['usual']}")
    print(f"edge board {last}: {len(board['rows'])} rows for {len({r['t'] for r in board['rows']})} names, {len(fresh)} new signals, {len(done)} settled")
    if args.dry_run:
        return 0
    append_csv(SIGNALS_CSV, SIGNAL_COLS, fresh)
    append_csv(TRADES_CSV, TRADE_COLS, done)
    BOARD_JSON.write_text(json.dumps(board, separators=(",", ":")) + "\n")
    print(f"wrote {BOARD_JSON.relative_to(ROOT)} ({BOARD_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
