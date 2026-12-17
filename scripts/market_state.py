"""Market state facts for the Today tab (MARKET-STATE, 2026-12-17).

Per index (SPY, QQQ), as of the last completed session, from Yahoo daily bars:
  * uptrend  = close > EMA21, EMA21 rising, EMA21 > SMA50, SMA50 rising (+ the four parts)
  * follow-through-day (FTD) state machine: none -> correction -> ftd -> post -> none
Written to the DERIVED file data/picks/market_state.json (overwritten each run; no CSV column).
The app shows these as facts only (owner directive: no advice). Never fatal: the workflow step
is continue-on-error. Studied definition: knowledge/ (RS entry-conditions study, 2026-12).

Constants (documented in README § Configurable parameters and CLAUDE.md as well):
  MS_EMA_SPAN         21    EMA span in the uptrend test (recursive, seeded with the first close)
  MS_SMA_LEN          50    SMA length in the uptrend test
  MS_RISING_LOOKBACK  5     a line is "rising" when above its value this many sessions earlier
  FTD_DD              0.08  correction starts at a close this far below the 252-session closing high
  FTD_MIN_DAY         4     earliest day of the rally attempt (low = day 1) a follow-through can occur
  FTD_UP_PCT          1.25  % close-to-close gain needed (on volume above the prior day's)
  FTD_WINDOW          40    sessions a follow-through stays "ftd" (day 1 = the FTD day)
  PEAK_WINDOW         252   rolling window of the closing high (min_periods PEAK_MIN)
  PEAK_MIN            60
  MARKET_STATE_JSON_NAME  file name under data/picks/ the PWA reads
  MARKET_STATE_INDICES    ("SPY", "QQQ")
  MARKET_STATE_SETTLED_ET 16:15 ET — a bar dated today is dropped before this (partial session)
"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yahoo_splits  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

MS_EMA_SPAN = 21
MS_SMA_LEN = 50
MS_RISING_LOOKBACK = 5
FTD_DD = 0.08
FTD_MIN_DAY = 4
FTD_UP_PCT = 1.25
FTD_WINDOW = 40
PEAK_WINDOW = 252
PEAK_MIN = 60
MARKET_STATE_JSON_NAME = "market_state.json"
MARKET_STATE_INDICES = ("SPY", "QQQ")
MARKET_STATE_SETTLED_ET = (16, 15)
MARKET_CHART_URL = yahoo_splits.with_split_events(
    "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d")
YAHOO_TIMEOUT_S = 15
MIN_BARS = 80  # enough for SMA50 + a rising check and a peak with PEAK_MIN history


def _ema(vals, span):
    a = 2.0 / (span + 1)
    out, e = [], None
    for v in vals:
        e = float(v) if e is None else a * float(v) + (1 - a) * e
        out.append(e)
    return out


def _sma_last(vals, n, back=0):
    end = len(vals) - back
    if end < n:
        return None
    return sum(vals[end - n:end]) / n


def uptrend_read(close):
    """PURE. close (oldest first) → {uptrend, above_ema21, ema21_rising, ema21_above_sma50,
    sma50_rising} (booleans), or None when there isn't enough history."""
    lb = MS_RISING_LOOKBACK
    if len(close) < MS_SMA_LEN + lb:
        return None
    e = _ema(close, MS_EMA_SPAN)
    s_now, s_then = _sma_last(close, MS_SMA_LEN), _sma_last(close, MS_SMA_LEN, lb)
    parts = {
        "above_ema21": bool(close[-1] > e[-1]),
        "ema21_rising": bool(e[-1] > e[-1 - lb]),
        "ema21_above_sma50": bool(e[-1] > s_now),
        "sma50_rising": bool(s_now > s_then),
    }
    return {"uptrend": all(parts.values()), **parts}


def ftd_state(close, volume):
    """PURE. Follow-through-day state machine over arrays (oldest first) → dict
    {state: none|correction|ftd|post, ftd_date_idx, ftd_day, drawdown_pct, rally_low}.
    Order per bar k: (1) ftd/post & close < rally_low -> correction; elif post & close >= peak ->
    none; elif ftd & k > until -> post; (2) none & drawdown <= -FTD_DD -> correction (low = k);
    (3) correction: new low when close <= low close; day = k - low_i + 1; FTD when
    day >= FTD_MIN_DAY, gain >= FTD_UP_PCT % and volume > prior volume."""
    n = len(close)
    peaks = []
    for k in range(n):
        w = close[max(0, k - PEAK_WINDOW + 1):k + 1]
        peaks.append(max(w) if len(w) >= PEAK_MIN else None)
    state, low_i, rally_low, until, ftd_k = "none", None, None, None, None
    for k in range(n):
        c, pk = close[k], peaks[k]
        if state in ("ftd", "post") and c < rally_low:
            state, low_i = "correction", k
        elif state == "post" and pk is not None and c >= pk:
            state = "none"
        elif state == "ftd" and k > until:
            state = "post"
        if state == "none" and pk is not None and c / pk - 1 <= -FTD_DD:
            state, low_i = "correction", k
        if state == "correction":
            if c <= close[low_i]:
                low_i = k
            day = k - low_i + 1
            if (k > 0 and day >= FTD_MIN_DAY and (c / close[k - 1] - 1) * 100 >= FTD_UP_PCT
                    and volume[k] > volume[k - 1]):
                state, rally_low, until, ftd_k = "ftd", close[low_i], k + FTD_WINDOW - 1, k
    pk = peaks[-1]
    return {
        "state": state,
        "ftd_idx": ftd_k if state in ("ftd", "post") else None,
        "ftd_day": (n - 1 - ftd_k + 1) if state == "ftd" else None,
        "drawdown_pct": None if pk is None else round((close[-1] / pk - 1) * 100, 2),
        "rally_low": round(rally_low, 4) if state in ("ftd", "post") else None,
    }


def market_state(close, volume, dates=None):
    """PURE. One index: arrays (oldest first) → the JSON record, or None when too short.
    {state, ftd_date, ftd_day, drawdown_pct, rally_low, last_date, close, uptrend, parts...}"""
    if len(close) < MIN_BARS or len(volume) != len(close):
        return None
    up = uptrend_read(close)
    f = ftd_state(close, volume)
    out = {"last_date": dates[-1] if dates else None, "close": round(float(close[-1]), 4), **up,
           "state": f["state"],
           "ftd_date": dates[f["ftd_idx"]] if dates and f["ftd_idx"] is not None else None,
           "ftd_day": f["ftd_day"], "drawdown_pct": f["drawdown_pct"], "rally_low": f["rally_low"]}
    return out


def bars_from_chart(payload, drop_date=None):
    """PURE. Yahoo chart JSON → (dates, closes, volumes), bars with a null close/volume skipped,
    a bar dated `drop_date` dropped. Splits cleaned first."""
    res = yahoo_splits.cleaned(payload)["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    off = int(res.get("meta", {}).get("gmtoffset") or 0)
    dates, cl, vol = [], [], []
    for ts, c, v in zip(res.get("timestamp") or [], q.get("close") or [], q.get("volume") or []):
        if c is None or v is None:
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=off)).strftime("%Y-%m-%d")
        if d == drop_date:
            continue
        dates.append(d); cl.append(float(c)); vol.append(float(v))
    return dates, cl, vol


def _fetch(sym):
    req = urllib.request.Request(MARKET_CHART_URL.format(sym=sym), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=YAHOO_TIMEOUT_S) as r:
        return json.load(r)


def _unsettled_today(now_utc=None):
    """Today's ET date when its session isn't settled yet (before MARKET_STATE_SETTLED_ET), else None."""
    try:
        from zoneinfo import ZoneInfo
        now = (now_utc or datetime.now(timezone.utc)).astimezone(ZoneInfo("America/New_York"))
    except Exception:
        return None
    if (now.hour, now.minute) < MARKET_STATE_SETTLED_ET and now.weekday() < 5:
        return now.strftime("%Y-%m-%d")
    return None


def build(fetch=_fetch, indices=MARKET_STATE_INDICES, now_utc=None):
    """→ the full document. An index that fails is omitted; raises when none worked."""
    drop = _unsettled_today(now_utc)
    out = {}
    for i, sym in enumerate(indices):
        try:
            dates, cl, vol = bars_from_chart(fetch(sym), drop_date=drop)
            rec = market_state(cl, vol, dates)
            if rec:
                out[sym] = rec
        except Exception as exc:
            print(f"  [warn] market_state {sym} failed: {exc}")
        if i < len(indices) - 1:
            time.sleep(0.3)
    if not out:
        raise RuntimeError("market_state: no index could be read")
    return {"date": max(r["last_date"] for r in out.values()),
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ftd": {"drawdown": FTD_DD, "min_day": FTD_MIN_DAY, "up_pct": FTD_UP_PCT, "window": FTD_WINDOW},
            "indices": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "picks" / MARKET_STATE_JSON_NAME))
    args = ap.parse_args()
    doc = build()
    Path(args.out).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    for sym, r in doc["indices"].items():
        print(f"  {sym}: {r['last_date']} uptrend={r['uptrend']} state={r['state']} "
              f"ftd_day={r['ftd_day']} dd={r['drawdown_pct']}%")


if __name__ == "__main__":
    main()
