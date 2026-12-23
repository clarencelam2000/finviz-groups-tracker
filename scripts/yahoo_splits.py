"""Clean Yahoo chart payloads: apply splits Yahoo left unadjusted, cut at bad-data jumps
(SPLIT-ADJ, 2026-12-15). One place for every Yahoo price reader in scripts/; the PWA's /bars
path does the same in JS (worker/src/index.js `splitAdjustChart` + docs/index.html
`barsAfterBreak`), kept equal by tests/test_yahoo_splits.py.

Two problems, two steps:

1. **Unadjusted splits.** Yahoo's chart endpoint sometimes leaves a split unadjusted: bars
   before the split stay on the old share basis. EMBJ (4:1, 2026-11-16) reads $78.73 →
   $18.90 overnight; SPWR (1:35 reverse, 2026-11-18) reads $0.097 → $4.19. Yahoo still lists
   the split itself when asked (`events=split`: date + numerator/denominator), so the fix is
   exact: if the bars around a listed split are on two bases, divide the earlier prices by the
   split factor and multiply their volume by it. History is kept.

   Which basis? r = first price on/after the split date (that session's open) ÷ last close
   before it. Unadjusted bars give r ≈ 1/factor, adjusted bars r ≈ 1. A split is applied only
   when r is clearly nearer 1/factor: log-distance to 1/factor < SPLIT_MATCH_MARGIN × the
   log-distance to 1. Small stock dividends (1–3%) can't be told apart from a normal day and
   are left as they are (SPLIT_MIN_FACTOR; ≤3% error).

2. **Bad-data jumps with no listed split.** A one-session close move beyond PRICE_BREAK_RATIO
   (2.5×) either way, with no split listed, is either real news (biotech readout, short
   squeeze) or bad data (a stale quote that jumps, a split Yahoo doesn't list). Real news
   trades heavily: the jump day's share volume AND dollar volume are both ≥ BREAK_REAL_VOLUME_X
   × the median of the BREAK_VOLUME_LOOKBACK sessions before. Bad data doesn't: an unlisted
   n:1 split moves share volume by n but leaves dollar volume flat; a stale quote has no volume
   before the jump. Only bad-data jumps cut the history (bars before the jump dropped); real
   news keeps it. With no volume at all, every jump cuts (the earlier PRICE-BREAK rule).

Measured 2026-12-15 over 2,584 tickers × 2 years: 126 listed splits, 4 left unadjusted (EMBJ,
SPWR and two ≤3% stock dividends); 24 jumps beyond 2.5× with no listed split, 17 real news by
the volume rule (BMNR, NVTS, MRNA, PRAX, ...), 7 bad data or split artifacts (AGXI ×3 stale,
WBX, CDLR, MFP, EMBJ's own null-bar jump, which the listed split fixes). See knowledge/investigations/yahoo-unadjusted-splits-2026-12-15.md.
"""
from __future__ import annotations

import copy
import math
import statistics
from datetime import datetime, timedelta, timezone

# SPLIT_EVENTS_PARAM — query parameter that makes Yahoo's chart endpoint list splits
# (chart.result[0].events.splits). Every chart URL in scripts/ adds it via with_split_events().
# Without it step 1 has nothing to work from (no-op) and only step 2 runs.
SPLIT_EVENTS_PARAM = "events=split"

# SPLIT_MATCH_MARGIN — a listed split is applied only when the gap across it is clearly on
# the old basis: log-distance(r, 1/factor) < this × log-distance(r, 1). 0.5 = at least twice as
# close. For a 2:1 split that means an overnight gap below about −37% (an adjusted series
# would need a −37% gap on the exact split day to be misread). Lower = stricter.
SPLIT_MATCH_MARGIN = 0.5
# SPLIT_MIN_FACTOR — listed splits that move the price by less than this factor either way
# (stock dividends such as SCCO's 1.008, OUT's 0.976) are left alone: a normal day's move
# hides which basis the bars are on. Measured: the listed ones were all ≤3%.
SPLIT_MIN_FACTOR = 1.2

# PRICE_BREAK_RATIO — a one-session close-to-close move beyond this factor either way (2.5 =
# a 60% drop or a 150% gain) with no listed split is checked by the volume rule. Mirrors
# PRICE_BREAK_RATIO in docs/index.html; keep equal (test-enforced).
PRICE_BREAK_RATIO = 2.5

# BREAK_REAL_VOLUME_X — a jump counts as real news when its day's share volume AND dollar
# volume are each at least this multiple of the median of the BREAK_VOLUME_LOOKBACK sessions
# before. Measured 2026-12-15: real news jumps ran 13×–7,654× share volume (dollar 4.6×+);
# bad-data jumps ≤ 2.3× share or ≤ 1.9× dollar. 3 sits in the gap. Mirrors docs/index.html.
BREAK_REAL_VOLUME_X = 3.0
# BREAK_VOLUME_LOOKBACK — sessions before the jump whose median volume is the baseline.
BREAK_VOLUME_LOOKBACK = 20
# BREAK_STALE_SHARE — if at least this share of those sessions had no volume, the quote was
# stale (AGXI sat at $9.50 on zero volume for weeks, then jumped): the jump is bad data.
BREAK_STALE_SHARE = 0.5

_PRICE_KEYS = ("open", "high", "low", "close")


def with_split_events(url: str) -> str:
    """URL with `events=split` added (idempotent)."""
    if "events=" in url:
        return url
    return url + ("&" if "?" in url else "?") + SPLIT_EVENTS_PARAM


def _local_date(ts: int, offset: int) -> str:
    return (datetime.fromtimestamp(ts, tz=timezone.utc) + timedelta(seconds=offset)).strftime("%Y-%m-%d")


def _result(payload):
    try:
        res = payload["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
    except (KeyError, IndexError, TypeError):
        return None, None
    return res, q


def split_events(payload) -> list[tuple[str, float, str]]:
    """PURE. Chart payload → [(exchange-local date, factor, "n:d"), ...] oldest first.
    factor = numerator / denominator: price after = price before / factor (4:1 → 4, 1:35 →
    1/35). Malformed, non-positive or 1:1 events are skipped."""
    res, _q = _result(payload)
    if res is None:
        return []
    splits = (res.get("events") or {}).get("splits") or {}
    offset = int(((res.get("meta") or {}).get("gmtoffset")) or 0)
    out = []
    for ev in splits.values():
        try:
            n, d, ts = float(ev["numerator"]), float(ev["denominator"]), int(ev["date"])
        except (KeyError, TypeError, ValueError):
            continue
        if n <= 0 or d <= 0 or n == d:
            continue
        out.append((_local_date(ts, offset), n / d, ev.get("splitRatio") or f"{n:g}:{d:g}"))
    return sorted(out)


def is_unadjusted(before_close, after_price, factor, margin=SPLIT_MATCH_MARGIN) -> bool:
    """PURE. True when after/before is clearly nearer 1/factor than 1 (log distance)."""
    if not before_close or not after_price or before_close <= 0 or after_price <= 0:
        return False
    r = after_price / before_close
    return abs(math.log(r * factor)) < margin * abs(math.log(r))


def break_is_real(volumes, closes, i, ratio_x=BREAK_REAL_VOLUME_X,
                  lookback=BREAK_VOLUME_LOOKBACK, stale_share=BREAK_STALE_SHARE) -> bool:
    """PURE. Is the jump into bar i (closes[i-1] → closes[i]) real trading? Needs volume:
    bar i's share volume and dollar volume both ≥ ratio_x × the median of the `lookback`
    bars before (bars with no volume left out of the median). False when there is no volume,
    when at least `stale_share` of those bars had none (stale quote), or on bad input."""
    if not volumes or i <= 0 or i >= len(volumes) or i >= len(closes):
        return False
    window = range(max(0, i - lookback), i)
    if not len(window):
        return False
    vols = [volumes[k] for k in window if volumes[k]]
    if len(window) - len(vols) >= stale_share * len(window) or not vols:
        return False
    dollars = [volumes[k] * closes[k] for k in window if volumes[k] and closes[k]]
    v, c = volumes[i], closes[i]
    if not v or not c or not dollars:
        return False
    return v >= ratio_x * statistics.median(vols) and v * c >= ratio_x * statistics.median(dollars)


def break_start(closes, volumes=None, ratio=PRICE_BREAK_RATIO) -> int:
    """PURE. Index of the first bar to keep: the bar AT the newest bad-data jump (the first
    bar on the new basis), or 0 when there is none. Bars with no close (None/≤0) are left out
    before anything is measured, both for the jump and for the volume baseline, the same as
    the PWA (whose /bars drops them), so the two cut on the same bar."""
    keep = [k for k, c in enumerate(closes) if c is not None and c > 0]
    cl = [closes[k] for k in keep]
    vol = [volumes[k] if k < len(volumes) else None for k in keep] if volumes else None
    for j in range(len(cl) - 1, 0, -1):
        r = cl[j] / cl[j - 1]
        if (r > ratio or r < 1 / ratio) and not break_is_real(vol, cl, j):
            return keep[j]
    return 0


# LAST_CLOSE_TOLERANCE — how far meta.regularMarketPrice may sit outside the last bar's
# high/low (as a fraction) and still fill its null close: rounding between the quote and the
# bar on a 2-dp feed. Same 0.1% as the worker's lastBarClose() (BARS-LAST-CLOSE).
LAST_CLOSE_TOLERANCE = 0.001


def last_bar_close(payload):
    """PURE (LAST-CLOSE-PY, 2026-12-16). After the close — and still the next morning — Yahoo
    can send the day's daily bar with open/high/low/volume filled but close null (NVDA on
    2026-12-15, seen 06:00 ET on 12-16). Every reader then lost that session: the radar (which
    drops a session most names miss) ended a day behind, and close_spark / ATRP / RMVP went
    blank for a picks run made then. meta.regularMarketPrice is that day's last trade.
    → the value to use for the FINAL bar's close, or None. Only for daily bars, only when the
    final close is null, meta.regularMarketTime is on the same exchange-local date as that bar,
    and the price sits inside its high/low (± LAST_CLOSE_TOLERANCE). Python twin of the
    worker's lastBarClose() (worker/src/index.js)."""
    res, q = _result(payload)
    if res is None:
        return None
    meta = res.get("meta") or {}
    stamps = res.get("timestamp") or []
    closes = q.get("close") or []
    if meta.get("dataGranularity") != "1d" or not stamps or len(closes) != len(stamps):
        return None
    if closes[-1] is not None:
        return None
    price, when = meta.get("regularMarketPrice"), meta.get("regularMarketTime")
    if not isinstance(price, (int, float)) or price <= 0 or not when:
        return None
    offset = int(meta.get("gmtoffset") or 0)
    if _local_date(int(when), offset) != _local_date(stamps[-1], offset):
        return None
    hi = (q.get("high") or [None] * len(stamps))[-1]
    lo = (q.get("low") or [None] * len(stamps))[-1]
    if not (isinstance(hi, (int, float)) and hi > 0 and isinstance(lo, (int, float)) and lo > 0):
        return None
    if lo * (1 - LAST_CLOSE_TOLERANCE) <= price <= hi * (1 + LAST_CLOSE_TOLERANCE):
        return float(price)
    return None


# HOLE_MAX_AGE_DAYS (BARS-HOLE, 2026-12-23) — how far back, in calendar days, a finished session that
# Yahoo's DAILY feed blanks is rebuilt from 15-minute bars. 7: the intraday request covers 6 sessions;
# older blanks stay dropped. Keep equal to the worker's constant (test-enforced).
HOLE_MAX_AGE_DAYS = 7
HOLE_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=6d&interval=15m"


def daily_holes(payload, now=None) -> list[str]:
    """PURE given `now` (epoch s). → finished sessions of a daily chart whose close is null.
    On 2026-12-23 Yahoo returned 2026-12-22 all null for nearly every US symbol. Not holes: today's bar,
    a null last close last_bar_close() can fill, a day on/before a listed split (two price bases).
    Twin of the worker's dailyHoles()."""
    res, q = _result(payload)
    if res is None or (res.get("meta") or {}).get("dataGranularity") != "1d":
        return []
    stamps, closes = res.get("timestamp") or [], q.get("close") or []
    if not stamps or len(stamps) != len(closes) or all(c is not None for c in closes[-10:]):
        return []
    now = datetime.now(timezone.utc).timestamp() if now is None else now
    offset = int((res.get("meta") or {}).get("gmtoffset") or 0)
    today, oldest = _local_date(now, offset), _local_date(now - HOLE_MAX_AGE_DAYS * 86400, offset)
    splits = [d for d, _f, _r in split_events(payload)]
    out = []
    for i, (ts, c) in enumerate(zip(stamps, closes)):
        d = _local_date(ts, offset)
        if c is not None or not oldest <= d < today or any(s >= d for s in splits):
            continue
        if i == len(stamps) - 1 and last_bar_close(payload) is not None:
            continue
        out.append(d)
    return out


def fill_daily_holes(payload, intraday, now=None):
    """PURE. Copy of `payload` with its daily_holes() rebuilt from an intraday chart payload; a day the
    intraday chart lacks stays null. Close = the last 15-minute price (within ~0.2% of the official close
    on the days checked); volume is approximate (Yahoo's intraday volume runs ~0.4–2x the daily figure)."""
    holes = daily_holes(payload, now)
    res, q = _result(intraday)
    if not holes or res is None:
        return payload
    offset = int((res.get("meta") or {}).get("gmtoffset") or 0)
    days = {}
    for i, ts in enumerate(res.get("timestamp") or []):
        row = [(q.get(k) or [])[i] if i < len(q.get(k) or []) else None for k in _PRICE_KEYS]
        if all(x is not None and x > 0 for x in row):
            vol = q.get("volume") or []
            days.setdefault(_local_date(ts, offset), []).append(row + [(vol[i] if i < len(vol) else None) or 0])
    out = copy.deepcopy(payload)
    ores, oq = _result(out)
    ooff = int((ores.get("meta") or {}).get("gmtoffset") or 0)
    for i, ts in enumerate(ores["timestamp"]):
        d = _local_date(ts, ooff)
        rows = days.get(d)
        if d not in holes or not rows:
            continue
        bar = {"open": rows[0][0], "high": max(r[1] for r in rows), "low": min(r[2] for r in rows),
               "close": rows[-1][3], "volume": sum(r[4] for r in rows)}
        for k, v in bar.items():
            if oq.get(k) and i < len(oq[k]):
                oq[k][i] = v
    return out


def repair_daily(payload, sym, get_json, now=None):
    """`payload` with blank finished days rebuilt. `get_json(url)` is called only when a day is
    blank; its errors propagate so the caller can count rate limits."""
    if not daily_holes(payload, now):
        return payload
    return fill_daily_holes(payload, get_json(HOLE_CHART_URL.format(sym=sym)), now)


def clean_chart(payload, trim=True, through=None, before=None):
    """PURE. → (payload, info). Step 1 (listed splits Yahoo left unadjusted) always; step 2
    (cut at the newest bad-data jump) when `trim`. `through` / `before` (YYYY-MM-DD) limit the
    jumps step 2 looks at to bars dated on/before `through` or strictly before `before`, so a
    `--date` re-run for a past day is never cut by a jump that came after it. `payload` is a deep copy when anything
    changed, else the input itself. info = {"splits": [{"date", "ratio", "factor"}],
    "cut": {"date", "from", "to"} or None}. Step 0 (a null final daily close filled from the
    quote, last_bar_close) is silent: it is a fill, not a correction. A malformed payload comes back untouched."""
    info = {"splits": [], "cut": None}
    res, q = _result(payload)
    if res is None:
        return payload, info
    # Step 0 (LAST-CLOSE-PY): fill the final daily bar's null close from the quote.
    fill = last_bar_close(payload)
    if fill is not None:
        payload = copy.deepcopy(payload)
        res, q = _result(payload)
        q["close"][-1] = fill
    stamps = res.get("timestamp") or []
    closes = q.get("close") or []
    if not stamps or len(closes) != len(stamps):
        return payload, info
    offset = int(((res.get("meta") or {}).get("gmtoffset")) or 0)
    dates = [_local_date(ts, offset) for ts in stamps]
    opens = q.get("open") or []

    todo = []
    for day, factor, ratio in split_events(payload):
        i = next((k for k, d in enumerate(dates) if d >= day), None)
        if max(factor, 1 / factor) < SPLIT_MIN_FACTOR:
            continue
        if not i:
            continue  # split after the last bar or on/before the first: one basis only
        prior = next((closes[k] for k in range(i - 1, -1, -1) if closes[k] is not None), None)
        k = next((k for k in range(i, len(closes)) if closes[k] is not None), None)
        if prior is None or k is None:
            continue
        after = opens[k] if k < len(opens) and opens[k] is not None else closes[k]
        if is_unadjusted(prior, after, factor):
            todo.append((i, factor, ratio, day))

    out = payload
    if todo:
        out = copy.deepcopy(payload)
        ores, oq = _result(out)
        adj = ((ores["indicators"].get("adjclose") or [{}])[0] or {}).get("adjclose")
        for i, factor, ratio, day in todo:
            for arr in [oq.get(k) for k in _PRICE_KEYS] + [adj]:
                if arr:
                    for k in range(min(i, len(arr))):
                        if arr[k] is not None:
                            arr[k] = arr[k] / factor
            vol = oq.get("volume")
            if vol:
                for k in range(min(i, len(vol))):
                    if vol[k] is not None:
                        vol[k] = vol[k] * factor
            info["splits"].append({"date": day, "ratio": ratio, "factor": factor})

    if trim:
        ores, oq = _result(out)
        cl = oq.get("close") or []
        n = len(cl)
        if through is not None or before is not None:
            n = sum(1 for d in dates if (through is None or d <= through) and (before is None or d < before))
        cut = break_start(cl[:n], (oq.get("volume") or [])[:n])
        if cut:
            prev = next(cl[k] for k in range(cut - 1, -1, -1) if cl[k] is not None)
            info["cut"] = {"date": dates[cut], "from": prev, "to": cl[cut]}
            if out is payload:
                out = copy.deepcopy(payload)
                ores, oq = _result(out)
            ores["timestamp"] = ores["timestamp"][cut:]
            for key, arr in list(oq.items()):
                if isinstance(arr, list):
                    oq[key] = arr[cut:]
            for block in ores["indicators"].get("adjclose") or []:
                if block and isinstance(block.get("adjclose"), list):
                    block["adjclose"] = block["adjclose"][cut:]
    return out, info


def cleaned(payload, trim=True, through=None, before=None):
    """PURE. clean_chart() without the info."""
    return clean_chart(payload, trim, through, before)[0]
