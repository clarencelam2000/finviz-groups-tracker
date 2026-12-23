"""Daily close history for the picks universe (`close_spark` column).

Why this exists: the owner's locked 3-up burst rule (R2, knowledge/swing-style-rulings.md)
needs each ticker's last 4 daily closes. Finviz's screener row only gives today's price, the
prior close and Perf Week (close 5 sessions back) — never the close 3 sessions back — and
picks.csv's own history is gappy per ticker (measured 2026-12-02: only 33% of a day's
tickers had a row 3 sessions earlier, and a name that just burst is often one that just
entered the screen). So the close history comes from Yahoo's public chart endpoint.

A 5-day heuristic (Perf Week in ATR) was tested as a no-fetch alternative and rejected: at
its best setting it caught 35% of the real rule's hits with 43% precision (80 tickers,
17,721 ticker-days; see knowledge/swing-style-rulings.md).

Storage contract: `close_spark` holds RAW observed closes (pipe-joined, oldest→newest,
ending on the picks date). The burst THRESHOLDS (2 ATR / 4 ATR / 3-up streak) are applied
client-side in docs/index.html, never persisted — per .claude/rules/data-pipeline.md a
config-dependent flag must not be stored as ground truth.

Failure contract: never blocks picks. Any fetch/parse failure, or a series whose last bar
isn't the picks date (stale), yields "" for that ticker; the PWA treats "" as "no burst
data" → no penalty. After YAHOO_MAX_CONSECUTIVE_FAILURES straight failures the run gives
up on the remaining tickers (Yahoo blocked/down), so a dead endpoint costs seconds, not
200 × timeout.

Unofficial endpoint: Yahoo can change or rate-limit it without notice. Stdlib-only
(urllib) so no new dependency.
"""

import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import yahoo_splits

# CLOSE_SPARK_BARS — number of trailing daily closes stored in close_spark (incl. the picks
# date). The burst rule needs 4 (close[t] and close[t-3], plus the two between for the
# 3-up streak); 6 leaves headroom for a future 5-bar read without a re-migration.
CLOSE_SPARK_BARS = 6
# CLOSE_SPARK_MIN_BARS — fewer usable closes than this → "" (can't evaluate the rule).
CLOSE_SPARK_MIN_BARS = 4
# YAHOO_CHART_URL — public v8 chart endpoint. 1y of daily bars (~250 sessions): close_spark
# only needs the last 6, but the same single request per ticker also feeds the ATRP regime
# read (ATRP-REGIME, 2026-12-04), which needs ATR warmup + a 50-session average + room for a
# long streak and its pre-streak baseline. One request either way; only the payload grows.
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1d"
YAHOO_CHART_URL = yahoo_splits.with_split_events(YAHOO_CHART_URL)
YAHOO_TIMEOUT_S = 10
# YAHOO_DELAY_S — politeness pause between tickers (~200 tickers → ~40 s added to the run).
YAHOO_DELAY_S = 0.2
# YAHOO_MAX_CONSECUTIVE_FAILURES — circuit breaker: stop fetching after this many failures
# in a row (endpoint blocked/down) and leave the remaining tickers blank.
YAHOO_MAX_CONSECUTIVE_FAILURES = 5


# Split and bad-data cleanup (SPLIT-ADJ, 2026-12-15; replaced PRICE-BREAK-PY's cut-at-any-2.5x
# rule). Every parser below runs the payload through yahoo_splits.cleaned() first: splits Yahoo
# lists but left unadjusted are applied (history kept: EMBJ 4:1, SPWR 1:35), and the history
# is cut only at a >PRICE_BREAK_RATIO jump that has no listed split and no real volume behind it
# (a stale quote, an unlisted split). Real news gaps (BMNR, MRNA, NVTS) keep their history.
# Chart URLs ask for split events (with_split_events). See scripts/yahoo_splits.py.
PRICE_BREAK_RATIO = yahoo_splits.PRICE_BREAK_RATIO


def yahoo_symbol(ticker):
    """Finviz ticker → Yahoo symbol. Finviz already uses Yahoo's dash form for share
    classes (BRK-B); a dotted form is mapped defensively."""
    return str(ticker).strip().upper().replace(".", "-")


def closes_from_chart(payload, date_str, n=CLOSE_SPARK_BARS, min_bars=CLOSE_SPARK_MIN_BARS):
    """PURE. Yahoo chart JSON → pipe-joined last `n` closes ending ON `date_str`, or "".

    Bars dated after date_str are dropped (a `--date` re-run for a past day). The last kept
    bar must be date_str itself, otherwise the series is stale (Yahoo hasn't posted today's
    bar yet) and "" is returned rather than silently shifting the window by a day. Null
    closes (Yahoo's placeholder for a missing bar) are skipped. Splits/bad data cleaned first
    (yahoo_splits.cleaned).
    """
    try:
        res = yahoo_splits.cleaned(payload, through=date_str)["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        closes = res["indicators"]["quote"][0].get("close") or []
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return ""
    bars = []
    for ts, c in zip(stamps, closes):
        if c is None:
            continue
        # gmtoffset shifts the bar's epoch into exchange-local time so the date is the
        # session date, not the UTC date (a 09:30 ET bar is the same day either way, but
        # this stays correct for any exchange).
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        if d <= date_str:
            bars.append((d, float(c)))
    if len(bars) < min_bars or bars[-1][0] != date_str:
        return ""
    return "|".join(f"{c:.4f}".rstrip("0").rstrip(".") for _, c in bars[-n:])


def _default_fetch(sym, url_template=YAHOO_CHART_URL):
    def get_json(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=YAHOO_TIMEOUT_S) as resp:
            return json.load(resp)

    payload = get_json(url_template.format(sym=sym))
    try:
        # BARS-HOLE: a finished day Yahoo's daily feed blanks is rebuilt from 15-minute bars.
        return yahoo_splits.repair_daily(payload, sym, get_json)
    except Exception as exc:  # the day stays missing, as before
        print(f"  [warn] {sym}: blank daily bar not rebuilt: {exc}")
        return payload


def fetch_close_sparks(tickers, date_str, fetch=_default_fetch, delay_s=YAHOO_DELAY_S,
                       max_consecutive_failures=YAHOO_MAX_CONSECUTIVE_FAILURES):
    """Return {ticker: close_spark} for every ticker (missing/failed → "").

    Thin wrapper over fetch_price_reads (kept for callers that only need the closes)."""
    sparks, _ = fetch_price_reads(tickers, date_str, fetch=fetch, delay_s=delay_s,
                                  max_consecutive_failures=max_consecutive_failures)
    return sparks


def fetch_price_reads(tickers, date_str, fetch=_default_fetch, delay_s=YAHOO_DELAY_S,
                      max_consecutive_failures=YAHOO_MAX_CONSECUTIVE_FAILURES, rmvp=None, trend=None, dvol=None):
    """One Yahoo request per ticker → ({ticker: close_spark}, {ticker: atrp_stats or None}).

    `fetch(sym)` is injectable so tests never touch the network. A ticker that fetched
    fine but came back stale/short counts as a success for the circuit breaker (the
    endpoint is up; the data just isn't usable). Never fatal.

    `rmvp`: optional dict filled in place with {ticker: rmvp_read() or None} from the same
    payload (RMVP-PICKS). Kept as an out-parameter so the 2-tuple return stays as it was.
    `trend`: same pattern for trend_read() (TREND-PICKS: EMA9/21 rising, prior-low U&R, stop in ATR).
    `dvol`: same pattern for dvol20_m() ({ticker: $M/day or None}; TOP-RS-CHIP-FACTS).
    """
    sparks, atrp = {}, {}
    consecutive = 0
    unique = list(dict.fromkeys(t for t in tickers if t))
    for i, t in enumerate(unique):
        if consecutive >= max_consecutive_failures:
            sparks[t], atrp[t] = "", None
            continue
        try:
            payload = fetch(yahoo_symbol(t))
            sparks[t] = closes_from_chart(payload, date_str)
            consecutive = 0
        except Exception as exc:  # network/HTTP/JSON — never fatal to picks
            print(f"  [warn] close_spark fetch failed for {t}: {exc}")
            sparks[t], atrp[t] = "", None
            consecutive += 1
        else:
            # Separate guard: an ATRP parse error on an odd payload must not blank close_spark
            # (which drives the burst penalty) or count as an endpoint failure.
            bars = None
            try:
                _clean, info = yahoo_splits.clean_chart(payload, through=date_str)
                for sp in info["splits"]:
                    print(f"  [warn] {t}: applied Yahoo's unadjusted {sp['ratio']} split of {sp['date']}")
                if info["cut"]:
                    print(f"  [warn] {t}: bad-data jump on {info['cut']['date']} "
                          f"({info['cut']['from']:.4g} → {info['cut']['to']:.4g}, no split listed, "
                          f"no volume behind it); ATRP/close_spark read only the bars since")
                bars = ohlc_from_chart(payload, date_str)
                atrp[t] = atrp_stats(bars, date_str)
            except Exception as exc:  # keeps `bars` if only atrp_stats failed (RMVP still reads them)
                print(f"  [warn] atrp read failed for {t}: {exc}")
                atrp[t] = None
            if rmvp is not None:
                # Own guard: an RMVP error must not touch close_spark or ATRP.
                try:
                    rmvp[t] = rmvp_read(bars, date_str) if bars else None
                except Exception as exc:
                    print(f"  [warn] rmvp read failed for {t}: {exc}")
                    rmvp[t] = None
            if dvol is not None:
                try:
                    dvol[t] = dvol20_m(payload, date_str)
                except Exception as exc:
                    print(f"  [warn] dvol read failed for {t}: {exc}")
                    dvol[t] = None
            if trend is not None:
                # Own guard: a trend-read error must not touch close_spark, ATRP or RMVP.
                try:
                    trend[t] = trend_read(bars, date_str) if bars else None
                except Exception as exc:
                    print(f"  [warn] trend read failed for {t}: {exc}")
                    trend[t] = None
        if delay_s and i < len(unique) - 1:
            time.sleep(delay_s)
    if rmvp is not None:
        for t in unique:
            rmvp.setdefault(t, None)
    if trend is not None:
        for t in unique:
            trend.setdefault(t, None)
    if dvol is not None:
        for t in unique:
            dvol.setdefault(t, None)
    if consecutive >= max_consecutive_failures:
        print(f"::warning::close_spark: gave up after {max_consecutive_failures} consecutive "
              f"Yahoo failures — burst penalty and ATRP read inactive for the remaining tickers today")
    filled = sum(1 for v in sparks.values() if v)
    print(f"  close_spark: {filled}/{len(unique)} tickers filled")
    print(f"  atrp: {sum(1 for v in atrp.values() if v)}/{len(unique)} tickers filled")
    if rmvp is not None:
        print(f"  rmvp: {sum(1 for v in rmvp.values() if v is not None)}/{len(unique)} tickers read, "
              f"{sum(1 for v in rmvp.values() if v)} with a live pivot")
    if trend is not None:
        print(f"  trend: {sum(1 for v in trend.values() if v)}/{len(unique)} tickers read, "
              f"{sum(1 for v in trend.values() if v and v['uar_pdl'])} with a prior-low U&R today")
    return sparks, atrp


# ---------------------------------------------------------------------------
# ATRP regime read (ATRP-REGIME, 2026-12-04)
# ---------------------------------------------------------------------------
# ATRP = ATR as a % of price. Comparing it to its own 50-session average says whether a
# stock's daily ranges are running wider than ITS normal, and the streak says for how long
# (e.g. TTWO after a launch: ATRP 4.87% vs a 3.82% average, above it 21 sessions running).
# It is a SIZING/CONTEXT read, not a buy signal: a wider normal range means a wider stop
# and fewer shares for the same dollar risk.
#
# Storage contract: written to the DERIVED file data/picks/atrp_latest.json (rebuilt every
# picks run, never appended, not a ground-truth CSV — no picks.csv column). It holds only
# the definitional stats below. The PWA shows them as plain facts with no threshold or flag
# (owner directive 2026-12-05: the app shows facts, not advice).
#
# ATRP_ATR_PERIOD — Wilder ATR period. 14 matches Finviz's ATR column, so the ATRP here
# agrees with ATR/Price on the picks row.
ATRP_ATR_PERIOD = 14
# ATRP_WARMUP_BARS — leading daily BARS (not ATR values) skipped before ATRP is used. ATR's
# first value lands on bar ATRP_ATR_PERIOD-1, so 42 bars drops ~29 ATR values. (The
# offline study scripts/analyze_atrp.py drops 42 ATR values instead; on a 1y pull both
# give the same latest-day numbers.) Why skip at all: Wilder smoothing is seeded
# with a simple mean and takes ~3 periods to forget the seed.
ATRP_WARMUP_BARS = 42
# ATRP_AVG_WINDOW — sessions in the ATRP average the streak is measured against (the
# trader's "50-day average"). The average includes today, as charting tools show it.
ATRP_AVG_WINDOW = 50
# ATRP_JSON_NAME — file name of the derived artifact the PWA reads, under data/picks/.
ATRP_JSON_NAME = "atrp_latest.json"


def ohlc_from_chart(payload, date_str):
    """PURE. Yahoo chart JSON → [(YYYY-MM-DD, high, low, close), ...] for bars dated
    ON or before `date_str`, oldest first. Bars with any null field are skipped.
    Returns [] on a malformed payload. Splits/bad data cleaned first (yahoo_splits.cleaned)."""
    try:
        res = yahoo_splits.cleaned(payload, through=date_str)["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        highs, lows, closes = q.get("high") or [], q.get("low") or [], q.get("close") or []
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    out = []
    for ts, h, l, c in zip(stamps, highs, lows, closes):
        if h is None or l is None or c is None:
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        if d <= date_str:
            out.append((d, float(h), float(l), float(c)))
    return out


def atr_wilder(bars, period=ATRP_ATR_PERIOD):
    """PURE. [(d, h, l, c), ...] → list of ATR values aligned to bars (None until the
    first `period` true ranges exist). TR uses the prior close; the first bar has no prior
    close so its TR is just high − low. Seed = mean of the first `period` TRs, then
    ATR = (prev × (period − 1) + TR) / period."""
    out = [None] * len(bars)
    trs = []
    atr = None
    for i, (_, h, l, c) in enumerate(bars):
        if i == 0:
            tr = h - l
        else:
            pc = bars[i - 1][3]
            tr = max(h - l, abs(h - pc), abs(l - pc))
        if atr is None:
            trs.append(tr)
            if len(trs) == period:
                atr = sum(trs) / period
                out[i] = atr
        else:
            atr = (atr * (period - 1) + tr) / period
            out[i] = atr
    return out


def atrp_stats(bars, date_str, period=ATRP_ATR_PERIOD, warmup=ATRP_WARMUP_BARS,
               window=ATRP_AVG_WINDOW):
    """PURE. OHLC bars ending ON `date_str` → ATRP regime stats, or None.

    Returns {"atrp", "avg50", "ratio", "streak", "base_pre"} where
      atrp     = today's ATR(14) / close × 100
      avg50    = mean ATRP over the last `window` sessions, today included
      ratio    = atrp / avg50
      streak   = consecutive sessions ending today with ATRP > that day's avg50
                 (0 when today is at/below its average)
      base_pre = mean ATRP over the `window` sessions that END the day before the streak
                 began — the "normal" before this run, uncontaminated by it (a long streak
                 pulls the rolling average up and hides itself). None when the streak is 0
                 or there isn't a full window of history before it.
    None when the last bar isn't `date_str` (stale) or there is less than one full average
    window of post-warmup ATRP."""
    if not bars or bars[-1][0] != date_str:
        return None
    atrs = atr_wilder(bars, period)
    atrp = []
    for i, (_, _, _, c) in enumerate(bars):
        a = atrs[i]
        if a is None or i < warmup or c <= 0:
            continue
        atrp.append(a / c * 100.0)
    if len(atrp) < window:
        return None
    avgs = [None] * len(atrp)
    run = sum(atrp[:window])
    avgs[window - 1] = run / window
    for j in range(window, len(atrp)):
        run += atrp[j] - atrp[j - window]
        avgs[j] = run / window
    last = len(atrp) - 1
    streak = 0
    j = last
    while j >= 0 and avgs[j] is not None and atrp[j] > avgs[j]:
        streak += 1
        j -= 1
    base_pre = None
    if streak:
        end = last - streak  # index of the day before the streak began
        if end - window + 1 >= 0:
            base_pre = sum(atrp[end - window + 1:end + 1]) / window
    r2 = lambda x: None if x is None else round(x, 3)
    return {
        "atrp": r2(atrp[last]),
        "avg50": r2(avgs[last]),
        "ratio": r2(atrp[last] / avgs[last]) if avgs[last] else None,
        "streak": streak,
        "base_pre": r2(base_pre),
    }


def write_atrp_json(path, date_str, stats, generated_at=None):
    """Write the derived ATRP artifact (overwrites; never appended). Tickers with no
    usable read are omitted — the PWA treats a missing ticker as "no ATRP read"."""
    from pathlib import Path
    doc = {
        "date": date_str,
        "generated_at": generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "atr_period": ATRP_ATR_PERIOD,
        "avg_window": ATRP_AVG_WINDOW,
        "tickers": {t: s for t, s in sorted(stats.items()) if s},
    }
    Path(path).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return len(doc["tickers"])


# ---------------------------------------------------------------------------
# RMVP pivots per pick (RMVP-PICKS, 2026-12-16)
# ---------------------------------------------------------------------------
# The owner's locked RMVP read (scripts/rmvp.py; JS twin rmvpLevels() in docs/index.html) on
# the same 1y Yahoo payload the picks run already fetches for close_spark/ATRP: no extra
# request. Only LIVE levels (not frozen) are kept — the ones a Picks row can trade against.
# Written to the DERIVED file data/picks/rmvp_latest.json (overwritten every picks run, never
# a CSV column). Facts only: level, coil low, distance from the close, age, flags.
# A ticker with a read but no live level is stored as [] (distinct from "no read" = absent).
#
# RMVP_JSON_NAME — file name under data/picks/ that the PWA reads.
RMVP_JSON_NAME = "rmvp_latest.json"


def rmvp_read(bars, date_str):
    """PURE. OHLC bars [(d, h, l, c), ...] ending ON `date_str` → list of live RMVP levels
    (most recent run first, at most rmvp.RMVP_MAX_LEVELS), or None when the last bar isn't
    `date_str` (stale) or there are too few bars for ADR(20).

    Each level: {p: level, low: coil low, pct: % from the close, atr: ATR(14) from the close
    (None if no ATR yet), age: bars since the run ended, forming, ema21, stale, start, end}."""
    import rmvp as _rmvp
    if not bars or bars[-1][0] != date_str or len(bars) < _rmvp.RMVP_ADR_LEN + _rmvp.RMVP_GAUGE_BARS:
        return None
    dates = [b[0] for b in bars]
    h = [b[1] for b in bars]
    l = [b[2] for b in bars]
    c = [b[3] for b in bars]
    r4 = lambda x: None if x is None else round(float(x), 4)
    r2 = lambda x: None if x is None else round(float(x), 2)
    out = []
    for L in _rmvp.rmvp_levels(h, l, c, dates=dates):
        if not L["live"]:
            continue
        out.append({"p": r4(L["price"]), "low": r4(L["coil_low"]), "pct": r2(L["pct_away"]),
                    "atr": r2(L["atr_away"]), "age": int(L["age"]), "forming": bool(L["forming"]),
                    "ema21": bool(L["ema21_compressed"]), "stale": bool(L["stale"]),
                    "start": L["start"], "end": L["end"]})
    return out


def write_rmvp_json(path, date_str, reads, generated_at=None):
    """Write the derived RMVP artifact (overwrites). Tickers with no read (None) are omitted;
    a read with no live level is []. Returns the number of tickers written."""
    from pathlib import Path
    import rmvp as _rmvp
    doc = {
        "date": date_str,
        "generated_at": generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_levels": _rmvp.RMVP_MAX_LEVELS,
        "tickers": {t: v for t, v in sorted(reads.items()) if v is not None},
    }
    Path(path).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return len(doc["tickers"])


# ---------------------------------------------------------------------------
# Trend / U&R facts per pick (TREND-PICKS, 2026-12-17)
# ---------------------------------------------------------------------------
# The entry conditions the owner studied for Top-RS names (undercut & rally of the prior day's
# low, 9/21 EMAs rising, stop = the day's low within N ATR), as plain per-ticker FACTS from the
# same 1y Yahoo pull as ATRP/RMVP — no extra request. Written to the DERIVED file
# data/picks/trend_latest.json (overwritten every EOD picks run; no picks.csv column). The PWA
# shows them on Top-RS rows only, as facts with no verdict colour. Knowledge:
# knowledge/ (RS entry-conditions study, 2026-12).
#
# TREND_EMA_FAST — fast EMA span (the owner's 9EMA). Recursive, alpha = 2/(span+1), seeded with
#   the first close (pandas ewm(adjust=False)).
# TREND_EMA_SLOW — slow EMA span (the owner's 21EMA; same as EMA21_SPAN).
# TREND_RISING_LOOKBACK — an EMA is "rising" when its last value is above its value this many
#   sessions earlier (5 = one trading week).
# TREND_MIN_BARS — fewer bars than this → no read (same seeding-error floor as EMA_MIN_BARS).
# TREND_JSON_NAME — file name under data/picks/ that the PWA reads.
TREND_EMA_FAST = 9
TREND_EMA_SLOW = 21
TREND_RISING_LOOKBACK = 5
TREND_MIN_BARS = 63
TREND_JSON_NAME = "trend_latest.json"
# TOP-RS-CHIP-FACTS (2026-12-17): two plain facts per picked ticker in the same file, shown on every
# Picks row and Morning card: `rs` (RS rating 1-99 from radar_recent.json, the prior session's;
# `rs_date` at the top level = that file's last date) and `dvol20_m` (average close x volume over
# the last DVOL_SESSIONS sessions, in $M, from the same Yahoo pull: the study's $ volume definition).
# DVOL_SESSIONS — sessions in the dollar-volume average; fewer volume bars than DVOL_MIN_BARS -> null.
DVOL_SESSIONS = 20
DVOL_MIN_BARS = 15


def dvol20_m(payload, date_str, sessions=DVOL_SESSIONS, min_bars=DVOL_MIN_BARS):
    """PURE. Yahoo chart JSON -> mean(close x volume) in $M over the last `sessions` bars dated on or
    before `date_str` that have both fields (split-cleaned first), or None with fewer than
    `min_bars`. Rounded to 1 dp."""
    try:
        res = yahoo_splits.cleaned(payload, through=date_str)["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        closes, vols = q.get("close") or [], q.get("volume") or []
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    dv = []
    for ts, c, v in zip(stamps, closes, vols):
        if c is None or v is None:
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        if d <= date_str:
            dv.append(float(c) * float(v))
    dv = dv[-sessions:]
    if len(dv) < min_bars:
        return None
    return round(sum(dv) / len(dv) / 1e6, 1)


def radar_rs_by_ticker(radar):
    """PURE. radar_recent.json dict -> ({TICKER: rs int}, last date or None). Reads the `rs` position
    named in `name_fields`; a missing/old file (no `rs` field) or a null value gives no entry."""
    try:
        fields = radar["name_fields"]
        i = fields.index("rs")
        names = radar["names"]
    except (KeyError, TypeError, ValueError):
        return {}, None
    out = {}
    for t, vals in names.items():
        try:
            v = vals[i]
        except (IndexError, TypeError):
            continue
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
            out[str(t).upper()] = int(round(v))
    dates = radar.get("dates") or []
    return out, (dates[-1] if dates else None)


def radar_field_by_ticker(radar, field):
    """PURE. radar_recent.json dict -> {TICKER: int} for one `name_fields` field (e.g. "tts", the
    trend-template streak; TOP-RS-TIEBREAKS). Missing file/field or a null value gives no entry."""
    try:
        i = radar["name_fields"].index(field)
        names = radar["names"]
    except (KeyError, TypeError, ValueError, AttributeError):
        return {}
    out = {}
    for t, vals in names.items():
        try:
            v = vals[i]
        except (IndexError, TypeError):
            continue
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
            out[str(t).upper()] = int(round(v))
    return out


def template_streak_by_ticker(radar):
    """PURE. radar_recent.json -> {TICKER: streak} (TOP-RS-TIEBREAKS): the radar's `tts` (sessions in a row
    passing all 8 template checks), 0 when the template was computed (`tt` known) but isn't passing today.
    A name with no template read (under a year of prices) gets no entry, so the PWA shows n/a."""
    tt, tts = radar_field_by_ticker(radar, "tt"), radar_field_by_ticker(radar, "tts")
    return {t: tts.get(t, 0) for t in tt}


def ema_series(closes, span):
    """PURE. Recursive EMA aligned to `closes` (alpha = 2/(span+1), seeded with the first close)."""
    alpha = 2.0 / (span + 1)
    out = []
    ema = None
    for c in closes:
        ema = float(c) if ema is None else alpha * float(c) + (1 - alpha) * ema
        out.append(ema)
    return out


# TOP-RS-SCORE constants (checklist facts in trend_read; thresholds live in the PWA, TOP_RS_CHECK_*):
# TREND_EMA_10 — span of the extra EMA whose U&R is tested (uar_e10). TREND_SMA_LEN — SMA length of
# the 50SMA U&R (uar_s50). TREND_ADR_BARS — bars in the average daily range (adr20_pct, mean of
# (high - low) / close x 100). TREND_PEAK_BARS — bars before the last one scanned for the highest
# stretch above the EMA21 in ATR (peak21_atr20). TREND_FIRST_PEAK_ATR — that stretch must reach this
# many ATR for a "first 21EMA pullback" (first21), with no low at/under the EMA21 since the peak.
TREND_EMA_10 = 10
TREND_SMA_LEN = 50
TREND_ADR_BARS = 20
TREND_PEAK_BARS = 20
TREND_FIRST_PEAK_ATR = 2.0


def trend_read(bars, date_str, fast=TREND_EMA_FAST, slow=TREND_EMA_SLOW,
               lookback=TREND_RISING_LOOKBACK, min_bars=TREND_MIN_BARS):
    """PURE. OHLC bars [(d, h, l, c), ...] ending ON `date_str` → trend / U&R facts, or None
    when the last bar isn't `date_str` (stale) or there are fewer than `min_bars` bars.

    Returns {e9, e9_up, e21, e21_up, atr, low, close, prior_low, uar_pdl, stop_atr, + the TOP-RS-SCORE
    keys adr20_pct, ext21_atr, ext9_atr, stop_pct, uar_e9/e10/e21/s50, uar_any, peak21_atr20, first21,
    + the DRENDEL-GAPS keys gap_ctx, gap_zone, gap_res_atr (see _gap_facts)}:
      e9/e21     = EMA(fast)/EMA(slow) at the last bar; *_up = above its value `lookback` sessions earlier
      atr        = Wilder ATR(14) (same as ATRP)
      prior_low  = the previous bar's low
      uar_pdl    = undercut & rally of the prior low: last low < prior_low and last close > prior_low
      stop_atr   = (close - low) / atr, 2 dp — the distance to a stop at the day's low, in ATR
    Key names are fixed (e9/e21) even if the spans are retuned."""
    if not bars or bars[-1][0] != date_str or len(bars) < max(min_bars, lookback + 2, TREND_SMA_LEN + 1, TREND_PEAK_BARS + 2):
        return None
    closes = [b[3] for b in bars]
    ef, es = ema_series(closes, fast), ema_series(closes, slow)
    atr = atr_wilder(bars)[-1]
    if atr is None or atr <= 0:
        return None
    _, _, low, close = bars[-1]
    prior_low = bars[-2][2]
    uar_pdl = bool(low < prior_low and close > prior_low)
    # TOP-RS-SCORE: the six-point checklist's facts (see the constants block above trend_read).
    e10 = ema_series(closes, TREND_EMA_10)
    s50_prev = sum(closes[-TREND_SMA_LEN - 1:-1]) / TREND_SMA_LEN  # SMA50 at the PRIOR bar
    uar_e9 = _uar_of(low, close, ef[-2])
    uar_e10 = _uar_of(low, close, e10[-2])
    uar_e21 = _uar_of(low, close, es[-2])
    uar_s50 = _uar_of(low, close, s50_prev)
    atrs = atr_wilder(bars)
    # 20 bars BEFORE the last one: how far the close stretched above the EMA21, in that bar's ATR.
    win = range(len(bars) - 1 - TREND_PEAK_BARS, len(bars) - 1)
    ext = [(i, (closes[i] - es[i]) / atrs[i]) for i in win if atrs[i]]
    peak_i, peak = (None, None)
    if ext:
        peak = max(v for _, v in ext)
        peak_i = max(i for i, v in ext if v == peak)  # latest bar at the peak
    first21 = bool(
        uar_e21 and peak is not None and peak >= TREND_FIRST_PEAK_ATR
        and all(bars[i][2] > es[i] for i in range(peak_i + 1, len(bars) - 1)))
    return {
        "e9": round(ef[-1], 4), "e9_up": bool(ef[-1] > ef[-1 - lookback]),
        "e21": round(es[-1], 4), "e21_up": bool(es[-1] > es[-1 - lookback]),
        "atr": round(atr, 4), "low": round(low, 4), "close": round(close, 4),
        "prior_low": round(prior_low, 4),
        "uar_pdl": uar_pdl,
        "stop_atr": round((close - low) / atr, 2),
        "adr20_pct": round(sum((b[1] - b[2]) / b[3] * 100 for b in bars[-TREND_ADR_BARS:]) / TREND_ADR_BARS, 2),
        "ext21_atr": round((close - es[-1]) / atr, 2), "ext9_atr": round((close - ef[-1]) / atr, 2),
        "stop_pct": round((close - low) / close * 100, 2),
        "uar_e9": uar_e9, "uar_e10": uar_e10, "uar_e21": uar_e21, "uar_s50": uar_s50,
        "uar_any": bool(uar_pdl or uar_e9 or uar_e10 or uar_e21 or uar_s50),
        "peak21_atr20": None if peak is None else round(peak, 2),
        "first21": first21,
        **_gap_facts(bars, atrs[-2]),
    }


def _gap_facts(bars, atr_prev):
    """DRENDEL-GAPS: how the last bar met the up gaps alive at the prior close (drendel_gaps.gap_context,
    close-only rules). gap_ctx 'ur' | 'test' | 'inside' | 'lost' | 'near' | None, the zone's $ edges,
    gap_tests = that zone's earlier tests, gap_res_atr = ATRs up to the nearest active down gap above
    the close, gap_n_up / gap_n_dn = active up / down gaps, gap_stack = signed run of same-direction
    newest gaps (+ up, - down).
    Facts only: the PWA shows them, the study (knowledge/gap-zones-study-2026-12.md) stays in knowledge/."""
    import drendel_gaps as dg
    try:
        g = dg.gap_context([b[1] for b in bars], [b[2] for b in bars], [b[3] for b in bars], atr_prev)
    except Exception as e:  # never let a gap read take down the trend read; say so in the run log
        print(f"[warn] gap read failed: {e!r}")
        return {"gap_ctx": None, "gap_zone": None, "gap_res_atr": None, "gap_tests": None,
                "gap_n_up": None, "gap_n_dn": None, "gap_stack": None}
    zone = None if g["ctx"] is None else [_sig(g["zone_bot"]), _sig(g["zone_top"])]
    res = None if g["res_atr"] is None else round(g["res_atr"], 2)
    return {"gap_ctx": g["ctx"], "gap_zone": zone, "gap_res_atr": res, "gap_tests": g["tests"],
            "gap_n_up": g["n_up"], "gap_n_dn": g["n_dn"], "gap_stack": g["stack"]}


def _sig(x):
    return round(float(x), 4)


def _uar_of(low, close, prior_line):
    """PURE. Undercut & rally of a line: the last low went under the prior bar's line value and the
    last close is back above it."""
    return bool(low < prior_line and close > prior_line)


def merge_rs_dvol(reads, rs_map, dvol_map, days_map=None, tts_map=None):
    """PURE. trend reads + {T: rs} + {T: dvol20_m} -> {T: dict} adding `rs` / `dvol20_m` (null when
    unknown). Only the picked tickers (keys of `reads` / `dvol_map`) are written: `rs_map` holds the
    whole radar universe (~2,300 names) and is a lookup only. A picked ticker with no trend read but a
    known rs or dvol still gets an entry (without the EMA keys); one with neither stays out. Input
    dicts are not modified. `days_map` ({T: n}, TOP-RS-SCORE) adds `top_rs_days20` to the tickers it
    names (only those that already have an entry). `tts_map` ({T: n}, TOP-RS-TIEBREAKS, the radar's
    trend-template streak) adds `tts` to every entry (null when unknown)."""
    out = {}
    for t in set(reads) | set(dvol_map or {}):
        base = dict(reads.get(t) or {})
        rs, dv = rs_map.get(str(t).upper()), (dvol_map or {}).get(t)
        if rs is None and dv is None and not base:
            continue
        base["rs"] = rs
        base["dvol20_m"] = dv
        if days_map and t in days_map:
            base["top_rs_days20"] = days_map[t]
        if tts_map is not None:
            base["tts"] = tts_map.get(str(t).upper())
        out[t] = base
    return out


def write_trend_json(path, date_str, reads, generated_at=None, rs_date=None):
    """Write the derived trend artifact (overwrites). Tickers with no read (None) are omitted.
    `rs_date` = the radar file's last date (the RS ratings' as-of). Returns the number of tickers written."""
    from pathlib import Path
    doc = {
        "date": date_str,
        "generated_at": generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ema_fast": TREND_EMA_FAST, "ema_slow": TREND_EMA_SLOW,
        "rising_lookback": TREND_RISING_LOOKBACK,
        "rs_date": rs_date,
        "tickers": {t: v for t, v in sorted(reads.items()) if v is not None},
    }
    Path(path).write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    return len(doc["tickers"])


# ---------------------------------------------------------------------------
# 21EMA reclaim reference (BARS-P1, 2026-12-04)
# ---------------------------------------------------------------------------
# The morning (10:05 ET) and pre-close (15:30 ET) status reads add the 21-day EMA as a
# third undercut-and-reclaim reference beside the prior low and the 50MA. Finviz gives
# no EMA, so the line is computed from Yahoo daily closes fetched LIVE by that run — no
# bar store, no picks.csv column (design:
# knowledge/decisions/ADR-015-price-bar-storage.md).
#
# EMA21_SPAN — the EMA period. 21 = the owner's "21EMA" line. Standard recursive EMA,
# alpha = 2/(span+1), seeded with the first close (pandas ewm(adjust=False) equivalent).
EMA21_SPAN = 21
# EMA_CHART_URL — 6 months of daily bars (~126 sessions), one request per ticker, the
# same cost as the 1-month close_spark request. Measured 2026-12-04 on 25 picks: an EMA21
# seeded 22 bars back is off by a median 1.0% (max 2.8%) of price — too noisy for an
# undercut test; 63 bars back is off by 0.014% (max 0.024%); 126 bars ≈ exact.
EMA_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=6mo&interval=1d"
EMA_CHART_URL = yahoo_splits.with_split_events(EMA_CHART_URL)
# EMA_MIN_BARS — fewer usable closes than this → no 21EMA reference for that ticker
# (e.g. a recent IPO). 63 ≈ 3 months, where the seeding error falls below ~0.03%.
EMA_MIN_BARS = 63


def daily_closes_from_chart(payload, before_date):
    """PURE. Yahoo chart JSON → [(YYYY-MM-DD, close), ...] for bars dated STRICTLY
    before `before_date`, oldest first. Null closes are skipped. Today's (partial,
    in-session) bar is excluded by construction when `before_date` is today, so the line
    is the EMA as of yesterday's close — fixed before the open, not drifting with price.
    Returns [] on a malformed payload. Splits/bad data cleaned first (yahoo_splits.cleaned)."""
    try:
        res = yahoo_splits.cleaned(payload, before=before_date)["chart"]["result"][0]
        stamps = res.get("timestamp") or []
        closes = res["indicators"]["quote"][0].get("close") or []
        offset = int(res.get("meta", {}).get("gmtoffset") or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        return []
    out = []
    for ts, c in zip(stamps, closes):
        if c is None:
            continue
        d = (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")
        if d < before_date:
            out.append((d, float(c)))
    return out


def ema_last(closes, span=EMA21_SPAN, min_bars=EMA_MIN_BARS):
    """PURE. Last value of the recursive EMA over `closes` (oldest first), or None when
    fewer than `min_bars` closes. alpha = 2/(span+1); seeded with the first close."""
    vals = [float(c) for c in closes]
    if len(vals) < max(1, min_bars):
        return None
    alpha = 2.0 / (span + 1)
    ema = vals[0]
    for c in vals[1:]:
        ema = alpha * c + (1 - alpha) * ema
    return ema


def fetch_ema21(tickers, before_date, fetch=None, delay_s=YAHOO_DELAY_S,
                max_consecutive_failures=YAHOO_MAX_CONSECUTIVE_FAILURES):
    """Return {ticker: ema21 float or None} as of the last close before `before_date`.

    Same contract as fetch_close_sparks: never fatal, injectable `fetch(sym)` for tests,
    circuit breaker after N straight failures (Yahoo blocked/down → every remaining
    ticker gets None, i.e. no 21EMA reference today; the 50MA/prior-low reads are
    unaffected)."""
    if fetch is None:
        def fetch(sym):
            return _default_fetch(sym, EMA_CHART_URL)
    out = {}
    consecutive = 0
    unique = list(dict.fromkeys(t for t in tickers if t))
    for i, t in enumerate(unique):
        if consecutive >= max_consecutive_failures:
            out[t] = None
            continue
        try:
            closes = [c for _, c in daily_closes_from_chart(fetch(yahoo_symbol(t)), before_date)]
            out[t] = ema_last(closes)
            consecutive = 0
        except Exception as exc:  # network/HTTP/JSON — never fatal to the status read
            print(f"  [warn] ema21 fetch failed for {t}: {exc}")
            out[t] = None
            consecutive += 1
        if delay_s and i < len(unique) - 1:
            time.sleep(delay_s)
    if consecutive >= max_consecutive_failures:
        print(f"::warning::ema21: gave up after {max_consecutive_failures} consecutive "
              f"Yahoo failures — no 21EMA reclaim reference for the remaining tickers")
    filled = sum(1 for v in out.values() if v is not None)
    print(f"  ema21: {filled}/{len(unique)} tickers filled")
    return out


# ---------------------------------------------------------------------------
# Opening range (first 30-minute candle) — OR-FLAG, issue #453 (owner yes 2026-12-05)
# ---------------------------------------------------------------------------
# The 10:05 ET Morning read (and the 15:30 pre-close read) store the RAW high/low of the
# 09:30–10:00 ET candle as `or_high` / `or_low`. Width in ATR and the "tight" flag
# (OR_TIGHT_ATR in docs/index.html) are computed client-side, never persisted — per
# .claude/rules/data-pipeline.md a config-dependent flag must not be stored as ground truth.
# Why Yahoo and not Finviz's own High/Low on the 10:07 row: measured 2026-12-04 over 3,724
# rows, Finviz's range differs from the real candle by > 0.05 ATR on about 1 in 4 names.
#
# OR_CHART_URL — one day of 30-minute bars (today's session only). The first bar is the
# opening range; later bars are ignored.
OR_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=30m"


def opening_range_from_chart(payload, date_str, now_et):
    """PURE. Yahoo 30-minute chart JSON → (or_high, or_low) of the 09:30 ET bar on
    `date_str`, or None.

    None when: the payload is malformed; there is no 09:30 bar for `date_str` (halted at
    the open, no trades in the first half hour, Yahoo hasn't posted it); the bar hasn't
    completed by `now_et` (a run started before 10:00 ET); or high <= low (a flat/no-trade
    bar has no usable range). Bar-time and DST handling reuse archive_bars.bars_from_chart
    so the archive and the live read can't disagree about which bar is the first one.
    """
    # Lazy import: archive_bars imports from this module at load time.
    from archive_bars import bars_from_chart
    for bar in bars_from_chart(payload, "", now_et):
        if bar["ts_et"] != f"{date_str} 09:30":
            continue
        try:
            hi, lo = float(bar["high"]), float(bar["low"])
        except (TypeError, ValueError):
            return None
        return (hi, lo) if hi > lo else None
    return None


def fetch_opening_ranges(tickers, date_str, now_et=None, fetch=None, delay_s=YAHOO_DELAY_S,
                         max_consecutive_failures=YAHOO_MAX_CONSECUTIVE_FAILURES):
    """Return {ticker: (or_high, or_low) or None} for today's 09:30 ET candle.

    Same contract as fetch_ema21: never fatal, injectable `fetch(sym)` for tests, circuit
    breaker after N straight failures (Yahoo blocked/down → the rest get None, and the
    Morning cards simply show no opening-range lines). `now_et` defaults to the current
    New York time and is re-read per ticker so a slow run never treats a bar as incomplete
    that has since closed."""
    from zoneinfo import ZoneInfo
    et = ZoneInfo("America/New_York")
    if fetch is None:
        def fetch(sym):
            return _default_fetch(sym, OR_CHART_URL)
    out = {}
    consecutive = 0
    unique = list(dict.fromkeys(t for t in tickers if t))
    for i, t in enumerate(unique):
        if consecutive >= max_consecutive_failures:
            out[t] = None
            continue
        try:
            when = now_et or datetime.now(et)
            out[t] = opening_range_from_chart(fetch(yahoo_symbol(t)), date_str, when)
            consecutive = 0
        except Exception as exc:  # network/HTTP/JSON — never fatal to the status read
            print(f"  [warn] opening-range fetch failed for {t}: {exc}")
            out[t] = None
            consecutive += 1
        if delay_s and i < len(unique) - 1:
            time.sleep(delay_s)
    if consecutive >= max_consecutive_failures:
        print(f"::warning::opening range: gave up after {max_consecutive_failures} "
              f"consecutive Yahoo failures — no opening range for the remaining tickers")
    filled = sum(1 for v in out.values() if v is not None)
    print(f"  opening range: {filled}/{len(unique)} tickers filled")
    return out
