#!/usr/bin/env python3
"""Weekly entry scoreboard from the 30-minute bar archive (BARS-SCOREBOARD).

Reruns the Dec 2026 30-minute bar study (knowledge/bars-entry-study-2026-12.md) over
every pick day the archive covers and writes one JSON document: per entry type, how a
paper trade on that entry did over 10 sessions against simply buying the same day's
picks at 10:00, plus a fixed letter grade. A Claude routine writes that JSON into the
Scoreboard view of the owner's trading cockpit page each Saturday, after
`archive_bars.yml` has saved the week's bars. If the archive doesn't hold the last
completed Mon-Fri week yet, it refuses (exit 3, nothing written; `--allow-stale` overrides).

Research output only: nothing here changes picks, the PWA or any pipeline CSV. The
grades restate the numbers against a fixed rubric (GRADE_* below); they are not
trading advice and the page says how thin the sample is.

Inputs (all read-only):
  * 30m bars: every `30m/YYYY/*.csv.gz` on the `bars` branch (read via `git show`, or
    from a directory with --bars-dir). De-duplicated on (ticker, ts_et), latest
    fetched_at wins, as the archive README says.
  * picks history: data/picks/history/picks_YYYY-MM.csv (or a legacy single picks.csv).
  * 10:05 and 15:30 status reads: data/picks/sessions/{morning,pre_close}.csv.
  * Daily bars: Yahoo chart endpoint, 1y daily, cached in --cache-dir for a day.

Study conventions (fixed; changing them changes every grade, so bump STUDY_VERSION):
  * D = picks date, E = next session (entry day). ATR = the picks row's ATR on D.
  * A 30-minute bar's path is assumed O-L-H-C when green, O-H-L-C when red.
  * A stop or target crossed by an overnight or bar-to-bar gap fills at the open.
  * Stop = low of E up to the entry, minus STOP_BUFFER_ATR (0.1 ATR).
  * paper10 = exit after HORIZON (10) sessions, or at the stop, in ATR.
  * race = share of trades that reach +1 ATR before -1 ATR.
  * Every average is per date first, then across dates (no row pooling).

Usage:
  python3 scripts/bars_scoreboard.py --out scoreboard.json [--prev latest.json]
  python3 scripts/bars_scoreboard.py --repo /path/to/checkout --bars-ref origin/bars \
      --cache-dir /tmp/sb-cache --out /tmp/sb/latest.json --prev /tmp/sb/prev.json
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import pickle
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yahoo_splits  # noqa: E402

# ---------------------------------------------------------------------------
# Configurable constants. Changing any of these changes the grades: bump
# STUDY_VERSION so the history array shows where the method moved.
# ---------------------------------------------------------------------------
STUDY_VERSION = 4          # 1 = hand-filled Dec 5 study; 2 = first scripted run (Dec 6);
                           # 3 = PR 471 review fixes: gap fills on entry, full bar sets only,
                           # split-safe levels, 10:05/15:30 reads see the rest of the read bar;
                           # 4 = daily prices rescaled to the archived bars (BAR_SCALE_TOLERANCE)
HORIZON = 10               # sessions after the entry day for paper10 / race
STOP_BUFFER_ATR = 0.1      # stop sits this far below the entry day's low so far
SPLIT_TOLERANCE = 0.02     # Finviz price on D vs Yahoo close on D: a gap wider than this
                           # (a split after D) rescales the Finviz ATR to Yahoo's adjusted prices
BAR_SCALE_TOLERANCE = 0.10 # archived bars' last close on a day vs Yahoo's daily close that day: a
                           # gap wider than this means a split since the bars were archived (bars
                           # are write-once, daily bars are re-fetched each run), so the daily
                           # prices are rescaled to the bars. 10% sits above a normal last-30-min
                           # move and below the smallest common split (5:4 = 20%).
READ_PRICE_SLACK_ATR = 0.5 # a 10:05/15:30 read price more than this outside its bar's range
                           # (e.g. a split since) is skipped as inconsistent with the bars
UNDERCUT_MAX_ATR = 1.0     # undercut entries: deepest allowed dip below the level, ATR
UNDERCUT_BY_BAR = 3        # undercut must start by this bar index (3 = 11:00 bar, i.e. before 11:30)
ORB_BY_BAR = 2             # opening-range break must fill by the end of this bar (2 = 10:30 bar)
EMA_TAP_BEFORE_BAR = 9     # 21EMA tap entry must fill before this bar starts (9 = 14:00)
VWAP_RECLAIM_BY_BAR = 5    # VWAP reclaim bar must be at or before this index (5 = 11:30 bar)
TOP_N_TICKERS = 5          # ex_top drops this many best-contributing tickers
HISTORY_KEEP = 26          # weekly history entries kept in the document

# Grade rubric (owner-facing, fixed). See grade().
GRADE_MIN_DATES = 10       # fewer dates than this (or trades below) -> "-" (too few)
GRADE_MIN_TRADES = 50
GRADE_DAYS_STRONG = 60     # % of dates beating the basket for A/B
GRADE_DAYS_WEAK = 45       # below this -> D
GRADE_FLAT_EDGE = 0.05     # |edge10| below this (ATR) -> C
PHASE_MIN_SESSIONS = 10    # a market phase = a run of >= this many sessions with
PHASE_LOOKBACK = 10        # SPY's PHASE_LOOKBACK-session change keeping one sign
PHASE_MIN_DATES = 5        # a phase needs this many entry dates to be scored

# events=split + yahoo_splits.cleaned(trim=False): listed splits Yahoo left unadjusted are
# applied before use (SPLIT-ADJ); nothing is cut (the study handles its own windows).
YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d&events=split"
BENCH = ["SPY", "QQQ", "IWM"]
TIMES = ["09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
         "13:00", "13:30", "14:00", "14:30", "15:00", "15:30"]

# Entry keys -> display names. Names match the cockpit page's rows.
ENTRY_NAMES = {
    "ur_pdl": "Undercut & rally at the prior-day low",
    "pdh": "Prior-day-high trigger, read at 10:05",
    "pullback": "Pullback reversal",
    "orb": "Opening range break",
    "ema21": "21EMA tap",
    "vwap": "VWAP reclaim",
    "pdh_late": "Trigger that first shows at 3:30",
    "ur_ma": "Undercut & rally at a key MA",
}
TRIGGER_KEY = {"PDL2": "ur_pdl", "REV2": "pullback", "ORB2": "orb", "EMA21b": "ema21",
               "VWAP2": "vwap", "URMA": "ur_ma"}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_bars(repo: Path, bars_ref: str | None, bars_dir: Path | None) -> pd.DataFrame:
    """All archived 30m bars, de-duplicated on (ticker, ts_et), latest fetched_at wins."""
    frames = []
    if bars_dir:
        for f in sorted(Path(bars_dir).rglob("*.csv.gz")):
            frames.append(pd.read_csv(f, dtype={"ticker": str}))
    else:
        names = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", bars_ref],
                               check=True, capture_output=True, text=True).stdout.split()
        for n in sorted(x for x in names if x.startswith("30m/") and x.endswith(".csv.gz")):
            raw = subprocess.run(["git", "-C", str(repo), "show", f"{bars_ref}:{n}"],
                                 check=True, capture_output=True).stdout
            frames.append(pd.read_csv(io.BytesIO(gzip.decompress(raw)), dtype={"ticker": str}))
    if not frames:
        return pd.DataFrame(columns=["ticker", "ts_et", "open", "high", "low", "close", "volume"])
    b = pd.concat(frames, ignore_index=True)
    b = b.sort_values("fetched_at").drop_duplicates(["ticker", "ts_et"], keep="last")
    b["date"] = b["ts_et"].str[:10]
    b["t"] = b["ts_et"].str[11:16]
    return b.sort_values(["ticker", "ts_et"]).reset_index(drop=True)


def load_picks(repo: Path) -> pd.DataFrame:
    cols = ["date", "list_category", "group", "ticker", "ATR", "Low", "High", "Price"]
    hist = repo / "data" / "picks" / "history"
    files = sorted(hist.glob("picks_????-??.csv")) if hist.is_dir() else []
    if not files:
        files = [repo / "data" / "picks" / "picks.csv"]
    frames = []
    for f in files:
        if not f.exists():
            continue
        header = pd.read_csv(f, nrows=0).columns
        frames.append(pd.read_csv(f, usecols=[c for c in cols if c in header], dtype=str, low_memory=False))
    p = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=cols)
    for c in ["ATR", "Low", "High", "Price"]:
        p[c] = p[c].map(to_float)
    return p


def fetch_daily(tickers, cache_dir: Path, max_age_hours=20, log=print) -> dict:
    """1y Yahoo daily bars per ticker -> {ticker: DataFrame(o,h,l,c,v) indexed by date}."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = cache_dir / "daily.pkl"
    data = {}
    if cache.exists() and (time.time() - cache.stat().st_mtime) < max_age_hours * 3600:
        data = pickle.loads(cache.read_bytes())
    missing = [t for t in sorted(set(tickers)) if t not in data]
    if missing:
        log(f"fetching daily bars for {len(missing)} tickers")
    failed = []
    for i, t in enumerate(missing):
        url = YAHOO_URL.format(sym=t.replace(".", "-"))
        ok = False
        for _ in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                payload = yahoo_splits.cleaned(json.load(urllib.request.urlopen(req, timeout=15)),
                                               trim=False)
                r = payload["chart"]["result"][0]
                q = r["indicators"]["quote"][0]
                tz = timezone(timedelta(seconds=r.get("meta", {}).get("gmtoffset", -18000)))
                rows = []
                for k, ts in enumerate(r.get("timestamp") or []):
                    vals = [q["open"][k], q["high"][k], q["low"][k], q["close"][k]]
                    if None in vals:
                        continue
                    rows.append((datetime.fromtimestamp(ts, tz).date().isoformat(), *vals, q["volume"][k]))
                data[t] = rows
                ok = True
                break
            except Exception:
                time.sleep(2)
        if not ok:
            failed.append(t)
        time.sleep(0.15)
        if i and i % 200 == 0:
            log(f"  {i}/{len(missing)}")
    if failed:
        log(f"[warn] Yahoo daily bars failed for {len(failed)} tickers: {', '.join(failed[:20])}"
            + (" ..." if len(failed) > 20 else ""))
    cache.write_bytes(pickle.dumps(data))
    out = {}
    for t, rows in data.items():
        if not rows:
            continue
        df = pd.DataFrame(rows, columns=["date", "o", "h", "l", "c", "v"]).drop_duplicates("date", keep="last")
        df = df.set_index("date").sort_index()
        df["ema21"] = df["c"].ewm(span=21, adjust=False).mean()
        df["sma50"] = df["c"].rolling(50).mean()
        out[t] = df
    return out


def to_float(x):
    try:
        if isinstance(x, str):
            x = x.replace("%", "").replace(",", "")
        v = float(x)
        return v if np.isfinite(v) else np.nan
    except Exception:
        return np.nan


# ---------------------------------------------------------------------------
# Path simulation (pure)
# ---------------------------------------------------------------------------
def bar_points(o, h, l, c):
    """Intrabar path assumption: green bar O-L-H-C, red bar O-H-L-C."""
    return [o, l, h, c] if c >= o else [o, h, l, c]


def walk(points, start_k, start_px, stop, target, gap_offset=0):
    """Walk the point path from index start_k (price start_px).

    Returns (outcome, k, fill) where outcome is 'stop', 'target' or None. A segment
    whose end index k satisfies (k - gap_offset) % 4 == 0 runs from one bar's close to
    the next bar's open, i.e. a gap: a level crossed there fills at that open.
    """
    prev = start_px
    for k in range(start_k + 1, len(points)):
        p = points[k]
        lo, hi = min(prev, p), max(prev, p)
        hit_s = stop is not None and lo <= stop
        hit_t = target is not None and hi >= target
        if hit_s or hit_t:
            first = ("stop" if p < prev else "target") if (hit_s and hit_t) else ("stop" if hit_s else "target")
            gap = (k - gap_offset) % 4 == 0
            level = stop if first == "stop" else target
            return first, k, (p if gap else level)
        prev = p
    return None, len(points) - 1, prev


def first_reach_up(pts, k0, level, gap_offset=0):
    """First segment at/after k0 where price reaches >= level -> (k, fill) or None.

    A segment ending at index k+1 with (k+1 - gap_offset) % 4 == 0 is a gap (one bar's
    close to the next bar's open), so a level crossed there fills at that open, same
    rule as walk().
    """
    for k in range(k0, len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        if a >= level:
            return k, a
        if a < level <= b:
            if (k + 1 - gap_offset) % 4 == 0:
                return k + 1, b
            return k, level
    return None


def simulate(pts, fwd_days, entry_k, entry_px, stop, atr, gap_offset=0):
    """Paper trade from pts[entry_k] at entry_px. pts covers the entry day; fwd_days
    adds HORIZON daily bars. Returns race1, fwd10 and the managed exit mA10 (ATR)."""
    pts = list(pts)
    marks = [len(pts) - 1]
    for (o, h, l, c) in fwd_days:
        pts += bar_points(o, h, l, c)
        marks.append(len(pts) - 1)
    res = {"nfwd": len(marks) - 1}
    out, _, _ = walk(pts, entry_k, entry_px, entry_px - atr, entry_px + atr, gap_offset)
    res["race1"] = 1.0 if out == "target" else (0.0 if out == "stop" else np.nan)
    res["fwd10"] = (pts[marks[HORIZON]] - entry_px) / atr if len(marks) > HORIZON else np.nan
    res["mA10"] = np.nan
    if stop is not None and entry_px > stop and len(marks) > HORIZON:
        out, k, fill = walk(pts, entry_k, entry_px, stop, None, gap_offset)
        ex = fill if (out == "stop" and k <= marks[HORIZON]) else pts[marks[HORIZON]]
        res["mA10"] = (ex - entry_px) / atr
        res["risk_atr"] = (entry_px - stop) / atr
    return res


def vwap_series(o, h, l, c, v):
    tp = (h + l + c) / 3
    cv = np.cumsum(v)
    return np.where(cv > 0, np.cumsum(tp * v) / np.maximum(cv, 1), np.nan)


# ---------------------------------------------------------------------------
# Triggers on the entry day (pure given arrays)
# ---------------------------------------------------------------------------
def find_triggers(o, h, l, c, v, dlow, yclose, ema21, sma50, ema_rising, atr):
    """Return [(trigger, entry_k, entry_px)] for one name on one entry day.

    o/h/l/c/v are the day's 13 30-minute bars from 09:30. dlow/yclose are the prior
    session's low and close; ema21/sma50 are the prior close's moving averages.
    """
    n = len(o)
    pts, bs = [], []
    for i in range(n):
        bs.append(len(pts))
        pts += bar_points(o[i], h[i], l[i], c[i])
    be = [s + 3 for s in bs]
    out = [("AT10", bs[1], o[1])]

    # ORB2: break of the 09:30 bar's high, filled by the end of the 10:30 bar.
    r = first_reach_up(pts[:be[ORB_BY_BAR] + 1], be[0], h[0] + 0.01)
    if r:
        out.append(("ORB2", r[0], r[1]))

    def undercut_reclaim(level):
        """Dip below `level` starting by UNDERCUT_BY_BAR, fill on the first trade back up
        through it, dip no deeper than UNDERCUT_MAX_ATR."""
        und = next((i for i in range(n) if l[i] < level), None)
        if und is None or und > UNDERCUT_BY_BAR:
            return None
        k0 = bs[und] + pts[bs[und]:bs[und] + 4].index(l[und])
        r_ = first_reach_up(pts, k0, level)
        if r_ and (level - min(pts[:r_[0] + 1])) / atr <= UNDERCUT_MAX_ATR:
            return r_
        return None

    # PDL2: undercut & rally at the prior-day low.
    if dlow and dlow > 0:
        r = undercut_reclaim(dlow)
        if r:
            out.append(("PDL2", r[0], r[1]))

    # URMA: undercut & rally at a key MA (21EMA, then 50SMA) that the prior close held
    # above and the day opened above. First MA that qualifies wins.
    for ma in (ema21, sma50):
        if ma and ma > 0 and yclose and yclose > ma and o[0] > ma:
            r = undercut_reclaim(ma)
            if r:
                out.append(("URMA", r[0], r[1]))
                break

    # EMA21b: tap of a rising 21EMA from above, entry on a break of the tap bar's high.
    if ema21 and ema_rising and yclose and yclose > ema21 and o[0] > ema21:
        tb = next((i for i in range(n) if l[i] <= ema21 + 0.1 * atr), None)
        if tb is not None and tb < n - 1:
            r = first_reach_up(pts[:bs[min(EMA_TAP_BEFORE_BAR, n - 1)] + 1], be[tb], h[tb] + 0.01)
            if r:
                out.append(("EMA21b", r[0], r[1]))

    # VWAP2: first hour closes above VWAP, a dip closes below it while holding the prior
    # low, a reclaim close above it by 11:30, entry on a break of the reclaim bar's high.
    vw = vwap_series(o, h, l, c, v)
    if dlow and c[0] > vw[0] and c[1] > vw[1]:
        dip = next((i for i in range(2, VWAP_RECLAIM_BY_BAR + 1) if c[i] < vw[i]), None)
        if dip is not None:
            rc = next((i for i in range(dip + 1, VWAP_RECLAIM_BY_BAR + 1) if c[i] > vw[i]), None)
            if rc is not None and l[:rc + 1].min() > dlow:
                r = first_reach_up(pts, be[rc], h[rc] + 0.01)
                if r:
                    out.append(("VWAP2", r[0], r[1]))

    # REV2: undercut the prior low, then at 15:30 above the prior close and in the top
    # half of the day's range -> buy the 15:30 open.
    if dlow and n == 13 and l[:12].min() < dlow:
        px, hi, lo = o[12], h[:12].max(), l[:12].min()
        if yclose and px > yclose and px > (hi + lo) / 2:
            out.append(("REV2", bs[12], px))
    return pts, out


# ---------------------------------------------------------------------------
# Building trade rows
# ---------------------------------------------------------------------------
def bars_ok(arr) -> bool:
    """Bars must be the session's slots in order from 09:30 with none missing (only the
    15:30 bar may be absent). Trigger rules index bars by position, so a missing 10:00
    bar would silently shift every time label."""
    t = [str(x) for x in arr[:, 0]]
    return len(t) >= 12 and t == TIMES[:len(t)]


def bar_scale(df, day, bar_close) -> float:
    """Factor that puts Yahoo daily prices onto the archived bars' scale for `day`.

    Archived 30m bars are split-adjusted as of their fetch and never rewritten; the daily
    frame is re-fetched each run. A split in between leaves them on different scales, so
    compare the bars' last close on `day` with Yahoo's close and return their ratio when the
    gap exceeds BAR_SCALE_TOLERANCE (1.0 otherwise, or when `day` isn't in the frame).
    """
    if df is None or day not in df.index or not bar_close > 0:
        return 1.0
    yc = df.loc[day, "c"]
    if not yc > 0:
        return 1.0
    ratio = bar_close / yc
    return ratio if abs(ratio - 1) > BAR_SCALE_TOLERANCE else 1.0


def need_benchmark(daily):
    if "SPY" not in daily:
        raise SystemExit("SPY daily bars could not be fetched from Yahoo; the scoreboard needs them "
                         "for session dates and the market tape. Nothing written.")


def build_trades(bars, picks, daily, log=print):
    need_benchmark(daily)
    spy = daily["SPY"]
    sessions = list(spy.index)
    nxt = {d: sessions[i + 1] for i, d in enumerate(sessions[:-1])}
    arch_dates = set(bars["date"].unique())
    bars_by = {k: g[["t", "open", "high", "low", "close", "volume"]].to_numpy()
               for k, g in bars.groupby(["ticker", "date"])}
    nd = (picks.groupby(["date", "ticker"])
          .agg(atr=("ATR", "first"), dlow=("Low", "first"), close=("Price", "first")).reset_index())
    nd["E"] = nd["date"].map(nxt)
    nd = nd[nd["E"].isin(arch_dates)]
    rows = []
    for rec in nd.itertuples(index=False):
        t, D, E, atr = rec.ticker, rec.date, rec.E, rec.atr
        arr = bars_by.get((t, E))
        if arr is None or not (atr and atr > 0) or not bars_ok(arr):
            continue
        df = daily.get(t)
        # Every Yahoo daily price below is put on the archived bars' scale (a split between
        # the bar archive and this run would otherwise mix scales).
        sc = bar_scale(df, E, float(arr[-1][4]))
        fwd, ema21, sma50, ema_rising, yclose, dlow = [], None, None, None, rec.close, rec.dlow
        if df is not None and E in df.index:
            j = df.index.get_loc(E)
            fwd = [tuple(x * sc for x in row)
                   for row in df.iloc[j + 1:j + 1 + HORIZON][["o", "h", "l", "c"]].to_numpy()]
        if df is not None and D in df.index:
            i = df.index.get_loc(D)
            ema21, sma50, yclose = df["ema21"].iloc[i] * sc, df["sma50"].iloc[i] * sc, df["c"].iloc[i] * sc
            # Finviz values are as of D. Take D's low from Yahoo (on the bars' scale) and
            # rescale ATR when a split came after D.
            dlow = df["l"].iloc[i] * sc
            adj = yclose / rec.close if rec.close and rec.close > 0 else 1.0
            if abs(adj - 1) > SPLIT_TOLERANCE:
                atr = atr * adj
            ema_rising = bool(i >= 5 and df["ema21"].iloc[i] > df["ema21"].iloc[i - 5])
            sma50 = sma50 if np.isfinite(sma50) else None
        o, h, l, c, v = (arr[:, i].astype(float) for i in (1, 2, 3, 4, 5))
        pts, trigs = find_triggers(o, h, l, c, v, dlow, yclose, ema21, sma50, ema_rising, atr)
        for trig, k, px in trigs:
            lod = min(pts[:k + 1])
            s = simulate(pts, fwd, k, px, lod - STOP_BUFFER_ATR * atr, atr)
            rows.append(dict(date=D, E=E, ticker=t, trig=trig, entry_time=TIMES[min(k // 4, 12)], **s))
    log(f"trade rows: {len(rows)}")
    return pd.DataFrame(rows)


def build_status(repo: Path, bars_by, daily, arch_dates):
    """10:05 (morning) and 15:30 (pre_close) status reads as paper trades at the read price."""
    out = []
    # read_bar = the bar in progress at the read (10:00 bar at 10:05, 15:30 bar at 15:30).
    # The path is the read price, then that bar's low/high/close, then later bars, so a
    # stop or target touched after the read inside the same bar is seen. The read's own
    # low already includes anything before the read, so the stop isn't hit by earlier prices.
    for sess, fname, read_bar in [("morning", "morning.csv", 1), ("pre_close", "pre_close.csv", 12)]:
        f = repo / "data" / "picks" / "sessions" / fname
        if not f.exists():
            continue
        m = pd.read_csv(f, dtype=str, low_memory=False).drop_duplicates(["date", "ticker"], keep="last")
        m = m[m["date"].isin(arch_dates)]
        for r in m.itertuples(index=False):
            arr = bars_by.get((r.ticker, r.date))
            atr, px, lo = to_float(r.atr), to_float(r.price), to_float(r.low)
            if arr is None or len(arr) <= read_bar or not atr > 0 or not px > 0 or not bars_ok(arr):
                continue
            o, h, l, c = (arr[:, i].astype(float) for i in (1, 2, 3, 4))
            # A read price far outside its own bar means the bars were rescaled since
            # (a split): skip rather than mix scales.
            if not (l[read_bar] - READ_PRICE_SLACK_ATR * atr <= px <= h[read_bar] + READ_PRICE_SLACK_ATR * atr):
                continue
            pts = [px] + bar_points(o[read_bar], h[read_bar], l[read_bar], c[read_bar])[1:]
            for i in range(read_bar + 1, len(arr)):
                pts += bar_points(o[i], h[i], l[i], c[i])
            df = daily.get(r.ticker)
            sc = bar_scale(df, r.date, c[-1])   # forward daily path on the bars' scale
            fwd = []
            if df is not None and r.date in df.index:
                j = df.index.get_loc(r.date)
                fwd = [tuple(x * sc for x in row)
                       for row in df.iloc[j + 1:j + 1 + HORIZON][["o", "h", "l", "c"]].to_numpy()]
            stop = (lo - STOP_BUFFER_ATR * atr) if (lo == lo and lo < px) else px - atr
            s = simulate(pts, fwd, 0, px, stop, atr, gap_offset=0)
            out.append(dict(sess=sess, E=r.date, ticker=r.ticker, status=r.status, **s))
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------
# Scoring (pure)
# ---------------------------------------------------------------------------
def spy_context(spy: pd.DataFrame, dates):
    """Per entry date: tape ('chop'/'trend' by SPY 10d efficiency ratio vs the window
    median) and market phase id (runs of >= PHASE_MIN_SESSIONS sessions where SPY's
    PHASE_LOOKBACK-session change keeps one sign; 'up from YYYY-MM-DD' / 'down from ...')."""
    r = spy["c"].pct_change()
    eff = {}
    for i in range(10, len(spy)):
        w = r.iloc[i - 9:i + 1].values
        path = np.abs(w).sum()
        eff[spy.index[i]] = abs(np.prod(1 + w) - 1) / path if path else np.nan
    chg = np.sign(spy["c"] - spy["c"].shift(PHASE_LOOKBACK))
    idx = list(spy.index)
    labels = {}
    counts = {"up": 0, "down": 0}
    i = 0
    while i < len(idx):
        s = chg.iloc[i]
        j = i
        while j + 1 < len(idx) and chg.iloc[j + 1] == s:
            j += 1
        if s != 0 and np.isfinite(s) and (j - i + 1) >= PHASE_MIN_SESSIONS:
            kind = "up" if s > 0 else "down"
            counts[kind] += 1
            for d in idx[i:j + 1]:
                labels[d] = f"{kind} from {idx[i]}"
        i = j + 1
    med = np.nanmedian([eff.get(d, np.nan) for d in dates]) if len(dates) else np.nan
    tape = {d: ("trend" if eff.get(d, np.nan) > med else "chop") for d in dates}
    phase = {d: labels.get(d) for d in dates}
    return tape, phase


def score_entry(own: pd.DataFrame, basket: pd.DataFrame, tape: dict, phase: dict,
                same_names: pd.DataFrame | None = None) -> dict:
    """Score one entry type. own/basket rows carry E, ticker, race1, mA10.

    edge10 = per-date mean of (own mA10 - basket mA10), across dates.
    """
    own = own.dropna(subset=["mA10"])
    bk = basket.dropna(subset=["mA10"]).groupby("E")[["mA10", "race1"]].mean()
    own = own[own["E"].isin(bk.index)]
    res = {"n": int(len(own)), "dates": int(own["E"].nunique())}
    if res["dates"] == 0:
        return res
    od = own.groupby("E")[["mA10", "race1"]].mean()
    d_edge = od["mA10"] - bk.loc[od.index, "mA10"]
    d_race = od["race1"] - bk.loc[od.index, "race1"]
    res["edge10"] = float(d_edge.mean())
    res["race"] = float(100 * d_race.mean())
    res["days"] = float(100 * (d_edge > 0).mean())
    res["paper10"] = float(od["mA10"].mean())
    # Same comparison with no stop (plain 10-session hold): shows how much the stop rule
    # moves the result. Not graded.
    oh = own.dropna(subset=["fwd10"]).groupby("E")["fwd10"].mean() if "fwd10" in own else pd.Series(dtype=float)
    bh = basket.dropna(subset=["fwd10"]).groupby("E")["fwd10"].mean() if "fwd10" in basket else pd.Series(dtype=float)
    common = oh.index.intersection(bh.index)
    res["hold10"] = float((oh[common] - bh[common]).mean()) if len(common) else None
    res["race_abs"] = float(100 * od["race1"].mean())
    for tp in ("chop", "trend"):
        s = d_edge[[tape.get(d) == tp for d in d_edge.index]]
        res[tp] = float(s.mean()) if len(s) else None
    contrib = own.assign(c=own["mA10"] - own["E"].map(bk["mA10"])).groupby("ticker")["c"].sum().sort_values(ascending=False)
    top = list(contrib.index[:TOP_N_TICKERS])
    rest = own[~own["ticker"].isin(top)]
    if len(rest):
        rd = rest.groupby("E")["mA10"].mean()
        res["ex_top"] = float((rd - bk.loc[rd.index, "mA10"]).mean())
    else:
        res["ex_top"] = None
    total = contrib.sum()
    res["top5_share"] = float(contrib.head(TOP_N_TICKERS).sum() / total) if total > 0 else None
    phases = {}
    for ph in sorted({p for p in phase.values() if p}):
        s = d_edge[[phase.get(d) == ph for d in d_edge.index]]
        if len(s) >= PHASE_MIN_DATES:
            phases[ph] = {"edge10": float(s.mean()), "days": float(100 * (s > 0).mean()), "dates": int(len(s))}
    res["phases"] = phases
    if same_names is not None and len(same_names):
        sn = same_names.dropna(subset=["mA10"])
        sn = sn[sn["E"].isin(od.index)].groupby("E")["mA10"].mean()
        if len(sn):
            res["selection"] = float((sn - bk.loc[sn.index, "mA10"]).mean())
            res["entry"] = float((od.loc[sn.index, "mA10"] - sn).mean())
    return res


def grade(s: dict) -> str:
    """Fixed rubric. Order: too few -> '-'; any D condition -> D; A; B; else C.

    A: edge10 > 0 and days >= 60% overall, and edge10 > 0 with days >= 60% inside at
       least one SPY up-phase AND one down-phase (each phase >= PHASE_MIN_DATES dates).
    B: edge10 > 0, days >= 60%, positive in both the chop and trend halves.
    C: |edge10| < 0.05 (a wash, even if slightly negative) or days 45-60%, or anything
       that is neither A, B nor D.
    D: edge10 <= -0.05, or days < 45%, or the top 5 tickers made > 100% of the gain.
    """
    if s.get("dates", 0) < GRADE_MIN_DATES or s.get("n", 0) < GRADE_MIN_TRADES or s.get("edge10") is None:
        return "-"
    e, days = s["edge10"], s["days"]
    top5 = s.get("top5_share")
    if e <= -GRADE_FLAT_EDGE or days < GRADE_DAYS_WEAK or (top5 is not None and top5 > 1.0):
        return "D"
    if abs(e) < GRADE_FLAT_EDGE:
        return "C"
    strong = e > 0 and days >= GRADE_DAYS_STRONG
    ph = s.get("phases") or {}
    passing = {k for k, v in ph.items() if v["edge10"] > 0 and v["days"] >= GRADE_DAYS_STRONG}
    if strong and any(k.startswith("up") for k in passing) and any(k.startswith("down") for k in passing):
        return "A"
    if strong and (s.get("chop") or 0) > 0 and (s.get("trend") or 0) > 0:
        return "B"
    return "C"


def verdict(key: str, s: dict, g: str) -> str:
    if g == "-":
        if s.get("n"):
            return f"Too few trades to grade ({s.get('n', 0)} on {s.get('dates', 0)} days)."
        return "Not tested yet."
    base = {"pdh": "that morning's other names", "pdh_late": "that afternoon's other names"}.get(key, "the 10:00 basket")
    e = s["edge10"]
    head = (f"Matched {base} over 10 sessions" if abs(e) < 0.005 else
            f"{'Beat' if e > 0 else 'Trailed'} {base} by {abs(e):.2f} ATR over 10 sessions")
    parts = [head, f"better on {s['days']:.0f}% of {s['dates']} days"]
    if key not in ("pdh", "pdh_late") and s.get("entry") is not None:
        parts.append(f"entry {s['entry']:+.2f}, names {s['selection']:+.2f}")
    return "; ".join(parts) + "."


def caveat(s: dict) -> str:
    notes = []
    h, e = s.get("hold10"), s.get("edge10")
    if h is not None and e is not None and abs(h - e) >= 0.15:
        notes.append(f"With no stop (plain 10-session hold) the edge is {h:+.2f} ATR.")
    t5 = s.get("top5_share")
    if t5 is not None and t5 > 0.5:
        notes.append(f"Top {TOP_N_TICKERS} tickers made {100 * t5:.0f}% of the gain.")
    if s.get("dates", 0) and s.get("dates", 0) < 20:
        notes.append(f"Only {s['dates']} days.")
    return " ".join(notes)


def _join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" and {names[-1]}"


def headline_for(entries) -> str:
    """Headline naming each A/B entry against its own baseline: the 10:00 basket for
    bar entries, the rest of that read's names for the 10:05/15:30 triggers."""
    low = lambda n: n[:1].lower() + n[1:]
    good = [e for e in entries if e["grade"] in ("A", "B")]
    bars_ = [low(e["name"]) for e in good if e["key"] not in ("pdh", "pdh_late")]
    reads = {"pdh": "the 10:05 trigger beat the rest of that morning's names",
             "pdh_late": "the 3:30 trigger beat the rest of that afternoon's names"}
    read_txt = [reads[e["key"]] for e in good if e["key"] in reads]
    if not bars_ and not read_txt:
        return "No entry beat its baseline this run."
    words = {1: "One entry", 2: "Two entries", 3: "Three entries", 4: "Four entries"}
    parts = []
    if bars_:
        parts.append(f"{words.get(len(bars_), f'{len(bars_)} entries')} beat a plain 10:00 buy: {_join(bars_)}")
    if read_txt:
        txt = _join(read_txt)
        parts.append(txt[:1].upper() + txt[1:] if not parts else txt)
    return "; ".join(parts) + "."


def r2(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 2)


def r1(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 1)


def build_document(T: pd.DataFrame, S: pd.DataFrame, spy: pd.DataFrame, prev: dict | None,
                   as_of: str) -> dict:
    dates = sorted(T["E"].unique()) if len(T) else []
    tape, phase = spy_context(spy, dates + sorted(S["E"].unique() if len(S) else []))
    basket = T[T["trig"] == "AT10"]
    at10 = basket.set_index(["E", "ticker"])
    scored = {}
    for trig, key in TRIGGER_KEY.items():
        own = T[T["trig"] == trig]
        same = at10.loc[at10.index.intersection(own.set_index(["E", "ticker"]).index)].reset_index()
        scored[key] = score_entry(own, basket, tape, phase, same)
    for key, sess in (("pdh", "morning"), ("pdh_late", "pre_close")):
        ss = S[S["sess"] == sess] if len(S) else S
        if len(ss):
            scored[key] = score_entry(ss[ss["status"] == "triggered"], ss, tape, phase)
        else:
            scored[key] = {"n": 0, "dates": 0}
    prev_entries = {e.get("key"): e for e in (prev or {}).get("entries", [])}
    baselines = {"pdh": "that morning's 10:05 read, all names", "pdh_late": "that afternoon's 3:30 read, all names"}
    entries = []
    for key in ["ur_pdl", "pdh", "pullback", "orb", "ema21", "vwap", "pdh_late", "ur_ma"]:
        s = scored.get(key, {})
        g = grade(s)
        entries.append({
            "key": key,
            "name": ENTRY_NAMES.get(key) or prev_entries.get(key, {}).get("name", key),
            "grade": g,
            "baseline": baselines.get(key, "same day's picks bought at 10:00"),
            "edge10": r2(s.get("edge10")), "race": r1(s.get("race")), "race_abs": r1(s.get("race_abs")),
            "days": r1(s.get("days")), "n": s.get("n") or None, "dates": s.get("dates") or None,
            "chop": r2(s.get("chop")), "trend": r2(s.get("trend")), "ex_top": r2(s.get("ex_top")),
            "top5_share": r2(s.get("top5_share")), "paper10": r2(s.get("paper10")),
            "hold10": r2(s.get("hold10")),
            "selection": r2(s.get("selection")), "entry": r2(s.get("entry")),
            "phases": {k: {"edge10": r2(v["edge10"]), "days": r1(v["days"]), "dates": v["dates"]}
                       for k, v in (s.get("phases") or {}).items()},
            "verdict": verdict(key, s, g),
            "caveat": caveat(s),
        })
    headline = headline_for(entries)
    bk = basket.dropna(subset=["mA10"]).groupby("E")["mA10"].mean()
    spy_w = spy.loc[[d for d in spy.index if dates and dates[0] <= d <= dates[-1]], "c"]
    phase_days = pd.Series([phase.get(d) for d in bk.index]).value_counts()
    scored_phases = [p for p, k in phase_days.items() if k >= PHASE_MIN_DATES]
    market = (f"SPY {spy_w.iloc[0]:.0f} to a {spy_w.min():.0f} low, then {spy_w.iloc[-1]:.0f}. "
              f"Phases with {PHASE_MIN_DATES}+ scored days: {', '.join(sorted(scored_phases)) or 'none'}.") if len(spy_w) else ""
    history = list((prev or {}).get("history", []))
    history = [h for h in history if h.get("as_of") != as_of]
    history.append({"as_of": as_of, "study_version": STUDY_VERSION,
                    "grades": {e["key"]: e["grade"] for e in entries},
                    "edges": {e["key"]: e["edge10"] for e in entries}})
    history = history[-HISTORY_KEEP:]
    doc = dict(prev or {})
    doc.update({
        "schema": max(2, int((prev or {}).get("schema", 1))),
        "study_version": STUDY_VERSION,
        "as_of": as_of,
        "window": f"{dates[0]} to {dates[-1]}" if dates else "",
        "pick_days": len(dates),
        "scored_days": int(bk.index.nunique()),
        "entries_simulated": int(len(T) + len(S)),
        "market": market,
        "headline": headline,
        "baseline": {"name": "Same day's picks bought at 10:00, stop 0.1 ATR under the day's low",
                     "paper10": r2(bk.mean()) if len(bk) else None,
                     # the cockpit page reads baseline.fwd10; same number as paper10
                     "fwd10": r2(bk.mean()) if len(bk) else None},
        "entries": entries,
        "rubric": {
            "-": f"Not tested, or fewer than {GRADE_MIN_DATES} days / {GRADE_MIN_TRADES} trades",
            "A": "Beat the 10:00 basket on most days in both a rising and a falling market phase",
            "B": "Beat the 10:00 basket on most days, in both choppy and trending tape",
            "C": "About the same as the 10:00 basket",
            "D": "Worse than the 10:00 basket, or the gain comes from a few names",
        },
        "caveats": [
            "Each day's last 10 sessions have no 10-session result yet, so the newest two weeks are not scored.",
            "Bars are 30 minutes: the order of high and low inside a bar is assumed, not seen.",
            "Grades restate the numbers against a fixed rule; they are not sizing or entry advice.",
        ],
        "next_run": "Saturdays after the weekly bar archive",
        "run_by": "bars_scoreboard.py (weekly job)",
        "history": history,
    })
    return doc


def stale_archive_message(bars_through: str, as_of: str) -> str | None:
    """Why the archive is too old to score on `as_of`, or None when it holds last week (FRESHNESS).

    On 2026-12-13 the routine ran at 05:36 UTC and the Saturday archive job, 15.5 h late,
    landed at 05:42: the run saw bars only through Dec 4, read that as "no new bars" and
    skipped the week in silence. Refusing makes that a visible failure instead.
    """
    from check_freshness import last_completed_week, week_monday  # noqa: WPS433 (no pandas needed)
    from datetime import date as _date
    need = last_completed_week(_date.fromisoformat(as_of))
    have = week_monday(_date.fromisoformat(bars_through))
    if have >= need:
        return None
    return (f"the bar archive ends {bars_through}, so the week of {need} isn't archived yet "
            f"(archive_bars.yml is a Saturday GitHub cron, which has started up to a day late). Rerun once it "
            f"lands, or pass --allow-stale to score the older bars anyway.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--bars-ref", default="origin/bars")
    ap.add_argument("--bars-dir", default=None)
    ap.add_argument("--cache-dir", default="/tmp/bars_scoreboard_cache")
    ap.add_argument("--prev", default=None, help="current scoreboard JSON; its history is kept")
    ap.add_argument("--out", required=True)
    ap.add_argument("--as-of", default=None, help="run date for the history entry (default: today, US Eastern)")
    ap.add_argument("--trades-out", default=None, help="optional pickle of the trade rows")
    ap.add_argument("--allow-stale", action="store_true",
                    help="score even when the archive doesn't hold last week yet (default: refuse, exit 3)")
    a = ap.parse_args(argv)
    repo = Path(a.repo)
    bars = load_bars(repo, a.bars_ref, Path(a.bars_dir) if a.bars_dir else None)
    if bars is None or len(bars) == 0:
        raise SystemExit(f"No 30-minute bars found at {a.bars_dir or a.bars_ref}; nothing written.")
    print(f"bars: {len(bars)} rows, {bars['ticker'].nunique()} tickers, {bars['date'].min()}..{bars['date'].max()}")
    as_of = a.as_of or datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    why = stale_archive_message(str(bars["date"].max()), as_of)
    if why and not a.allow_stale:
        print(f"::error::Scoreboard not run: {why}")
        return 3
    if why:
        print(f"warning: {why} (--allow-stale)")
    picks = load_picks(repo)
    daily = fetch_daily(list(bars["ticker"].unique()) + BENCH, Path(a.cache_dir))
    T = build_trades(bars, picks, daily)
    bars_by = {k: g[["t", "open", "high", "low", "close", "volume"]].to_numpy()
               for k, g in bars.groupby(["ticker", "date"])}
    S = build_status(repo, bars_by, daily, set(bars["date"].unique()))
    print(f"status rows: {len(S)}")
    if a.trades_out:
        pd.to_pickle({"T": T, "S": S}, a.trades_out)
    prev = json.loads(Path(a.prev).read_text()) if a.prev and Path(a.prev).exists() else None
    doc = build_document(T, S, daily["SPY"], prev, as_of)
    doc["bars_through"] = str(bars["date"].max())
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(doc, indent=2, sort_keys=True))
    for e in doc["entries"]:
        print(f"{e['key']:9s} {e['grade']}  edge10={e['edge10']} days={e['days']} n={e['n']} dates={e['dates']} "
              f"chop={e['chop']} trend={e['trend']} ex_top={e['ex_top']} top5={e['top5_share']} paper10={e['paper10']} phases={e['phases']}")
    print("headline:", doc["headline"])
    print("market:", doc["market"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
