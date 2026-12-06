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
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import price_history  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PICKS_CSV = ROOT / "data" / "picks" / "picks.csv"
BENCHMARK_CSV = ROOT / "data" / "benchmark" / "snapshots.csv"
# CACHE_DIR — raw Yahoo daily chart JSON per symbol, the Focus-membership cache and the
# trades output. Under the gitignored exports/: daily bars are re-fetchable (ADR-015).
CACHE_DIR = ROOT / "exports" / "r_expectancy"
TRADES_CSV = CACHE_DIR / "r_trades.csv"

# DAILY_CHART_URL — 2y of daily bars: room for the 50SMA warm-up before the first pick
# (2026-06-25) plus every forward window, for well over a year before it needs widening.
DAILY_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
# BARS_REF — git ref of the orphan 30-minute archive branch (archive_bars.py, ADR-015).
BARS_REF = "origin/bars"

# ENTRY_WINDOW_SESSIONS — sessions after the pick date in which an entry may happen. Only 1
# is implemented: the pick list rebuilds nightly, so a re-picked name gets its own test.
ENTRY_WINDOW_SESSIONS = 1
# EXIT_RULES — daily-close MA exits scored side by side (each also exits at the stop).
EXIT_RULES = ["ema21", "sma50"]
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
# MIN_RISK_ATR — R is sized as if the stop were at least this many ATR below the fill. An
# undercut-and-rally stop is often a few cents under the level (median ~0.15 ATR, a quarter
# under 0.07 ATR), and dividing by a near-zero risk turns ordinary moves into +/-1000R. The
# stop itself is NOT moved. `atr_ret` (exit - fill in ATR) carries no such assumption and is
# the cross-setup comparison; `tiny` flags trades whose real stop was tighter than this.
MIN_RISK_ATR = 0.25

try:  # the Focus slice = the Morning scrape universe; track the live constants
    from collect_morning import MORNING_FOCUS_SCORE_FLOOR as FOCUS_SCORE_FLOOR  # noqa: E402
    from collect_morning import MORNING_FOCUS_TOP_N as FOCUS_TOP_N  # noqa: E402
except Exception:  # pragma: no cover
    FOCUS_TOP_N, FOCUS_SCORE_FLOOR = 100, 0.3


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

PICK_COLS = ["date", "list_category", "ticker", "Price", "High", "Low", "ATR"]


def load_picks(path: Path = PICKS_CSV) -> pd.DataFrame:
    """Picks history, only the columns this study needs.

    TODO(#455): switch to scripts/picks_store.load_picks_history() once that PR merges;
    picks.csv is being split by month and this direct read will break then.
    """
    df = pd.read_csv(path, usecols=PICK_COLS, dtype=str)
    for c in ["Price", "High", "Low", "ATR"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def bars_from_chart(payload) -> pd.DataFrame:
    """PURE. Yahoo chart JSON -> DataFrame[date, open, high, low, close], oldest first.
    Bars with a null OHLC field are dropped; dates are exchange-local (gmtoffset)."""
    try:
        res = payload["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
        cols = [q.get(k) or [] for k in ("open", "high", "low", "close")]
    except (KeyError, IndexError, TypeError, ValueError):
        return pd.DataFrame(columns=["date", "open", "high", "low", "close"])
    rows = []
    for ts, o, h, l, c in zip(stamps, *cols):
        if None in (o, h, l, c):
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        rows.append((d, float(o), float(h), float(l), float(c)))
    df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close"])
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


def load_30m(ref: str = BARS_REF, repo: Path = ROOT) -> dict:
    """{(ticker, date): DataFrame[time, open, high, low, close]} from the bars branch.

    Reads every 30m/*.csv.gz with `git show` (no checkout), dedupes on (ticker, ts_et)
    keeping the last fetch, as the archive's README asks readers to. Missing branch -> {}."""
    try:
        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref], cwd=repo,
                               capture_output=True, text=True, check=True).stdout.split()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}
    frames = []
    for n in names:
        if not n.endswith(".csv.gz"):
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
    the MA columns); `ib` = the entry session's 30-minute bars or None.

    Returns {r, mfe, hold, reason, open}; hold counts sessions incl. the entry session."""
    fill, stop = entry["fill"], entry["stop"]
    risk = fill - stop
    if risk <= 0 or len(days) == 0:
        return None
    best = fill

    def done(px, k, reason, is_open=False):
        return {"r": (px - fill) / risk, "mfe": (best - fill) / risk, "hold": k + 1,
                "reason": reason, "open": is_open}

    if entry["ambiguous"]:
        return done(stop, 0, "stop_ambiguous")
    # Entry session after the fill.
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
    o, h, l, c = (days[k].to_numpy() for k in ("open", "high", "low", "close"))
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


# ---------------------------------------------------------------------------
# Building trades
# ---------------------------------------------------------------------------

SETUPS_30M = ["pdh", "orh30", "pivot30"] + [f"uar_{lv}" for lv in UAR_LEVELS]
SETUPS_DAILY = [f"uar_{lv}_close" for lv in UAR_LEVELS]


def pick_entries(p, b: pd.DataFrame, i: int, ib) -> dict:
    """All entries for one pick. `b` = indicator bars, `i` = index of the pick date in b
    (the entry session is i + 1), `ib` = entry-session 30-minute bars or None."""
    day = b.iloc[i + 1]
    close_d = b["close"].iloc[i]
    levels = {
        "prior_low": p["Low"],
        "ema21": b["ema21"].iloc[i] if b["ema21"].iloc[i] < close_d else float("nan"),
        "sma50": b["sma50"].iloc[i] if b["sma50"].iloc[i] < close_d else float("nan"),
        "swing_low": swing_low(b["low"].to_numpy(), close_d, i),
    }
    out = {}
    out["pdh"] = entry_pdh_30m(ib, p["High"], p["Low"]) if ib is not None else entry_pdh_daily(day, p["High"], p["Low"])
    for lv, x in levels.items():
        out[f"uar_{lv}_close"] = entry_uar_daily(day, x)
        if ib is not None:
            out[f"uar_{lv}"] = entry_uar_30m(ib, x)
    if ib is not None:
        out["orh30"] = entry_orh30(ib)
        out["pivot30"] = entry_pivot30(ib)
    return out


def risk_units(entry: dict, res: dict, atr: float, min_risk_atr: float = MIN_RISK_ATR) -> dict:
    """PURE. Re-express a managed trade (whose r/mfe use the raw stop distance) as:
    r / mfe on a risk floored at `min_risk_atr` x ATR, atr_ret = move in ATR, and flags."""
    risk = entry["fill"] - entry["stop"]
    move, best = res["r"] * risk, res["mfe"] * risk
    if _nan(atr) or atr <= 0:
        return {"r": float("nan"), "mfe": float("nan"), "r_raw": res["r"], "atr_ret": float("nan"),
                "risk_atr": float("nan"), "tiny": False}
    denom = max(risk, min_risk_atr * atr)
    return {"r": move / denom, "mfe": best / denom, "r_raw": res["r"], "atr_ret": move / atr,
            "risk_atr": risk / atr, "tiny": bool(risk < min_risk_atr * atr)}


def build_trades(picks: pd.DataFrame, bars: dict, ib_map: dict, exits=EXIT_RULES) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(trades, eligibility). Picks are deduped on (date, ticker); bucket membership is kept
    as a pipe-joined `buckets` string. `eligibility` has one row per pick with the context
    columns and whether 30-minute bars existed, so fill rates can be computed per setup."""
    if len(picks) == 0:
        return pd.DataFrame(), pd.DataFrame()
    buckets = picks.groupby(["date", "ticker"])["list_category"].agg(lambda s: "|".join(sorted(set(s))))
    uniq = picks.drop_duplicates(["date", "ticker"]).set_index(["date", "ticker"])
    uniq["buckets"] = buckets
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
        ctx = {"date": date, "ticker": ticker, "buckets": p["buckets"], "entry_date": entry_date,
               "has_30m": ib is not None,
               "red_prior": bool(i > 0 and b["close"].iloc[i] < b["close"].iloc[i - 1]),
               "rsi3": float(b["rsi3"].iloc[i]),
               "tight": bool(b["range_atr5"].iloc[i] < TIGHT_RANGE_ATR),
               # Yahoo-derived ATR(14): a few Finviz ATR cells are broken (one implied a 275-ATR stop).
               "atr": float(b["atr14"].iloc[i])}
        elig.append(ctx)
        days = b.iloc[i + 1:].reset_index(drop=True)
        for setup, e in pick_entries(p, b, i, ib).items():
            if e is None:
                continue
            for ex in exits:
                res = manage(e, days, ib if e["bar"] is not None else None, ex)
                if res is None:
                    continue
                trades.append({**ctx, "setup": setup, "exit": ex, "fill": e["fill"], "stop": e["stop"],
                               "ambiguous": e["ambiguous"], **res, **risk_units(e, res, ctx["atr"])})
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


def tape_labels(benchmark_csv: Path = BENCHMARK_CSV) -> dict:
    """{date: 'chop'|'trend'} split at the median SPY efficiency ratio (analyze_signals)."""
    from analyze_signals import efficiency_series
    if not benchmark_csv.exists():
        return {}
    eff = efficiency_series(pd.read_csv(benchmark_csv)).dropna()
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
    if setup == "pdh":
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
    print(f"\neligible picks: {n_all} (30-minute bars on the entry session: {n_30}, from {window_start})")
    for setup in SETUPS_30M + SETUPS_DAILY:
        for ex in EXIT_RULES:
            t = trades[(trades["setup"] == setup) & (trades["exit"] == ex)]
            if len(t) == 0:
                continue
            base = n_30 if setup in SETUPS_30M and setup != "pdh" else n_all
            print(f"\n== {setup}  exit=stop or close<{ex} ==")
            for label, m in slices(t, setup, tape, focus, window_start):
                print(_fmt(label, summarize(t[m], base if label == "all" else None)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-fetch", action="store_true", help="use cached daily bars only")
    ap.add_argument("--no-focus", action="store_true", help="skip the Focus-list slice")
    ap.add_argument("--bars-ref", default=BARS_REF, help="git ref of the 30-minute archive")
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

    trades, elig = build_trades(picks, bars, ib_map)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    trades.to_csv(TRADES_CSV, index=False)
    print(f"trades written: {TRADES_CSV} ({len(trades)} rows)")
    focus = None if args.no_focus else focus_members(picks["date"].unique())
    report(trades, elig, tape_labels(), focus)


if __name__ == "__main__":
    main()
