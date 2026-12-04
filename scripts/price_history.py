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

# CLOSE_SPARK_BARS — number of trailing daily closes stored in close_spark (incl. the picks
# date). The burst rule needs 4 (close[t] and close[t-3], plus the two between for the
# 3-up streak); 6 leaves headroom for a future 5-bar read without a re-migration.
CLOSE_SPARK_BARS = 6
# CLOSE_SPARK_MIN_BARS — fewer usable closes than this → "" (can't evaluate the rule).
CLOSE_SPARK_MIN_BARS = 4
# YAHOO_CHART_URL — public v8 chart endpoint; 1mo of daily bars is ~21 sessions, plenty.
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1mo&interval=1d"
YAHOO_TIMEOUT_S = 10
# YAHOO_DELAY_S — politeness pause between tickers (~200 tickers → ~40 s added to the run).
YAHOO_DELAY_S = 0.2
# YAHOO_MAX_CONSECUTIVE_FAILURES — circuit breaker: stop fetching after this many failures
# in a row (endpoint blocked/down) and leave the remaining tickers blank.
YAHOO_MAX_CONSECUTIVE_FAILURES = 5


def yahoo_symbol(ticker):
    """Finviz ticker → Yahoo symbol. Finviz already uses Yahoo's dash form for share
    classes (BRK-B); a dotted form is mapped defensively."""
    return str(ticker).strip().upper().replace(".", "-")


def closes_from_chart(payload, date_str, n=CLOSE_SPARK_BARS, min_bars=CLOSE_SPARK_MIN_BARS):
    """PURE. Yahoo chart JSON → pipe-joined last `n` closes ending ON `date_str`, or "".

    Bars dated after date_str are dropped (a `--date` re-run for a past day). The last kept
    bar must be date_str itself, otherwise the series is stale (Yahoo hasn't posted today's
    bar yet) and "" is returned rather than silently shifting the window by a day. Null
    closes (Yahoo's placeholder for a missing bar) are skipped.
    """
    try:
        res = payload["chart"]["result"][0]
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
    req = urllib.request.Request(url_template.format(sym=sym),
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=YAHOO_TIMEOUT_S) as resp:
        return json.load(resp)


def fetch_close_sparks(tickers, date_str, fetch=_default_fetch, delay_s=YAHOO_DELAY_S,
                       max_consecutive_failures=YAHOO_MAX_CONSECUTIVE_FAILURES):
    """Return {ticker: close_spark} for every ticker (missing/failed → "").

    `fetch(sym)` is injectable so tests never touch the network. A ticker that fetched
    fine but came back stale/short counts as a success for the circuit breaker (the
    endpoint is up; the data just isn't usable).
    """
    out = {}
    consecutive = 0
    unique = list(dict.fromkeys(t for t in tickers if t))
    for i, t in enumerate(unique):
        if consecutive >= max_consecutive_failures:
            out[t] = ""
            continue
        try:
            out[t] = closes_from_chart(fetch(yahoo_symbol(t)), date_str)
            consecutive = 0
        except Exception as exc:  # network/HTTP/JSON — never fatal to picks
            print(f"  [warn] close_spark fetch failed for {t}: {exc}")
            out[t] = ""
            consecutive += 1
        if delay_s and i < len(unique) - 1:
            time.sleep(delay_s)
    if consecutive >= max_consecutive_failures:
        print(f"::warning::close_spark: gave up after {max_consecutive_failures} consecutive "
              f"Yahoo failures — burst penalty inactive for the remaining tickers today")
    filled = sum(1 for v in out.values() if v)
    print(f"  close_spark: {filled}/{len(unique)} tickers filled")
    return out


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
# EMA_MIN_BARS — fewer usable closes than this → no 21EMA reference for that ticker
# (e.g. a recent IPO). 63 ≈ 3 months, where the seeding error falls below ~0.03%.
EMA_MIN_BARS = 63


def daily_closes_from_chart(payload, before_date):
    """PURE. Yahoo chart JSON → [(YYYY-MM-DD, close), ...] for bars dated STRICTLY
    before `before_date`, oldest first. Null closes are skipped. Today's (partial,
    in-session) bar is excluded by construction when `before_date` is today, so the line
    is the EMA as of yesterday's close — fixed before the open, not drifting with price.
    Returns [] on a malformed payload."""
    try:
        res = payload["chart"]["result"][0]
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
