"""analyze_entries_exits.py — every entry and exit the PWA charts draw, on Top RS stocks (ENTRY-EXIT-WIDE, 2026-12-23).

Research only. Owner ask (2026-12-23): widen the entries beyond the same-day undercut and rally (U&R). A stock
can base under a moving average for days and reclaim it later; and anything the chart draws ("if I tell you to
show it on the chart, that means that I look at it") can be an entry or an exit. Same run: the live exit rules
changed that day (ENGINE-RULES, #670), old vs new vs one rule at a time.

LIST   now    = the app's Top RS bucket: rank <= TOP_N by the PRIOR day's RS rating, Focus gate (live_rs_top30).
       recent = was in that Top N on any of the last RECENT_SESSIONS closes (gate: $ volume, <= 4 ATR over the
                50-day). A stock basing under its averages drops off the list, so delayed entries need this one.
ENTRIES (level known at the prior close unless the name says close; "close" fills at the day's close)
  uar_*     same-day U&R: low under yesterday's level, close back above. pdl = prior low, e9/e21/s50/s200. Stop: day low.
  rec_*     first close back above the average after `days` (1..BASE_MAX) closes under it. _lod stop = that day's
            low; _base stop = lowest low since the first close under.
  brk_*     buy stop over the highest high of those days, live while under the average and BREAK_GRACE sessions
            after; once per base. _pdl stop = prior day's low; _base stop = base low.
  on_*      sat ON the average: last ON_BARS closes within ON_BAND_ATR of it; buy stop over their high, stop their low.
  tag_*     the chart's faint triangle: low within 0.25 ATR above the average, never under it, close above.
  cluster   9/21/50 within CLUSTER_ATR; first close above all three.
  rmvp_*    buy stop over the nearest live RMVP line (within RMVP_NEAR_ATR). Stop: coil low or prior low.
  gap_ur / gap_test   gap zone undercut and reclaimed / tested and held (drendel_gaps close rules).
  rs_up     RS line vs SPY closes above its 21EMA after 3+ days under. rs_nhbp = RS line 252-day high before price.
  rs_hl     SPY makes a lower closing low, the stock a higher one (chart's Tall RS mark, read 2 sessions later).
  div_bull  lower closing low with RSI higher, read 2 sessions later. macd_up / rsi50 = crosses.
  fib       pullback reaches 38.2-78.6% of the last 60-session leg (>= 5 ATR), closes back above that line.
  w10       weekly close back above the 10-week average after 1+ weekly closes under. Stop: the week's low.
  pdh, hh20 buy stop over the prior day's / 20-day high, stop = prior low.   any = every close (control).
EXITS  first of the stop (gap = open) and: a close under e9 / e21 / s20 / s50 / 10-week average (w10, week's end);
  s50a = close under the 50-day only once it has closed above it since entry; e21x2 = two in a row; rs_dn = RS line
  under its 21EMA 3 days; macd_dn; div_bear; coil_lost; gap_lost; ext7 = all sold 7 ATR over the 50-day, else s50;
  hold = stop or MAX_HOLD. Engine: eng_v1 (before 2026-12-23), eng (live), eng_no2c, eng_nobe, eng_t15 (the 15%
  trim taken at +3R), eng_noatr (no 7 ATR trims), eng_arm (50/20-day rules start after a close above), eng_sw (switch).
R after 0.02 ATR slippage a side, max hold 120 sessions, open trades marked at the last close: as in the setup ledger.

Rerun (bars ~6 min once, build ~3.5 min on 4 cores, report ~1 min):
    python3 scripts/analyze_entries_exits.py fetch  --cache /tmp/bars10y
    python3 scripts/analyze_entries_exits.py build  --cache /tmp/bars10y --out /tmp/ee
    python3 scripts/analyze_entries_exits.py report --out /tmp/ee --md knowledge/entries_exits/report.md
    # size curve: build --top 10|20|30|50 --out /tmp/ee/topN for each, then
    python3 scripts/analyze_entries_exits.py sizes --out /tmp/ee --md knowledge/entries_exits/sizes.md
Check figure: uar_pdl, list `now`, exit s50, 2022-26 = +0.21R on 5,577 trades (setup ledger row 156, second half: +0.22R).
Study: knowledge/entries-exits-study-2026-12.md. Main window from MAIN_FROM; the years before are the unseen check.
"""
from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_picks_sources as aps  # noqa: E402
import rmvp  # noqa: E402
from analyze_momentum_rank import market_states  # noqa: E402
from analyze_radar_stages import MAX_HOLD, SLIPPAGE_ATR, load_bars  # noqa: E402
from analyze_radar_tails import ohlc_from_chart  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from rmvp_causal import CausalRMVP  # noqa: E402
from theme_radar import Throttle, fetch_one, load_baskets, trend_template  # noqa: E402

TOP_N = 30              # the app's Top RS list size
RECENT_SESSIONS = 25    # `recent` list: on the Top N within this many closes (covers a 20-session base)
MAIN_FROM = 2022        # tuned on this year onward; earlier years only check the winners
BASE_MAX = 20           # longest stretch of closes under the average that still counts (owner: 1-10 or 1-20)
BREAK_GRACE = 5         # sessions after the reclaim in which the base high can still break
ON_BARS, ON_BAND_ATR = 5, 0.75
CLUSTER_ATR, RMVP_NEAR_ATR, FIB_MIN_ATR, FIB_BARS = 1.0, 1.0, 5.0, 60
SWING, DIV_LOOK = 2, 60  # chart PC_SWING_BARS; how far back the earlier swing may sit
MAS = ("e9", "e21", "s50", "s200")
G: dict = {}


# ── indicators ───────────────────────────────────────────────────────────────────────────────────────────
def rsi(c: np.ndarray, n: int = 14) -> np.ndarray:
    """Wilder RSI, as the chart's rsiSeries (NaN until n changes)."""
    d = np.diff(c, prepend=np.nan)
    out = np.full(len(c), np.nan)
    ok = np.nonzero(np.isfinite(d))[0]
    if len(ok) <= n:
        return out
    s = ok[0]
    ag, al = np.maximum(d[s:s + n], 0).mean(), np.maximum(-d[s:s + n], 0).mean()
    for i in range(s + n - 1, len(c)):
        if i > s + n - 1:
            x = d[i] if np.isfinite(d[i]) else 0.0
            ag, al = (ag * (n - 1) + max(x, 0)) / n, (al * (n - 1) + max(-x, 0)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def ema(c, n):
    return pd.Series(c).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy()


def sma(c, n):
    return pd.Series(c).rolling(n, min_periods=n).mean().to_numpy()


def streak(flag: np.ndarray) -> np.ndarray:
    """PURE. Consecutive True values ending on each bar."""
    out, k = np.zeros(len(flag), int), 0
    for i, f in enumerate(flag):
        k = k + 1 if f else 0
        out[i] = k
    return out


def next_true(flag: np.ndarray) -> np.ndarray:
    """PURE. First index >= k where flag is True (len if never)."""
    n = len(flag)
    idx = np.where(flag, np.arange(n), n)
    return np.minimum.accumulate(idx[::-1])[::-1]


def swing_div(c, ind, kind: str, gap: float = 1.0) -> np.ndarray:
    """PURE. True on the bar where a divergence becomes known: a swing close (extreme of SWING closes each side)
    SWING bars ago, beyond the previous swing within DIV_LOOK bars, with the indicator the other way by `gap`."""
    s, n = 1 if kind == "bull" else -1, len(c)
    out, prev = np.zeros(n, bool), None
    for i in range(SWING, n - SWING):
        w = c[i - SWING:i + SWING + 1] * s
        if not np.isfinite(w).all() or w[SWING] != w.min() or w[SWING] == w[SWING - 1]:
            continue
        if prev is not None and i - prev <= DIV_LOOK and (c[i] - c[prev]) * s < 0 and (ind[i] - ind[prev]) * s >= gap:
            out[i + SWING] = True
        prev = i
    return out


def gap_events(h, l, c) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """PURE. drendel_gaps' close-model up gaps, carried forward bar by bar: (ur, test, lost) as gap_context reports
    them for each bar against the zones alive at the prior close. The zone nearest the low decides."""
    n = len(c)
    ur, test, lost = (np.zeros(n, bool) for _ in range(3))
    zones: list[list[float]] = []       # [bottom, top, born]
    for j in range(1, n):
        lo, cl = l[j], c[j]
        if not np.isfinite(cl):
            continue
        for zb, zt, _ in sorted(zones, key=lambda g: 0.0 if g[0] <= lo <= g[1] else min(abs(lo - g[0]), abs(lo - g[1]))):
            if cl < zb and lo <= zt:
                lost[j] = True
            elif lo < zb <= cl:
                ur[j] = True
            elif zb <= cl < zt and lo <= zt:
                pass
            elif zb <= lo <= zt and cl >= zt:
                test[j] = True
            else:
                continue
            break
        zones = [[b, min(t, cl), i] for b, t, i in zones if cl >= b and j - i < 500]
        if lo > c[j - 1]:
            zones.append([c[j - 1], lo, j])
    return ur, test, lost


# ── exits ────────────────────────────────────────────────────────────────────────────────────────────────
# "eng" = the app's rules when the study ran; TWO-CLOSE-RULE (same day) made "eng_no2c" the live ones.
ENG = dict(be_r=3.0, two=2, trail=False, trim_start=7, trim3=0.0, arm=False, switch=None, severe=3.0)
ENGINES = {
    "eng_v1": {**ENG, "be_r": 1.0, "trail": True}, "eng": ENG, "eng_no2c": {**ENG, "two": 999},
    "eng_nobe": {**ENG, "be_r": 999}, "eng_t15": {**ENG, "trim3": 0.15}, "eng_noatr": {**ENG, "trim_start": 999},
    "eng_arm": {**ENG, "arm": True},
    "eng_sw": {**ENG, "be_r": 999, "two": 999, "trim_start": 999, "severe": 999, "switch": 5.0},
}


def engine(j, fill, stop0, o, h, l, c, s20, s50, atr, cfg, max_hold=MAX_HOLD):
    """PURE. worker-positions advance() folded over the bars after entry bar j (lists in). Returns
    (value of one share, exit index, reason): sold pieces at their prices plus the rest at the exit."""
    risk, end = fill - stop0, min(len(c) - 1, j + max_hold)
    cur = floor = stop0
    basis50, caution, top, qty, got, peak, trimmed = False, 0, 0, 1.0, 0.0, -9e9, False
    up20 = up50 = not cfg["arm"]
    for k in range(j + 1, end + 1):
        ck, s2, s5, a = c[k], s20[k], s50[k], atr[k]
        if ck != ck:
            continue
        if l[k] <= cur:
            return got + qty * (o[k] if o[k] < cur else cur), k, "stop"
        peak = max(peak, (h[k] - fill) / risk)
        up20, up50 = up20 or ck > s2, up50 or ck > s5
        if cfg["switch"] is not None and peak < cfg["switch"]:
            if ck < s2 and up20:
                return got + qty * ck, k, "below20"
        elif ck < s5 and up50:
            return got + qty * ck, k, "below50"
        if a > 0 and (c[k - 1] - ck) / a >= cfg["severe"]:
            return got + qty * ck, k, "drop3atr"
        if ck < s2:
            caution += up20
            if caution >= cfg["two"]:
                return got + qty * ck, k, "two20"
        elif s2 == s2:
            caution = 0
        if peak >= cfg["be_r"] and (h[k] - fill) / risk >= cfg["be_r"]:
            floor = max(floor, fill)
        if cfg["trim3"] and not trimmed and peak >= 3:
            px = max(o[k], fill + 3 * risk)
            got, qty, trimmed = got + qty * cfg["trim3"] * px, qty * (1 - cfg["trim3"]), True
        if cfg["trail"]:
            want = s5 > fill
            t = s5 if want else s2
            if t == t:
                cur, basis50 = (max(floor, t), want) if want != basis50 else (max(cur, t, floor), basis50)
        cur = max(cur, floor)
        if a > 0 and s5 == s5:
            for m in range(cfg["trim_start"], int((ck - s5) // a) + 1):
                if m > top:
                    got, qty, top = got + qty * 0.1 * ck, qty * 0.9, m
    return got + qty * c[end], end, "open"


# ── one symbol ───────────────────────────────────────────────────────────────────────────────────────────
def find_entries(o, h, l, c, ma, atr, rs, spy, dates, days):
    """PURE. {setup: [(bar, entry, stop, intraday, days under the average)]} for the bars in `days`."""
    n, out = len(c), {}
    want = np.zeros(n, bool)
    want[days] = True

    def add(name, j, en, st, intra=False, d=0):
        if want[j] and np.isfinite(en) and np.isfinite(st):
            out.setdefault(name, []).append((j, en, st, intra, d))

    def closes(name, flag, stop=l, under=None):
        for j in np.nonzero(flag & want)[0]:
            add(name, j, c[j], stop[j], False, 0 if under is None else int(under[j]))
    prev = {k: np.r_[np.nan, v[:-1]] for k, v in ma.items()}
    pl = np.r_[np.nan, l[:-1]]
    with np.errstate(invalid="ignore"):
        for name, lev in (("pdl", pl), *prev.items()):
            before = None if name == "pdl" else np.r_[0, streak(c < ma[name])[:-1]]
            closes(f"uar_{name}", (l < lev) & (c > lev), under=before)     # days = closes under before today
        for name, m in ma.items():
            under = c < m
            run = streak(under)
            start, hi, lo, live = None, -np.inf, np.inf, 0
            for j in range(1, n):
                d = run[j - 1]
                if d == 1:
                    start, hi, lo, live = j - 1, h[j - 1], l[j - 1], BREAK_GRACE
                elif d > 1 and start is not None:
                    hi, lo = max(hi, h[j - 1]), min(lo, l[j - 1])
                elif d == 0 and start is not None:
                    live -= 1
                    lo = min(lo, l[j - 1])
                if start is None or m[start] != m[start]:
                    continue
                nd = d or (j - 1 - start - (BREAK_GRACE - live - 1))   # closes under so far
                if nd > BASE_MAX or live < 0:
                    start = None
                    continue
                if h[j] > hi:           # first break of the base high
                    en = max(o[j], hi)
                    add(f"brk_{name}_base", j, en, lo, True, nd)
                    add(f"brk_{name}_pdl", j, en, l[j - 1], True, nd)
                    if c[j] >= m[j] or d == 0:
                        start = None if d == 0 else start
                    hi = np.inf         # once per base
                if d and c[j] > m[j]:   # first close back above
                    add(f"rec_{name}_lod", j, c[j], l[j], False, d)
                    add(f"rec_{name}_base", j, c[j], min(lo, l[j]), False, d)
            on = streak(np.abs(c - m) <= ON_BAND_ATR * atr)
            last = -99
            for j in range(ON_BARS, n):
                if on[j - 1] >= ON_BARS and h[j] > (t := h[j - ON_BARS:j].max()) and j - last > ON_BARS:
                    add(f"on_{name}", j, max(o[j], t), l[j - ON_BARS:j].min(), True, int(on[j - 1]))
                    last = j
            closes(f"tag_{name}", (l >= m) & (l <= m + 0.25 * atr) & (c > m) & (np.r_[0, run[:-1]] == 0))
        trio = np.vstack([ma["e9"], ma["e21"], ma["s50"]])
        above = c > trio.max(0)
        closes("cluster", above & ~np.r_[True, above[:-1]] & (trio.max(0) - trio.min(0) <= CLUSTER_ATR * atr))
        r21 = ema(rs, 21)
        below = streak(rs < r21)
        closes("rs_up", (rs > r21) & (np.r_[0, below[:-1]] >= 3))
        rsh = rs >= pd.Series(rs).rolling(252, min_periods=120).max().to_numpy()
        nh = c >= pd.Series(c).rolling(252, min_periods=120).max().to_numpy()
        closes("rs_nhbp", rsh & ~nh & ~np.r_[False, rsh[:-1]])
        ind = rsi(c)
        low3 = pd.Series(l).rolling(SWING + 1).min().to_numpy()
        closes("div_bull", swing_div(c, ind, "bull"), low3)
        closes("rsi50", (ind > 50) & (np.r_[np.nan, ind[:-1]] <= 50))
        mc = ema(c, 12) - ema(c, 26)
        sg = pd.Series(mc).ewm(span=9, adjust=False, min_periods=9).mean().to_numpy()
        closes("macd_up", (mc > sg) & (np.r_[np.nan, (mc - sg)[:-1]] <= 0))
    prev_low = None                     # SPY lower closing low, stock higher
    for i in range(SWING, n - SWING):
        w = spy[i - SWING:i + SWING + 1]
        if w[SWING] == w.min() and w[SWING] < w[SWING - 1]:
            if prev_low is not None and spy[i] < spy[prev_low] and i + SWING > prev_low + SWING + 1:
                a = c[max(0, prev_low - SWING):prev_low + SWING + 1]
                b = c[prev_low + SWING + 1:i + SWING + 1]
                if len(b) and np.isfinite(a).all() and np.isfinite(b).all() and b.min() > a.min() and c[i + SWING] > b.min():
                    add("rs_hl", i + SWING, c[i + SWING], l[i:i + SWING + 1].min())
            prev_low = i
    ur, test, lost = gap_events(h, l, c)
    closes("gap_ur", ur)
    closes("gap_test", test)
    cr = CausalRMVP(h, l, c)
    for j in days:
        p = j - 1
        add("any", j, c[j], l[j])
        if h[j] > h[p]:
            add("pdh", j, max(o[j], h[p]), l[p], True)
        t20 = h[max(0, j - 20):j].max()
        if h[j] > t20:
            add("hh20", j, max(o[j], t20), l[p], True)
        if h[j] > c[p]:
            lv = [x for x in cr.levels(p) if x["live"] and 0 < x["price"] - c[p] <= RMVP_NEAR_ATR * atr[p]]
            if lv and h[j] > (x := min(lv, key=lambda x: x["price"]))["price"]:
                en = max(o[j], x["price"])
                add("rmvp_coil", j, en, x["coil_low"], True)
                add("rmvp_pdl", j, en, l[p], True)
        s = max(0, j - FIB_BARS)
        k = s + int(np.argmax(h[s:j]))
        if k > s and l[j] < c[p] + atr[p]:
            f = l[s:k].min()
            leg = h[k] - f
            if leg >= FIB_MIN_ATR * atr[p]:
                hit = [x for x in (.786, .618, .5, .382) if l[j] <= h[k] - x * leg < c[j]]
                if hit and l[j] >= h[k] - .9 * leg:
                    add("fib", j, c[j], l[j], False, int(hit[0] * 100))
    wk = dates.to_period("W-FRI")
    ends = np.nonzero(np.r_[wk[1:] != wk[:-1], True])[0]
    wc, w10 = c[ends], sma(c[ends], 10)
    for i in range(10, len(ends)):
        if wc[i] > w10[i] and wc[i - 1] < w10[i - 1]:
            add("w10", int(ends[i]), wc[i], l[ends[i - 1] + 1:ends[i] + 1].min())
    return out, {"lost": lost, "macd": mc < sg, "rs_dn": streak(rs < r21) >= 3, "div": swing_div(c, ind, "bear"),
                 "w10": (ends, wc < w10), "cr": cr}


def work(sym: str) -> list[dict]:
    F, ci = G["F"], G["col"][sym]
    first = int(np.argmax(np.isfinite(F["close"][:, ci])))
    o, h, l, c = (pd.Series(F[k][first:, ci]).ffill().to_numpy() for k in ("open", "high", "low", "close"))
    traded = np.isfinite(F["close"][first:, ci])
    a14, elig = G["A"][first:, ci], G["elig"][first:, ci]
    n = len(c)
    days = [j for j in np.nonzero(elig)[0] + 1 if j < n and traded[j] and a14[j - 1] > 0]
    if not days:
        return []
    dates, spy = G["dates"][first:], G["spy"][first:]
    ma = {"e9": ema(c, 9), "e21": ema(c, 21), "s50": sma(c, 50), "s200": sma(c, 200)}
    s20, watr = sma(c, 20), rmvp.wilder_atr(h, l, c)
    E, sig = find_entries(o, h, l, c, ma, a14, c / spy, spy, dates, days)
    with np.errstate(invalid="ignore"):
        flags = {k: c < v for k, v in (("e9", ma["e9"]), ("e21", ma["e21"]), ("s20", s20), ("s50", ma["s50"]))}
        flags["e21x2"] = streak(flags["e21"]) >= 2
        flags["rs_dn"], flags["div_bear"], flags["gap_lost"], flags["macd_dn"] = sig["rs_dn"], sig["div"], sig["lost"], sig["macd"]
        ends, wb = sig["w10"]
        flags["w10"] = np.zeros(n, bool)
        flags["w10"][ends[wb]] = True
        flags["ext7"] = flags["s50"] | ((c - ma["s50"]) / watr >= 7)
        flags["hold"] = np.zeros(n, bool)
    coil = np.zeros(n, bool)        # close under the newest live RMVP coil's low
    lo_day, hi_day = days[0], min(n - 1, days[-1] + MAX_HOLD)
    for k in range(lo_day, hi_day + 1):
        lv = [x["coil_low"] for x in sig["cr"].levels(k - 1) if x["live"]]
        coil[k] = bool(lv) and c[k] < lv[0]
    flags["coil_lost"] = coil
    nxt = {k: next_true(v) for k, v in flags.items()}
    nab = next_true(c > ma["s50"])
    ol, hl, ll, cl, s2l, s5l, al = (x.tolist() for x in (o, h, l, c, s20, ma["s50"], watr))
    peak = pd.Series((c - ma["e21"]) / np.where(a14 > 0, a14, np.nan))
    rows = []
    for setup, evs in E.items():
        for j, en, st, intra, d in evs:
            p = j - 1
            slip = SLIPPAGE_ATR * a14[p]
            risk = en + slip - st
            if not risk > 0 or en <= st:
                continue
            end = min(n - 1, j + MAX_HOLD)
            if end <= j:
                continue
            row = {"sym": sym, "j": j + first, "setup": setup, "days": d, "entry": en, "stop": st, "atr": a14[p], "next_gap": o[j + 1] - en}
            dead = intra and l[j] <= st       # daily bars can't order entry and stop: take the worse
            hit = np.nonzero(l[j + 1:end + 1] <= st)[0]
            hs = j + 1 + int(hit[0]) if len(hit) else n + 1
            for k, nx in nxt.items():
                e = min(int(nx[j + 1]), end)
                px, x = (st, j) if dead else (min(o[hs], st), hs) if hs <= e else (c[e], e)
                row[f"r_{k}"] = (px - en - 2 * slip) / risk
                if k == "s50":
                    row["hold_s50"] = x - j
            arm = int(nab[j])
            e = min(int(nxt["s50"][max(arm, j + 1)]) if arm < n else end, end)
            px = st if dead else min(o[hs], st) if hs <= e else c[e]
            row["r_s50a"] = (px - en - 2 * slip) / risk
            for k, cfg in ENGINES.items():
                v, x, why = (st, j, "stop") if dead else engine(j, en, st, ol, hl, ll, cl, s2l, s5l, al, cfg)
                row[f"r_{k}"] = (v - en - 2 * slip) / risk
                if k == "eng":
                    row["why_eng"], row["hold_eng"] = why, x - j
            q = p - int(np.argmax(peak.to_numpy()[max(0, p - 19):p + 1][::-1]))
            row["peak21"], row["touch21"] = peak.iloc[q], bool((l[q + 1:p + 1] <= ma["e21"][q + 1:p + 1]).any())
            row.update(e9_up=ma["e9"][p] > ma["e9"][max(0, p - 5)], e21_up=ma["e21"][p] > ma["e21"][max(0, p - 5)],
                       **{f"e9_s{k}": (ma["e9"][p] - ma["e9"][max(0, p - k)]) / a14[p] for k in (3, 5, 10)},   # 9EMA slope, ATR
                       ext21=(c[p] - ma["e21"][p]) / a14[p], ext50=(c[j] - ma["s50"][j]) / a14[p], zone=l[j] <= ma["e21"][j] + .25 * a14[p])
            rows.append(row)
    return rows


# ── build ────────────────────────────────────────────────────────────────────────────────────────────────
def symbols() -> list[str]:
    return sorted({yahoo_symbol(t) for kind in load_baskets().values() for v in kind.values() for t in v})


def build(cache: Path, out: Path, top: int = TOP_N, app_list: bool = False) -> None:
    F = load_bars(cache, [s for s in symbols() if s not in ("SPY", "QQQ")], "10y")
    ix = {s: ohlc_from_chart(fetch_one(s, rng="10y", cache_dir=cache)) for s in ("SPY", "QQQ")}
    F = {k: v.reindex(ix["SPY"].index) for k, v in F.items()}
    C, cols = F["close"], list(F["close"].columns)
    S, A = aps.build_sets(F, {s: "ALL" for s in cols}, pd.DataFrame(True, index=C.index, columns=["ALL"]), None)
    tt, s50 = trend_template(C), C.rolling(50, min_periods=50).mean()
    dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
    pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False).astype(bool)
    on = aps.top_n_per_row(tt["rs"].shift(1), pre, top)
    if app_list:    # the list as the app shows it the evening before the entry: same-close ratings, ties by dollar volume
        pre = (C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)
        on = aps.top_n_per_row(tt["rs"] + dv.rank(axis=1, pct=True) * .5, pre & tt["rs"].notna(), top)
    now = (on & S["base"]).fillna(False).astype(bool)       # = build_sets' live_rs_top30 at 30
    recent = on.rolling(RECENT_SESSIONS, min_periods=1).max().astype(bool) & (dv >= aps.MIN_DOLLAR_VOL_M) & ((C - s50) / A <= aps.EXT_MAX_ATR)
    elig = (now | recent).to_numpy().copy()
    elig[:aps.WARMUP - 1] = False
    qqq = ix["QQQ"].reindex(C.index).ffill()
    G.update(F={k: F[k].to_numpy() for k in ("open", "high", "low", "close")}, A=A.to_numpy(), elig=elig, dates=C.index,
             spy=ix["SPY"]["close"].to_numpy(), col={s: i for i, s in enumerate(cols)})
    todo = [s for i, s in enumerate(cols) if elig[:, i].any()]
    print(f"{len(cols)} symbols, {len(todo)} ever on the list", flush=True)
    adr_f = ((F["high"] - F["low"]) / C).rolling(20).mean() * 100
    if os.environ.get("BUILD_SERIAL") == "1":   # small hosts: no fork, chunked frames (MCAP-FLOOR-DOSE)
        import gc
        del F, S, A, s50, pre, qqq
        gc.collect()
        parts = []
        for a in range(0, len(todo), 200):
            parts.append(pd.DataFrame([r for i in todo[a:a + 200] for r in work(i)]))
            print(f"  {min(a + 200, len(todo))}/{len(todo)}", flush=True)
        T = pd.concat(parts, ignore_index=True)
        del parts
        gc.collect()
        qqq = ix["QQQ"].reindex(C.index).ffill()
    else:
        with Pool(int(os.environ.get("PROCS", 0)) or None) as pool:
            T = pd.DataFrame([r for part in pool.imap_unordered(work, todo, chunksize=4) for r in part])
    i, p = T["sym"].map(G["col"]).to_numpy(), T["j"].to_numpy() - 1

    def at(df):
        return df.to_numpy()[p, i]
    T["date"], T["now"], T["recent"] = C.index[T["j"]], at(now), at(recent)
    T["rs"], T["dvol"] = at(tt["rs"]), at(dv)
    T["adr"] = at(adr_f)
    T["days20"] = at(on.astype(float).rolling(20, min_periods=1).sum())
    ind = {yahoo_symbol(t): g for g, v in load_baskets()["industry"].items() for t in v}
    T["industry"] = T["sym"].map(ind).fillna("")
    grp = on.T.groupby([ind.get(s, "") for s in cols]).sum().T
    gc = {g: k for k, g in enumerate(grp.columns)}
    T["crowd"] = grp.to_numpy()[p, T["industry"].map(gc).to_numpy()]
    T["rsi_qqq"] = rsi(qqq["close"].to_numpy())[p]
    for k, v in market_states(ix["SPY"], qqq).items():
        T[f"m_{k}"] = np.asarray(v, bool)[p]
    T["stop_atr"], T["stop_pct"] = (T["entry"] - T["stop"]) / T["atr"], (T["entry"] - T["stop"]) / T["entry"] * 100
    first21 = T["setup"].str.contains("e21") & (T["peak21"] >= 2) & ~T["touch21"]
    T["checks"] = ((T["rs"] >= 98).astype(int) + (T["dvol"] >= 175) + (T["adr"] >= 3) + (T["stop_pct"] >= 1)
                   + ((T["ext21"] >= 0.45) | first21) + ((T["crowd"] <= 2) & (T["days20"] < 17)))
    T["year"] = T["date"].dt.year
    out.mkdir(parents=True, exist_ok=True)
    T.to_pickle(out / "trades.pkl")
    print(f"{len(T):,} trades, {T['date'].min():%Y-%m-%d} to {T['date'].max():%Y-%m-%d}")


def fetch(cache: Path) -> None:
    th = Throttle()
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda s: bool(fetch_one(s, rng="10y", cache_dir=cache, throttle=th)), ["SPY", "QQQ", *symbols()]))
    print(f"{len(list(cache.glob('*.json')))} files, aborted={th.aborted}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("fetch", "build", "report", "sizes"))
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--top", type=int, default=TOP_N, help="build: list size (the size curve uses 10, 20, 50)")
    ap.add_argument("--app-list", action="store_true", help="build: rank as the app does (same-close ratings, ties by dollar volume)")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fetch(a.cache)
    elif a.cmd == "build":
        build(a.cache, a.out, a.top, a.app_list)
    elif a.cmd == "sizes":      # --out holds topN folders, one per build --top N
        from entries_exits_report import sizes
        sizes({n: a.out / f"top{n}" for n in (10, 20, 30, 50) if (a.out / f"top{n}").exists()}, a.md)
    else:
        from entries_exits_report import report
        report(pd.read_pickle(a.out / "trades.pkl"), a.md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
