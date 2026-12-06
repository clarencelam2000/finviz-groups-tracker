"""R-multiple expectancy per pick (issue #404, PICKS-4B first slice).

Question: if you took a pick with the plan the app shows, how many R do winners make
versus losers, and what is the average R per trade?

The plan the app shows (Morning tab "I took it" ticket, default `stopBasis: 'prior_low'`;
levels from `collect_morning.load_pick_levels`):
    trigger = the pick day's High   (buy when the next session trades through it)
    stop    = the pick day's Low
    1R      = fill price - stop     (a gap-up fill above the trigger widens the real risk)

Two entries are scored side by side:
    trigger  buy-stop at the pick day's High on the NEXT session only
             (ENTRY_WINDOW_SESSIONS); fill = max(open, trigger). Not filled = no trade.
    close    buy at the pick day's close (the `Price` column, "the pick price").

Three stops are scored side by side: prior_low (the default), 20ma and 50ma (MA levels
rebuilt from Finviz's %-distance SMA columns on the pick day, the PWA's own formula).

Exit, per horizon H in HORIZONS (sessions, the entry session counts as session 1):
    - open at/below the stop  -> out at the open  (gap through the stop, worse than -1R)
    - low at/below the stop   -> out at the stop  (-1R)
    - otherwise               -> out at the close of session H
This is a fixed-horizon exit, NOT the trailing engine in worker-positions/src/advance.js
(trims, +1R breakeven floor, MA exits). Replaying that engine is the follow-up R-EXP-ENGINE.

Same-session ambiguity (trigger entry only): when the entry session also trades down to
the stop, daily bars cannot tell which came first. It is scored as a stop-out (the
conservative read) and counted in `ambiguous` so the size of the guess is visible.

Bars: Yahoo daily OHLC (the same public chart endpoint price_history.py uses), cached as
raw JSON under CACHE_DIR (gitignored `exports/`). Yahoo covers every pick, not just the
held/watched names in D1, so the survivorship concern in #404 is limited to tickers Yahoo
no longer serves; the run prints how many those are.

Headline numbers collapse to one value per pick date first (alpha-study working agreement:
a busy day must not outvote a quiet one), then average across dates. Tape split (chop /
trend) reuses analyze_signals.efficiency_series on SPY, split at the median.

Usage:
    python3 scripts/analyze_r_expectancy.py            # fetch missing bars, print report
    python3 scripts/analyze_r_expectancy.py --no-fetch # report from cached bars only
    python3 scripts/analyze_r_expectancy.py --no-focus # skip the Focus-list slice
"""

from __future__ import annotations

import argparse
import json
import math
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
# CACHE_DIR — raw Yahoo chart JSON per symbol plus the Focus-membership cache. Lives under
# the gitignored exports/ so bars are never committed (daily bars are re-fetchable, ADR-015).
CACHE_DIR = ROOT / "exports" / "r_expectancy"
TRADES_CSV = CACHE_DIR / "r_trades.csv"

# DAILY_CHART_URL — 2y of daily bars per ticker: picks history starts 2026-06-25, so 2y keeps
# every pick's forward window in range for well over a year before this needs widening.
DAILY_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"

# ENTRY_WINDOW_SESSIONS — how many sessions after the pick date the trigger may fill. 1 =
# the next session only, matching the Morning tab (a pick is replaced by the next night's
# list). Raising it scores "buy whenever it breaks out within N days".
ENTRY_WINDOW_SESSIONS = 1

# HORIZONS — holding periods in sessions, entry session = 1. 5 and 10 are the owner's
# swing horizons (alpha-study working agreement: horizons follow the trading horizon).
HORIZONS = [5, 10]

ENTRY_MODES = ["trigger", "close"]
STOP_BASES = ["prior_low", "20ma", "50ma"]

# FOCUS_TOP_N / FOCUS_SCORE_FLOOR — the Focus slice mirrors the morning scrape universe
# (collect_morning.MORNING_FOCUS_TOP_N / MORNING_FOCUS_SCORE_FLOOR): the list the owner
# actually sees on the Morning tab. Imported so the slice tracks the live constants.
try:
    from collect_morning import MORNING_FOCUS_SCORE_FLOOR as FOCUS_SCORE_FLOOR  # noqa: E402
    from collect_morning import MORNING_FOCUS_TOP_N as FOCUS_TOP_N  # noqa: E402
except Exception:  # pragma: no cover - collect_morning imports playwright lazily, but be safe
    FOCUS_TOP_N, FOCUS_SCORE_FLOOR = 100, 0.3


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

PICK_COLS = ["date", "list_category", "ticker", "Price", "High", "Low", "ATR", "SMA20", "SMA50"]


def load_picks(path: Path = PICKS_CSV) -> pd.DataFrame:
    """Picks history, only the columns this study needs.

    TODO(#455): switch to scripts/picks_store.load_picks_history() once that PR merges;
    picks.csv is being split by month and this direct read will break then.
    """
    df = pd.read_csv(path, usecols=PICK_COLS, dtype=str)
    for c in ["Price", "High", "Low", "ATR"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    for c in ["SMA20", "SMA50"]:
        df[c] = pd.to_numeric(df[c].str.rstrip("%"), errors="coerce")
    return df


def bars_from_chart(payload) -> pd.DataFrame:
    """PURE. Yahoo chart JSON -> DataFrame[date, open, high, low, close], oldest first.

    Bars with any null OHLC field are dropped (Yahoo's placeholder for a missing bar).
    Dates are exchange-local session dates (gmtoffset applied), same as price_history.
    """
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
    # Yahoo occasionally repeats the live bar; keep the last print per date.
    return df.drop_duplicates("date", keep="last").reset_index(drop=True)


def fetch_bars(tickers, cache_dir: Path = CACHE_DIR, fetch=None, delay_s=price_history.YAHOO_DELAY_S,
               refresh_after: str | None = None) -> dict:
    """{ticker: bars DataFrame} for every ticker that has (or can fetch) a cached payload.

    A cached payload is reused unless its last bar is older than `refresh_after`
    (YYYY-MM-DD), so a re-run only re-fetches names whose forward windows have grown.
    `fetch(sym)` is injectable for tests. Failures are skipped (reported by the caller).
    """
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
            if refresh_after and (len(b) == 0 or b["date"].iloc[-1] < refresh_after):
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


# ---------------------------------------------------------------------------
# Pure trade simulation
# ---------------------------------------------------------------------------

def ma_level(price: float, pct: float) -> float:
    """Finviz SMA% is the distance of price from the MA: ma = price / (1 + pct/100)."""
    if price is None or pct is None or any(map(_nan, (price, pct))):
        return float("nan")
    return price / (1 + pct / 100.0)


def stop_for(row, basis: str) -> float:
    if basis == "prior_low":
        return row["Low"]
    if basis == "20ma":
        return ma_level(row["Price"], row["SMA20"])
    if basis == "50ma":
        return ma_level(row["Price"], row["SMA50"])
    raise ValueError(basis)


def _nan(x) -> bool:
    try:
        return math.isnan(float(x))
    except (TypeError, ValueError):
        return True


def simulate(fwd: pd.DataFrame, entry_mode: str, trigger: float, close_px: float, stop: float,
             horizons=HORIZONS, entry_window: int = ENTRY_WINDOW_SESSIONS) -> dict | None:
    """PURE. Score one pick against its forward bars (sessions strictly after the pick date).

    Returns None when there is no trade (bad levels, trigger never filled, no forward bars).
    Otherwise {fill, stop, risk, entry_offset, ambiguous, r_<H>, mfe_<H>, done_<H>, stopped_<H>}:
      r_H       R multiple at horizon H (NaN when the window is incomplete and not stopped)
      mfe_H     best high reached by the exit, in R (how far the trade ran in its favour)
      done_H    True when the H-session result is final (stopped, or H sessions exist)
    """
    if fwd is None or len(fwd) == 0 or _nan(stop):
        return None
    o, h, l, c = (fwd[k].to_numpy() for k in ("open", "high", "low", "close"))

    ambiguous = False
    if entry_mode == "trigger":
        if _nan(trigger) or trigger <= stop:
            return None
        start = None
        for k in range(min(entry_window, len(fwd))):
            if h[k] >= trigger:
                start = k
                break
            if l[k] <= stop:
                return None  # stop broke before any breakout: plan invalidated, no trade
        if start is None:
            return None
        fill = max(o[start], trigger)
        # Opened above the trigger but already below the stop is impossible (stop < trigger);
        # an entry session that also prints at/below the stop is order-ambiguous on daily bars.
        ambiguous = l[start] <= stop
    elif entry_mode == "close":
        if _nan(close_px) or close_px <= stop:
            return None
        start, fill = 0, close_px
    else:
        raise ValueError(entry_mode)

    risk = fill - stop
    if risk <= 0:
        return None
    out = {"fill": fill, "stop": stop, "risk": risk, "entry_offset": start, "ambiguous": ambiguous}

    # First stop-out, if any. On a trigger entry session the stop only counts when the
    # session is ambiguous (see module docstring); otherwise the breakout bar is held.
    exit_px, exit_k = None, None
    for k in range(start, len(fwd)):
        if k == start and entry_mode == "trigger":
            if ambiguous:
                exit_px, exit_k = stop, k
                break
            continue
        if o[k] <= stop:
            exit_px, exit_k = o[k], k  # gapped through the stop: out at the open
            break
        if l[k] <= stop:
            exit_px, exit_k = stop, k
            break
    for H in horizons:
        last = start + H - 1  # index of session H
        r, mfe, done, stopped = float("nan"), float("nan"), False, False
        if exit_k is not None and exit_k <= last:
            stopped, done = True, True
            # An ambiguous entry session is assumed to hit the stop first: no favourable run.
            hi = fill if ambiguous else h[start:exit_k + 1].max()
            r = (exit_px - fill) / risk
            mfe = (max(hi, fill) - fill) / risk
        elif last < len(fwd):
            done = True
            r = (c[last] - fill) / risk
            mfe = (max(h[start:last + 1].max(), fill) - fill) / risk
        out[f"r_{H}"], out[f"mfe_{H}"] = r, mfe
        out[f"done_{H}"], out[f"stopped_{H}"] = done, stopped
    return out


def build_trades(picks: pd.DataFrame, bars: dict, entry_modes=ENTRY_MODES, stop_bases=STOP_BASES,
                 horizons=HORIZONS) -> pd.DataFrame:
    """One row per (date, ticker, entry_mode, stop_basis) that produced a trade.

    `picks` is deduped on (date, ticker) here; bucket membership is carried as a
    pipe-joined `buckets` string so per-bucket slices can still be cut.
    """
    if len(picks) == 0:
        return pd.DataFrame()
    buckets = picks.groupby(["date", "ticker"])["list_category"].agg(lambda s: "|".join(sorted(set(s))))
    uniq = picks.drop_duplicates(["date", "ticker"]).set_index(["date", "ticker"])
    uniq["buckets"] = buckets
    rows = []
    for (date, ticker), p in uniq.iterrows():
        b = bars.get(ticker)
        if b is None:
            continue
        fwd = b[b["date"] > date].reset_index(drop=True)
        for basis in stop_bases:
            stop = stop_for(p, basis)
            for mode in entry_modes:
                res = simulate(fwd, mode, p["High"], p["Price"], stop, horizons=horizons)
                if res is None:
                    continue
                res.update({"date": date, "ticker": ticker, "buckets": p["buckets"],
                            "entry_mode": mode, "stop_basis": basis,
                            "risk_atr": res["risk"] / p["ATR"] if p["ATR"] else float("nan")})
                rows.append(res)
    return pd.DataFrame(rows)


def fill_counts(picks: pd.DataFrame, bars: dict) -> tuple[int, int]:
    """(picks with a next-session bar, picks whose next session traded through the trigger)."""
    eligible = filled = 0
    for (date, ticker), p in picks.drop_duplicates(["date", "ticker"]).set_index(["date", "ticker"]).iterrows():
        b = bars.get(ticker)
        if b is None:
            continue
        nxt = b[b["date"] > date]
        if len(nxt) == 0:
            continue
        eligible += 1
        filled += bool(nxt["high"].iloc[0] >= p["High"])
    return eligible, filled


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------

def summarize(trades: pd.DataFrame, H: int) -> dict:
    """PURE. Expectancy stats at horizon H over finished trades.

    `exp_dated` = mean over pick dates of that date's mean R (the headline);
    `exp_pooled` = plain mean over trades (for reference).
    """
    t = trades[trades.get(f"done_{H}", pd.Series(dtype=bool)) == True]  # noqa: E712
    r = t[f"r_{H}"] if len(t) else pd.Series(dtype=float)
    if len(r) == 0:
        return {"n": 0, "dates": 0}
    wins, losses = r[r > 0], r[r <= 0]
    return {
        "n": int(len(r)),
        "dates": int(t["date"].nunique()),
        "win_rate": float((r > 0).mean()),
        "avg_win_r": float(wins.mean()) if len(wins) else float("nan"),
        "avg_loss_r": float(losses.mean()) if len(losses) else float("nan"),
        "exp_pooled": float(r.mean()),
        "exp_dated": float(t.groupby("date")[f"r_{H}"].mean().mean()),
        "dates_positive": float((t.groupby("date")[f"r_{H}"].mean() > 0).mean()),
        "stopped": float(t[f"stopped_{H}"].mean()),
        "median_r": float(r.median()),
        "mfe_winners": float(t.loc[r > 0, f"mfe_{H}"].mean()) if len(wins) else float("nan"),
        "ambiguous": int(t["ambiguous"].sum()),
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
    done = set(have["date"])
    new = []
    for d in sorted(set(dates) - done):
        try:
            f = replay(d, "focus")
        except Exception as e:  # a date replay can't rebuild is skipped, not fatal
            print(f"  focus replay skipped {d}: {e}")
            continue
        f = f[f["focus_score"] >= FOCUS_SCORE_FLOOR].head(FOCUS_TOP_N)
        new.append(pd.DataFrame({"date": d, "ticker": f["ticker"]}))
    if new:
        have = pd.concat([have] + new, ignore_index=True)
        cache_dir.mkdir(parents=True, exist_ok=True)
        have.to_csv(path, index=False)
    return set(zip(have["date"], have["ticker"]))


def _fmt_row(label: str, s: dict) -> str:
    if not s.get("n"):
        return f"  {label:<26} n=0"
    return (f"  {label:<26} n={s['n']:>5} d={s['dates']:>3}  exp {s['exp_dated']:+.2f}R"
            f" (pooled {s['exp_pooled']:+.2f})  win {s['win_rate']:.0%}"
            f"  avgW {s['avg_win_r']:+.2f}  avgL {s['avg_loss_r']:+.2f}"
            f"  stopped {s['stopped']:.0%}  days+ {s['dates_positive']:.0%}"
            f"  mfeW {s['mfe_winners']:.2f}" + (f"  amb {s['ambiguous']}" if s["ambiguous"] else ""))


def report(trades: pd.DataFrame, tape: dict, focus: set | None, horizons=HORIZONS) -> None:
    for mode in ENTRY_MODES:
        for basis in STOP_BASES:
            t = trades[(trades["entry_mode"] == mode) & (trades["stop_basis"] == basis)]
            if len(t) == 0:
                continue
            print(f"\n== entry={mode}  stop={basis}  (median 1R = {t['risk_atr'].median():.2f} ATR) ==")
            for H in horizons:
                print(f" horizon {H} sessions")
                print(_fmt_row("all picks", summarize(t, H)))
                if focus is not None:
                    keys = list(zip(t["date"], t["ticker"]))
                    print(_fmt_row("focus (morning list)", summarize(t[[k in focus for k in keys]], H)))
                for tp in ("chop", "trend"):
                    print(_fmt_row(f"tape={tp}", summarize(t[t["date"].map(tape) == tp], H)))
                for bucket in sorted({b for s in t["buckets"] for b in s.split("|")}):
                    print(_fmt_row(f"bucket={bucket}", summarize(t[t["buckets"].str.contains(bucket)], H)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-fetch", action="store_true", help="use cached bars only")
    ap.add_argument("--no-focus", action="store_true", help="skip the Focus-list slice")
    args = ap.parse_args()

    picks = load_picks()
    tickers = sorted(picks["ticker"].dropna().unique())
    print(f"picks: {len(picks)} rows, {picks['date'].nunique()} dates, {len(tickers)} tickers")
    bars = fetch_bars(tickers, fetch=False if args.no_fetch else None,
                      refresh_after=None if args.no_fetch else picks["date"].max())
    missing = [t for t in tickers if t not in bars]
    print(f"bars: {len(bars)} tickers; {len(missing)} with no Yahoo bars"
          + (f" (e.g. {', '.join(missing[:10])})" if missing else ""))

    eligible, filled = fill_counts(picks, bars)
    if eligible:
        print(f"trigger fill rate (next session trades through pick-day High): "
              f"{filled}/{eligible} = {filled / eligible:.0%}")

    trades = build_trades(picks, bars)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    trades.to_csv(TRADES_CSV, index=False)
    print(f"trades written: {TRADES_CSV} ({len(trades)} rows)")

    focus = None if args.no_focus else focus_members(picks["date"].unique())
    report(trades, tape_labels(), focus)


if __name__ == "__main__":
    main()
