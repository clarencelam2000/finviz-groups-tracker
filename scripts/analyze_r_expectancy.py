"""R-multiple expectancy per pick, by entry setup (issue #404, PICKS-4B first slice).

Question: for each way the owner enters a pick, how many R do winners make versus losers,
and what is the average R per trade?

Every setup is tried on the session AFTER the pick date only (ENTRY_WINDOW_SESSIONS = 1):
the pick list rebuilds nightly, so a name still on tomorrow's list is tested again tomorrow.
1R = fill - stop. Setups (owner definitions, 2026-12-06 chat):

  pdh            buy-stop at the pick day's High; stop = the pick day's Low (the Morning
                 ticket default). Filters are carried as columns, not separate setups:
                 red_prior (pick-day close below the prior close), rsi3 (Wilder RSI(3) at
                 the pick-day close), tight (5-day mean range/ATR < 1.0, the app's Coiled test).
  uar_<level>    undercut and rally: the session trades below <level>, then crosses back
                 above it; buy the cross at <level>; stop = the session low so far.
                 Levels: prior_low (pick-day Low), ema21 and sma50 (as of the pick-day close,
                 only when the pick closed above them) and swing_low (the latest pivot low
                 below the pick-day close: a low under the SWING_WING bars on each side,
                 within SWING_LOOKBACK sessions).
                 Two timings: `uar_<level>` = first 30-minute close back above the level,
                 bought at that close (where archived; the owner buys the cross itself, which
                 30-minute bars can't order against a deeper low);
                 `uar_<level>_close` = daily bars, the session closes back above the level,
                 bought at the close (stop = the day's low). The daily one exists for every
                 date; the 30-minute one only from the start of the bar archive (2026-09-11).
  orh30          30-minute opening range (09:30 bar) high break: the first 30-minute close
                 above it, filled at that close (the owner's trigger is a 5-minute close;
                 30-minute bars are the finest archived, so the fill is later and usually
                 worse). Stop = the opening range low.
  rmvp           RMVP pivot break (RMVP-STUDY, 2026-12-15): the owner's locked RMVP spec
                 (scripts/rmvp.py) on daily bars up to the pick-day close; the nearest live
                 level above that close is a buy-stop, stop = its coil low. 30-minute fill
                 where archived (daily bar otherwise), like pdh. `rmvp_pdl` = same trigger,
                 stop = the pick-day Low (only when that is below the level): same stop as pdh,
                 so the two compare the trigger alone. `rmvp5` / `rmvp5_pdl` = 5-minute fills.
  pivot30        the owner's "V6b": after a string of >= PIVOT_MIN_RED red 30-minute bars,
                 the most recent green bar's high is the trigger (a newer green bar redraws
                 it); stop = that green bar's low; a 30-minute close below the red string's
                 low voids the setup, before or after the fill.

Exits (pass 1, per EXIT_RULES): the stop (at the open if the session gaps through it), or
a daily close below the 21EMA (`ema21`) or below the 50SMA (`sma50`), at that close.
Trades still open at the end of the data are marked to the last close and flagged `open`.
Passes 2 (the worker-positions advance.js engine) and 3 (Ariel-style trims + MA trail) are
tracked as R-EXP-ENGINE / R-EXP-ARIEL in .session/SPRINT.md.

Order inside a session: 30-minute bars decide it where archived. A 30-minute bar that both
fills and touches the stop is scored as a stop-out and counted `ambiguous`; on dates without
30-minute bars the same applies to the whole daily bar.

Headline numbers collapse to one value per pick date, then average across dates
(alpha-study working agreement). Tape split (chop / trend) reuses
analyze_signals.efficiency_series on SPY, split at the median.

Usage:
    python3 scripts/analyze_r_expectancy.py              # fetch missing daily bars, report
    python3 scripts/analyze_r_expectancy.py --no-fetch   # cached daily bars only
    python3 scripts/analyze_r_expectancy.py --no-focus   # skip the Focus-list slice
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import math
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import picks_store  # noqa: E402
import rmvp  # noqa: E402
import price_history  # noqa: E402
import yahoo_splits  # noqa: E402
from picks_config import PICKS_HISTORY_DIR  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BENCHMARK_CSV = ROOT / "data" / "benchmark" / "snapshots.csv"
# CACHE_DIR — raw Yahoo daily chart JSON per symbol, the Focus-membership cache and the
# trades output. Under the gitignored exports/: daily bars are re-fetchable (ADR-015).
CACHE_DIR = ROOT / "exports" / "r_expectancy"
TRADES_CSV = CACHE_DIR / "r_trades.csv"

# DAILY_CHART_URL — 2y of daily bars: room for the 50SMA warm-up before the first pick
# (2026-06-25) plus every forward window, for well over a year before it needs widening.
DAILY_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d&events=split"
# BARS_REF — git ref of the orphan 30-minute archive branch (archive_bars.py, ADR-015).
BARS_REF = "origin/bars"

# ENTRY_WINDOW_SESSIONS — sessions after the pick date in which an entry may happen. Only 1
# is implemented: the pick list rebuilds nightly, so a re-picked name gets its own test.
ENTRY_WINDOW_SESSIONS = 1
# EXIT_RULES — management rules scored side by side on every filled entry:
#   "ema21" / "sma50": pass 1 — the stop, or the first daily close below that MA.
#   "engine": pass 2 — the owner's real management, a line-for-line port of
#             worker-positions/src/advance.js advance() with ENGINE_CONFIG defaults
#             (first stop, to entry once the high reaches +3R; close below the 50SMA, 3-ATR one-day drop, 10% trims at each whole ATR level
#             >= 7 above the 50SMA). ENGINE-RULES + TWO-CLOSE-RULE, 2026-12-23. Studies published before that
#             ran the older rules (20SMA/50SMA trailing stop, breakeven at +1R, two-close exit): rerun them
#             with the env var ENGINE_RULES=v1. The +3R trim suggestion is advice, not modeled.
#   "ariel": pass 3 — Ariel-style (secondhand sources, knowledge/r-expectancy-2026-12.md):
#            cut at the close of the session after entry if below the fill, trim
#            ARIEL_TRIM_FRAC at the close of entry session + ARIEL_TRIM_AFTER if in profit
#            (stop -> breakeven), trail the rest on a close below the 10SMA.
EXIT_RULES = ["ema21", "sma50", "engine", "ariel"]
# Engine constants mirror worker-positions ENGINE_CONFIG (keep in step if those change).
# Guarded by tests/test_engine_parity.py (REPO-GUARDS-2): the constants are compared with
# advance.js, and _manage_engine is run on the shared fixture tests/fixtures/engine_parity.json
# that advance.js generates (worker-positions/test/parity/gen_engine_parity.mjs).
ENGINE_BREAKEVEN_R = 3.0
ENGINE_TRIM_START_ATR, ENGINE_TRIM_PCT = 7, 0.1
# Closes in a row below the 20SMA that exit; 999 = off (default since TWO-CLOSE-RULE, 2026-12-23; 2 before).
ENGINE_TWO_CLOSE_EXIT = 999
# PRE_WIDEN_TRAIL (advance.js, ENGINE-20SMA-TAIL): what trails the stop while the wanted basis is the 20MA.
# "none" (default since ENGINE-RULES, 2026-12-23) = no 20SMA trail, stop stays at max(first stop,
# breakeven floor); "20ma" = trail the 20SMA. Per-trade override: entry["engine_cfg"].
ENGINE_PRE_WIDEN_TRAIL = "none"
# WIDEN_TRAIL_BASIS (advance.js): True = trail the stop on the 50SMA once it is above entry. False since
# ENGINE-RULES: only a close below the 50SMA exits.
ENGINE_WIDEN_TRAIL_BASIS = False
# The rules before ENGINE-RULES. ENGINE_RULES=v1 in the environment applies them under every trade's own
# engine_cfg, so a study published before 2026-12-23 reruns to its published numbers.
ENGINE_RULES_V1 = {"BREAKEVEN_R": 1.0, "PRE_WIDEN_TRAIL": "20ma", "WIDEN_TRAIL_BASIS": True, "TWO_CLOSE_EXIT": 2}
ENGINE_BASE_CFG = ENGINE_RULES_V1 if os.environ.get("ENGINE_RULES") == "v1" else {}
# EXIT_SWITCH_R (advance.js, TOP-RS-EXIT-SWITCH, owner 2026-12-18): None = off. A number k makes the
# close-below hard exit use the 20SMA until the trade's peak intraday-high R has reached k, then the
# 50SMA (replaces the 50SMA hard exit). Per-trade override: entry["engine_cfg"]["EXIT_SWITCH_R"].
ENGINE_EXIT_SWITCH_R = None
# Top RS preset (owner 2026-12-17): the overrides the PWA sent for top_rs picks until 2026-12-23 (= the standard rules now)
# (docs/index.html TOP_RS_ENGINE_PRESET). Pass as entry["engine_cfg"] to study it.
TOP_RS_ENGINE_PRESET = {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}
# Top RS "20SMA close until +5R, then 50SMA" preset (docs/index.html TOP_RS_SWITCH_PRESET): initial
# stop only, no trail/breakeven/trims, close-based exits (the study also capped holds at 120 sessions).
TOP_RS_SWITCH_PRESET = {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none", "WIDEN_TRAIL_BASIS": False,
                        "BREAKEVEN_R": 999, "TRIM_START_ATR": 999, "SEVERE_BREAKDOWN_ATR": 999,
                        "EXIT_SWITCH_R": 5}
ENGINE_SEVERE_BREAKDOWN_ATR = 3.0
ARIEL_TRIM_AFTER = 2       # sessions after the entry session (entry = 0): trim at the 3rd close
ARIEL_TRIM_FRAC = 1 / 3
ARIEL_TRAIL_SMA = 10
EMA_SPAN = 21          # 21EMA, recursive, seeded with the first close (= price_history.ema_last)
SMA_WINDOW = 50
RSI_PERIOD = 3         # RSI(3), Wilder smoothing
RSI_CUTS = [30, 50, 70]  # fixed before the first run (owner idea: skip overheated PDH entries)
ATR_PERIOD = 14
TIGHT_BARS, TIGHT_RANGE_ATR = 5, 1.0   # = LAUNCH_TIGHT_RANGE_BARS / _RANGE_ATR in docs/index.html
SWING_WING = 2         # a swing low is lower than this many bars on each side
SWING_LOOKBACK = 20    # how far back (sessions) to look for the latest swing low
PIVOT_MIN_RED = 2      # red 30-minute bars needed to call it a pullback "string"
UAR_LEVELS = ["prior_low", "ema21", "sma50", "swing_low"]
# SLIPPAGE_ATR — execution cost per side, in ATR, charged on every trade (2026-12-06, owner:
# "tight U&R stops are a feature, 40R trades are what we look for"). R = (move - 2*slip) /
# (stop distance + slip): the entry fills `slip` worse and the stop-out exits `slip` worse, so a
# cents-wide stop still gives a large but finite R. This replaced the old 0.25-ATR risk floor,
# which shrank a real 0.1-ATR-stop winner by ~2.5x. Result is sensitive to it on U&R (U&R 21EMA,
# Ariel exit: 0 -> +34R noise, 0.02 -> +1.0R, 0.05 -> +0.07R), so it is a measured assumption to
# replace with the owner's real fills when available. 0.02 ATR = 6 cents on a $3-ATR stock.
SLIPPAGE_ATR = 0.02
# MIN_RISK_ATR — optional floor on the risk used for R (stop itself not moved). 0 = off since
# SLIPPAGE_ATR took over; pre-2026-12-06 runs used 0.25. `tiny` flags stops under TINY_STOP_ATR.
MIN_RISK_ATR = 0.0
TINY_STOP_ATR = 0.25

try:  # the Focus slice = the Morning scrape universe; track the live constants
    from collect_morning import MORNING_FOCUS_SCORE_FLOOR as FOCUS_SCORE_FLOOR  # noqa: E402
    from collect_morning import MORNING_FOCUS_TOP_N as FOCUS_TOP_N  # noqa: E402
except Exception:  # pragma: no cover
    FOCUS_TOP_N, FOCUS_SCORE_FLOOR = 100, 0.3


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

PICK_COLS = ["date", "list_category", "ticker", "Price", "High", "Low", "ATR"]


def load_picks(path: Path = PICKS_HISTORY_DIR) -> pd.DataFrame:
    """Picks history (all monthly files, via picks_store), only the columns this study
    needs. `path` may be the history folder or a single CSV file."""
    df = picks_store.load_history_df(path, usecols=PICK_COLS)
    for c in ["Price", "High", "Low", "ATR"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def bars_from_chart(payload) -> pd.DataFrame:
    """PURE. Yahoo chart JSON -> DataFrame[date, open, high, low, close], oldest first.
    Bars with a null OHLC field are dropped; dates are exchange-local (gmtoffset). Listed
    splits Yahoo left unadjusted are applied first (SPLIT-ADJ, yahoo_splits; nothing cut)."""
    try:
        res = yahoo_splits.cleaned(payload, trim=False)["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
        cols = [q.get(k) or [] for k in ("open", "high", "low", "close")]
        vol = q.get("volume") or []
    except (KeyError, IndexError, TypeError, ValueError):
        return pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"])
    rows = []
    for i, (ts, o, h, l, c) in enumerate(zip(stamps, *cols)):
        if None in (o, h, l, c):
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        v = vol[i] if i < len(vol) and vol[i] is not None else float("nan")
        rows.append((d, float(o), float(h), float(l), float(c), float(v)))
    df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume"])
    return df.drop_duplicates("date", keep="last").reset_index(drop=True)


def fetch_bars(tickers, cache_dir: Path = CACHE_DIR, fetch=None, delay_s=price_history.YAHOO_DELAY_S,
               refresh_after: str | None = None) -> dict:
    """{ticker: daily bars} from the JSON cache, fetching what is missing or stale.

    A cached payload is re-fetched when its last bar is older than `refresh_after`.
    `fetch(sym)` is injectable for tests; `fetch=False` means cache only."""
    if fetch is None:
        def fetch(sym):
            return price_history._default_fetch(sym, DAILY_CHART_URL)
    bars_dir = cache_dir / "bars"
    bars_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for i, t in enumerate(sorted(set(tickers))):
        sym = price_history.yahoo_symbol(t)
        path = bars_dir / f"{sym}.json"
        payload = None
        if path.exists():
            payload = json.loads(path.read_text())
            b = bars_from_chart(payload)
            if refresh_after and fetch is not False and (len(b) == 0 or b["date"].iloc[-1] < refresh_after):
                payload = None
        if payload is None and fetch is not False:
            try:
                payload = fetch(sym)
                path.write_text(json.dumps(payload))
            except Exception:
                payload = None
            if delay_s:
                time.sleep(delay_s)
        if payload is not None:
            b = bars_from_chart(payload)
            if len(b):
                out[t] = b
        if (i + 1) % 200 == 0:
            print(f"  bars: {i + 1} tickers checked", flush=True)
    return out


# 5-minute bars (R-EXP-5M). Yahoo serves 5m bars for ~60 days only, so they are cached
# raw (gzip JSON per symbol) under CACHE_DIR/bars5m, and archived weekly on the `bars` branch
# (5m/, since 2026-12-06). main() reads the archive and fills gaps from this cache.
INTRADAY_CHART_URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
                      "?range=60d&interval=5m")
INTRADAY_MINUTES = 5


def intraday_from_chart(payload, minutes: int = INTRADAY_MINUTES) -> dict:
    """PURE. Yahoo intraday chart JSON -> {date: DataFrame[time, open, high, low, close]}.
    Regular-session bars on the `minutes` grid (09:30 .. 16:00 - minutes), exchange time
    zone (DST-safe); null OHLC bars dropped. The last, possibly unfinished, bar of the
    current session is the caller's problem (studies only read settled sessions)."""
    from zoneinfo import ZoneInfo
    try:
        res = payload["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        tz = ZoneInfo((res.get("meta") or {}).get("exchangeTimezoneName") or "America/New_York")
    except (KeyError, IndexError, TypeError, ValueError):
        return {}
    rows = []
    last = 16 * 60 - minutes
    for i, ts in enumerate(stamps):
        vals = [(q.get(k) or [None] * (i + 1))[i] if i < len(q.get(k) or []) else None
                for k in ("open", "high", "low", "close")]
        if any(v is None for v in vals):
            continue
        t = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(tz)
        m = t.hour * 60 + t.minute
        if t.minute % minutes or not (9 * 60 + 30 <= m <= last):
            continue
        rows.append((t.strftime("%Y-%m-%d"), t.strftime("%H:%M"), *map(float, vals)))
    if not rows:
        return {}
    df = pd.DataFrame(rows, columns=["date", "time", "open", "high", "low", "close"])
    df = df.drop_duplicates(["date", "time"], keep="last")
    return {d: g.drop(columns="date").reset_index(drop=True) for d, g in df.groupby("date")}


def fetch_intraday(tickers, cache_dir: Path = CACHE_DIR, fetch=None, delay_s=price_history.YAHOO_DELAY_S) -> dict:
    """{(ticker, date): 5-minute bars} from the gzip cache, fetching symbols not cached yet.
    `fetch=False` = cache only. Failures are skipped (a ticker with no bars is no trade)."""
    if fetch is None:
        def fetch(sym):
            return price_history._default_fetch(sym, INTRADAY_CHART_URL)
    d5 = cache_dir / "bars5m"
    d5.mkdir(parents=True, exist_ok=True)
    out = {}
    for i, t in enumerate(sorted(set(tickers))):
        sym = price_history.yahoo_symbol(t)
        path = d5 / f"{sym}.json.gz"
        payload = None
        if path.exists():
            payload = json.loads(gzip.decompress(path.read_bytes()))
        elif fetch is not False:
            try:
                payload = fetch(sym)
                path.write_bytes(gzip.compress(json.dumps(payload).encode()))
            except Exception:
                payload = None
            if delay_s:
                time.sleep(delay_s)
        if payload is not None:
            for d, g in intraday_from_chart(payload).items():
                out[(t, d)] = g
        if (i + 1) % 200 == 0:
            print(f"  5m bars: {i + 1} tickers checked", flush=True)
    return out


def load_5m_archive(ref: str = BARS_REF, repo: Path = ROOT) -> dict:
    """{(ticker, date): 5-minute bars} from the `bars` branch's 5m/ folder (R-EXP-5M-ARCHIVE,
    seeded 2026-12-06 from 2026-09-11; weekly after). Same shape as fetch_intraday()."""
    return load_30m(ref, repo, subdir="5m")


# 1-minute bars (R-EXP-1M): Yahoo serves them ~30 days back, at most ~7 days per request.
# Used only to settle the bar-ordering question on the most recent sessions.
ONE_MIN_CHART_URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
                     "?interval=1m&period1={p1}&period2={p2}")


def fetch_1m(ticker_dates, cache_dir: Path = CACHE_DIR, fetch=None, delay_s=price_history.YAHOO_DELAY_S) -> dict:
    """{(ticker, date): 1-minute bars} for the given (ticker, date) pairs, one request per
    ticker per Monday-start week, cached gzip under CACHE_DIR/bars1m. `fetch=False` = cache
    only; `fetch(url)` is injectable."""
    import calendar
    if fetch is None:
        def fetch(url):
            req = __import__("urllib.request").request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with __import__("urllib.request").request.urlopen(req, timeout=price_history.YAHOO_TIMEOUT_S) as r:
                return json.load(r)
    d1 = cache_dir / "bars1m"
    d1.mkdir(parents=True, exist_ok=True)
    weeks = {}
    for t, d in ticker_dates:
        day = datetime.strptime(d, "%Y-%m-%d")
        weeks.setdefault((t, (day - timedelta(days=day.weekday())).strftime("%Y-%m-%d")), set()).add(d)
    out = {}
    for i, ((t, wk), days_) in enumerate(sorted(weeks.items())):
        sym = price_history.yahoo_symbol(t)
        path = d1 / f"{sym}_{wk}.json.gz"
        payload = None
        if path.exists():
            payload = json.loads(gzip.decompress(path.read_bytes()))
        elif fetch is not False:
            start = datetime.strptime(wk, "%Y-%m-%d")
            p1 = calendar.timegm(start.timetuple())
            p2 = calendar.timegm((start + timedelta(days=6)).timetuple())
            try:
                payload = fetch(ONE_MIN_CHART_URL.format(sym=sym, p1=p1, p2=p2))
                path.write_bytes(gzip.compress(json.dumps(payload).encode()))
            except Exception:
                payload = None
            if delay_s:
                time.sleep(delay_s)
        if payload is not None:
            for d, g in intraday_from_chart(payload, 1).items():
                if d in days_:
                    out[(t, d)] = g
        if (i + 1) % 100 == 0:
            print(f"  1m bars: {i + 1} ticker-weeks checked", flush=True)
    return out


def _load_1m_cache(cache_dir: Path = CACHE_DIR) -> dict:
    """Every cached 1-minute session (bars1m/*.json.gz), {(ticker, date): bars}."""
    out = {}
    for path in sorted((cache_dir / "bars1m").glob("*.json.gz")):
        t = path.name.rsplit("_", 1)[0]
        for d, g in intraday_from_chart(json.loads(gzip.decompress(path.read_bytes())), 1).items():
            out[(t, d)] = g
    return out


def load_30m(ref: str = BARS_REF, repo: Path = ROOT, subdir: str = "30m") -> dict:
    """{(ticker, date): DataFrame[time, open, high, low, close]} from the bars branch.

    Reads every <subdir>/*.csv.gz (30m, or 5m via load_5m_archive) with `git show` (no
    checkout), dedupes on (ticker, ts_et) keeping the last fetch, as the archive's README asks
    readers to. Missing branch -> {}. Only files under `subdir/` are read: the branch holds
    both 30m/ and 5m/ since 2026-12-06, and mixing them would corrupt the bars."""
    try:
        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref], cwd=repo,
                               capture_output=True, text=True, check=True).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}
    frames = []
    for n in names:
        if not (n.startswith(subdir + "/") and n.endswith(".csv.gz")):
            continue
        raw = subprocess.run(["git", "show", f"{ref}:{n}"], cwd=repo, capture_output=True, check=True).stdout
        frames.append(pd.read_csv(io.BytesIO(gzip.decompress(raw))))
    if not frames:
        return {}
    df = pd.concat(frames, ignore_index=True).sort_values(["ticker", "ts_et", "fetched_at"])
    df = df.drop_duplicates(["ticker", "ts_et"], keep="last")
    df["date"], df["time"] = df["ts_et"].str[:10], df["ts_et"].str[11:16]
    cols = ["time", "open", "high", "low", "close"]
    return {k: g[cols].reset_index(drop=True) for k, g in df.groupby(["ticker", "date"], sort=False)}


# ---------------------------------------------------------------------------
# Indicators (pure)
# ---------------------------------------------------------------------------

def rsi_wilder(close: pd.Series, period: int = RSI_PERIOD) -> pd.Series:
    d = close.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss)
    rsi[loss == 0] = 100.0
    rsi.iloc[:period] = np.nan
    return rsi


def add_indicators(b: pd.DataFrame) -> pd.DataFrame:
    """Daily bars + ema21, sma50, rsi3, atr14 (Wilder) and range_atr5 (5-day mean range/ATR)."""
    b = b.copy()
    c, h, l = b["close"], b["high"], b["low"]
    b["ema21"] = c.ewm(span=EMA_SPAN, adjust=False).mean()
    b["sma50"] = c.rolling(SMA_WINDOW).mean()
    b["sma20"] = c.rolling(20).mean()
    b["sma10"] = c.rolling(ARIEL_TRAIL_SMA).mean()
    b["rsi3"] = rsi_wilder(c)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / ATR_PERIOD, adjust=False).mean()
    b["atr14"] = atr
    b["range_atr5"] = ((h - l) / atr).rolling(TIGHT_BARS).mean()
    return b


def swing_low(lows: np.ndarray, close_now: float, i: int, wing: int = SWING_WING,
              lookback: int = SWING_LOOKBACK) -> float:
    """Latest pivot low below `close_now`, confirmed by bar i (needs `wing` bars after it)."""
    for j in range(i - wing, max(wing, i - lookback) - 1, -1):
        left, right = lows[j - wing:j], lows[j + 1:j + wing + 1]
        if lows[j] < left.min() and lows[j] <= right.min() and lows[j] < close_now:
            return float(lows[j])
    return float("nan")


def _nan(x) -> bool:
    try:
        return math.isnan(float(x))
    except (TypeError, ValueError):
        return True


# ---------------------------------------------------------------------------
# Entries (pure). Each returns None (no trade) or
# {fill, stop, bar: index of the fill bar in `ib` or None, ambiguous, void}
# ---------------------------------------------------------------------------

def entry_pdh_daily(day, trigger, stop):
    if _nan(trigger) or _nan(stop) or trigger <= stop or day["high"] < trigger:
        return None
    if day["open"] <= stop:
        return None  # opened through the stop before any breakout
    return {"fill": max(day["open"], trigger), "stop": stop, "bar": None,
            "ambiguous": bool(day["low"] <= stop), "void": None}


def entry_pdh_30m(ib, trigger, stop):
    if _nan(trigger) or _nan(stop) or trigger <= stop:
        return None
    for k, r in enumerate(ib.itertuples(index=False)):
        if r.open <= stop:
            return None
        if r.high >= trigger:
            return {"fill": max(r.open, trigger), "stop": stop, "bar": k,
                    "ambiguous": bool(r.low <= stop), "void": None}
        if r.low <= stop:
            return None  # stop broke first: plan invalidated
    return None


def entry_uar_daily(day, level):
    """Undercut and rally, daily timing: the session trades below the level and closes back
    above it; buy AT THE CLOSE (the 15:30 pre-close read), stop = the day's low. Filling at
    the level instead would only count reclaims that held, which is hindsight."""
    if _nan(level) or not (day["low"] < level < day["close"]):
        return None
    return {"fill": float(day["close"]), "stop": float(day["low"]), "bar": None, "ambiguous": False, "void": None}


def entry_uar_30m(ib, level):
    """Undercut and rally on 30-minute bars: after the session trades below the level, buy
    the first 30-minute CLOSE back above it, at that close; stop = the session low so far.
    The owner buys the cross itself, but a 30-minute bar can't show whether a deeper low
    came after the cross, so the close is the earliest point where fill and stop are both
    known (same treatment as orh30)."""
    if _nan(level) or len(ib) == 0:
        return None
    under, low_so_far = False, float("inf")
    for k, r in enumerate(ib.itertuples(index=False)):
        low_so_far = min(low_so_far, r.low)
        under = under or r.low < level
        if under and r.close > level:
            return {"fill": float(r.close), "stop": low_so_far, "bar": k, "ambiguous": False, "void": None}
    return None


def entry_orh30(ib):
    if len(ib) < 2 or ib["time"].iloc[0] != "09:30":
        return None
    orh, orl = ib["high"].iloc[0], ib["low"].iloc[0]
    if orh <= orl:
        return None
    for k in range(1, len(ib)):
        if ib["close"].iloc[k] > orh:
            return {"fill": float(ib["close"].iloc[k]), "stop": float(orl), "bar": k,
                    "ambiguous": False, "void": None}
    return None


def entry_uar_5m(ib, level):
    """Undercut and rally on 5-minute bars, bought on the cross back above the level (the
    owner's entry). Fill at the level (or the bar open if it opened above it); stop = the
    session low so far INCLUDING the cross bar (assumes the low came before the cross —
    at 5 minutes the alternative order is a small effect, and the owner's call is that it
    doesn't matter). A bar that dips under and closes back above in one go counts too."""
    if _nan(level) or ib is None or len(ib) == 0:
        return None
    under, low_so_far = False, float("inf")
    for k, r in enumerate(ib.itertuples(index=False)):
        low_before, low_so_far = low_so_far, min(low_so_far, r.low)
        if not under:
            if r.low < level:
                under = True
                if r.close > level:
                    return {"fill": float(level), "stop": low_so_far, "bar": k, "ambiguous": False,
                            "void": None, "order_risk": True}
            continue
        if r.high > level:
            # order_risk: this bar also made a new session low, so it may have crossed first
            # and then broken the earlier low (a stop-out). The *_worst setups score it so.
            return {"fill": float(max(r.open, level)), "stop": low_so_far, "bar": k, "ambiguous": False,
                    "void": None, "order_risk": bool(r.low < low_before)}
    return None


def entry_orh5(ib, or_minutes: int = 30):
    """Owner's ORH: opening range = 09:30-10:00 (from 5-minute bars); buy the first
    5-minute CLOSE above the OR high, at that close; stop = OR low."""
    if ib is None or len(ib) < 2 or ib["time"].iloc[0] != "09:30":
        return None
    end = f"{9 + (30 + or_minutes) // 60:02d}:{(30 + or_minutes) % 60:02d}"
    orb = ib[ib["time"] < end]
    if len(orb) < or_minutes // INTRADAY_MINUTES:
        return None
    orh, orl = orb["high"].max(), orb["low"].min()
    for k in range(len(orb), len(ib)):
        if ib["close"].iloc[k] > orh:
            return {"fill": float(ib["close"].iloc[k]), "stop": float(orl), "bar": k,
                    "ambiguous": False, "void": None}
    return None


def entry_pivot30(ib, min_red: int = PIVOT_MIN_RED):
    """Owner's V6b on 30-minute bars (see module docstring)."""
    reds, run_low = 0, float("inf")       # current consecutive red run
    setup_low = None                      # low of the red string(s) behind an armed setup
    trigger = green_low = None
    for k, r in enumerate(ib.itertuples(index=False)):
        if trigger is not None and r.high > trigger:
            if r.open <= green_low:
                return None
            return {"fill": max(r.open, trigger), "stop": float(green_low), "bar": k,
                    "ambiguous": bool(r.low <= green_low), "void": float(setup_low)}
        if setup_low is not None and r.close < setup_low:
            setup_low = trigger = green_low = None   # pullback became a breakdown
        if r.close < r.open:                          # red
            reds, run_low = reds + 1, min(run_low, r.low)
            if setup_low is not None:
                setup_low = min(setup_low, r.low)
        elif r.close > r.open:                        # green
            if reds >= min_red:
                setup_low = run_low if setup_low is None else min(setup_low, run_low)
            if setup_low is not None:
                trigger, green_low = float(r.high), float(r.low)
            reds, run_low = 0, float("inf")
    return None


# ---------------------------------------------------------------------------
# Exit (pure)
# ---------------------------------------------------------------------------

def manage(entry: dict, days: pd.DataFrame, ib, exit_ma: str) -> dict | None:
    """Walk a filled trade forward. `days` = daily bars from the entry session onward (with
    the indicator columns); `ib` = the entry session's intraday bars or None. `exit_ma` is
    one of EXIT_RULES.

    Returns {r, mfe, hold, reason, open} with r on the raw stop distance (risk_units
    re-floors it); hold counts sessions incl. the entry session. With trims, r is the
    blended result of the whole position (trimmed pieces at their trim prices)."""
    fill, stop = entry["fill"], entry["stop"]
    risk = fill - stop
    if risk <= 0 or len(days) == 0:
        return None
    best = fill

    def done(px, k, reason, is_open=False, sold=0.0, proceeds=0.0):
        r = (proceeds + (1 - sold) * px - fill) / risk
        return {"r": r, "mfe": (best - fill) / risk, "hold": k + 1, "reason": reason, "open": is_open}

    if entry["ambiguous"]:
        return done(stop, 0, "stop_ambiguous")
    # Entry session after the fill: the broker stop is live; the setup's void rule applies.
    if ib is not None and entry["bar"] is not None:
        for r in ib.iloc[entry["bar"] + 1:].itertuples(index=False):
            if r.open <= stop:
                return done(r.open, 0, "stop_gap")
            if r.low <= stop:
                return done(stop, 0, "stop")
            best = max(best, r.high)
            if entry["void"] is not None and r.close < entry["void"]:
                return done(r.close, 0, "void")
        best = max(best, ib["close"].iloc[-1])
    else:
        best = max(best, days["high"].iloc[0])
    col = {k: days[k].to_numpy() for k in ("open", "high", "low", "close")}
    if exit_ma == "engine":
        return _manage_engine(entry, days, col, best, done)
    if exit_ma == "ariel":
        return _manage_ariel(entry, days, col, best, done)
    o, h, l, c = col["open"], col["high"], col["low"], col["close"]
    ma = days[exit_ma].to_numpy()
    if c[0] < ma[0]:
        return done(c[0], 0, exit_ma)
    for k in range(1, len(c)):
        if o[k] <= stop:
            return done(o[k], k, "stop_gap")
        if l[k] <= stop:
            return done(stop, k, "stop")
        best = max(best, h[k])
        if c[k] < ma[k]:
            return done(c[k], k, exit_ma)
    return done(c[-1], len(c) - 1, "open", is_open=True)


def _ok(x) -> bool:
    return x is not None and not (isinstance(x, float) and math.isnan(x))


def _manage_engine(entry, days, col, best, done):
    """advance.js advance() folded over the bars after the entry session (the sweep never
    advances the entry-day bar). Exit prices: stop (or the open on a gap), else the close."""
    fill, stop0 = entry["fill"], entry["stop"]
    risk = fill - stop0
    o, h, l, c = col["open"], col["high"], col["low"], col["close"]
    s20, s50, atr = (days[k].to_numpy() for k in ("sma20", "sma50", "atr14"))
    ecfg = {**ENGINE_BASE_CFG, **(entry.get("engine_cfg") or {})}  # per-position meta.config overrides (see ENGINE_PRE_WIDEN_TRAIL)
    two_close = ecfg.get("TWO_CLOSE_EXIT", ENGINE_TWO_CLOSE_EXIT)
    pre_widen = ecfg.get("PRE_WIDEN_TRAIL", ENGINE_PRE_WIDEN_TRAIL)
    widen_on = ecfg.get("WIDEN_TRAIL_BASIS", ENGINE_WIDEN_TRAIL_BASIS)
    be_r = ecfg.get("BREAKEVEN_R", ENGINE_BREAKEVEN_R)
    trim_start = ecfg.get("TRIM_START_ATR", ENGINE_TRIM_START_ATR)
    severe = ecfg.get("SEVERE_BREAKDOWN_ATR", ENGINE_SEVERE_BREAKDOWN_ATR)
    switch_r = ecfg.get("EXIT_SWITCH_R", ENGINE_EXIT_SWITCH_R)
    peak_r = None
    cur, floor, basis, caution, top_trim = stop0, stop0, "20ma", 0, 0
    qty, proceeds = 1.0, 0.0
    for k in range(1, len(c)):
        sold = 1 - qty
        if l[k] <= cur:
            gap = o[k] < cur
            return {**done(o[k] if gap else cur, k, "gap_down_below_stop" if gap else "stop_hit",
                           sold=sold, proceeds=proceeds), "mfe": (max(best, h[k]) - fill) / risk}
        best = max(best, h[k])
        hr = (h[k] - fill) / risk
        peak_r = hr if peak_r is None else max(peak_r, hr)
        if switch_r is not None and not (peak_r >= switch_r):
            if _ok(s20[k]) and c[k] < s20[k]:
                return done(c[k], k, "close_below_20ma", sold=sold, proceeds=proceeds)
        elif _ok(s50[k]) and c[k] < s50[k]:
            return done(c[k], k, "close_below_50ma", sold=sold, proceeds=proceeds)
        if _ok(atr[k]) and atr[k] > 0 and (c[k - 1] - c[k]) / atr[k] >= severe:
            return done(c[k], k, "severe_breakdown", sold=sold, proceeds=proceeds)
        if _ok(s20[k]) and c[k] < s20[k]:
            caution += 1
            if caution >= two_close:
                return done(c[k], k, "two_close_below_20ma", sold=sold, proceeds=proceeds)
        elif _ok(s20[k]):
            caution = 0
        if (h[k] - fill) / risk >= be_r:
            floor = max(floor, fill)
        want = "50ma" if widen_on and _ok(s50[k]) and s50[k] > fill else "20ma"
        trail = s50[k] if want == "50ma" else (None if pre_widen == "none" else s20[k])
        if trail is not None and _ok(trail):
            if want != basis:
                cur, basis = max(floor, trail), want
            else:
                cur = max(cur, trail, floor)
        else:
            cur = max(cur, floor)
        if _ok(s50[k]) and _ok(atr[k]) and atr[k] > 0:
            ext = (c[k] - s50[k]) / atr[k]
            for m in range(trim_start, int(math.floor(ext)) + 1):
                if m > top_trim:
                    piece = qty * ENGINE_TRIM_PCT
                    qty -= piece
                    proceeds += piece * c[k]
                    top_trim = m
    return done(c[-1], len(c) - 1, "open", is_open=True, sold=1 - qty, proceeds=proceeds)


def _manage_ariel(entry, days, col, best, done):
    """Ariel-style pass (see EXIT_RULES). Day 0 = entry session (already handled)."""
    fill, stop = entry["fill"], entry["stop"]
    o, h, l, c = col["open"], col["high"], col["low"], col["close"]
    sma = days[f"sma{ARIEL_TRAIL_SMA}"].to_numpy()
    sold, proceeds = 0.0, 0.0
    for k in range(1, len(c)):
        if o[k] <= stop:
            return done(o[k], k, "stop_gap", sold=sold, proceeds=proceeds)
        if l[k] <= stop:
            return done(stop, k, "stop", sold=sold, proceeds=proceeds)
        best = max(best, h[k])
        if k == 1 and c[k] < fill:
            return done(c[k], k, "cut_day1", sold=sold, proceeds=proceeds)
        if k == ARIEL_TRIM_AFTER and sold == 0 and c[k] > fill:
            sold, proceeds = ARIEL_TRIM_FRAC, ARIEL_TRIM_FRAC * c[k]
            stop = max(stop, fill)
        if _ok(sma[k]) and c[k] < sma[k]:
            return done(c[k], k, f"close_below_{ARIEL_TRAIL_SMA}sma", sold=sold, proceeds=proceeds)
    return done(c[-1], len(c) - 1, "open", is_open=True, sold=sold, proceeds=proceeds)


# ---------------------------------------------------------------------------
# Building trades
# ---------------------------------------------------------------------------

SETUPS_30M = ["pdh", "orh30", "pivot30", "rmvp", "rmvp_pdl"] + [f"uar_{lv}" for lv in UAR_LEVELS]
SETUPS_DAILY = [f"uar_{lv}_close" for lv in UAR_LEVELS]
SETUPS_1M = ["pdh1"] + [f"uar1_{lv}" for lv in UAR_LEVELS]
SETUPS_5M = (["pdh5", "orh5", "rmvp5", "rmvp5_pdl"] + [f"uar5_{lv}" for lv in UAR_LEVELS]
             + [f"uar5_{lv}_worst" for lv in UAR_LEVELS])


def rmvp_trigger(b: pd.DataFrame, i: int) -> tuple[float, float] | None:
    """PURE. (level, coil low) of the nearest LIVE RMVP level above the pick-day close, from
    bars up to and including the pick day only (no look-ahead), or None."""
    h, l, c = (b[k].to_numpy()[:i + 1] for k in ("high", "low", "close"))
    above = [L for L in rmvp.rmvp_levels(h, l, c) if L["live"] and L["price"] > c[-1]]
    if not above:
        return None
    L = min(above, key=lambda x: x["price"])
    return float(L["price"]), float(L["coil_low"])


def pick_entries(p, b: pd.DataFrame, i: int, ib, ib5=None) -> dict:
    """All entries for one pick. `b` = indicator bars, `i` = index of the pick date in b
    (the entry session is i + 1), `ib` = entry-session 30-minute bars or None."""
    day = b.iloc[i + 1]
    close_d = b["close"].iloc[i]
    # Pick-day High/Low come from the SAME Yahoo bars as the price path, not the picks row's
    # Finviz High/Low: Yahoo bars are split-adjusted as of the fetch, Finviz's values are as of
    # the pick date, so a split after the pick put the trigger and stop on the wrong scale.
    pick_high, pick_low = float(b["high"].iloc[i]), float(b["low"].iloc[i])
    levels = {
        "prior_low": pick_low,
        "ema21": b["ema21"].iloc[i] if b["ema21"].iloc[i] < close_d else float("nan"),
        "sma50": b["sma50"].iloc[i] if b["sma50"].iloc[i] < close_d else float("nan"),
        "swing_low": swing_low(b["low"].to_numpy(), close_d, i),
    }
    out = {}
    rt = rmvp_trigger(b, i)
    if rt is not None:
        lvl, coil = rt
        stops = {"rmvp": coil, "rmvp_pdl": pick_low if pick_low < lvl else float("nan")}
        for name, stp in stops.items():
            out[name] = (entry_pdh_30m(ib, lvl, stp) if ib is not None else entry_pdh_daily(day, lvl, stp))
            if ib5 is not None:
                out[name.replace("rmvp", "rmvp5")] = entry_pdh_30m(ib5, lvl, stp)
    out["pdh"] = entry_pdh_30m(ib, pick_high, pick_low) if ib is not None else entry_pdh_daily(day, pick_high, pick_low)
    for lv, x in levels.items():
        out[f"uar_{lv}_close"] = entry_uar_daily(day, x)
        if ib is not None:
            out[f"uar_{lv}"] = entry_uar_30m(ib, x)
    if ib is not None:
        out["orh30"] = entry_orh30(ib)
        out["pivot30"] = entry_pivot30(ib)
    if ib5 is not None:
        out["pdh5"] = entry_pdh_30m(ib5, pick_high, pick_low)
        out["orh5"] = entry_orh5(ib5)
        for lv, x in levels.items():
            e = entry_uar_5m(ib5, x)
            out[f"uar5_{lv}"] = e
            # Worst case: every bar that can't be ordered counts as a stop-out.
            out[f"uar5_{lv}_worst"] = dict(e, ambiguous=e["order_risk"]) if e else None
    return out


def risk_units(entry: dict, res: dict, atr: float, min_risk_atr: float = MIN_RISK_ATR,
               slippage_atr: float = SLIPPAGE_ATR) -> dict:
    """PURE. Re-express a managed trade (whose r/mfe use the raw stop distance) as R after
    slippage: (move - 2*slip) / max(stop distance + slip, floor). atr_ret = raw move in ATR."""
    risk = entry["fill"] - entry["stop"]
    move, best = res["r"] * risk, res["mfe"] * risk
    if _nan(atr) or atr <= 0:
        return {"r": float("nan"), "mfe": float("nan"), "r_raw": res["r"], "atr_ret": float("nan"),
                "risk_atr": float("nan"), "tiny": False}
    slip = slippage_atr * atr
    denom = max(risk + slip, min_risk_atr * atr)
    if denom <= 0:
        return {"r": float("nan"), "mfe": float("nan"), "r_raw": res["r"], "atr_ret": move / atr,
                "risk_atr": risk / atr, "tiny": True}
    return {"r": (move - 2 * slip) / denom, "mfe": (best - slip) / denom, "r_raw": res["r"],
            "atr_ret": move / atr, "risk_atr": risk / atr, "tiny": bool(risk < TINY_STOP_ATR * atr)}


def pick_features(b: pd.DataFrame, i: int) -> dict:
    """PURE. Facts known at the pick-day close (plus the entry-session open gap), used as
    filters in the criteria search. ATR-scaled where it is a distance."""
    c, h, l, o = (b[k].to_numpy() for k in ("close", "high", "low", "open"))
    atr = float(b["atr14"].iloc[i])
    def safe(x):
        return float(x) if np.isfinite(x) else float("nan")
    vol = b["volume"].to_numpy() if "volume" in b else np.full(len(b), np.nan)
    prior = vol[max(0, i - 50):i]
    prior = prior[np.isfinite(prior)]
    avg_vol = float(prior.mean()) if len(prior) else float("nan")
    rng = h[i] - l[i]
    return {
        "ext21": safe((c[i] - b["ema21"].iloc[i]) / atr),
        "ext20": safe((c[i] - b["sma20"].iloc[i]) / atr),
        "ext50": safe((c[i] - b["sma50"].iloc[i]) / atr),
        "clv": safe((c[i] - l[i]) / rng) if rng > 0 else float("nan"),
        "range_atr": safe(rng / atr),
        "ret5_atr": safe((c[i] - c[i - 5]) / atr) if i >= 5 else float("nan"),
        "ret20_pct": safe((c[i] / c[i - 20] - 1) * 100) if i >= 20 else float("nan"),
        "relvol": safe(vol[i] / avg_vol) if avg_vol and np.isfinite(avg_vol) else float("nan"),
        "sma50_slope": safe((b["sma50"].iloc[i] / b["sma50"].iloc[i - 10] - 1) * 100) if i >= 10 else float("nan"),
        "atrp": safe(atr / c[i] * 100),
        "gap_atr": safe((o[i + 1] - c[i]) / atr) if i + 1 < len(c) else float("nan"),
        # App's R2 burst read: 3 up closes in a row and the 3-day move in ATR.
        "three_up": bool(i >= 3 and c[i] > c[i - 1] > c[i - 2] > c[i - 3]),
        "burst3_atr": safe((c[i] - c[i - 3]) / atr) if i >= 3 else float("nan"),
        "ext_pick_high_atr": safe((h[i] - c[i]) / atr),   # how far the close sits under the trigger
    }


def build_trades(picks: pd.DataFrame, bars: dict, ib_map: dict, exits=EXIT_RULES,
                 ib5_map: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(trades, eligibility). Picks are deduped on (date, ticker); bucket membership is kept
    as a pipe-joined `buckets` string. `eligibility` has one row per pick with the context
    columns and whether intraday bars existed, so fill rates can be computed per setup.
    `ib5_map` = {(ticker, date): 5-minute bars} for the 5m setups (optional)."""
    if len(picks) == 0:
        return pd.DataFrame(), pd.DataFrame()
    ib5_map = ib5_map or {}
    buckets = picks.groupby(["date", "ticker"])["list_category"].agg(lambda s: "|".join(sorted(set(s))))
    uniq = picks.drop_duplicates(["date", "ticker"]).set_index(["date", "ticker"])
    uniq["buckets"] = buckets
    # Consecutive prior pick dates per ticker (how many sessions in a row it was on the list).
    all_dates = sorted(picks["date"].unique())
    pos = {d: k for k, d in enumerate(all_dates)}
    on = {}
    for d, t in uniq.index:
        on.setdefault(t, set()).add(pos[d])
    ind = {}
    trades, elig = [], []
    for (date, ticker), p in uniq.iterrows():
        raw = bars.get(ticker)
        if raw is None:
            continue
        if ticker not in ind:
            ind[ticker] = add_indicators(raw)
        b = ind[ticker]
        hits = np.flatnonzero(b["date"].to_numpy() == date)
        if len(hits) == 0 or hits[0] + 1 >= len(b):
            continue
        i = int(hits[0])
        entry_date = b["date"].iloc[i + 1]
        ib = ib_map.get((ticker, entry_date))
        ib5 = ib5_map.get((ticker, entry_date))
        streak, k = 0, pos[date] - 1
        while k >= 0 and k in on[ticker]:
            streak, k = streak + 1, k - 1
        ctx = {"date": date, "ticker": ticker, "buckets": p["buckets"], "entry_date": entry_date,
               "has_30m": ib is not None, "has_5m": ib5 is not None,
               "red_prior": bool(i > 0 and b["close"].iloc[i] < b["close"].iloc[i - 1]),
               "rsi3": float(b["rsi3"].iloc[i]),
               "tight": bool(b["range_atr5"].iloc[i] < TIGHT_RANGE_ATR),
               "streak": streak,
               # Yahoo-derived ATR(14): a few Finviz ATR cells are broken (one implied a 275-ATR stop).
               "atr": float(b["atr14"].iloc[i]),
               **pick_features(b, i)}
        elig.append(ctx)
        days = b.iloc[i + 1:].reset_index(drop=True)
        for setup, e in pick_entries(p, b, i, ib, ib5).items():
            if e is None:
                continue
            frame = ib5 if setup in SETUPS_5M else ib
            fill_time = frame["time"].iloc[e["bar"]] if e["bar"] is not None and frame is not None else ""
            for ex in exits:
                res = manage(e, days, frame if e["bar"] is not None else None, ex)
                if res is None:
                    continue
                trades.append({**ctx, "setup": setup, "exit": ex, "fill": e["fill"], "stop": e["stop"],
                               "fill_time": fill_time, "ambiguous": e["ambiguous"], **res,
                               **risk_units(e, res, ctx["atr"])})
    return pd.DataFrame(trades), pd.DataFrame(elig)


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------

def summarize(t: pd.DataFrame, eligible: int | None = None) -> dict:
    """PURE. Expectancy stats over trades. `exp_dated` (headline) = mean over pick dates of
    that date's mean R; `exp_pooled` = plain mean over trades."""
    if len(t) == 0:
        return {"n": 0}
    r = t["r"]
    wins, losses = r[r > 0], r[r <= 0]
    per_date = t.groupby("date")["r"].mean()
    return {
        "n": int(len(t)), "dates": int(t["date"].nunique()),
        "fill_rate": (len(t) / eligible) if eligible else float("nan"),
        "win_rate": float((r > 0).mean()),
        "avg_win_r": float(wins.mean()) if len(wins) else float("nan"),
        "avg_loss_r": float(losses.mean()) if len(losses) else float("nan"),
        "exp_dated": float(per_date.mean()), "exp_pooled": float(r.mean()),
        "exp_atr": float(t.groupby("date")["atr_ret"].mean().mean()),
        "tiny_share": float(t["tiny"].mean()),
        "dates_positive": float((per_date > 0).mean()),
        "median_hold": float(t["hold"].median()),
        "open_share": float(t["open"].mean()),
        "stop_share": float(t["reason"].astype(str).str.startswith("stop").mean()),
        "ambiguous": int(t["ambiguous"].sum()),
        "risk_atr": float(t["risk_atr"].median()),
    }


def tape_labels(benchmark_csv: Path = BENCHMARK_CSV,
                sessions_csv: Path = ROOT / "data" / "industries" / "snapshots.csv") -> dict:
    """{date: 'chop'|'trend'} split at the median SPY efficiency ratio (analyze_signals).

    The industry snapshot dates are the session calendar (TAPE-1), so a window
    over a SPY gap is NaN instead of silently spanning extra sessions.
    """
    from analyze_signals import efficiency_series
    if not benchmark_csv.exists():
        return {}
    sessions = None
    if sessions_csv.exists():
        sessions = pd.read_csv(sessions_csv, usecols=["date"], dtype={"date": str})["date"].unique().tolist()
    eff = efficiency_series(pd.read_csv(benchmark_csv, dtype={"date": str}),
                            sessions=sessions).dropna()
    if len(eff) == 0:
        return {}
    med = eff.median()
    return {d: ("chop" if v <= med else "trend") for d, v in eff.items()}


def focus_members(dates, cache_dir: Path = CACHE_DIR) -> set:
    """{(date, ticker)} in the Morning scrape universe for each pick date (cached)."""
    from replay_picks import replay
    path = cache_dir / "focus_members.csv"
    have = pd.read_csv(path, dtype=str) if path.exists() else pd.DataFrame(columns=["date", "ticker"])
    new = []
    for d in sorted(set(dates) - set(have["date"])):
        try:
            f = replay(d, "focus")
        except Exception as e:
            print(f"  focus replay skipped {d}: {e}")
            continue
        f = f[f["focus_score"] >= FOCUS_SCORE_FLOOR].head(FOCUS_TOP_N)
        new.append(pd.DataFrame({"date": d, "ticker": f["ticker"]}))
    if new:
        have = pd.concat([have] + new, ignore_index=True)
        cache_dir.mkdir(parents=True, exist_ok=True)
        have.to_csv(path, index=False)
    return set(zip(have["date"], have["ticker"]))


def slices(t: pd.DataFrame, setup: str, tape: dict, focus: set | None, window_start: str | None):
    """(label, frame-mask) pairs for one setup's trades."""
    out = [("all", pd.Series(True, index=t.index))]
    if window_start and not setup.endswith("_close") and setup != "pdh":
        pass  # 30-minute setups only exist inside the archive window already
    elif window_start:
        out.append((f"since {window_start}", t["entry_date"] >= window_start))
    if focus is not None:
        out.append(("focus (morning list)", pd.Series([k in focus for k in zip(t["date"], t["ticker"])], index=t.index)))
    for tp in ("chop", "trend"):
        out.append((f"tape={tp}", t["date"].map(tape) == tp))
    if setup in ("pdh", "pdh5"):
        out.append(("red prior candle", t["red_prior"]))
        out.append(("green prior candle", ~t["red_prior"]))
        for cut in RSI_CUTS:
            out.append((f"rsi3<{cut}", t["rsi3"] < cut))
        out.append(("red + rsi3<50", t["red_prior"] & (t["rsi3"] < 50)))
        out.append(("tight (coiled)", t["tight"]))
    return out


def _fmt(label: str, s: dict) -> str:
    if not s.get("n"):
        return f"    {label:<22} n=0"
    fr = f" fill {s['fill_rate']:.0%}" if not _nan(s.get("fill_rate")) else ""
    return (f"    {label:<22} n={s['n']:>5} d={s['dates']:>3}{fr}  {s['exp_atr']:+.2f}ATR"
            f"  exp {s['exp_dated']:+.2f}R (pooled {s['exp_pooled']:+.2f})  win {s['win_rate']:.0%}  avgW {s['avg_win_r']:+.2f}"
            f"  avgL {s['avg_loss_r']:+.2f}  days+ {s['dates_positive']:.0%}  hold {s['median_hold']:.0f}"
            f"  1R {s['risk_atr']:.2f}ATR  tiny {s['tiny_share']:.0%}  open {s['open_share']:.0%}"
            + (f"  amb {s['ambiguous']}" if s["ambiguous"] else ""))


def report(trades: pd.DataFrame, elig: pd.DataFrame, tape: dict, focus: set | None) -> None:
    window_start = elig.loc[elig["has_30m"], "entry_date"].min() if elig["has_30m"].any() else None
    n_all, n_30 = len(elig), int(elig["has_30m"].sum())
    n_5 = int(elig["has_5m"].sum()) if "has_5m" in elig else 0
    print(f"\neligible picks: {n_all} (30-minute bars on the entry session: {n_30}, from {window_start};"
          f" 5-minute: {n_5})")
    for setup in SETUPS_30M + SETUPS_5M + SETUPS_1M + SETUPS_DAILY:
        for ex in EXIT_RULES:
            t = trades[(trades["setup"] == setup) & (trades["exit"] == ex)]
            if len(t) == 0:
                continue
            base = n_5 if setup in SETUPS_5M else n_30 if setup in SETUPS_30M and setup != "pdh" else n_all
            print(f"\n== {setup}  exit={ex} ==")
            for label, m in slices(t, setup, tape, focus, window_start):
                print(_fmt(label, summarize(t[m], base if label == "all" else None)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-fetch", action="store_true", help="use cached daily bars only")
    ap.add_argument("--no-focus", action="store_true", help="skip the Focus-list slice")
    ap.add_argument("--bars-ref", default=BARS_REF, help="git ref of the 30-minute archive")
    ap.add_argument("--fetch-5m", action="store_true",
                    help="fetch missing 5-minute bars (Yahoo keeps ~60 days); default: cache only")
    args = ap.parse_args()

    picks = load_picks()
    tickers = sorted(picks["ticker"].dropna().unique())
    print(f"picks: {len(picks)} rows, {picks['date'].nunique()} dates, {len(tickers)} tickers")
    bars = fetch_bars(tickers, fetch=False if args.no_fetch else None,
                      refresh_after=None if args.no_fetch else picks["date"].max())
    missing = [t for t in tickers if t not in bars]
    print(f"daily bars: {len(bars)} tickers; {len(missing)} with none"
          + (f" (e.g. {', '.join(missing[:10])})" if missing else ""))
    ib_map = load_30m(args.bars_ref)
    print(f"30-minute sessions loaded: {len(ib_map)}")
    recent = sorted(picks.loc[picks["date"] >= min(k[1] for k in ib_map) if ib_map else "", "ticker"].unique())
    ib5_map = load_5m_archive(args.bars_ref)
    n_arch = len(ib5_map)
    for k, v in fetch_intraday(recent, fetch=None if args.fetch_5m else False).items():
        ib5_map.setdefault(k, v)
    print(f"5-minute sessions loaded: {len(ib5_map)} ({n_arch} from the bars archive)")

    trades, elig = build_trades(picks, bars, ib_map, ib5_map=ib5_map)
    # 1-minute re-run (R-EXP-1M): the same 5m entry logic on 1-minute bars, for the sessions
    # Yahoo still serves at 1m (cache only). Settles the bar-order question on those dates:
    # uar1_* vs uar5_* / uar5_*_worst on the same fills.
    ib1_map = _load_1m_cache()
    if ib1_map:
        first = min(k[1] for k in ib1_map)
        sub = picks[picks["ticker"].isin({k[0] for k in ib1_map})]
        t1, _ = build_trades(sub, bars, {}, ib5_map=ib1_map)
        if len(t1):
            t1 = t1[(t1["entry_date"] >= first) & t1["setup"].str.match(r"^(uar5_[a-z0-9_]+|pdh5)$")
                    & ~t1["setup"].str.endswith("_worst")]
            t1["setup"] = t1["setup"].str.replace("uar5_", "uar1_").str.replace("pdh5", "pdh1")
            trades = pd.concat([trades, t1], ignore_index=True)
        print(f"1-minute sessions loaded: {len(ib1_map)} (from {first}); 1m trades: {len(t1)}")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    trades.to_csv(TRADES_CSV, index=False)
    print(f"trades written: {TRADES_CSV} ({len(trades)} rows)")
    focus = None if args.no_focus else focus_members(picks["date"].unique())
    report(trades, elig, tape_labels(), focus)


if __name__ == "__main__":
    main()
