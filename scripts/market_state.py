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
  MS_SMA50_LEN        50    SMA length of the "above the 50SMA" fact and of the Webster pre-correction test
  MS_SMA200_LEN       200   SMA length of the "above the 200SMA" fact (RESTED-LEG, 2026-12-20: the rested-leg
                            setup made +0.04R a trade with QQQ below its 200-day vs +3.57R above; null under 200 closes)
  WB_MIN_DAY          4     Webster: earliest day of the rally attempt a qualifying day can confirm (FTD)
  WB_UP_PCT           1.0   Webster: % close-to-close gain a qualifying day needs (and volume above the prior day's)
  WB_PEAK_WINDOW      252   Webster: closing-high window for "a new high ends the cycle" (min WB_PEAK_MIN)
  WB_PEAK_MIN         60
  WB_PINK_CLOSE_POS   0.5   Webster: a down day closing in the upper half of its range starts a rally attempt ("pink" day)
  MY_UP_REBOUND_DD    0.08  groups.my_up: an index counts as rebounding when it closed this far below its 252-session
                            closing high at some point in the last MY_UP_REBOUND_LOOKBACK sessions and now closes
                            above an EMA21 that is above its value MS_RISING_LOOKBACK sessions earlier
  MY_UP_REBOUND_LOOKBACK 60
  MARKET_STATE_JSON_NAME  file name under data/picks/ the PWA reads
  MARKET_STATE_INDICES    ("SPY", "QQQ")
  MARKET_STATE_SETTLED_ET 16:15 ET — a bar dated today is dropped before this (partial session)
  OB_RSI_N            14    QQQ overbought read (TWIN-DISPLAY, 2026-12-21): Wilder RSI length
  OB_RSI_LEVEL        70    on when RSI(14) is above this at the close ...
  OB_CALM_SESSIONS    120   ... and QQQ has not closed OB_DROP under its PEAK_WINDOW closing high for more than
  OB_DROP             0.08  this many sessions. The tested definition of knowledge/market-breadth-study-2026-12.md
                            § 4b–4c ("QQQ overbought after a long calm run"; the study calls it the price twin).
                            Retuning these changes what the study tested; the app shows the study's results.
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
MS_SMA50_LEN = 50
WB_MIN_DAY = 4
WB_UP_PCT = 1.0
WB_PEAK_WINDOW = 252
WB_PEAK_MIN = 60
WB_PINK_CLOSE_POS = 0.5
MY_UP_REBOUND_DD = 0.08
MY_UP_REBOUND_LOOKBACK = 60
MARKET_STATE_JSON_NAME = "market_state.json"
MARKET_STATE_INDICES = ("SPY", "QQQ")
MARKET_STATE_SETTLED_ET = (16, 15)
MARKET_CHART_URL = yahoo_splits.with_split_events(
    "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d")
YAHOO_TIMEOUT_S = 15
MS_SMA200_LEN = 200  # "above the 200SMA" fact (RESTED-LEG); null under 200 closes
# QQQ overbought read (TWIN-DISPLAY): the study's tested setting; see the docstring. The 2y pull gives ~500
# sessions, so "sessions since the drop" is capped at what was fetched (`since_drop_capped`).
OB_RSI_N = 14
OB_RSI_LEVEL = 70
OB_CALM_SESSIONS = 120
OB_DROP = 0.08
OB_INDEX = "QQQ"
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


def webster_states(high, low, close, volume, min_day=WB_MIN_DAY, up_pct=WB_UP_PCT):
    """PURE. Webster follow-through state machine (MARKET-REMINDERS) over arrays (oldest first).
    Port of knowledge/picks-sources/lab.py `webster` with its defaults (pre="ma", pink=True, vol=True,
    trouble line = the FTD day's low, update=True). States: up (no correction tracked) / out (seeking a
    bottom) / rally (day 1.. , no FTD yet) / ftd / trouble (close under the latest FTD's low).
    → {states: [...per bar], days: [...], ftd_idx: index of the latest FTD day or None,
       line: that day's low (the line in the sand) or None, rally_low: float or None}."""
    n = len(close)
    e21 = _ema(close, MS_EMA_SPAN)
    s50 = [None if k + 1 < MS_SMA50_LEN else sum(close[k + 1 - MS_SMA50_LEN:k + 1]) / MS_SMA50_LEN
           for k in range(n)]
    peak = [max(close[max(0, k - WB_PEAK_WINDOW + 1):k + 1]) if k + 1 >= WB_PEAK_MIN else None
            for k in range(n)]
    st, dy = ["up"] * n, [0] * n
    s, cyc_low, rally_low, d, fl, ftd_idx = "up", float("inf"), None, 0, None, None
    for k in range(1, n):
        gain = (close[k] / close[k - 1] - 1) * 100
        rng = high[k] - low[k]
        up_day = close[k] > close[k - 1]
        pink_day = (close[k] < close[k - 1] and rng > 0
                    and (close[k] - low[k]) / rng >= WB_PINK_CLOSE_POS)
        qual = gain >= up_pct and volume[k] > volume[k - 1]
        pk = peak[k]
        if s == "up":
            if s50[k] is not None and close[k] < e21[k] and close[k] < s50[k]:
                s, cyc_low = "out", low[k]
        elif s in ("ftd", "trouble"):
            if low[k] < rally_low:
                s, cyc_low = "out", low[k]
            elif pk is not None and close[k] >= pk:
                s = "up"
            else:
                d += 1
                if qual and d >= min_day:
                    s, fl, ftd_idx = "ftd", low[k], k
                elif s == "ftd" and close[k] < fl:
                    s = "trouble"
        elif s == "rally":
            if low[k] < rally_low:
                s, cyc_low = "out", low[k]
            else:
                d += 1
                if d >= min_day and qual:
                    s, fl, ftd_idx = "ftd", low[k], k
        if s == "out":  # not an elif: a bar that just fell into "out" is also checked for a rally day
            cyc_low = min(cyc_low, low[k])
            if up_day or pink_day:
                s, d, rally_low = "rally", 1, cyc_low
        st[k], dy[k] = s, d
    return {"states": st, "days": dy, "ftd_idx": ftd_idx,
            "line": fl if s in ("ftd", "trouble") else None,
            "rally_low": rally_low if s in ("rally", "ftd", "trouble") else None}


def rebounding(close):
    """PURE. groups.my_up's second leg for one index: closed >= MY_UP_REBOUND_DD under its 252-session
    closing high within the last MY_UP_REBOUND_LOOKBACK sessions, and now closes above an EMA21 that is
    above its value MS_RISING_LOOKBACK sessions earlier."""
    n = len(close)
    if n < MS_SMA_LEN + MS_RISING_LOOKBACK:
        return False
    e = _ema(close, MS_EMA_SPAN)
    deepest = 0.0
    for k in range(max(0, n - MY_UP_REBOUND_LOOKBACK), n):
        if k + 1 < PEAK_MIN:
            continue
        pk = max(close[max(0, k - PEAK_WINDOW + 1):k + 1])
        deepest = min(deepest, close[k] / pk - 1)
    return bool(deepest <= -MY_UP_REBOUND_DD and close[-1] > e[-1]
                and e[-1] > e[-1 - MS_RISING_LOOKBACK])


def groups_read(records, closes):
    """PURE. records = {sym: market_state record}, closes = {sym: closes}. → the top-level `groups`
    object (the tape segments the Lab study splits on): my_up, up_or_ftd, segment, webster_trouble_both.
    None when SPY or QQQ is missing or has no `above_sma50` (an old record)."""
    if "SPY" not in records or "QQQ" not in records:
        return None
    r = [records["SPY"], records["QQQ"]]
    if any(x.get("above_sma50") is None for x in r):
        return None
    any_up = any(x["uptrend"] for x in r)
    any_ftd = any(x["state"] == "ftd" for x in r)
    my_up = bool(all(x["above_sma50"] for x in r) or rebounding(closes["SPY"]) or rebounding(closes["QQQ"]))
    up_or_ftd = bool(any_up or any_ftd)
    if my_up and up_or_ftd:
        seg = "both"
    elif up_or_ftd:
        seg = "up_only" if any_up else "ftd_only"
    elif my_up:
        seg = "my_up_only"
    else:
        seg = "neither"
    wb = [x.get("webster") for x in r]
    return {"my_up": my_up, "up_or_ftd": up_or_ftd, "segment": seg,
            "webster_trouble_both": bool(all(w and w["state"] == "trouble" for w in wb))}


def rsi_wilder(close, n=OB_RSI_N):
    """PURE. Wilder RSI per bar (list, None until the first change). Same recursion as pandas
    ewm(alpha=1/n, adjust=False) on the gains and losses, seeded with the first change, which is what
    the study used (scripts/analyze_market_breadth_gates.rsi_wilder)."""
    out = [None] * len(close)
    up = dn = None
    a = 1.0 / n
    for i in range(1, len(close)):
        d = close[i] - close[i - 1]
        g, l = max(d, 0.0), max(-d, 0.0)
        up = g if up is None else (1 - a) * up + a * g
        dn = l if dn is None else (1 - a) * dn + a * l
        out[i] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out


def overbought_read(close, dates=None):
    """PURE. QQQ overbought after a long calm run (TWIN-DISPLAY), as of the last bar:
    {on, rsi14, pct_below_high, sessions_since_drop, since_drop_capped, on_sessions, rsi_level,
     calm_sessions, drop, last_date}. On = RSI(OB_RSI_N) > OB_RSI_LEVEL and no close OB_DROP under the
    PEAK_WINDOW closing high (min PEAK_MIN) for more than OB_CALM_SESSIONS sessions. None when too short."""
    if len(close) < MIN_BARS:
        return None
    rsi = rsi_wilder(close)
    since, last, on = [], None, []
    for i, c in enumerate(close):
        lo = max(0, i - PEAK_WINDOW + 1)
        peak = max(close[lo:i + 1]) if i + 1 >= PEAK_MIN else None
        if peak is not None and c / peak - 1 <= -OB_DROP:
            last = i
        since.append(i - last if last is not None else i)
        on.append(bool(rsi[i] is not None and rsi[i] > OB_RSI_LEVEL and since[i] > OB_CALM_SESSIONS))
    run = 0
    for v in reversed(on):
        if not v:
            break
        run += 1
    peak = max(close[-PEAK_WINDOW:])
    return {"on": on[-1], "rsi14": None if rsi[-1] is None else round(rsi[-1], 1),
            "pct_below_high": round((1 - close[-1] / peak) * 100, 2),
            "sessions_since_drop": since[-1], "since_drop_capped": last is None,
            "on_sessions": run, "rsi_level": OB_RSI_LEVEL, "calm_sessions": OB_CALM_SESSIONS, "drop": OB_DROP,
            "last_date": dates[-1] if dates else None}


def market_state(close, volume, dates=None, high=None, low=None):
    """PURE. One index: arrays (oldest first) → the JSON record, or None when too short.
    {state, ftd_date, ftd_day, drawdown_pct, rally_low, last_date, close, uptrend, parts...,
     above_sma50, sma50, and — when `high`/`low` are given — webster {state, day, ftd_date, line, rally_low}}"""
    if len(close) < MIN_BARS or len(volume) != len(close):
        return None
    up = uptrend_read(close)
    f = ftd_state(close, volume)
    out = {"last_date": dates[-1] if dates else None, "close": round(float(close[-1]), 4), **up,
           "state": f["state"],
           "ftd_date": dates[f["ftd_idx"]] if dates and f["ftd_idx"] is not None else None,
           "ftd_day": f["ftd_day"], "drawdown_pct": f["drawdown_pct"], "rally_low": f["rally_low"]}
    sma50 = _sma_last(close, MS_SMA50_LEN)
    out["above_sma50"] = bool(close[-1] > sma50)
    out["sma50"] = round(sma50, 4)
    sma200 = _sma_last(close, MS_SMA200_LEN) if len(close) >= MS_SMA200_LEN else None
    out["above_sma200"] = None if sma200 is None else bool(close[-1] > sma200)
    out["sma200"] = None if sma200 is None else round(sma200, 4)
    if high is not None and low is not None and len(high) == len(close) == len(low):
        w = webster_states(high, low, close, volume)
        wi = w["ftd_idx"]
        out["webster"] = {
            "state": w["states"][-1], "day": w["days"][-1],
            "ftd_date": dates[wi] if dates and wi is not None and w["states"][-1] in ("ftd", "trouble") else None,
            "line": None if w["line"] is None else round(w["line"], 4),
            "rally_low": None if w["rally_low"] is None else round(w["rally_low"], 4)}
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


def ohlcv_from_chart(payload, drop_date=None):
    """PURE. Like bars_from_chart but → dict of lists dates/high/low/close/volume (a bar with any null
    field is skipped, so the arrays stay aligned with bars_from_chart's)."""
    res = yahoo_splits.cleaned(payload)["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    off = int(res.get("meta", {}).get("gmtoffset") or 0)
    out = {"dates": [], "high": [], "low": [], "close": [], "volume": []}
    for ts, h, l, c, v in zip(res.get("timestamp") or [], q.get("high") or [], q.get("low") or [],
                              q.get("close") or [], q.get("volume") or []):
        if None in (h, l, c, v):
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=off)).strftime("%Y-%m-%d")
        if d == drop_date:
            continue
        out["dates"].append(d)
        for k, x in (("high", h), ("low", l), ("close", c), ("volume", v)):
            out[k].append(float(x))
    return out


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
    out, closes, overbought = {}, {}, None
    for i, sym in enumerate(indices):
        try:
            b = ohlcv_from_chart(fetch(sym), drop_date=drop)
            rec = market_state(b["close"], b["volume"], b["dates"], high=b["high"], low=b["low"])
            if rec:
                out[sym] = rec
                closes[sym] = b["close"]
                if sym == OB_INDEX:
                    ob = overbought_read(b["close"], b["dates"])
                    if ob:
                        overbought = ob
        except Exception as exc:
            print(f"  [warn] market_state {sym} failed: {exc}")
        if i < len(indices) - 1:
            time.sleep(0.3)
    if not out:
        raise RuntimeError("market_state: no index could be read")
    doc = {"date": max(r["last_date"] for r in out.values()),
           "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "ftd": {"drawdown": FTD_DD, "min_day": FTD_MIN_DAY, "up_pct": FTD_UP_PCT, "window": FTD_WINDOW},
           "indices": out}
    g = groups_read(out, closes)
    if g:
        doc["groups"] = g
    if overbought:
        doc["qqq_overbought"] = overbought
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "picks" / MARKET_STATE_JSON_NAME))
    args = ap.parse_args()
    doc = build()
    Path(args.out).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    for sym, r in doc["indices"].items():
        print(f"  {sym}: {r['last_date']} uptrend={r['uptrend']} state={r['state']} "
              f"ftd_day={r['ftd_day']} dd={r['drawdown_pct']}% webster={r.get('webster')}")
    print(f"  groups: {doc.get('groups')}")
    print(f"  qqq_overbought: {doc.get('qqq_overbought')}")


if __name__ == "__main__":
    main()
