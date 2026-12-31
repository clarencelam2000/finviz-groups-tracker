"""theme_radar.py — theme radar: which industries and themes are starting to move (THEME-RADAR).

Turns the scans top swing traders describe for spotting a theme early into daily counts per
Finviz industry and Finviz theme (same baskets as scripts/theme_breadth.py). Research and the
numbers on our own data: knowledge/theme-radar-study-2026-12.md.

Per basket and session it counts members that are:

- **burst** (the "fast scan", a 3-stock burst when 3+ names do it): average dollar volume of at
  least LIQUID_DOLLAR_VOL_M ($100M/day over DOLLAR_VOL_WINDOW sessions), up at least BURST_PCT
  (4%) over BURST_SESSIONS (3) sessions, and closing above their 21-day EMA.
- **leading / lagging** (Martin Luk's lists, the "slow scan"): close above both the 50- and
  150-day EMA = leading; below both = lagging; anything else = mediocre (not stored: n - lead - lag).
- **bonde** (Pradeep Bonde's dominance scan): up at least BONDE_PCT (15%) over BONDE_SESSIONS (10).
- **surge** (Oliver Kell's volume clue): volume at least VOL_SURGE_X (2x) its VOL_AVG_WINDOW-day
  average on an up close.

The PWA decides what counts as a burst day for a basket (RADAR_MIN_NAMES, 3 names) and when a burst
is the first in a while (RADAR_QUIET_SESSIONS); those are display rules, so they are not stored.

Prices: Yahoo's per-symbol chart endpoint (OHLCV; the batch spark endpoint has no volume), RANGE
of history so the 150-day EMA is settled for every session written. FETCH_WORKERS requests in
parallel, spaced by MIN_REQUEST_GAP_S; a 429/403 makes every worker wait (Retry-After or
RATE_LIMIT_COOLDOWN_S) and after RATE_LIMIT_ABORT of them the run stops asking (RADAR-YAHOO).
Writes the DERIVED data/themes/radar_recent.json (rebuilt in full every run; nothing appended) and
the small data/themes/radar_waves.json (burst counts only, for the Today line). If Yahoo returns
under MIN_SYMBOL_SHARE of the symbols, both old files are kept and the script exits 1 so the
workflow step shows red; the PWA shows how far behind the file is.

Known gap (same as breadth): members are TODAY's lists for every past session (survivorship).

Usage:
    python scripts/theme_radar.py                       # daily (theme_breadth.yml, after breadth)
    python scripts/theme_radar.py --bars-cache DIR      # reuse / fill a {SYM}.json chart cache
    python scripts/theme_radar.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leader_edges  # noqa: E402
import leader_health  # noqa: E402
import vars_days  # noqa: E402
import vars_switch  # noqa: E402
import char_read  # noqa: E402
import narrow_live  # noqa: E402
import yahoo_splits  # noqa: E402
from price_history import yahoo_symbol  # noqa: E402
from theme_breadth import (  # noqa: E402
    BASKET_TYPE_INDUSTRY, BASKET_TYPE_THEME, MARKET_CAPS_JSON, MEMBERS_JSON, THEME_MEMBERS_JSON, THEMES_DIR,
    _et_dates, _now_et, drop_unsettled, load_subthemes, theme_baskets,
)

RADAR_JSON = THEMES_DIR / "radar_recent.json"
# RADAR_WAVES_JSON — burst counts per basket only (~1/10 the size), so the Today tab's "New burst
# waves" line doesn't download the full radar file (RADAR-TODAY-SIZE).
RADAR_WAVES_JSON = THEMES_DIR / "radar_waves.json"
SCHEMA = 15  # 2: + coverage {symbols, priced}; 3: idx compounds the median daily move (was mean)
#            4: + trend template / RS / 52-week high (LEADERS: name fields rs, tt, h52, nh; counts tt, tt_n, nh)
#            5: + RS line vs SPY (RS-LINE-RADAR: name field rsl; counts rsl, rslp; waves rsl_names)
#            6: + close, ATR, ADR% and 9/21 EMA + 50 SMA levels per name (SCREEN-LEVELS: c, atr, adr, e9, e21, s50)
#            7: + close ÷ 40-day SMA and its rank among the Top RS pre-filter (MOM40: m40, m40r; waves m40_ranks)
#            8: + rested-leg setups (RESTED-LEG: top-level `rested`, copied to waves; see RL_* below)
#            9: + top RS leaders in a 15% pullback (LEADER-HEALTH: top-level `leader_health`, copied to waves;
#               scripts/leader_health.py LH_*); bars keep the open (the tested stop fills at a gap's open)
#           10: + three study edges (LEADER-EDGES, scripts/leader_edges.py): `emergence` and `fallen` (both copied to waves),
#               `group_slope` (radar_recent.json only: Themes → Ranks reads it there)
#           11: + VARS days of tonight's RS 90+ names (VARS-DAYS: top-level `vars`, copied to waves; scripts/vars_days.py VD_*)
#           12: + market cap and VARS-day count per name (SCREEN-MCAP / VARS-ALL: name fields mc, vd)
#           13: + changes of character (CC-SCREEN: top-level `character`, copied to waves; scripts/char_read.py block())
#           14: + the big-company VARS switch and $5B+ thirds (VARS-SWITCH: top-level `vars_switch`, copied to waves; scripts/vars_switch.py VS_*)
#           15: + the narrow-the-net rules (NARROW-NET-ZONE, scripts/narrow_live.py): top-level `narrow`, copied to waves

# ── Prices ──────────────────────────────────────────────────────────────────
# CHART_URL — Yahoo v8 chart, one symbol, daily OHLCV.
# events=split lists splits so bars_from_chart can apply the ones Yahoo left unadjusted
# (SPLIT-ADJ, scripts/yahoo_splits.py; SPWR's 1:35 read as +4,200% in a day before).
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d&events=split"
# RANGE — history per symbol. 2 years leaves ~370 sessions before the oldest written session,
# so the 150-day EMA's seed weight is (149/151)^370 ≈ 0.7%.
RANGE = "2y"
# FETCH_WORKERS — parallel chart requests. ~0.25 s each from a cloud session (2026-12-14), so
# ~2,300 symbols take ~2-3 minutes with 4 workers. Raise only if Yahoo stays quiet.
FETCH_WORKERS = 4
# FETCH_RETRIES — tries per symbol (with a short backoff) before it is left out.
FETCH_RETRIES = 3
# MIN_SYMBOL_SHARE — write nothing (keep the old file) if fewer than this share of symbols load.
# 0.9: a basket missing a tenth of its names reads as fewer bursts for its whole history, so a
# labelled stale file beats a quietly thinner one.
MIN_SYMBOL_SHARE = 0.9
# ── Yahoo politeness (RADAR-YAHOO) ──
# MIN_REQUEST_GAP_S — least time between any two request starts, across all workers (plus up to
# REQUEST_JITTER_S random). 0.12 s caps the run at ~8 requests/s; ~2,300 symbols ≈ 5 min at most.
MIN_REQUEST_GAP_S = 0.12
REQUEST_JITTER_S = 0.05
# RATE_LIMIT_COOLDOWN_S — on HTTP 429/403 every worker pauses this long (or the server's
# Retry-After, capped at RATE_LIMIT_MAX_WAIT_S) before the next request.
RATE_LIMIT_COOLDOWN_S = 30
RATE_LIMIT_MAX_WAIT_S = 120
# RATE_LIMIT_ABORT — after this many 429/403 answers in one run, stop asking Yahoo; the remaining
# symbols count as not loaded (so the run usually keeps the old file instead of pushing on).
RATE_LIMIT_ABORT = 5
HTTP_TIMEOUT_S = 20
UA = {"User-Agent": "Mozilla/5.0"}

# ── Scans ───────────────────────────────────────────────────────────────────
# Fast scan (article: "3+ liquid stocks, each trading $100M+ a day, jump 4%+ within three trading
# days while above their 21-day moving average").
BURST_PCT = 4.0             # % gain over BURST_SESSIONS sessions (close vs close N sessions back)
BURST_SESSIONS = 3
BURST_EMA_SPAN = 21         # close must be above this EMA (span, adjust=False)
LIQUID_DOLLAR_VOL_M = 100.0  # average close x volume, $ millions per day
DOLLAR_VOL_WINDOW = 20      # sessions in that average
# Slow scan (Martin Luk's Leading / Mediocre / Lagging lists: 50- and 150-day EMA).
LEAD_FAST_SPAN = 50
LEAD_SLOW_SPAN = 150
# Bonde: names up BONDE_PCT % or more over BONDE_SESSIONS sessions.
BONDE_PCT = 15.0
BONDE_SESSIONS = 10
# Kell: volume >= VOL_SURGE_X times its average over the prior VOL_AVG_WINDOW sessions, up close.
VOL_SURGE_X = 2.0
VOL_AVG_WINDOW = 50
# RADAR_SESSIONS — sessions of counts written for the PWA (about 6 months).
# Minervini Trend Template + RS rating (LEADERS, 2026-12-15). The bottom-up read: which stocks are
# in a confirmed Stage-2 uptrend, then which industries/themes they cluster in (Themes → Leaders).
# Template (Minervini, "Trade Like a Stock Market Wizard", ch. 5), all 8 must hold:
#   1 close > SMA150 and > SMA200   2 SMA150 > SMA200   3 SMA200 above its value TT_SMA200_RISING
#   sessions back   4 SMA50 > SMA150 and > SMA200   5 close > SMA50   6 close ≥ (1 + TT_ABOVE_LOW_PCT%)
#   × 52-week low   7 close ≥ (1 − TT_NEAR_HIGH_PCT%) × 52-week high   8 RS rating ≥ TT_MIN_RS.
# 52-week high/low are CLOSING highs/lows over TT_YEAR sessions (the chart cache keeps closes only;
# Finviz's 52W High uses intraday highs, so ours reads a little closer to the high).
TT_SMA_FAST, TT_SMA_MID, TT_SMA_SLOW = 50, 150, 200
TT_SMA200_RISING = 21    # "200-day trending up for at least 1 month" (his minimum; he prefers 4–5 months)
TT_YEAR = 252            # sessions in the 52-week high/low window
TT_ABOVE_LOW_PCT = 30.0  # his "at least 30% above the 52-week low"
TT_NEAR_HIGH_PCT = 25.0  # his "within 25% of the 52-week high"
TT_MIN_RS = 70           # his "RS ranking no less than 70"
# RS rating: IBD-style weighted 12-month return (the latest quarter counts double):
# 2 × r63 + r126 + r189 + r252, ranked against every stock the radar prices that day → 1..99.
# The universe is the radar's ~2,300 $1B+ industry/theme members, not the whole market, so a 70
# here is "beats 70% of these", a stricter crowd than IBD's (which includes small caps).
RS_WINDOWS = (63, 126, 189, 252)
RS_WEIGHTS = (2, 1, 1, 1)
# RS line (RS-LINE-RADAR, 2026-12-16): close ÷ RS_BENCH_SYMBOL's close on the same session, the
# line IBD / Minervini chart under the price. Unlike the RS rating (a rank against the other
# radar stocks) it compares a stock with the market itself. "At a high" = the line at or above
# its max over the last TT_YEAR sessions (needs that many sessions of line); "before price" = at a
# high while the close is not at its own 52-week closing high (the line leads the price).
# Same rule as the PWA chart strip (rsLineSeries), which reads the worker's 1-year bars.
# RS_BENCH_SYMBOL is fetched once per run, apart from the members (so it never joins the RS
# rating's ranking or the names table). If it fails to load, the RS line fields stay null.
RS_BENCH_SYMBOL = "SPY"
NN_QQQ_SYMBOL = "QQQ"   # NARROW-NET-ZONE: the off-high rule dates QQQ's 63-session low (scripts/narrow_live.py)

RADAR_SESSIONS = 130
# MIN_BASKET_NAMES — a basket is written only with at least this many names priced (a burst needs 3).
MIN_BASKET_NAMES = 3
# A trailing session priced on fewer than this share of the symbols is dropped (RADAR-THIN-LAST,
# 2026-12-15): after the close Yahoo can serve the day's daily bar with a null close for most
# names (seen 2026-12-14 ~20:40 ET: 8 of 2,306 priced), which wrote a "today" where every count
# was ~0. Dropping it leaves the previous session as the last one; the PWA's stale line says so.
MIN_SESSION_PRICED_SHARE = 0.5


# ── Fetch ───────────────────────────────────────────────────────────────────
def bars_from_chart(payload: dict, log: list | None = None) -> pd.DataFrame | None:
    """PURE. v8 chart payload → DataFrame[close, volume, high, low, open] indexed by ET session date, or None.
    high/low (SCREEN-LEVELS, schema 6) feed only the per-name ATR / ADR% (level_facts); a
    missing high or low is NaN and never drops a bar. open (schema 9) is for the leader-health tested stop, which
    fills at the open when a session gaps through it.

    Cleaned first (yahoo_splits.clean_chart, SPLIT-ADJ): listed splits Yahoo left unadjusted
    are applied; a bad-data jump (no listed split, no volume) starts the bars after it. When
    `log` is a list, the clean-up info is appended to it if anything changed."""
    payload, info = yahoo_splits.clean_chart(payload)
    if log is not None and (info["splits"] or info["cut"]):
        log.append(info)
    try:
        res = payload["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        ts = res.get("timestamp")
        close, vol = q.get("close"), q.get("volume")
        hi, lo, op = q.get("high"), q.get("low"), q.get("open")
    except (KeyError, IndexError, TypeError):
        return None
    if not ts or not close or len(ts) != len(close):
        return None
    if not vol or len(vol) != len(ts):
        vol = [None] * len(ts)
    if not hi or len(hi) != len(ts):
        hi = [None] * len(ts)
    if not lo or len(lo) != len(ts):
        lo = [None] * len(ts)
    if not op or len(op) != len(ts):
        op = [None] * len(ts)
    f = lambda xs: [np.nan if x is None else float(x) for x in xs]  # noqa: E731
    df = pd.DataFrame({"close": f(close), "volume": f(vol), "high": f(hi), "low": f(lo), "open": f(op)},
                      index=_et_dates(ts))
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["close"])
    return df if len(df) else None


def _get_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as r:
        return json.loads(r.read().decode("utf-8"))


class Throttle:
    """Shared by all fetch workers: spaces request starts, pauses everyone after a rate limit,
    and gives up for the run after RATE_LIMIT_ABORT of them. `clock`/`sleep` are injectable."""

    def __init__(self, gap=MIN_REQUEST_GAP_S, jitter=REQUEST_JITTER_S, clock=time.monotonic,
                 sleep=time.sleep, rand=random.random):
        self.gap, self.jitter, self.clock, self.sleep, self.rand = gap, jitter, clock, sleep, rand
        self.lock = threading.Lock()
        self.next_at = 0.0
        self.limited = 0
        self.not_found = 0

    @property
    def aborted(self) -> bool:
        return self.limited >= RATE_LIMIT_ABORT

    def wait(self):
        with self.lock:
            now = self.clock()
            at = max(now, self.next_at)
            self.next_at = at + self.gap + self.jitter * self.rand()
        if at > now:
            self.sleep(at - now)

    def rate_limited(self, retry_after: str | None):
        try:
            wait = float(retry_after) if retry_after else RATE_LIMIT_COOLDOWN_S
        except ValueError:
            wait = RATE_LIMIT_COOLDOWN_S
        wait = min(max(wait, 1.0), RATE_LIMIT_MAX_WAIT_S)
        with self.lock:
            self.limited += 1
            self.next_at = max(self.next_at, self.clock() + wait)
            n = self.limited
        print(f"::warning::theme_radar: Yahoo rate limit #{n} (waiting {wait:.0f}s"
              + ("; stopping requests for this run)" if n >= RATE_LIMIT_ABORT else ")"))


def _repair(payload, sym, get_json, throttle):
    """BARS-HOLE: rebuild a finished day Yahoo's daily feed blanks (one more, throttled, request
    per symbol, only on such a day). On failure the chart is used as it came."""
    def get(url):
        if throttle.aborted:
            raise RuntimeError("rate limited")
        throttle.wait()
        return get_json(url)
    try:
        return yahoo_splits.repair_daily(payload, sym, get)
    except urllib.error.HTTPError as e:
        if e.code in (429, 403):
            throttle.rate_limited(e.headers.get("Retry-After") if e.headers else None)
        why = f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001
        why = str(e)
    print(f"  [warn] {sym}: blank daily bar not rebuilt: {why}")
    return payload


def fetch_one(sym: str, rng=RANGE, get_json=_get_json, cache_dir: Path | None = None,
              sleep=time.sleep, throttle: Throttle | None = None):
    """One symbol's chart payload (from cache_dir when present), or None after retries.

    404 (unknown/delisted symbol) is not retried. 429/403 goes to the shared throttle."""
    if cache_dir is not None:
        p = cache_dir / f"{sym}.json"
        if p.exists():
            try:
                return json.loads(p.read_text())
            except ValueError:
                pass
    throttle = throttle or Throttle(gap=0, jitter=0, sleep=sleep)
    for attempt in range(FETCH_RETRIES):
        if throttle.aborted:
            return None
        throttle.wait()
        try:
            payload = get_json(CHART_URL.format(sym=sym, rng=rng))
            payload = _repair(payload, sym, get_json, throttle)
            if cache_dir is not None:
                cache_dir.mkdir(parents=True, exist_ok=True)
                (cache_dir / f"{sym}.json").write_text(json.dumps(payload))
            return payload
        except urllib.error.HTTPError as e:
            if e.code == 404:
                with throttle.lock:
                    throttle.not_found += 1
                return None
            if e.code in (429, 403):
                throttle.rate_limited(e.headers.get("Retry-After") if e.headers else None)
                continue
            sleep(1.5 * (attempt + 1))
        except Exception:  # noqa: BLE001
            sleep(1.5 * (attempt + 1))
    return None


def fetch_bars(symbols: list[str], cache_dir: Path | None = None, workers=FETCH_WORKERS,
               get_json=_get_json, throttle: Throttle | None = None) -> dict[str, pd.DataFrame]:
    throttle = throttle or Throttle()
    out = {}
    fixed = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for sym, payload in zip(symbols, ex.map(
                lambda s: fetch_one(s, get_json=get_json, cache_dir=cache_dir, throttle=throttle),
                symbols)):
            log = []
            df = bars_from_chart(payload, log) if payload else None
            if df is not None:
                out[sym] = df
            fixed += [(sym, x) for x in log]
    for sym, info in fixed:
        for sp in info["splits"]:
            print(f"  [split] {sym}: applied Yahoo's unadjusted {sp['ratio']} split of {sp['date']}")
        if info["cut"]:
            print(f"  [split] {sym}: bad-data jump on {info['cut']['date']}; bars start there")
    return out


# ── Scans (pure) ────────────────────────────────────────────────────────────
def _ema(C: pd.DataFrame, span: int) -> pd.DataFrame:
    # Per name over its own closes, so a missing bar skips one day only (as in theme_breadth).
    return pd.DataFrame({c: C[c].dropna().ewm(span=span, adjust=False, min_periods=span).mean()
                         for c in C.columns}, index=C.index, columns=C.columns)


def _pct_back(C: pd.DataFrame, n: int) -> pd.DataFrame:
    """% change vs the close n of the name's own sessions back."""
    return pd.DataFrame({c: (C[c].dropna() / C[c].dropna().shift(n) - 1) * 100 for c in C.columns},
                        index=C.index, columns=C.columns)


def _sma(C: pd.DataFrame, n: int) -> pd.DataFrame:
    return pd.DataFrame({c: C[c].dropna().rolling(n, min_periods=n).mean() for c in C.columns},
                        index=C.index, columns=C.columns)


def _roll(C: pd.DataFrame, n: int, how: str) -> pd.DataFrame:
    return pd.DataFrame({c: getattr(C[c].dropna().rolling(n, min_periods=n), how)() for c in C.columns},
                        index=C.index, columns=C.columns)


def rs_score(C: pd.DataFrame) -> pd.DataFrame:
    """PURE. The unrounded number behind the RS rating: the weighted 12-month return. The rating stops at 99, so
    several stocks can share it; this orders them."""
    return sum(w * _pct_back(C, n) for n, w in zip(RS_WINDOWS, RS_WEIGHTS))


def rs_rating(C: pd.DataFrame) -> pd.DataFrame:
    """PURE. RS rating 1..99 per session: the weighted 12-month return (RS_WINDOWS/RS_WEIGHTS)
    ranked across every name that has it that session. NaN until a name has RS_WINDOWS[-1] + 1 closes."""
    pct = rs_score(C).rank(axis=1, pct=True, method="average")
    return (pct * 99).clip(lower=1).round()


def trend_template(C: pd.DataFrame, rs: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    """PURE. Minervini's 8 trend-template criteria per name and session.

    → {"met": criteria met (0..8, NaN until every input exists), "tt": all 8 met,
       "h52": % below the 52-week closing high (≤ 0), "nh": close is a new 52-week closing high}."""
    rs = rs_rating(C) if rs is None else rs
    s50, s150, s200 = _sma(C, TT_SMA_FAST), _sma(C, TT_SMA_MID), _sma(C, TT_SMA_SLOW)
    s200_back = pd.DataFrame({c: s200[c].dropna().shift(TT_SMA200_RISING) for c in C.columns},
                             index=C.index, columns=C.columns)
    hi, lo = _roll(C, TT_YEAR, "max"), _roll(C, TT_YEAR, "min")
    ready = s200_back.notna() & hi.notna() & rs.notna() & C.notna()
    crit = [(C > s150) & (C > s200), s150 > s200, s200 > s200_back, (s50 > s150) & (s50 > s200),
            C > s50, C >= lo * (1 + TT_ABOVE_LOW_PCT / 100), C >= hi * (1 - TT_NEAR_HIGH_PCT / 100),
            rs >= TT_MIN_RS]
    met = sum(c.astype(int) for c in crit).where(ready)
    # bit i set = criterion i+1 met (same order as above; the PWA's TT_CRITERIA labels them)
    mask = sum(c.astype(int) * (1 << i) for i, c in enumerate(crit)).where(ready)
    return {"met": met, "mask": mask, "tt": (met == len(crit)) & ready, "h52": ((C / hi - 1) * 100).where(ready),
            "nh": (C >= hi) & ready, "rs": rs, "tt_ok": ready}


def rs_line_flags(C: pd.DataFrame, bench: pd.Series | None, price_nh: pd.DataFrame | None = None,
                  nh_ok: pd.DataFrame | None = None, year: int = TT_YEAR) -> dict[str, pd.DataFrame] | None:
    """PURE. RS line vs a benchmark close series (indexed like C) → {"rsl_ok": a year of line,
    "rsl": line at/above its `year`-session max, "rslp": at a high while price_nh (the close's own
    52-week closing high) is False where nh_ok says it is known, "_rsl": % below the line's high (≤ 0)}. None without
    a benchmark. A session the benchmark has no close is NaN for every name (not ready)."""
    if bench is None or not len(bench):
        return None
    b = bench.reindex(C.index)
    line = C.div(b.where(b > 0), axis=0)
    hi = _roll(line, year, "max")
    ok = hi.notna() & line.notna()
    at = (line >= hi * (1 - 1e-9)) & ok
    out = {"rsl_ok": ok, "rsl": at, "_rsl": ((line / hi - 1) * 100).where(ok)}
    if price_nh is not None:
        known = nh_ok if nh_ok is not None else pd.DataFrame(True, index=C.index, columns=C.columns)
        out["rslp"] = at & known & ~price_nh.astype(bool)
    return out


def name_flags(C: pd.DataFrame, V: pd.DataFrame, template: bool = True,
               bench: pd.Series | None = None) -> dict[str, pd.DataFrame]:
    """PURE. Closes C and volumes V (sessions x tickers) → boolean frames per scan + inputs.

    Every frame is sessions x tickers. A flag is False where its inputs aren't available yet.
    template=False skips the trend template / RS frames (tt, nh, tt_ok, _rs, _tt_*, _h52): the
    slowest part, which the burst/lead studies in analyze_theme_radar.py don't read. build_payload
    needs them (COUNT_KEYS, name_rows), so it keeps the default.
    bench (with template): the benchmark's closes → RS line frames rsl, rslp, rsl_ok, _rsl
    (rs_line_flags). rslp is only counted where the template's 52-week high is known.
    """
    V = V.reindex(index=C.index, columns=C.columns)
    e21, e50, e150 = (_ema(C, s) for s in (BURST_EMA_SPAN, LEAD_FAST_SPAN, LEAD_SLOW_SPAN))
    r_burst = _pct_back(C, BURST_SESSIONS)
    r_bonde = _pct_back(C, BONDE_SESSIONS)
    dv = pd.DataFrame({c: (C[c] * V[c]).dropna().rolling(DOLLAR_VOL_WINDOW, min_periods=DOLLAR_VOL_WINDOW)
                       .mean() / 1e6 for c in C.columns}, index=C.index, columns=C.columns)
    vavg = pd.DataFrame({c: V[c].dropna().shift(1).rolling(VOL_AVG_WINDOW, min_periods=VOL_AVG_WINDOW)
                         .mean() for c in C.columns}, index=C.index, columns=C.columns)
    vratio = V / vavg.replace(0, np.nan)
    up = pd.DataFrame({c: C[c].dropna().diff() > 0 for c in C.columns},
                      index=C.index, columns=C.columns).fillna(False).astype(bool)
    priced = C.notna()
    lead_ok = e50.notna() & e150.notna() & priced
    out = {
        "priced": priced,
        "burst": (dv >= LIQUID_DOLLAR_VOL_M) & (r_burst >= BURST_PCT) & (C > e21) & e21.notna(),
        "lead": lead_ok & (C > e50) & (C > e150),
        "lag": lead_ok & (C < e50) & (C < e150),
        "bonde": r_bonde >= BONDE_PCT,
        "surge": (vratio >= VOL_SURGE_X) & up,
        "lead_ok": lead_ok,
        # inputs, for the per-name table
        "_r3": r_burst, "_r10": r_bonde, "_dv": dv, "_vr": vratio,
        "_x21": (C / e21 - 1) * 100,
    }
    if template:
        tt = trend_template(C)
        out.update({"tt": tt["tt"], "nh": tt["nh"], "tt_ok": tt["tt_ok"], "_rs": tt["rs"],
                    "_tt_met": tt["met"], "_h52": tt["h52"], "_tt_mask": tt["mask"]})
        rl = rs_line_flags(C, bench, tt["nh"], tt["tt_ok"])
        if rl:
            out.update(rl)
    return out


COUNT_KEYS = ("burst", "lead", "lag", "bonde", "surge", "tt", "nh")
# RS line counts (schema 5), written only when the benchmark loaded: members with the line at a
# 52-week high (rsl) and at a high before price (rslp). No "with a year of line" series: the app
# doesn't read one, and it was the largest of the three (~60 KB raw over ~185 baskets).
RSL_COUNT_KEYS = ("rsl", "rslp")


def basket_index(C: pd.DataFrame, cols: list[str], dates) -> list:
    """PURE. Equal-weight basket index over `dates`: 100 at the first date, compounding the
    MEDIAN daily return of the members priced each day (a missing bar drops that name for that day).

    Median, not mean (THEME-RANKS, 2026-12-14): Yahoo sometimes serves an unadjusted reverse split
    (SPWR 0.097 → 4.19 in one bar) or a stale quote that then jumps (AGXI flat at 9.50 for weeks).
    With the mean one such name moved a 62-stock basket +67% in a day; the median ignores it. The
    PWA ranks baskets by this index (Themes → Ranks). See knowledge/theme-ranks-2026-12.md."""
    r = C[cols].pct_change(fill_method=None).median(axis=1).reindex(dates)
    r.iloc[0] = 0.0
    return [round(float(x), 1) for x in (1 + r.fillna(0)).cumprod() * 100]


def basket_counts(flags: dict[str, pd.DataFrame], cols: list[str], dates) -> dict:
    """PURE. Per-session counts for one basket → {n, lead_n, burst: [...], ...} lists over dates."""
    out = {"n": [int(x) for x in flags["priced"][cols].reindex(dates).sum(axis=1)],
           "lead_n": [int(x) for x in flags["lead_ok"][cols].reindex(dates).sum(axis=1)],
           # members with a full trend-template read (enough history): the share's denominator
           "tt_n": [int(x) for x in flags["tt_ok"][cols].reindex(dates).sum(axis=1)]}
    for k in COUNT_KEYS:
        out[k] = [int(x) for x in flags[k][cols].reindex(dates).fillna(False).sum(axis=1)]
    if "rsl_ok" in flags:
        for k in RSL_COUNT_KEYS:
            out[k] = [int(x) for x in flags[k][cols].reindex(dates).fillna(False).sum(axis=1)]
    return out


def pass_streak(col: pd.Series, d) -> int | None:
    """PURE. Consecutive sessions (of this name's own priced sessions) up to d that the boolean
    series is True; None when it is False at d."""
    v = col.loc[:d]
    if not len(v) or not bool(v.iloc[-1]):
        return None
    falses = np.flatnonzero(~v.to_numpy(dtype=bool))
    return int(len(v) - (falses[-1] + 1 if len(falses) else 0))


def _r(x, nd=1):
    return None if x is None or pd.isna(x) else round(float(x), nd)


def name_rows(flags: dict[str, pd.DataFrame], d) -> dict[str, list]:
    """PURE. Latest-session facts per ticker, in NAME_FIELDS order up to (not including)
    LEVEL_FIELDS; build_payload appends those from each symbol's bars (level_facts).

    list: "L" leading, "G" lagging, "M" mediocre, "" when the 150-day EMA isn't ready yet.
    rs: RS rating 1..99; tt: trend-template criteria met 0..8; h52: % below the 52-week closing
    high; nh: 1 on a new 52-week closing high; ttm: bitmask of the criteria met (bit i =
    criterion i+1); tts: sessions in the current run of passing all 8 (1 = first day today,
    None when not passing). rs/tt/h52/ttm are null until a name has a year of bars.
    rsl: % below the RS line's 52-week high, exactly 0 only at a high (a near miss is ≤ -0.1, so
    a reader can test rsl === 0); null without a year of line or without the benchmark.
    """
    has_rsl = "_rsl" in flags
    out = {}
    for t in flags["priced"].columns:
        if not bool(flags["priced"].at[d, t]):
            continue
        lst = ""
        if bool(flags["lead_ok"].at[d, t]):
            lst = "L" if flags["lead"].at[d, t] else ("G" if flags["lag"].at[d, t] else "M")
        out[t] = [_r(flags["_r3"].at[d, t]), _r(flags["_r10"].at[d, t]), _r(flags["_dv"].at[d, t], 0),
                  _r(flags["_vr"].at[d, t], 2), _r(flags["_x21"].at[d, t]), lst,
                  int(bool(flags["burst"].at[d, t])), int(bool(flags["bonde"].at[d, t])),
                  int(bool(flags["surge"].at[d, t])),
                  None if pd.isna(flags["_rs"].at[d, t]) else int(flags["_rs"].at[d, t]),
                  None if pd.isna(flags["_tt_met"].at[d, t]) else int(flags["_tt_met"].at[d, t]),
                  _r(flags["_h52"].at[d, t]), int(bool(flags["nh"].at[d, t])),
                  None if pd.isna(flags["_tt_mask"].at[d, t]) else int(flags["_tt_mask"].at[d, t]),
                  pass_streak(flags["tt"][t][flags["priced"][t]], d),
                  _rsl_field(flags, d, t) if has_rsl else None]
    return out


def _rsl_field(flags, d, t):
    v = flags["_rsl"].at[d, t]
    if pd.isna(v):
        return None
    if bool(flags["rsl"].at[d, t]):
        return 0
    return min(round(float(v), 1), -0.1)


NAME_FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52", "nh",
               "ttm", "tts", "rsl"]
# SCREEN-LEVELS (schema 6): the last session's close and the price levels the app's free-form
# extension filters measure against, so a filter can use a live price (Morning) or ATR or %,
# plus a few bar facts from plan § 4 (the same Yahoo bars):
#   c: close; atr: Wilder ATR(LEVEL_ATR_PERIOD) in $; adr: ADR% = mean((high − low) ÷ close) × 100
#   over LEVEL_ADR_SESSIONS sessions (same formula as price_history adr20_pct, the Top RS
#   checklist); e9 / e21: 9- and 21-day EMA of closes, null under LEVEL_EMA_MIN_BARS closes;
#   s10 / s50 / s200: 10-, 50- and 200-day SMA of closes;
#   dh: sessions since the highest close of the last TT_YEAR sessions (0 = closed at it today);
#   ins: 1 = inside day (high ≤ prior high and low ≥ prior low), 0 = not;
#   nr7: 1 = today's high − low is the narrowest of the last LEVEL_NR_SESSIONS sessions (ties count);
#   stk: 1 = MAs stacked 10 SMA > 21 EMA > 50 SMA > 200 SMA, 0 = not (null if one is missing).
# Dollar values keep LEVEL_SIG_DIGITS significant digits (a $3 stock keeps cents' fractions).
# Null where the name has too few bars (ATR needs LEVEL_ATR_PERIOD + 1, the MAs their span).
LEVEL_FIELDS = ["c", "atr", "adr", "e9", "e21", "s50", "s10", "s200", "dh", "ins", "nr7", "stk"]
NAME_FIELDS = NAME_FIELDS + LEVEL_FIELDS
LEVEL_ATR_PERIOD = 14    # same Wilder ATR(14) as price_history.atr_wilder / atrp_latest.json
LEVEL_ADR_SESSIONS = 20  # ADR% window (Kell / Qullamaggie's 20-day average daily range)
LEVEL_EMA_FAST = 9       # 9 EMA (the owner's third extension MA, after the 21 EMA and 50 SMA)
LEVEL_SMA_MID = 50       # 50-day SMA; the 21 EMA span is BURST_EMA_SPAN
LEVEL_SMA_SHORT = 10     # 10-day SMA (first MA of the stack check)
LEVEL_SMA_LONG = 200     # 200-day SMA (last MA of the stack check)
# LEVEL_EMA_MIN_BARS: fewer closes than this → no 9 / 21 EMA. An EMA seeded from the first close
# is off by ~0.7% at 25 bars and ~0.02% at 63 vs a chart's EMA; same floor as
# price_history.EMA_MIN_BARS (63). Raising it blanks the EMAs of more recent IPOs.
LEVEL_EMA_MIN_BARS = 63
LEVEL_NR_SESSIONS = 7    # NR7 window: today plus the 6 sessions before it
# MOM40 (STOCKBEE-MOMRANK, 2026-12-19, schema 7): Stockbee's momentum ratio and its rank.
#   m40: close ÷ its MOM_SMA_SESSIONS-day simple average of closes (today included, TC2000's
#        C/AVGC40), 3 decimals; null under MOM_SMA_SESSIONS closes.
#   m40r: rank of m40 (1 = highest) among the names the Top RS Picks bucket ranks: 20-day $ volume
#        >= MOM_RANK_MIN_DOLLAR_VOL_M, within MOM_RANK_NEAR_HIGH_PCT of the 52-week closing high,
#        close above its 50-day SMA (ttm bit MOM_RANK_SMA50_BIT; ties: higher $ volume, then
#        ticker); null outside that set.
# Facts only (study: knowledge/stockbee-momentum-rank-2026-12.md). radar_waves.json carries
# m40_ranks {ticker: rank} for ranks 1..MOM_WAVES_MAX_RANK so Picks rows needn't load this file.
MOM_FIELDS = ["m40", "m40r"]
NAME_FIELDS = NAME_FIELDS + MOM_FIELDS
# SCREEN-MCAP / VARS-ALL (2026-12-29, schema 12): facts for the Leaders screen, null when unknown.
#   mc: market cap in $M at the last close (market_caps_now: Finviz's figure moved with the stock's own closes);
#   vd: VARS days, sessions of the last vars_days.VD_SESSIONS (126) that beat SPY in ATRs, for every stock with that history
#       (the ranks and tested results in `vars` stay RS 90+ only).
EXTRA_FIELDS = ["mc", "vd"]
NAME_FIELDS = NAME_FIELDS + EXTRA_FIELDS
CAP_MAX_AGE_DAYS = 120   # a stored cap older than this many days is left out (share counts drift a few % a quarter)
MOM_SMA_SESSIONS = 40           # the video's 40-day column (its "two-month momentum")
MOM_RANK_MIN_DOLLAR_VOL_M = 15.0  # = picks_config.TOP_RS_MIN_DOLLAR_VOL_M (same set Top RS ranks)
MOM_RANK_NEAR_HIGH_PCT = 20.0     # = picks_config.TOP_RS_NEAR_HIGH_PCT
MOM_WAVES_MAX_RANK = 50           # radar_waves.json m40_ranks: ranks 1..this (~1 KB)
MOM_RANK_SMA50_BIT = 1 << 4       # = picks_config.TOP_RS_SMA50_BIT: template criterion 5, close > SMA50
LEVEL_SIG_DIGITS = 5     # significant digits kept for $ levels (e.g. 123.45, 3.4567)


def _sig(x, digits=LEVEL_SIG_DIGITS):
    if x is None or pd.isna(x) or not np.isfinite(x):
        return None
    x = float(x)
    if x == 0:
        return 0.0
    return round(x, max(0, digits - 1 - int(np.floor(np.log10(abs(x))))))


def level_facts(b: pd.DataFrame, d) -> list | None:
    """PURE. One symbol's bars (bars_from_chart frame) → values in LEVEL_FIELDS order on session d,
    or None when d isn't one of its priced sessions. Each value is None when it can't be read yet.
    ATR / ADR / inside day / NR7 use only bars with a high and a low; the MAs and dh use every close."""
    b = b.loc[:d]
    if not len(b) or b.index[-1] != d or pd.isna(b["close"].iloc[-1]):
        return None
    c = b["close"].dropna()
    last = lambda x: x.iloc[-1] if len(x) else None
    ema_ok = len(c) >= LEVEL_EMA_MIN_BARS
    e9 = last(c.ewm(span=LEVEL_EMA_FAST, adjust=False).mean()) if ema_ok else None
    e21 = last(c.ewm(span=BURST_EMA_SPAN, adjust=False).mean()) if ema_ok else None
    sma = lambda n: last(c.rolling(n, min_periods=n).mean())
    s10, s50, s200 = sma(LEVEL_SMA_SHORT), sma(LEVEL_SMA_MID), sma(LEVEL_SMA_LONG)
    dh = None
    if len(c) >= TT_YEAR:
        w = c.iloc[-TT_YEAR:].to_numpy()
        dh = int(len(w) - 1 - int(np.flatnonzero(w == w.max())[-1]))
    atr = adr = ins = nr7 = None
    if "high" in b and "low" in b:
        hl = b[["high", "low", "close"]].dropna()
        hl = hl[(hl["high"] >= hl["low"]) & (hl["low"] > 0)]
        # NOTE: a dropped bar (no high/low) means the next true range uses the close before it.
        # Yahoo rarely drops one, and Wilder smoothing over 14 bars makes the effect negligible.
        if len(hl) and hl.index[-1] == d:
            if len(hl) > LEVEL_ATR_PERIOD:
                from price_history import atr_wilder  # lazy: keeps the import surface small
                rows = list(zip(hl.index, hl["high"], hl["low"], hl["close"]))
                atr = atr_wilder(rows, LEVEL_ATR_PERIOD)[-1]
            if len(hl) >= LEVEL_ADR_SESSIONS:
                t = hl.iloc[-LEVEL_ADR_SESSIONS:]
                adr = round(float(((t["high"] - t["low"]) / t["close"]).mean() * 100), 2)
            if len(hl) >= 2:
                h, l = hl["high"].to_numpy(), hl["low"].to_numpy()
                ins = int(h[-1] <= h[-2] and l[-1] >= l[-2])
                if len(hl) >= LEVEL_NR_SESSIONS:
                    rng = (h - l)[-LEVEL_NR_SESSIONS:]
                    nr7 = int(rng[-1] <= rng[:-1].min())
    mas = [s10, e21, s50, s200]
    stk = None if any(m is None or pd.isna(m) for m in mas) else int(s10 > e21 > s50 > s200)
    return [_sig(c.iloc[-1]), _sig(atr), adr, _sig(e9), _sig(e21), _sig(s50), _sig(s10), _sig(s200),
            dh, ins, nr7, stk]


def trim_thin_sessions(C: pd.DataFrame, min_share=MIN_SESSION_PRICED_SHARE) -> pd.DataFrame:
    """PURE. Drop trailing sessions priced on fewer than min_share of the columns."""
    if C.empty:
        return C
    share = C.notna().mean(axis=1)
    keep = len(C)
    while keep > 0 and share.iloc[keep - 1] < min_share:
        keep -= 1
    if keep < len(C):
        print(f"::warning::theme_radar: dropped {len(C) - keep} trailing session(s) priced on under "
              f"{min_share:.0%} of symbols ({', '.join(d.strftime('%Y-%m-%d') for d in C.index[keep:])})")
    return C.iloc[:keep]


# RESTED-LEG (2026-12-20, owner ask; study knowledge/rested-leg-robustness-2026-12.md on the research
# branch, ledger rows 111, 122, 126). Read at a session's close from that symbol's own bars:
#   leg   = 40-session high ÷ 40-session low (highs and lows, today included); >= RL_LEG_MIN = a 90%+ run
#   rest  = sessions since the 10-session high (0 = made it today); >= RL_REST_MIN = it has paused
#   spike = largest one-day log gain of the last 40 ÷ the 40-session log gain (null when that gain is
#           <= RL_SPIKE_MIN_MOVE); >= RL_SPIKE_MAX = one day made most of the move (excluded)
#   vdu   = mean volume of the last 5 sessions ÷ mean of the 15 before them; <= RL_QUIET_MAX = "quiet rest"
#           (the 0.8 was picked walk-forward on earlier years only and came out the same each year)
# A name is listed when the three label reads pass and it is in the Top RS set: RS rank (among the
# Top RS pre-filter, as m40r) <= RL_RS_RANK_MAX, 0 < (close − 50SMA) ÷ ATR <= RL_EXT_MAX_ATR, 9 and
# 21 EMA above their values RL_RISING_LOOKBACK sessions back.
#   state "forming": the label passes at this close → the next session can trigger. `lines` = the
#                    levels a trigger dips under and closes back above (this session's low, 9/10/21 EMA,
#                    50 SMA), only those under the close.
#   state "running": the leg passes and there's no spike, but the 10-session high is under RL_REST_MIN
#                    sessions old: a name to watch, not a setup (never traded in the study).
#   state "triggered": the label passed at the PRIOR close and this session was an undercut-and-
#                    reclaim of one of the prior session's lines with the low within RL_STOP_MAX_ATR
#                    ATR of the close (the tested entry: buy this close, stop at this low).
# The live RS rank is tonight's radar (the study's list used the radar one session older).
RL_LEG_MIN = 1.9
RL_REST_MIN = 3
RL_SPIKE_MAX = 0.6
RL_SPIKE_MIN_MOVE = 0.05
RL_QUIET_MAX = 0.8
RL_RS_RANK_MAX = 20
RL_EXT_MAX_ATR = 4.0       # = analyze_picks_sources.EXT_MAX_ATR (the ledger's gate)
RL_STOP_MAX_ATR = 1.0      # the ledger's stop cap
RL_BO_RS_RANK_MAX = 10     # breakout line on the card: RS rank <= 10 (ledger row 137, knowledge/rested-leg-entries-2026-12.md)
RL_RISING_LOOKBACK = 5
RL_LEG_SESSIONS = 40
RL_REST_SESSIONS = 10
RL_LINES = ("pdl", "e9", "e10", "e21", "s50")
# RESTED-GONE (owner ask 2026-12-23: the NTSK box vanished without a reason): a name that leaves the
# list stays in `rested.gone` for this many sessions with the reads that fail at the latest close.
RL_GONE_SESSIONS = 5
# The live track record: every "triggered" item is appended once (date, ticker) to RL_SIGNALS_CSV, taken
# or not, and rows are never rewritten, so forward results can be checked against the backtest.
RL_SIGNALS_CSV = THEMES_DIR / "rested_signals.csv"
RL_SIGNAL_COLS = ["date", "ticker", "lines", "close", "stop", "stop_atr", "leg", "leg_days", "rest",
                  "vdu", "quiet", "rs", "rs_rank", "logged_at"]


def _rl_reads(h, l, c, v, t: int) -> dict | None:
    """PURE. The label reads at bar index t (numpy arrays, oldest first); None without enough bars."""
    n = RL_LEG_SESSIONS
    if t < n or t >= len(c):
        return None
    hw, lw = h[t - n + 1:t + 1], l[t - n + 1:t + 1]
    if np.isnan(hw).any() or np.isnan(lw).any() or lw.min() <= 0:
        return None
    ihi, ilo = int(np.argmax(hw)), int(np.argmin(lw))
    leg = float(hw.max() / lw.min())
    h10 = h[t - RL_REST_SESSIONS + 1:t + 1]
    rest = int(len(h10) - 1 - int(np.flatnonzero(h10 == np.nanmax(h10))[-1]))
    lr = np.log(c[t - n + 1:t + 1] / c[t - n:t])
    lr40 = float(np.log(c[t] / c[t - n]))
    spike = float(np.nanmax(lr) / lr40) if lr40 > RL_SPIKE_MIN_MOVE else None
    vdu = None
    if t >= 19:
        a, b = v[t - 4:t + 1], v[t - 19:t - 4]
        if not (np.isnan(a).any() or np.isnan(b).any()) and b.mean() > 0:
            vdu = float(a.mean() / b.mean())
    ok = leg >= RL_LEG_MIN and rest >= RL_REST_MIN and not (spike is not None and spike >= RL_SPIKE_MAX)
    return {"leg": leg, "ilo": t - n + 1 + ilo, "ihi": t - n + 1 + ihi, "rest": rest,
            "ih10": t - rest, "spike": spike, "vdu": vdu, "ok": ok}


def rested_leg_item(b: pd.DataFrame, d) -> dict | None:
    """PURE. One symbol's bars (close/high/low/volume) → its rested-leg item on session d, or None.
    The caller checks the Top RS set. ATR here is the study's: a simple 14-session mean of the true
    range (analyze_radar_tails.atr), read on the label's session, for the 50-SMA gate and the stop
    cap. Dates are YYYY-MM-DD; $ values LEVEL_SIG_DIGITS significant digits."""
    b = b.loc[:d]
    if len(b) < 70 or b.index[-1] != d or not {"high", "low", "volume"} <= set(b.columns):
        return None
    h, l, c, v = (b[k].to_numpy(float) for k in ("high", "low", "close", "volume"))
    if np.isnan(c[-1]) or np.isnan(l[-1]):
        return None
    cs = pd.Series(c).ffill()
    ema = lambda span: cs.ewm(span=span, adjust=False).mean().to_numpy()  # noqa: E731
    e9, e10, e21 = ema(LEVEL_EMA_FAST), ema(10), ema(BURST_EMA_SPAN)
    s50 = cs.rolling(LEVEL_SMA_MID, min_periods=LEVEL_SMA_MID).mean().to_numpy()
    pc = np.r_[np.nan, c[:-1]]
    trng = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a14 = pd.Series(trng).rolling(LEVEL_ATR_PERIOD, min_periods=LEVEL_ATR_PERIOD).mean().to_numpy()
    t, k = len(c) - 1, RL_RISING_LOOKBACK
    day = lambda i: b.index[i].strftime("%Y-%m-%d")  # noqa: E731

    def rising(i):
        return bool(e9[i] > e9[i - k] and e21[i] > e21[i - k])

    def gated(i):
        return bool(a14[i] > 0 and 0 < (c[i] - s50[i]) / a14[i] <= RL_EXT_MAX_ATR)

    def lines_at(i):
        return {"pdl": l[i], "e9": e9[i], "e10": e10[i], "e21": e21[i], "s50": s50[i]}

    now, prev = _rl_reads(h, l, c, v, t), _rl_reads(h, l, c, v, t - 1)
    item = None
    if prev and prev["ok"] and rising(t - 1) and gated(t - 1):
        atr = a14[t - 1]
        lv = lines_at(t - 1)
        hit = [name for name in RL_LINES if not np.isnan(lv[name]) and l[t] < lv[name] < c[t]]
        if hit and (c[t] - l[t]) <= RL_STOP_MAX_ATR * atr:
            item = {"st": "triggered", "r": prev, "hit": hit, "stop": _sig(l[t]),
                    "sa": round(float((c[t] - l[t]) / atr), 2)}
    if item is None and now and now["ok"] and rising(t) and gated(t):
        lv = lines_at(t)
        item = {"st": "forming", "r": now,
                "lines": {name: _sig(x) for name, x in lv.items() if not np.isnan(x) and x < c[t]}}
    if (item is None and now and not now["ok"] and now["leg"] >= RL_LEG_MIN and now["rest"] < RL_REST_MIN
            and not (now["spike"] is not None and now["spike"] >= RL_SPIKE_MAX) and rising(t) and gated(t)):
        item = {"st": "running", "r": now}   # the leg is there but it hasn't paused yet: not a setup
    if item is None:
        return None
    r = item.pop("r")
    hi10 = float(np.nanmax(h[t - RL_REST_SESSIONS + 1:t + 1]))
    item.update({"leg": round(r["leg"], 2), "ld": int(r["ihi"] - r["ilo"]),
                 "lo": [day(r["ilo"]), _sig(l[r["ilo"]])], "hi": [day(r["ihi"]), _sig(h[r["ihi"]])],
                 "rest": r["rest"] + (1 if item["st"] == "triggered" else 0), "hd": day(r["ih10"]),
                 "off": round(float((c[t] / hi10 - 1) * 100), 1),
                 "spk": None if r["spike"] is None else round(r["spike"], 2),
                 "vdu": None if r["vdu"] is None else round(r["vdu"], 2),
                 "quiet": bool(r["vdu"] is not None and r["vdu"] <= RL_QUIET_MAX),
                 "c": _sig(c[t]), "s50": _sig(s50[t]), "atr": _sig(a14[t])})
    if now and now["ok"] and item["st"] != "running" and rising(t) and gated(t) and a14[t] > 0 and h[t] > l[t]:
        # The label is on at this close, so tomorrow's break of today's high is a tested breakout entry
        # (ledger rows 136-137): buy stop over today's high, stop today's low, exit a close under the 50-day.
        item.update({"bo": _sig(h[t]), "bol": _sig(l[t]), "bsa": round(float((h[t] - l[t]) / a14[t]), 2)})
    return item


def rested_why(b: pd.DataFrame | None, d) -> list[dict]:
    """PURE. The reads of rested_leg_item that fail on session d, as [{k, v?, day?}]; [] when the bars
    pass them all (then the name left on the Top RS set, see rested_gone). k: nodata, leg (v = high ÷
    low), spike (v = share, day = the biggest day), below50, ext (v = ATRs over the 50 SMA), ema."""
    if b is None:
        return [{"k": "nodata"}]
    b = b.loc[:d]
    if len(b) < 70 or b.index[-1] != d or not {"high", "low", "volume"} <= set(b.columns):
        return [{"k": "nodata"}]
    h, l, c, v = (b[k].to_numpy(float) for k in ("high", "low", "close", "volume"))
    t = len(c) - 1
    r = _rl_reads(h, l, c, v, t)
    if r is None or np.isnan(c[t]) or np.isnan(l[t]):
        return [{"k": "nodata"}]
    cs = pd.Series(c).ffill()
    ema = lambda span: cs.ewm(span=span, adjust=False).mean().to_numpy()  # noqa: E731
    s50 = cs.rolling(LEVEL_SMA_MID, min_periods=LEVEL_SMA_MID).mean().to_numpy()
    pc = np.r_[np.nan, c[:-1]]
    trng = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a14 = float(pd.Series(trng).rolling(LEVEL_ATR_PERIOD, min_periods=LEVEL_ATR_PERIOD).mean().iloc[-1])
    out = []
    if r["leg"] < RL_LEG_MIN:
        out.append({"k": "leg", "v": math.floor(r["leg"] * 100) / 100})   # rounded to the failing side
    if r["spike"] is not None and r["spike"] >= RL_SPIKE_MAX:
        lr = np.log(c[t - RL_LEG_SESSIONS + 1:t + 1] / c[t - RL_LEG_SESSIONS:t])
        i = t - RL_LEG_SESSIONS + 1 + int(np.nanargmax(lr))
        out.append({"k": "spike", "v": math.ceil(r["spike"] * 100) / 100, "day": b.index[i].strftime("%Y-%m-%d")})
    if a14 > 0 and c[t] <= s50[t]:
        out.append({"k": "below50"})
    elif a14 > 0 and (c[t] - s50[t]) / a14 > RL_EXT_MAX_ATR:
        out.append({"k": "ext", "v": math.ceil(float((c[t] - s50[t]) / a14) * 100) / 100})
    for span in (LEVEL_EMA_FAST, BURST_EMA_SPAN):
        e = ema(span)
        if not e[t] > e[t - RL_RISING_LOOKBACK]:
            out.append({"k": "ema"})
            break
    return out


def rested_gone(items: dict, prev: dict | None, ranks: dict[str, int], bars: dict[str, pd.DataFrame], d,
                sessions: list[str]) -> dict:
    """PURE. {ticker: {last, was, why}} for names listed within the last RL_GONE_SESSIONS sessions that
    are not in tonight's items. sessions: the radar's dates, oldest first, ending on d. On a re-run of
    the same session, a name the first run listed and this one doesn't is gone too (last = today)."""
    if not prev or not sessions:
        return {}
    today = sessions[-1]
    seen = {t: {"last": g.get("last"), "was": g.get("was")} for t, g in (prev.get("gone") or {}).items()}
    if prev.get("date") and prev["date"] <= today:
        for t, it in (prev.get("items") or {}).items():
            seen[t] = {"last": prev["date"], "was": it.get("st")}
    out = {}
    for t, g in seen.items():
        if t in items or g["last"] not in sessions or not 0 <= len(sessions) - 1 - sessions.index(g["last"]) <= RL_GONE_SESSIONS:
            continue
        why = rested_why(bars.get(t), d)
        rank = ranks.get(t)
        if why != [{"k": "nodata"}] and (rank is None or rank > RL_RS_RANK_MAX):
            why.append({"k": "rank", "v": rank} if rank is not None else {"k": "prefilter"})
        out[t] = {**g, "why": why}
    return out


def rested_legs(names: dict[str, list], fields: list[str], bars: dict[str, pd.DataFrame], d,
                prev: dict | None = None, prev_session: str | None = None,
                sessions: list[str] | None = None) -> dict:
    """PURE. {date, items: {ticker: item}, rules} for every name in the Top RS set (RS rank among the
    m40r pre-filter <= RL_RS_RANK_MAX) that is forming or triggered on d (rested_leg_item checks the
    50-SMA gate). prev: the stored `rested` block; when its date is prev_session (the session before d),
    a name that was "forming" there is checked for a trigger on d whatever its rank tonight (a dip-and-
    reclaim day is when a name can slip out of the top 20; the study ranked on the label session) and
    keeps that rank (`carried`: 1)."""
    i = {k: fields.index(k) for k in ("rs", "dv", "h52", "ttm")}
    num = lambda x: x if isinstance(x, (int, float)) and np.isfinite(x) else None  # noqa: E731
    cands = []
    for t, row in names.items():
        rs, dv, h52, ttm = (num(row[i[k]]) for k in ("rs", "dv", "h52", "ttm"))
        if None in (rs, dv, h52, ttm):
            continue
        if dv < MOM_RANK_MIN_DOLLAR_VOL_M or h52 < -MOM_RANK_NEAR_HIGH_PCT or not int(ttm) & MOM_RANK_SMA50_BIT:
            continue
        cands.append((-rs, -dv, t))
    items = {}
    for rank, (_, _, t) in enumerate(sorted(cands), start=1):
        if rank > RL_RS_RANK_MAX:
            break
        it = rested_leg_item(bars[t], d) if t in bars else None
        if it:
            it.update({"rs": names[t][i["rs"]], "rsk": rank})
            items[t] = it
    today = pd.Timestamp(d).strftime("%Y-%m-%d")
    if prev and prev_session and prev.get("date") in (prev_session, today):
        rerun = prev["date"] == today   # second run of a session: keep what the first run carried
        for t, old in (prev.get("items") or {}).items():
            was_due = old.get("carried") if rerun else old.get("st") == "forming"
            if not was_due or t in items or t not in bars:
                continue
            it = rested_leg_item(bars[t], d)
            if it and it["st"] == "triggered":
                for k in ("bo", "bol", "bsa"):   # out of tonight's top 20: not a labelled day, so no breakout level
                    it.pop(k, None)
                it.update({"rs": names[t][i["rs"]] if t in names else old.get("rs"), "rsk": old.get("rsk"), "carried": 1})
                items[t] = it
    ranks = {t: rank for rank, (_, _, t) in enumerate(sorted(cands), start=1)}
    gone = rested_gone(items, prev, ranks, bars, d, sessions or [])
    return {"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "items": items, "gone": gone,
            "rules": {"leg_min": RL_LEG_MIN, "rest_min": RL_REST_MIN, "spike_max": RL_SPIKE_MAX,
                      "quiet_max": RL_QUIET_MAX, "rs_rank_max": RL_RS_RANK_MAX, "ext_max_atr": RL_EXT_MAX_ATR,
                      "stop_max_atr": RL_STOP_MAX_ATR, "bo_rs_rank_max": RL_BO_RS_RANK_MAX}}


# RECLAIM-CARD (2026-12-23, owner yes; study knowledge/reclaim-study-2026-12.md): stocks that slipped off the Top RS
# list and close back above a short average. The list ranks the radar's stocks as Picks' Top RS bucket does (same pre-filter
# as mom_ranks, RS rating, ties by $ volume) but WITHOUT the $2B floor and Finviz filters Picks adds, so 7-11 of 30 names
# differ a night. Definitions are the study's (scripts/analyze_entries_exits.py --app-list), so
# changing one means rerunning it.
#   RC_LIST_N        = picks_config.TOP_RS_SLOTS: the list a stock must have been on
#   RC_LIST_SESSIONS   on that list on any of this many evenings before the reclaim, and not on the last one
#   RC_MAX_UNDER       closes under the average before it: 1 to this (11-20 under the 9EMA did worse than the baseline; under the 21EMA they didn't, on 866 trades)
RC_LIST_N = 30
RC_LIST_SESSIONS = 25
RC_MAX_UNDER = 10
RC_MIN_INDUSTRY = 5        # an industry needs this many scored members to have a #1 (study: 5+)
RC_FIRST_TOP = 10        # RANK-VOLUME: `first_top` = industry #1s also this high on the list by unrounded RS (knowledge/rank-volume-study-2026-12.md)
# OWN-MOVES-MARK: `own` = list stocks whose daily moves correlate under RC_OWN_CORR with RS_BENCH_SYMBOL's over RC_OWN_SESSIONS sessions.
# The Picks chip quotes a backtest of exactly these (knowledge/spy-linked-study-2026-12.md): change one, rerun it and update OWN_MOVES_HISTORY.
RC_OWN_CORR = 0.2
RC_OWN_SESSIONS = 60
# Left out of the mark: on the Top 30 their low-correlation stocks did better than the rest, not worse.
RC_OWN_SKIP = ("Biotechnology", "Drug Manufacturers - Specialty & Generic", "Drug Manufacturers - General", "Diagnostics & Research")
# STACKED-EDGES (2026-12-24; study knowledge/stacked-edges-study-2026-12.md): `stack` = every stock of tonight's list with its place in its industry, its
# correlation with RS_BENCH_SYMBOL and the prices tomorrow's entries hang on, plus the market sign. The app's R figures (STACK_GRID in docs/index.html)
# are a backtest of exactly these: change one and rerun scripts/analyze_stacked_edges.py.
RC_WITH_CORR = 0.5       # follows SPY from here up (= analyze_spy_linked.LINKED)
RC_SIGN_SHARE = 0.4      # market sign: on when this share of the list follows SPY (= analyze_leaders_linked.LEVEL)
RC_SIGN_SESSIONS = 130   # sessions of that share kept for the Billboard's line and "last on"
RC_RISING_SESSIONS = 5   # 21EMA rising = above its value this many sessions ago (the undercut entries' own gate)
RC_MAS = (("e21", BURST_EMA_SPAN), ("e9", LEVEL_EMA_FAST))   # 21EMA first: it names the item when both are crossed


def _list_ranks(rs: pd.Series, dv: pd.Series, ok: pd.Series) -> pd.Series:
    """PURE. One session's Top RS ranks (1 = best): RS rating, then $ volume, then ticker."""
    t = pd.DataFrame({"rs": -rs, "dv": -dv})[ok & rs.notna() & dv.notna()]
    t = t.loc[sorted(t.index)].sort_values(["rs", "dv"], kind="stable")
    return pd.Series(np.arange(1, len(t) + 1), index=t.index)


def industry_firsts(score: pd.Series, industries: dict[str, list[str]]) -> dict[str, str]:
    """PURE. {ticker: industry} for the highest rs_score of each industry with RC_MIN_INDUSTRY+ scored members."""
    out = {}
    for ind, tickers in industries.items():
        v = score.reindex(list(dict.fromkeys(yahoo_symbol(t) for t in tickers))).dropna()
        if len(v) >= RC_MIN_INDUSTRY:
            out[v.idxmax()] = ind
    return out


def own_moves(C: pd.DataFrame, bench: pd.Series | None, names, d) -> dict[str, float] | None:
    """PURE. {ticker: correlation} of the names under RC_OWN_CORR on session d (each needs all RC_OWN_SESSIONS moves). None without the benchmark."""
    if bench is None or not np.isfinite(bench.reindex(C.index).get(d, np.nan)):
        return None
    b = bench.reindex(C.index).loc[:d].dropna().iloc[-RC_OWN_SESSIONS - 1:]     # the benchmark's dates: a day only some stocks have can't blank the rest
    r, b = C.loc[b.index, sorted(names)].pct_change(fill_method=None).iloc[1:], b.pct_change().iloc[1:]
    v = r.loc[:, r.notna().all()].corrwith(b) if len(r) == RC_OWN_SESSIONS else pd.Series(dtype=float)
    return {t: round(float(x), 2) for t, x in v.items() if round(float(x), 2) < RC_OWN_CORR}


def reclaims(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, flags: dict, industries: dict[str, list[str]], d,
             bench: pd.Series | None = None) -> dict | None:
    """PURE. {date, items, watch, rules}: off-list stocks on session d.

    items: closed back above the 21 or 9EMA on d after 1..RC_MAX_UNDER closes under it; gates read the evening before (p).
    watch: closed under one on d with 1..RC_MAX_UNDER closes under so far, same gates read on d: the next session's
    candidates, with the average's value now (`lv`). first: tonight's list members with the highest rs_score of their
    industry (the Picks "#1 in industry" chip; first_top = those among the list's RC_FIRST_TOP strongest; not on items: it failed the same-day check there). own: own_moves() of tonight's list without RC_OWN_SKIP industries and names over RL_EXT_MAX_ATR (key left out without the benchmark). None with too little history."""
    k = C.index.get_loc(d)
    if k < RC_LIST_SESSIONS + 1:
        return None
    s50 = C.rolling(LEVEL_SMA_MID, min_periods=LEVEL_SMA_MID).mean()
    pc = C.shift(1)
    tr_ = np.fmax(np.fmax((H - L).to_numpy(), (H - pc).abs().to_numpy()), (L - pc).abs().to_numpy())
    atr = pd.DataFrame(tr_, index=C.index, columns=C.columns).iloc[max(0, k - 40):k + 1].rolling(
        LEVEL_ATR_PERIOD, min_periods=LEVEL_ATR_PERIOD).mean()
    rs, dv, h52 = flags["_rs"], flags["_dv"], flags["_h52"]
    pre = (C > s50) & (dv >= MOM_RANK_MIN_DOLLAR_VOL_M) & (h52 >= -MOM_RANK_NEAR_HIGH_PCT)
    ranks = {i: _list_ranks(rs.iloc[i], dv.iloc[i], pre.iloc[i]) for i in range(k - RC_LIST_SESSIONS, k + 1)}
    on = {i: set(r.index[r <= RC_LIST_N]) for i, r in ranks.items()}
    F = C.ffill()
    ema = {name: F.ewm(span=span, adjust=False).mean() for name, span in RC_MAS}
    ind_of = {yahoo_symbol(t): g for g, v in industries.items() for t in v}

    def off_list(i):
        """{ticker: sessions since it was last on the list}, gates read on session i."""
        seen = {}
        for back in range(1, RC_LIST_SESSIONS):
            for t in on[i - back]:
                seen.setdefault(t, back)
        ext = (C.iloc[i] - s50.iloc[i]) / atr.loc[C.index[i]]
        return {t: b for t, b in seen.items() if t not in on[i] and dv.iloc[i][t] >= MOM_RANK_MIN_DOLLAR_VOL_M
                and ext[t] <= RL_EXT_MAX_ATR}

    def under(t, name, i):
        """Closes in a row under the average, ending on session i."""
        n = 0
        while n <= RC_MAX_UNDER and i - n >= 0 and F[t].iloc[i - n] < ema[name][t].iloc[i - n]:
            n += 1
        return n

    def item(t, left):
        r = rs.iloc[k][t]
        return {"rs": None if pd.isna(r) else int(r), "left": left, "ind": ind_of.get(t),
                "c": _sig(C.iloc[k][t]), "dv": _r(dv.iloc[k][t], 0)}

    items, watch = {}, {}
    for t, left in off_list(k - 1).items():
        c, lo, a = C.iloc[k][t], L.iloc[k][t], atr[t].iloc[-2]
        if pd.isna(c) or pd.isna(lo) or not c > lo or not a > 0:
            continue
        got = [(name, under(t, name, k - 1)) for name, _ in RC_MAS if c > ema[name][t].iloc[k]]
        got = [(name, n) for name, n in got if n]       # it was under it the evening before
        if not got or not 1 <= got[0][1] <= RC_MAX_UNDER:
            continue
        items[t] = {**item(t, left), "ma": got[0][0], "n": got[0][1], "both": int(len(got) > 1),
                    "stop": _sig(lo), "sa": round(float((c - lo) / a), 2), "on": int(t in on[k]),
                    "a": round(float(a / C.iloc[k - 1][t] * 100), 2)}      # a usual day (ATR) as % of price, the evening before (CALM-RECLAIMS)
    for t, left in off_list(k).items():
        got = [(name, under(t, name, k)) for name, _ in RC_MAS]
        got = [(name, n) for name, n in got if 1 <= n <= RC_MAX_UNDER]
        if t in items or not got or pd.isna(C.iloc[k][t]) or not atr[t].iloc[-1] > 0:
            continue
        a = atr[t].iloc[-1]
        # 21EMA under for too long and above the shown price: a close over it too names the 21EMA, which isn't listed
        long21 = under(t, "e21", k) > RC_MAX_UNDER and ema["e21"][t].iloc[k] > max(ema[n][t].iloc[k] for n, _ in got)
        watch[t] = {**item(t, left), "lv": {name: [_sig(ema[name][t].iloc[k]), n] for name, n in got},
                    "gap": round(float(min(ema[name][t].iloc[k] for name, _ in got) - C.iloc[k][t]) / float(a), 2),
                    **({"cap": _sig(ema["e21"][t].iloc[k])} if long21 else {})}
    score = rs_score(C).iloc[k]
    first = industry_firsts(score, industries)
    tonight = {t: g for t, g in sorted(first.items()) if t in on[k]}   # the Top RS list's industry leaders
    top = set(score.reindex(sorted(on[k])).nlargest(RC_FIRST_TOP).index)        # RANK-VOLUME: and which are its RC_FIRST_TOP strongest
    ext = (C.iloc[k] - s50.iloc[k]) / atr.loc[d]
    own = own_moves(C, bench, [t for t in on[k] if ind_of.get(t) not in RC_OWN_SKIP and ext[t] <= RL_EXT_MAX_ATR], d)
    return {"date": pd.Timestamp(d).strftime("%Y-%m-%d"), "items": items, "watch": watch, "first": tonight, "first_top": [t for t in tonight if t in top],
            **({} if own is None else {"own": own}),
            "rules": {"list_n": RC_LIST_N, "list_sessions": RC_LIST_SESSIONS, "max_under": RC_MAX_UNDER,
                      "ext_max_atr": RL_EXT_MAX_ATR}}


def stack_cell(place: float | None, top: bool, corr: float | None, drug: bool) -> tuple[str | None, str | None]:
    """PURE. The study's two reads: (lead10 / lead / rest, own / mid / with). None where a read is missing."""
    p = None if place is None else "rest" if place != 1 else "lead10" if top else "lead"
    link = None if corr is None else "with" if corr >= RC_WITH_CORR else "own" if corr < RC_OWN_CORR and not drug else "mid"
    return p, link


def stack(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, flags: dict, industries: dict[str, list[str]], d, bench: pd.Series | None) -> dict | None:
    """PURE. {date, names, sign, rules}: tonight's RC_LIST_N list read the way the stacked-edges study read it.

    names: k = place on the list by unrounded RS, ind, pl of n = place among its industry's scored members (None under
    RC_MIN_INDUSTRY), corr with the benchmark, p / l = stack_cell, was = last session's [p, l] (None = not on the list),
    c, atr, ext (ATR over the 50-day), hi / lo of the session, e9 / e21 / s50, up = 21EMA rising, u9 = closes in a row under the 9EMA.
    sign: share of the list with corr >= RC_WITH_CORR, newest last. None without the benchmark or enough history."""
    k = C.index.get_loc(d)
    if bench is None or k < RC_OWN_SESSIONS + RC_LIST_SESSIONS or not np.isfinite(bench.reindex(C.index).get(d, np.nan)):
        return None
    F = C.ffill()
    s50 = C.rolling(LEVEL_SMA_MID, min_periods=LEVEL_SMA_MID).mean()
    rs, dv, h52 = flags["_rs"], flags["_dv"], flags["_h52"]
    pre = (C > s50) & (dv >= MOM_RANK_MIN_DOLLAR_VOL_M) & (h52 >= -MOM_RANK_NEAR_HIGH_PCT)
    first = max(RC_OWN_SESSIONS, k - RC_SIGN_SESSIONS + 1)
    lists = {}
    for i in range(first, k + 1):
        r = _list_ranks(rs.iloc[i], dv.iloc[i], pre.iloc[i])
        lists[i] = list(r.index[r <= RC_LIST_N])
    cols = sorted({t for v in lists.values() for t in v})
    if not lists.get(k) or not cols:
        return None
    start = max(0, first - RC_OWN_SESSIONS - 1)
    R = F[cols].iloc[start:].pct_change(fill_method=None)
    corr = R.rolling(RC_OWN_SESSIONS).corr(bench.reindex(C.index).ffill().iloc[start:].pct_change())
    share = {i: float(np.mean([corr[t].loc[C.index[i]] >= RC_WITH_CORR for t in v])) if len(v) == RC_LIST_N else None for i, v in lists.items()}
    score = rs_score(C)
    ind_of = {yahoo_symbol(t): g for g, v in industries.items() for t in v}
    sym = {g: list(dict.fromkeys(yahoo_symbol(t) for t in v)) for g, v in industries.items()}

    def read(i):
        """{ticker: (rank on the list, place, members, corr, p, l)} for session i."""
        sc, out = score.iloc[i], {}
        order = sc.reindex(lists[i]).rank(ascending=False, method="first")
        for t in lists[i]:
            g = ind_of.get(t)
            v = sc.reindex(sym[g]).dropna() if g else pd.Series(dtype=float)
            place = int((v > sc[t]).sum()) + 1 if len(v) >= RC_MIN_INDUSTRY else None
            x = corr[t].loc[C.index[i]]
            x = float(x) if np.isfinite(x) else None
            out[t] = (int(order[t]), place, len(v), x, *stack_cell(place, order[t] <= RC_FIRST_TOP, x, g in RC_OWN_SKIP))
        return out

    now, prev = read(k), read(k - 1) if k - 1 in lists else {}
    pc = C.shift(1)
    tr_ = np.fmax(np.fmax((H - L)[cols].to_numpy(), (H - pc)[cols].abs().to_numpy()), (L - pc)[cols].abs().to_numpy())
    atr = pd.DataFrame(tr_[max(0, k - 40):k + 1], columns=cols).rolling(LEVEL_ATR_PERIOD, min_periods=LEVEL_ATR_PERIOD).mean().iloc[-1]
    e9, e21 = (F[cols].ewm(span=n, adjust=False).mean() for n in (LEVEL_EMA_FAST, BURST_EMA_SPAN))
    under = (F[cols] < e9).to_numpy()[:k + 1]
    names = {}
    for t, (rank, place, members, x, p, link) in sorted(now.items(), key=lambda v: v[1][0]):
        a, j = atr[t], cols.index(t)
        if not a > 0:
            continue
        names[t] = {"k": rank, "ind": ind_of.get(t), "pl": place, "n": members, "corr": None if x is None else round(x, 3), "p": p, "l": link,
                    "was": list(prev[t][4:]) if t in prev else None, "c": _sig(C.iloc[k][t]), "atr": _sig(a),
                    "ext": round(float((C.iloc[k][t] - s50.iloc[k][t]) / a), 2), "hi": _sig(H.iloc[k][t]), "lo": _sig(L.iloc[k][t]),
                    "e9": _sig(e9[t].iloc[k]), "e21": _sig(e21[t].iloc[k]), "s50": _sig(s50.iloc[k][t]),
                    "up": int(e21[t].iloc[k] > e21[t].iloc[k - RC_RISING_SESSIONS]),
                    "u9": int(np.argmin(under[::-1, j])) if not under[:, j].all() else k + 1}
    on = [i for i in share if share[i] is not None and share[i] >= RC_SIGN_SHARE]
    run = 0
    while k - run in on:
        run += 1
    last = [i for i in on if i <= k - run]
    end = last[-1] if last else None
    begin = end
    while begin is not None and begin - 1 in on:
        begin -= 1
    day = lambda i: C.index[i].strftime("%Y-%m-%d")  # noqa: E731
    return {"date": day(k), "names": names,
            "sign": {"share": [None if v is None else round(v, 3) for v in share.values()], "on": k in on, "on_sessions": run,
                     "last_on": None if end is None else {"start": day(begin), "end": day(end)}},
            "rules": {"list_n": RC_LIST_N, "top": RC_FIRST_TOP, "with": RC_WITH_CORR, "own": RC_OWN_CORR, "sessions": RC_OWN_SESSIONS,
                      "share": RC_SIGN_SHARE, "ext_max_atr": RL_EXT_MAX_ATR}}


def rested_signal_rows(rested: dict | None, existing: set, logged_at: str | None) -> list[list]:
    """PURE. New RL_SIGNALS_CSV rows for the triggered items of `rested` whose (date, ticker) isn't in
    `existing`."""
    if not rested:
        return []
    d, out = rested.get("date"), []
    for t, it in sorted((rested.get("items") or {}).items()):
        if it.get("st") != "triggered" or (d, t) in existing:
            continue
        out.append([d, t, "|".join(it.get("hit") or []), it.get("c"), it.get("stop"), it.get("sa"), it.get("leg"),
                    it.get("ld"), it.get("rest"), it.get("vdu"), int(bool(it.get("quiet"))), it.get("rs"),
                    it.get("rsk"), logged_at])
    return out


def append_rested_signals(rested: dict | None, path: Path = RL_SIGNALS_CSV, logged_at: str | None = None) -> int:
    """Append the new triggered rows to the signal log (header on first write). Returns rows added."""
    import csv
    existing = set()
    if path.exists():
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                existing.add((r["date"], r["ticker"]))
    rows = rested_signal_rows(rested, existing, logged_at)
    if not rows:
        return 0
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(RL_SIGNAL_COLS)
        w.writerows(rows)
    return len(rows)


def mom_ratio(b: pd.DataFrame, d, n: int = MOM_SMA_SESSIONS) -> float | None:
    """PURE. Close ÷ its n-day simple average of closes on session d (window ends on d), 3 dp;
    None when d isn't a priced session or there are fewer than n closes."""
    c = b["close"].loc[:d].dropna()
    if not len(c) or c.index[-1] != d or len(c) < n:
        return None
    m = float(c.iloc[-n:].mean())
    return round(float(c.iloc[-1]) / m, 3) if m > 0 else None


def mom_ranks(names: dict[str, list], fields: list[str]) -> dict[str, int]:
    """PURE. ticker → rank of m40 (1 = highest) among names with dv >= MOM_RANK_MIN_DOLLAR_VOL_M,
    h52 >= -MOM_RANK_NEAR_HIGH_PCT and the template's close-above-SMA50 bit set in ttm: exactly
    collect_picks.select_top_rs's pre-filter. Ties: higher dv, then ticker."""
    i = {k: fields.index(k) for k in ("m40", "dv", "h52", "ttm")}
    num = lambda v: v if isinstance(v, (int, float)) and np.isfinite(v) else None  # noqa: E731
    cands = []
    for t, row in names.items():
        m, dv, h52, ttm = (num(row[i[k]]) for k in ("m40", "dv", "h52", "ttm"))
        if None in (m, dv, h52, ttm):
            continue
        if dv < MOM_RANK_MIN_DOLLAR_VOL_M or h52 < -MOM_RANK_NEAR_HIGH_PCT or not int(ttm) & MOM_RANK_SMA50_BIT:
            continue
        cands.append((-m, -dv, t))
    return {t: k + 1 for k, (_, _, t) in enumerate(sorted(cands))}


def market_caps_now(caps: dict | None, C: pd.DataFrame, d, max_age_days: int = CAP_MAX_AGE_DAYS) -> dict[str, int]:
    """PURE. Yahoo symbol → market cap in $M on session d: the stored Finviz cap ([cap, date]) × close on d ÷ the last close on or
    before that date. Both closes come from tonight's split-adjusted series, so a split since doesn't move it. Left out: no
    price at either end, or a cap older than max_age_days."""
    out = {}
    for t, v in (caps or {}).items():
        if t not in C.columns or not isinstance(v, (list, tuple)) or len(v) != 2 or not v[0]:
            continue
        day = pd.Timestamp(v[1])
        c = C[t].loc[:d].dropna()
        then = c.loc[:day]
        if not len(then) or c.index[-1] != d or (d - day).days > max_age_days:
            continue
        out[t] = max(1, round(float(v[0]) * float(c.iloc[-1]) / float(then.iloc[-1])))
    return out


def load_industries(path: Path = MARKET_CAPS_JSON) -> dict[str, str]:
    """{Yahoo symbol: Finviz industry} seen on the screener pages (theme_breadth.save_caps), or {} (NARROW-NET-ZONE)."""
    try:
        return json.loads(path.read_text()).get("industry") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def load_caps(path: Path = MARKET_CAPS_JSON) -> dict | None:
    try:
        return json.loads(path.read_text()).get("caps")
    except (OSError, ValueError, AttributeError) as e:
        print(f"::warning::theme_radar: market caps not read, left out this run: {e!r}")
        return None


def build_payload(baskets: dict[str, dict[str, list[str]]], bars: dict[str, pd.DataFrame],
                  sessions=RADAR_SESSIONS, generated_at: str | None = None,
                  symbols_total: int | None = None, bench: pd.DataFrame | None = None, qqq: pd.DataFrame | None = None,
                  prev_rested: dict | None = None, lh_logged: list[dict] | None = None, lh_first_run: bool = False,
                  caps: dict | None = None, industries: dict[str, str] | None = None) -> dict:
    """PURE. Members per basket type + bars per Yahoo symbol → the radar_recent.json dict.
    bench: RS_BENCH_SYMBOL's bars (close column) for the RS line; None leaves it out.
    prev_rested: the stored file's `rested` block (rested_legs carries its forming names one session).
    lh_logged: the rows already in leader_health.LH_SIGNALS_CSV; when given, tonight's new rows go in
    payload["_lh_new"] (main() appends them and drops the key) and the live tally in leader_health.live.
    lh_first_run: no signal log yet, so tonight's rows catch up every break since leader_health.LH_LIVE_FROM once."""
    # caps: MARKET_CAPS_JSON's {symbol: [$M, date]} for the mc field; None leaves it null.
    # industries: load_industries() for names outside an industry basket's 40 (the narrow-the-net block only).
    C = trim_thin_sessions(pd.DataFrame({s: b["close"] for s, b in bars.items()}).sort_index())
    V = pd.DataFrame({s: b["volume"] for s, b in bars.items()}).reindex(index=C.index, columns=C.columns)
    bclose = bench["close"].reindex(C.index) if bench is not None and len(bench) else None
    flags = name_flags(C, V, bench=bclose)
    dates = C.index[-sessions:]
    payload = {"schema": SCHEMA, "generated_at": generated_at,
               "coverage": {"symbols": int(symbols_total if symbols_total is not None else len(bars)),
                            "priced": len(bars)},
               "dates": [d.strftime("%Y-%m-%d") for d in dates],
               "rules": {"burst_pct": BURST_PCT, "burst_sessions": BURST_SESSIONS,
                         "burst_ema": BURST_EMA_SPAN, "liquid_dollar_vol_m": LIQUID_DOLLAR_VOL_M,
                         "dollar_vol_window": DOLLAR_VOL_WINDOW, "lead_fast": LEAD_FAST_SPAN,
                         "lead_slow": LEAD_SLOW_SPAN, "bonde_pct": BONDE_PCT,
                         "bonde_sessions": BONDE_SESSIONS, "vol_surge_x": VOL_SURGE_X,
                         "vol_avg_window": VOL_AVG_WINDOW,
                         "tt_sma": [TT_SMA_FAST, TT_SMA_MID, TT_SMA_SLOW],
                         "tt_sma200_rising": TT_SMA200_RISING, "tt_year": TT_YEAR,
                         "tt_above_low_pct": TT_ABOVE_LOW_PCT, "tt_near_high_pct": TT_NEAR_HIGH_PCT,
                         "tt_min_rs": TT_MIN_RS, "rs_windows": list(RS_WINDOWS),
                         "rs_weights": list(RS_WEIGHTS),
                         "rs_line_bench": RS_BENCH_SYMBOL if bclose is not None else None},
               "baskets": {}, "name_fields": NAME_FIELDS, "names": {}}
    if not len(dates):  # every session trimmed as thin: nothing to count (main() keeps the old files)
        return payload
    for btype, members in baskets.items():
        out = {}
        for basket, tickers in sorted(members.items()):
            cols = list(dict.fromkeys(yahoo_symbol(t) for t in tickers if yahoo_symbol(t) in C.columns))
            if len(cols) < MIN_BASKET_NAMES:
                continue
            row = basket_counts(flags, cols, dates)
            row["idx"] = basket_index(C, cols, dates)
            row["members"] = cols
            out[basket] = row
        payload["baskets"][btype] = out
    if len(dates):
        d = dates[-1]
        names = name_rows(flags, d)
        blank = [None] * len(LEVEL_FIELDS)
        for t, row in names.items():
            lv = level_facts(bars[t], d) if t in bars else None
            row.extend(lv or blank)
            row.extend([mom_ratio(bars[t], d) if t in bars else None, None])  # MOM_FIELDS; m40r below
        ranks = mom_ranks(names, NAME_FIELDS)
        i_r = NAME_FIELDS.index("m40r")
        for t, r in ranks.items():
            names[t][i_r] = r
        H, L = (pd.DataFrame({s: b[f] for s, b in bars.items() if f in b}).reindex(index=C.index, columns=C.columns)
                for f in ("high", "low"))
        mc, vd_all = {}, None
        try:
            mc = market_caps_now(caps, C, d)
        except Exception as e:  # noqa: BLE001  (one column must never cost the night's radar)
            print(f"::warning::theme_radar: market caps failed, left out this run: {e!r}")
        try:
            vd_all = vars_days.day_counts(C, H, L, bench, d)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: VARS day counts failed, left out this run: {e!r}")
        for t, row in names.items():   # EXTRA_FIELDS, last in NAME_FIELDS
            row.extend([mc.get(t), None if vd_all is None or t not in vd_all.index else int(vd_all[t])])
        payload["names"] = names
        prev_s = dates[-2].strftime("%Y-%m-%d") if len(dates) > 1 else None
        payload["rested"] = rested_legs(names, NAME_FIELDS, bars, d, prev=prev_rested, prev_session=prev_s,
                                        sessions=[x.strftime("%Y-%m-%d") for x in dates])
        try:
            payload["reclaims"] = reclaims(C, H, L, flags, baskets.get(BASKET_TYPE_INDUSTRY, {}), d, bclose)
        except Exception as e:  # noqa: BLE001  (one card must never cost the night's radar)
            print(f"::warning::theme_radar: reclaim list failed, left out this run: {e!r}")
        try:
            payload["stack"] = stack(C, H, L, flags, baskets.get(BASKET_TYPE_INDUSTRY, {}), d, bclose)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: stacked list failed, left out this run: {e!r}")
        try:
            vd = vars_days.vars_days(C, H, L, V, flags["_rs"], bench, d)
            if vd:
                payload["vars"] = vd
            else:
                print(f"::warning::theme_radar: no VARS days for {d.date()} (SPY has no bar that day, or too few RS 90+ names)")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: VARS days failed, left out this run: {e!r}")
        try:
            vs = vars_switch.block(C, H, L, V, flags["_rs"], mc, bench, d, vars_switch.load_history())
            if vs:
                payload["vars_switch"] = vs
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: VARS switch failed, left out this run: {e!r}")
        try:   # NARROW-NET-ZONE: QQQ's bars only date the off-high rule; without them that field is null
            ind_of = {}
            for g, tickers in baskets.get(BASKET_TYPE_INDUSTRY, {}).items():
                for t in tickers:
                    ind_of.setdefault(yahoo_symbol(t), g)
            for t, g in (industries or {}).items():   # an industry's names past its basket's 40 largest, as the study counted them
                if t in C.columns:
                    ind_of.setdefault(t, g)
            nb = narrow_live.block(C, H, L, V, rs_score(C), mc, ind_of, qqq["close"] if qqq is not None and len(qqq) else None, d)
            if nb:
                payload["narrow"] = nb
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: narrow-the-net rules failed, left out this run: {e!r}")
        try:
            payload["character"] = char_read.block(C, H, L, V, flags["_rs"], d)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::theme_radar: changes of character failed, left out this run: {e!r}")
        try:
            payload.update(leader_health_block(C, V, bars, flags["_rs"], baskets.get(BASKET_TYPE_INDUSTRY, {}), lh_logged,
                                               generated_at, first_run=lh_first_run))
        except Exception as e:  # noqa: BLE001  (same: never fatal)
            print(f"::warning::theme_radar: leader health failed, left out this run: {e!r}")
        payload.update(leader_edges_blocks(C, V, flags.get("_rs"), bclose, baskets, bars))
    return payload


def leader_edges_blocks(C: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame, bench: pd.Series | None,
                        baskets: dict[str, dict[str, list[str]]],
                        bars: dict[str, pd.DataFrame] | None = None) -> dict:
    """PURE. The three study edges (LEADER-EDGES, schema 10; scripts/leader_edges.py, knowledge/leader-edges-2026-12.md):
    {"emergence", "fallen", "group_slope"}, each worked out in a try of its own and left out (with a warning) if it fails, so
    one block never costs the radar or the other two. An industry is a stock's first Finviz industry, as in the study.
    bars: the raw bars (high, open) for tonight's high `h` and the 200-day trigger's tested entry `pe`; None leaves them null."""
    ind_of = {}
    for g, tickers in baskets.get(BASKET_TYPE_INDUSTRY, {}).items():
        for t in tickers:
            ind_of.setdefault(yahoo_symbol(t), g)
    H = O = None
    if bars:
        H, O = (pd.DataFrame({s: b[f] for s, b in bars.items() if f in b}).reindex(index=C.index, columns=C.columns)
                for f in ("high", "open"))
    out = {}
    for key, fn in (("emergence", lambda: leader_edges.emergence(C, V, rs, bench, ind_of, H=H)),
                    ("fallen", lambda: leader_edges.fallen_leaders(C, V, rs, H=H, O=O, spy=bench)),
                    ("group_slope", lambda: leader_edges.group_slope(C, V, rs, baskets, sym=yahoo_symbol))):
        try:
            out[key] = fn()
        except Exception as e:  # noqa: BLE001  (never fatal)
            print(f"::warning::theme_radar: {key} failed, left out this run: {e!r}")
    return out


def leader_health_block(C: pd.DataFrame, V: pd.DataFrame, bars: dict[str, pd.DataFrame], rs: pd.DataFrame,
                        industries: dict[str, list[str]], logged: list[dict] | None = None,
                        logged_at: str | None = None, first_run: bool = False) -> dict:
    """PURE. {"leader_health": block} (+ "_lh_new": new signal rows when `logged` is given): top RS leaders in a 15%
    pullback on the last session (scripts/leader_health.py; LEADER-HEALTH, schema 9). An industry is a stock's first
    Finviz industry, as in the study (knowledge/leader-greens-2026-12.md option 1). The live tally is worked out in a try
    of its own: if it fails the card still ships, without `live`. first_run: see build_payload's lh_first_run."""
    H, L, O = (pd.DataFrame({s: b[f] for s, b in bars.items() if f in b}).reindex(index=C.index, columns=C.columns)
               for f in ("high", "low", "open"))
    ind_of = {}
    for g, tickers in industries.items():
        for t in tickers:
            ind_of.setdefault(yahoo_symbol(t), g)
    block = leader_health.leader_health(C, H, L, V, rs, ind_of, O=O)
    out = {"leader_health": block}
    if logged is not None:
        have = {(r.get("kind"), r.get("break_date"), r.get("ticker")) for r in logged}
        new = leader_health.signal_rows(C, H, L, V, rs, ind_of, have, logged_at, O=O, catch_up_all=first_run)
        out["_lh_new"] = new
        rows = logged + [dict(zip(leader_health.LH_SIGNAL_COLS, r)) for r in new]
        try:
            block["live"] = leader_health.score([{k: "" if v is None else str(v) for k, v in r.items()} for r in rows],
                                                C, L, O)
        except Exception as e:  # noqa: BLE001  (never fatal: the card ships without the live line)
            print(f"::warning::theme_radar: leader-health live tally failed, left out this run: {e!r}")
    return out


# radar_waves.json carries, besides each basket's burst series (Today wave line, Picks ⚡ chip):
#   market: {tt, tt_n, nh} per session, summed over INDUSTRIES (a stock is in one industry, so no
#           double count; themes overlap) → the Today "Trend template" line (LEADERS-TAPE);
#   tt_now: [passing, with a full read] per industry on the last session → the Picks "TT n/m"
#           chip (LEADERS-PICKS).
# Only the last session per industry, not the series: the series for 145 industries would
# triple the file (~54 → ~170 KB) for a chip that shows one number.
WAVES_MARKET_KEYS = ("tt", "tt_n", "nh")
# RS-LINE-RADAR (schema 5): the RS line counts join `market` when every industry has them, and
# `rsl_names` lists today's tickers with the RS line at a 52-week high ("high") and, of those, the
# ones whose price isn't at its own high ("lead") — a few hundred tickers, ~2 KB, so the Picks
# chip doesn't need the 800 KB full file.
WAVES_RSL_KEYS = ("rsl", "rslp")


def waves_payload(payload: dict) -> dict:
    """PURE. The Today/Picks slice of the radar: dates, coverage, each basket's burst counts
    (shaped like radar_recent.json so radarFacts() reads either file), the industry-summed
    template series `market` and each industry's last-session `tt_now` (schema 4+ only)."""
    out = {"schema": payload["schema"], "generated_at": payload["generated_at"],
           "coverage": payload.get("coverage"), "dates": payload["dates"], "baskets": {}}
    for bt, bs in payload["baskets"].items():
        out["baskets"][bt] = {}
        for k, v in bs.items():
            w = {"burst": v["burst"]}
            if bt == BASKET_TYPE_INDUSTRY and v.get("tt") and v.get("tt_n"):
                w["tt_now"] = [v["tt"][-1], v["tt_n"][-1]]
            out["baskets"][bt][k] = w
    ind = payload["baskets"].get(BASKET_TYPE_INDUSTRY, {})
    n = len(payload["dates"])
    if ind and all(all(len(v.get(f) or []) == n for f in WAVES_MARKET_KEYS) for v in ind.values()):
        out["market"] = {f: [int(sum(v[f][i] for v in ind.values())) for i in range(n)]
                         for f in WAVES_MARKET_KEYS}
        if all(all(len(v.get(f) or []) == n for f in WAVES_RSL_KEYS) for v in ind.values()):
            out["market"].update({f: [int(sum(v[f][i] for v in ind.values())) for i in range(n)]
                                  for f in WAVES_RSL_KEYS})
    rn = rsl_names(payload)
    if rn is not None:
        out["rsl_names"] = rn
    mr = m40_ranks(payload)
    if mr is not None:
        out["m40_ranks"] = mr
    if payload.get("rested") is not None:
        out["rested"] = payload["rested"]
    if payload.get("reclaims") is not None:
        out["reclaims"] = payload["reclaims"]
    if payload.get("leader_health") is not None:
        out["leader_health"] = payload["leader_health"]
    for k in ("emergence", "fallen"):   # LEADER-EDGES (schema 10); group_slope stays in radar_recent.json
        if payload.get(k) is not None:
            out[k] = payload[k]
    for k in ("stack", "vars", "vars_switch", "character", "narrow"):
        if payload.get(k) is not None:
            out[k] = payload[k]
    return out


def m40_ranks(payload: dict, max_rank: int = MOM_WAVES_MAX_RANK) -> dict | None:
    """PURE. {ticker: m40r} for ranks 1..max_rank, or None when the file has no m40r field."""
    F = payload.get("name_fields") or []
    if "m40r" not in F:
        return None
    i = F.index("m40r")
    return {t: row[i] for t, row in sorted((payload.get("names") or {}).items(), key=lambda x: (x[1][i] or 1e9))
            if isinstance(row[i], int) and row[i] <= max_rank}


def rsl_names(payload: dict) -> dict | None:
    """PURE. Today's tickers with the RS line at a 52-week high → {"high": [...], "lead": [...]}
    (lead = also not at a 52-week closing high in price; a subset of high), or None when the
    names table has no rsl field or no name has a value (benchmark didn't load)."""
    F = payload.get("name_fields") or []
    if "rsl" not in F or "nh" not in F:
        return None
    ir, ih, it = F.index("rsl"), F.index("nh"), F.index("tt") if "tt" in F else None
    rows = payload.get("names") or {}
    if not any(r[ir] is not None for r in rows.values()):
        return None
    high = sorted(t for t, r in rows.items() if r[ir] == 0)
    lead = [t for t in high if rows[t][ih] == 0 and (it is None or rows[t][it] is not None)]
    return {"high": high, "lead": lead}


# ── Driver ──────────────────────────────────────────────────────────────────
def fetch_bench(sym: str = RS_BENCH_SYMBOL, cache_dir: Path | None = None, get_json=_get_json,
                throttle: Throttle | None = None) -> pd.DataFrame | None:
    """The RS line benchmark's bars (one more chart request). Never fatal: None + a warning,
    and the run writes the radar without the RS line fields."""
    payload = fetch_one(sym, get_json=get_json, cache_dir=cache_dir, throttle=throttle or Throttle())
    df = bars_from_chart(payload) if payload else None
    if df is None or not len(df):
        print(f"::warning::theme_radar: {sym} didn't load; " + ("RS line fields left out this run" if sym == RS_BENCH_SYMBOL
                                                                else "the fields that read it are left out this run"))
        return None
    return df


def load_baskets() -> dict[str, dict[str, list[str]]]:
    out = {}
    ind = json.loads(MEMBERS_JSON.read_text()) if MEMBERS_JSON.exists() else None
    if ind and ind.get("industries"):
        out[BASKET_TYPE_INDUSTRY] = ind["industries"]
    th = json.loads(THEME_MEMBERS_JSON.read_text()) if THEME_MEMBERS_JSON.exists() else None
    if th and th.get("themes"):
        out[BASKET_TYPE_THEME] = theme_baskets(th["themes"], load_subthemes())
    return out


def existing_last_date(path: Path) -> str | None:
    """The newest session in an existing radar file, or None (missing/unreadable)."""
    try:
        dates = json.loads(path.read_text()).get("dates") or []
    except (OSError, ValueError, AttributeError):
        return None
    return dates[-1] if dates else None


def would_go_backwards(new_last: str, old_last: str | None) -> bool:
    """PURE. True when a new radar would end on an EARLIER session than the file it replaces.

    RADAR-NO-REWIND (2026-12-16): a pre-market rerun (05:15 ET, triggered by the late GitHub
    picks backstop) found Yahoo's newest daily close still null, dropped that session and
    replaced the 12-15 radar with a 12-14 one, so that evening's Top RS picks ranked on RS two
    sessions old. A run that ends earlier than the stored file keeps the stored file.
    """
    return old_last is not None and new_last < old_last


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, help="dir of {SYM}.json chart payloads: read if there, write if fetched")
    ap.add_argument("--dry-run", action="store_true", help="compute and print, write nothing")
    args = ap.parse_args(argv)

    baskets = load_baskets()
    if not baskets:
        print("::warning::theme_radar: no member files; nothing to do")
        return 0
    symbols = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v})
    t0 = time.time()
    throttle = Throttle()
    bars = fetch_bars(symbols, cache_dir=args.bars_cache, throttle=throttle)
    print(f"prices: {len(bars)} of {len(symbols)} symbols in {time.time() - t0:.0f}s "
          f"({throttle.not_found} not found, {throttle.limited} rate limits)")
    if len(bars) < MIN_SYMBOL_SHARE * len(symbols):
        print(f"::error::theme_radar: only {len(bars)} of {len(symbols)} symbols loaded "
              f"(need {MIN_SYMBOL_SHARE:.0%}); keeping the old radar files, the app shows them as behind")
        return 1
    now = _now_et()
    bars = {s: drop_unsettled(b, now) for s, b in bars.items()}
    bench = fetch_bench(cache_dir=args.bars_cache, throttle=throttle)
    bench = drop_unsettled(bench, now) if bench is not None else None
    qqq = fetch_bench(NN_QQQ_SYMBOL, cache_dir=args.bars_cache, throttle=throttle)   # NARROW-NET-ZONE's off-high rule
    qqq = drop_unsettled(qqq, now) if qqq is not None else None
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prev_rested = None
    try:
        prev_rested = json.loads(RADAR_WAVES_JSON.read_text()).get("rested") if RADAR_WAVES_JSON.exists() else None
    except (OSError, ValueError):
        prev_rested = None   # never fatal: without it a trigger on a name that slipped out of the top 20 is missed
    lh_first = not leader_health.LH_SIGNALS_CSV.exists()   # the log's first run catches up since LH_LIVE_FROM
    try:
        lh_logged = leader_health.read_signals()
    except (OSError, ValueError) as e:
        print(f"::warning::theme_radar: leader-health signal log not read, no live tally this run: {e!r}")
        lh_logged = None
    payload = build_payload(baskets, bars, generated_at=stamp, symbols_total=len(symbols), bench=bench, qqq=qqq,
                            prev_rested=prev_rested, lh_logged=lh_logged, lh_first_run=lh_first, caps=load_caps(),
                            industries=load_industries())
    lh_new = payload.pop("_lh_new", None)   # None: the block failed or the log wasn't read; write nothing (keeps the catch-up)
    if not payload["dates"]:
        print("::error::theme_radar: no session left after dropping thin ones; keeping the old radar files")
        return 1
    latest = payload["dates"][-1] if payload["dates"] else "-"
    for btype, bs in payload["baskets"].items():
        hot = sorted(((v["burst"][-1], k) for k, v in bs.items()), reverse=True)[:5]
        print(f"{btype}: {len(bs)} baskets; most burst names on {latest}: "
              + ", ".join(f"{k} {c}" for c, k in hot))
    if args.dry_run:
        return 0
    old_last = existing_last_date(RADAR_JSON)
    if would_go_backwards(latest, old_last):
        print(f"::warning::theme_radar: this run ends on {latest}, the stored radar on {old_last}; "
              "keeping the stored files (RADAR-NO-REWIND)")
        return 0
    RADAR_JSON.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    RADAR_WAVES_JSON.write_text(json.dumps(waves_payload(payload), separators=(",", ":")) + "\n")
    print(f"wrote {RADAR_JSON.relative_to(THEMES_DIR.parent.parent)} ({RADAR_JSON.stat().st_size // 1024} KB)")
    rl = payload.get("rested") or {}
    n_rl = append_rested_signals(rl, logged_at=payload.get("generated_at"))
    print(f"rested legs on {rl.get('date')}: " + ", ".join(f"{t} {it['st']}" for t, it in (rl.get("items") or {}).items())
          + f"; {n_rl} new signal(s) logged")
    n_lh = leader_health.append_signals(lh_new) if lh_new is not None else 0
    lh = payload.get("leader_health") or {}
    print(f"leader health on {lh.get('date')}: {len(lh.get('items') or {})} leaders in a 15% pullback, "
          f"{len(lh.get('gone') or {})} left lately; {n_lh} new signal row(s) logged")
    em, fl, gs = (payload.get(k) or {} for k in ("emergence", "fallen", "group_slope"))
    print(f"leader edges: early-emergence list {(em.get('n') or {}).get('flag')} (+{(em.get('n') or {}).get('watch')} at 4 points); "
          f"ex-leader comebacks {len(fl.get('items') or {})}, armed {fl.get('n_armed')}; "
          f"group takeoffs {len(gs.get('takeoff') or [])}")
    vd, i_rs = payload.get("vars"), NAME_FIELDS.index("rs")
    n_vd = vars_days.append_log(vd, {t: v[i_rs] for t, v in payload["names"].items()})
    print(f"VARS days on {(vd or {}).get('date')}: {(vd or {}).get('n')} RS 90+ names ranked; {n_vd} logged")
    vs = payload.get("vars_switch") or {}
    n_vs = vars_switch.append_log(payload.get("vars_switch"))
    print(f"VARS switch on {vs.get('date')}: {vs.get('state')} (mega {vs.get('mega')}, {vs.get('p_mega')} of its past; fast {vs.get('fast')}); "
          f"{vs.get('n_big')} $5B+ names; {n_vs} logged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
