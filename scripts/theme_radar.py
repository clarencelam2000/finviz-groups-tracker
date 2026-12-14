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
parallel. Writes the DERIVED data/themes/radar_recent.json (rebuilt in full every run; nothing
appended). If Yahoo returns under MIN_SYMBOL_SHARE of the symbols the old file is kept.

Known gap (same as breadth): members are TODAY's lists for every past session (survivorship).

Usage:
    python scripts/theme_radar.py                       # daily (theme_breadth.yml, after breadth)
    python scripts/theme_radar.py --bars-cache DIR      # reuse / fill a {SYM}.json chart cache
    python scripts/theme_radar.py --dry-run
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402
from theme_breadth import (  # noqa: E402
    BASKET_TYPE_INDUSTRY, BASKET_TYPE_THEME, MEMBERS_JSON, THEME_MEMBERS_JSON, THEMES_DIR,
    _et_dates, _now_et, dedupe_themes, drop_unsettled,
)

RADAR_JSON = THEMES_DIR / "radar_recent.json"
SCHEMA = 1

# ── Prices ──────────────────────────────────────────────────────────────────
# CHART_URL — Yahoo v8 chart, one symbol, daily OHLCV.
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range={rng}&interval=1d"
# RANGE — history per symbol. 2 years leaves ~370 sessions before the oldest written session,
# so the 150-day EMA's seed weight is (149/151)^370 ≈ 0.7%.
RANGE = "2y"
# FETCH_WORKERS — parallel chart requests. ~0.25 s each from a cloud session (2026-12-14), so
# ~2,300 symbols take ~2-3 minutes with 4 workers. Raise only if Yahoo stays quiet.
FETCH_WORKERS = 4
# FETCH_RETRIES — tries per symbol (with a short backoff) before it is left out.
FETCH_RETRIES = 3
# MIN_SYMBOL_SHARE — write nothing (keep the old file) if fewer than this share of symbols load.
MIN_SYMBOL_SHARE = 0.5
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
RADAR_SESSIONS = 130
# MIN_BASKET_NAMES — a basket is written only with at least this many names priced (a burst needs 3).
MIN_BASKET_NAMES = 3


# ── Fetch ───────────────────────────────────────────────────────────────────
def bars_from_chart(payload: dict) -> pd.DataFrame | None:
    """PURE. v8 chart payload → DataFrame[close, volume] indexed by ET session date, or None."""
    try:
        res = payload["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        ts = res.get("timestamp")
        close, vol = q.get("close"), q.get("volume")
    except (KeyError, IndexError, TypeError):
        return None
    if not ts or not close or len(ts) != len(close):
        return None
    if not vol or len(vol) != len(ts):
        vol = [None] * len(ts)
    df = pd.DataFrame({"close": [np.nan if c is None else float(c) for c in close],
                       "volume": [np.nan if v is None else float(v) for v in vol]},
                      index=_et_dates(ts))
    df = df[~df.index.duplicated(keep="last")].dropna(subset=["close"])
    return df if len(df) else None


def _get_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_one(sym: str, rng=RANGE, get_json=_get_json, cache_dir: Path | None = None,
              sleep=time.sleep):
    """One symbol's chart payload (from cache_dir when present), or None after retries."""
    if cache_dir is not None:
        p = cache_dir / f"{sym}.json"
        if p.exists():
            try:
                return json.loads(p.read_text())
            except ValueError:
                pass
    for attempt in range(FETCH_RETRIES):
        try:
            payload = get_json(CHART_URL.format(sym=sym, rng=rng))
            if cache_dir is not None:
                cache_dir.mkdir(parents=True, exist_ok=True)
                (cache_dir / f"{sym}.json").write_text(json.dumps(payload))
            return payload
        except Exception:  # noqa: BLE001
            sleep(1.5 * (attempt + 1))
    return None


def fetch_bars(symbols: list[str], cache_dir: Path | None = None, workers=FETCH_WORKERS,
               get_json=_get_json) -> dict[str, pd.DataFrame]:
    out = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for sym, payload in zip(symbols, ex.map(
                lambda s: fetch_one(s, get_json=get_json, cache_dir=cache_dir), symbols)):
            df = bars_from_chart(payload) if payload else None
            if df is not None:
                out[sym] = df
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


def name_flags(C: pd.DataFrame, V: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """PURE. Closes C and volumes V (sessions x tickers) → boolean frames per scan + inputs.

    Every frame is sessions x tickers. A flag is False where its inputs aren't available yet.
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
    return {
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


COUNT_KEYS = ("burst", "lead", "lag", "bonde", "surge")


def basket_index(C: pd.DataFrame, cols: list[str], dates) -> list:
    """PURE. Equal-weight basket index over `dates`: 100 at the first date, compounding the mean
    daily return of the members priced each day (a missing bar drops that name for that day)."""
    r = C[cols].pct_change(fill_method=None).mean(axis=1).reindex(dates)
    r.iloc[0] = 0.0
    return [round(float(x), 1) for x in (1 + r.fillna(0)).cumprod() * 100]


def basket_counts(flags: dict[str, pd.DataFrame], cols: list[str], dates) -> dict:
    """PURE. Per-session counts for one basket → {n, lead_n, burst: [...], ...} lists over dates."""
    out = {"n": [int(x) for x in flags["priced"][cols].reindex(dates).sum(axis=1)],
           "lead_n": [int(x) for x in flags["lead_ok"][cols].reindex(dates).sum(axis=1)]}
    for k in COUNT_KEYS:
        out[k] = [int(x) for x in flags[k][cols].reindex(dates).fillna(False).sum(axis=1)]
    return out


def _r(x, nd=1):
    return None if x is None or pd.isna(x) else round(float(x), nd)


def name_rows(flags: dict[str, pd.DataFrame], d) -> dict[str, list]:
    """PURE. Latest-session facts per ticker: [r3, r10, dv, vr, x21, list, burst, bonde, surge].

    list: "L" leading, "G" lagging, "M" mediocre, "" when the 150-day EMA isn't ready yet.
    """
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
                  int(bool(flags["surge"].at[d, t]))]
    return out


NAME_FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge"]


def build_payload(baskets: dict[str, dict[str, list[str]]], bars: dict[str, pd.DataFrame],
                  sessions=RADAR_SESSIONS, generated_at: str | None = None) -> dict:
    """PURE. Members per basket type + bars per Yahoo symbol → the radar_recent.json dict."""
    C = pd.DataFrame({s: b["close"] for s, b in bars.items()}).sort_index()
    V = pd.DataFrame({s: b["volume"] for s, b in bars.items()}).reindex(index=C.index, columns=C.columns)
    flags = name_flags(C, V)
    dates = C.index[-sessions:]
    payload = {"schema": SCHEMA, "generated_at": generated_at,
               "dates": [d.strftime("%Y-%m-%d") for d in dates],
               "rules": {"burst_pct": BURST_PCT, "burst_sessions": BURST_SESSIONS,
                         "burst_ema": BURST_EMA_SPAN, "liquid_dollar_vol_m": LIQUID_DOLLAR_VOL_M,
                         "dollar_vol_window": DOLLAR_VOL_WINDOW, "lead_fast": LEAD_FAST_SPAN,
                         "lead_slow": LEAD_SLOW_SPAN, "bonde_pct": BONDE_PCT,
                         "bonde_sessions": BONDE_SESSIONS, "vol_surge_x": VOL_SURGE_X,
                         "vol_avg_window": VOL_AVG_WINDOW},
               "baskets": {}, "name_fields": NAME_FIELDS, "names": {}}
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
        payload["names"] = name_rows(flags, dates[-1])
    return payload


# ── Driver ──────────────────────────────────────────────────────────────────
def load_baskets() -> dict[str, dict[str, list[str]]]:
    out = {}
    ind = json.loads(MEMBERS_JSON.read_text()) if MEMBERS_JSON.exists() else None
    if ind and ind.get("industries"):
        out[BASKET_TYPE_INDUSTRY] = ind["industries"]
    th = json.loads(THEME_MEMBERS_JSON.read_text()) if THEME_MEMBERS_JSON.exists() else None
    if th and th.get("themes"):
        out[BASKET_TYPE_THEME] = dedupe_themes(th["themes"])
    return out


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
    bars = fetch_bars(symbols, cache_dir=args.bars_cache)
    print(f"prices: {len(bars)} of {len(symbols)} symbols in {time.time() - t0:.0f}s")
    if len(bars) < MIN_SYMBOL_SHARE * len(symbols):
        print("::warning::theme_radar: Yahoo returned under half the symbols; keeping the old file")
        return 0
    now = _now_et()
    bars = {s: drop_unsettled(b, now) for s, b in bars.items()}
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = build_payload(baskets, bars, generated_at=stamp)
    latest = payload["dates"][-1] if payload["dates"] else "-"
    for btype, bs in payload["baskets"].items():
        hot = sorted(((v["burst"][-1], k) for k, v in bs.items()), reverse=True)[:5]
        print(f"{btype}: {len(bs)} baskets; most burst names on {latest}: "
              + ", ".join(f"{k} {c}" for c, k in hot))
    if args.dry_run:
        return 0
    RADAR_JSON.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    print(f"wrote {RADAR_JSON.relative_to(THEMES_DIR.parent.parent)} ({RADAR_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
