"""theme_breadth.py — industry participation breadth (THEME-BREADTH, owner yes 2026-12-10).

For each Finviz industry, what share of its largest stocks closes above its 10-day simple
moving average and above its 21-day exponential moving average. Research and rationale:
`knowledge/theme-breadth-overheat-2026-12.md`; build plan: `planning/theme-breadth-build.md`.

Two steps per run:

1. Members (weekly). For every Finviz industry, the screener
   `screener/stocks?v=111&f=cap_smallover,industry_<value>&o=-marketcap` lists its stocks by
   market cap. We keep names worth >= MEMBER_MIN_CAP_M ($1B), the MEMBER_TOP_N (40) largest.
   Saved to data/themes/industry_members.json with the fetch date; refreshed when older than
   MEMBERS_MAX_AGE_DAYS. Plain HTTP is tried first (works from cloud sessions as of
   2026-12-10), then headless Chromium (what collect_picks.py uses on GitHub Actions). If both
   fail, the old file is kept and a ::warning:: is printed — breadth still runs on it.

   Themes (THEME-BREADTH-THEMES, owner-approved 2026-12-10): every Finviz screener theme's full
   list (`f=theme_<value>`, no cap filter), saved raw to data/themes/theme_members.json on the
   same weekly clock. At compute time a stock that sits in more than THEME_MAX_SHARED (3) themes
   is dropped from every theme (shared mega-caps made theme indices near-copies). A run refreshes
   at most one member set, so industries and themes don't hit Finviz on the same day.

2. Breadth (daily). Daily closes for the union of members come from Yahoo's batch spark
   endpoint (SPARK_BATCH symbols per request). Per industry and session:
   pct_above_10sma, pct_above_21ema (EMA span 21, adjust=False), n = names with a valid EMA.
   Rows with n < MIN_NAMES are not written. Upserted into data/themes/breadth.csv,
   last-write-wins on (date, basket_type, basket). A daily run rewrites the last
   WRITE_SESSIONS sessions, so a missed day is filled by the next run.

Also writes the DERIVED data/themes/breadth_recent.json (industries) and
breadth_recent_theme.json (themes), last RECENT_SESSIONS sessions, wide layout, for the PWA.
Rows carry basket_type "industry" or "theme". Thrust / broad-episode logic is NOT stored: it depends on tunable
constants, so the PWA computes it from the raw percentages (data-pipeline rules).

Known gap: --backfill uses TODAY's members for every past date (survivorship). A stock that
left the industry or fell under $1B is missing from old dates. Fine for a participation read;
do not treat the backfilled history as point-in-time.

Usage:
    python scripts/theme_breadth.py                 # daily: refresh members if stale, upsert
    python scripts/theme_breadth.py --refresh-members
    python scripts/theme_breadth.py --backfill [--bars-cache DIR] [--cache-before YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import csv
import html as htmllib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_history import yahoo_symbol  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "data" / "themes"
BREADTH_CSV = THEMES_DIR / "breadth.csv"
RECENT_JSON = THEMES_DIR / "breadth_recent.json"
MEMBERS_JSON = THEMES_DIR / "industry_members.json"
# THEME-BREADTH-THEMES: raw Finviz theme lists (every name, before de-duplication) and the PWA
# view of theme breadth. De-duplication is applied at compute time (THEME_MAX_SHARED), so the
# raw lists stay reusable if the cutoff changes.
THEME_MEMBERS_JSON = THEMES_DIR / "theme_members.json"
# MARKET_CAPS_JSON (SCREEN-MCAP, 2026-12-29): {source, caps: {Yahoo symbol: [cap in $M, session date]}, industry: {Yahoo symbol:
# Finviz industry} (NARROW-NET-ZONE, 2026-12-30)}. Filled from the
# screener pages the member refreshes already load (no extra requests), so each stock's number is up to
# ~a week old; theme_radar.market_caps_now() moves it with the stock's close since that date.
MARKET_CAPS_JSON = THEMES_DIR / "market_caps.json"
RECENT_THEME_JSON = THEMES_DIR / "breadth_recent_theme.json"
# THEME-HOME (2026-12-18): Finviz sub-theme member lists (268, all subsets of a parent theme),
# used only to pick a widely shared stock's home themes (theme_baskets). Seeded from
# knowledge/theme-breadth/finviz_themes_2026-12-10.json; since THEME-HOME-REFRESH (2026-12-20)
# the daily run refreshes it a slice at a time (refresh_subthemes: at most
# SUBTHEME_REQUESTS_PER_RUN pages per run, oldest lists first, each list at most
# SUBTHEME_MAX_AGE_DAYS old). A stock missing from it falls back to the old drop rule.
THEME_SUBTHEMES_JSON = THEMES_DIR / "theme_subthemes.json"

BREADTH_COLUMNS = ["date", "basket_type", "basket", "pct_above_10sma", "pct_above_21ema", "n"]
BASKET_TYPE_INDUSTRY = "industry"
BASKET_TYPE_THEME = "theme"

# ── Membership ──────────────────────────────────────────────────────────────
# SCREENER_URL — Finviz screener, one industry, cap >= $300M ("smallover"), largest first.
# The industry filter key is `industry_` (the old `ind_` form 302-redirects to it).
SCREENER_URL = ("https://finviz.com/screener/stocks?v=111&f=cap_smallover,industry_{value}"
                "&o=-marketcap&r={offset}")
# SCREENER_PAGE_SIZE — rows per screener page (Finviz default view).
SCREENER_PAGE_SIZE = 20
# THEME_SCREENER_URL — Finviz screener, one theme, every listed stock (no cap filter: the
# research used the full theme lists), largest first.
THEME_SCREENER_URL = "https://finviz.com/screener/stocks?v=111&f=theme_{value}&o=-marketcap&r={offset}"
# THEME_MAX_SHARED — a stock in at most this many Finviz themes is counted in all of them.
# Finviz themes share mega-caps (AMZN in 21 of 41, GOOGL 20, MSFT 18, NVDA 17), which makes
# theme indices near-copies, so a stock in MORE themes is counted only in its THEME_HOME_N home
# themes (THEME-HOME, 2026-12-18; before that it was dropped from every theme, which left
# Cybersecurity with 6 of Finviz's 20 names: CRWD, PANW, FTNT, ZS, OKTA, NET all removed).
# Research: knowledge/theme-breadth-overheat-2026-12.md § Theme baskets revisited. Owner-approved
# cutoff 2026-12-10. Lower = fewer, purer names per theme.
THEME_MAX_SHARED = 3
# THEME_HOME_N — how many home themes a stock in more than THEME_MAX_SHARED themes is counted
# in: the themes its Finviz sub-themes point to most (ties → the smaller theme). 2 kept the theme
# indices about as distinct as the old drop rule (avg pairwise corr 0.58 vs 0.55 over 2 years;
# 3 gave 0.59 with 10 pairs above 0.9). Higher = bigger, more alike baskets.
THEME_HOME_N = 2
# THEME_MAX_PAGES — pagination safety cap per theme (largest theme had 88 names = 5 pages).
THEME_MAX_PAGES = 10
# SUBTHEME_SCREENER_URL — Finviz screener, one sub-theme, every listed stock, largest first
# (same shape as THEME_SCREENER_URL; the filter key is `subtheme_`).
SUBTHEME_SCREENER_URL = "https://finviz.com/screener/stocks?v=111&f=subtheme_{value}&o=-marketcap&r={offset}"
# SCREENER_FILTERS_URL — the plain screener page; every filter's options (theme, sub-theme,
# industry) are embedded in it as JSON (knowledge/theme-breadth/fetch_finviz_themes.py).
SCREENER_FILTERS_URL = "https://finviz.com/screener/stocks?v=111"
# SUBTHEME_MAX_PAGES — pagination safety cap per sub-theme (largest had 18 names = 1 page, 2026-12).
SUBTHEME_MAX_PAGES = 3
# SUBTHEME_REQUESTS_PER_RUN — most sub-theme pages one daily run asks for (~268 lists of 1 page
# each, so a full refresh takes 3 runs). Kept well under the ~300-requests/day level where
# Finviz answered HTTP 429; the run also skips sub-themes when a member file refreshed.
SUBTHEME_REQUESTS_PER_RUN = 90
# SUBTHEME_MAX_AGE_DAYS — a sub-theme list older than this (calendar days) is due for a refresh.
SUBTHEME_MAX_AGE_DAYS = 7
# MEMBER_MIN_CAP_M — members must be worth at least this many $ millions ($1B). Owner-approved
# basket rule 2026-12-10. Lower = more small, noisy names; higher = fewer industries reach MIN_NAMES.
MEMBER_MIN_CAP_M = 1000
# MEMBER_TOP_N — at most this many members per industry (the largest by market cap). Caps the
# mega-industries (Biotech, Banks) so one basket isn't 200 names. Owner-approved 2026-12-10.
MEMBER_TOP_N = 40
# MEMBERS_MAX_AGE_DAYS — refresh the member file when it is older than this (calendar days).
MEMBERS_MAX_AGE_DAYS = 7
# FINVIZ_DELAY_S — pause between screener requests (~160 requests per refresh, ~5 minutes).
FINVIZ_DELAY_S = 1.5
# FINVIZ_429_BACKOFF_S — waits before retrying a page that got HTTP 429 (rate limit). Finviz
# returned 429 after ~200 quick requests from a cloud session on 2026-12-10.
FINVIZ_429_BACKOFF_S = (30, 90)
# FINVIZ_MAX_FAILED_INDUSTRIES — if more industries than this fail to load, the refresh is
# treated as blocked and the old member file is kept.
FINVIZ_MAX_FAILED_INDUSTRIES = 10
# SKIP_INDUSTRY_VALUES — screener options that are not real industries.
SKIP_INDUSTRY_VALUES = {"", "modal", "stocksexshell", "shellcompanies", "exchangetradedfund"}
HTTP_TIMEOUT_S = 30
UA = {"User-Agent": "Mozilla/5.0"}

# ── Prices ──────────────────────────────────────────────────────────────────
# SPARK_URL — Yahoo batch close endpoint: timestamp + close per symbol, many symbols per call.
SPARK_URL = "https://query1.finance.yahoo.com/v8/finance/spark?symbols={syms}&range={rng}&interval=1d"
# SPARK_BATCH — symbols per spark request (20 verified 2026-12-10).
SPARK_BATCH = 20
# SPARK_RANGE_DAILY / SPARK_RANGE_BACKFILL — history pulled per run. 6 months gives the
# 21 EMA ~100 sessions to settle before the WRITE_SESSIONS we keep.
SPARK_RANGE_DAILY = "6mo"
SPARK_RANGE_BACKFILL = "2y"
SPARK_DELAY_S = 0.5
# SETTLED_ET — a bar dated today (ET) is used only at/after this ET time; before it, Yahoo's
# last bar is an intraday partial and is dropped.
SETTLED_ET = (16, 15)

# ── Breadth ─────────────────────────────────────────────────────────────────
SMA_WINDOW = 10   # pct_above_10sma: close > simple average of the last 10 closes
EMA_SPAN = 21     # pct_above_21ema: close > EMA(21), pandas ewm(span=21, adjust=False)
# EMA_WARMUP_BARS — sessions after the first close before a row is written: by then the
# EMA's seed weight is (20/22)^63 ≈ 0.25%, so a 6-month and a 2-year pull agree.
EMA_WARMUP_BARS = 63
# MIN_NAMES — an industry/session row is written only with at least this many names that
# have a valid 21 EMA. Matches the research's MIN_NAMES.
MIN_NAMES = 8
# WRITE_SESSIONS — a daily run rewrites this many most recent sessions (self-heal for a
# missed day or a late Yahoo correction).
WRITE_SESSIONS = 5
# BREADTH_KEEP_N_SHARE — a daily rewrite of a session already stored keeps the stored row when
# the new row was priced on fewer than this share of the stored row's names (a partial Yahoo
# read, BREADTH-NULL-LAST 2026-12-17). 0.9 lets a member or two drop (delisting) through; 0 turns
# the guard off.
BREADTH_KEEP_N_SHARE = 0.9
# RECENT_SESSIONS — sessions kept in breadth_recent.json for the PWA (~6 months): enough
# for its thrust (10-session) and broad-episode (5 + 21 + 30 day) look-backs.
RECENT_SESSIONS = 130


# ── Finviz parsing (pure) ───────────────────────────────────────────────────
def _embedded_object(page: str, marker: str):
    """Return the JSON object that starts at `marker` in the page, or None."""
    i = page.find(marker)
    if i < 0:
        return None
    depth = 0
    in_str = esc = False
    for j in range(i, len(page)):
        ch = page[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(page[i:j + 1])
                except ValueError:
                    return None
    return None


def parse_industry_options(page: str) -> list[tuple[str, str]]:
    """Screener page → [(filter value, industry label)], shells/ETFs skipped."""
    return parse_filter_options(page, "industry")


def parse_theme_options(page: str) -> list[tuple[str, str]]:
    """Screener page → [(filter value, theme label)]."""
    return parse_filter_options(page, "theme")


def parse_filter_options(page: str, key: str) -> list[tuple[str, str]]:
    """Screener page → [(value, label)] for one embedded filter definition (`{"key":"<key>"...}`)."""
    obj = _embedded_object(page, '{"key":"%s"' % key)
    if not obj:
        return []
    return [(o["value"], htmllib.unescape(o["label"])) for o in obj.get("options", [])
            if o.get("value") not in SKIP_INDUSTRY_VALUES]


def parse_screener_rows(page: str) -> list[dict]:
    """Screener page → [{ticker, industry, market_cap_m}] from the embedded rows JSON."""
    i = page.find('"rows":[')
    if i < 0:
        return []
    out = []
    for m in re.finditer(r'\{"text":\{', page[i:]):
        obj = _embedded_object(page[i + m.start():], '{"text":')
        if not obj:
            continue
        t, n = obj.get("text", {}), obj.get("numbers", {})
        if t.get("type", "stock") != "stock" or not t.get("ticker"):
            continue
        cap = n.get("marketCap")
        out.append({"ticker": t["ticker"], "industry": t.get("industry"),
                    "market_cap_m": float(cap) if isinstance(cap, (int, float)) else None})
    return out


def select_members(rows: list[dict], min_cap_m=MEMBER_MIN_CAP_M, top_n=MEMBER_TOP_N) -> list[str]:
    """Largest `top_n` tickers worth >= min_cap_m, de-duplicated, largest first."""
    seen, keep = set(), []
    for r in sorted((r for r in rows if r["market_cap_m"] is not None
                     and r["market_cap_m"] >= min_cap_m),
                    key=lambda r: -r["market_cap_m"]):
        if r["ticker"] not in seen:
            seen.add(r["ticker"])
            keep.append(r["ticker"])
    return keep[:top_n]


def members_stale(members: dict | None, today: date, max_age_days=MEMBERS_MAX_AGE_DAYS) -> bool:
    if not members or not members.get("industries"):
        return True
    try:
        fetched = date.fromisoformat(members["fetched"])
    except (KeyError, ValueError):
        return True
    return (today - fetched).days > max_age_days


def dedupe_themes(themes: dict[str, list[str]], max_shared=THEME_MAX_SHARED) -> dict[str, list[str]]:
    """Drop every ticker that appears in more than `max_shared` themes (order kept)."""
    count: dict[str, int] = {}
    for tickers in themes.values():
        for t in set(tickers):
            count[t] = count.get(t, 0) + 1
    return {k: [t for t in v if count[t] <= max_shared] for k, v in themes.items()}


def subtheme_parents(themes: dict[str, list[str]], subthemes: dict[str, list[str]]) -> dict[str, str]:
    """PURE. Each sub-theme → the theme holding most of its tickers (ties → the smaller theme)."""
    sets = {k: set(v) for k, v in themes.items()}
    out = {}
    for name, tickers in subthemes.items():
        s = set(tickers)
        # Most shared tickers, then the smaller theme, then (full tie) the name that sorts last.
        best = max(sets, key=lambda t: (len(s & sets[t]), -len(sets[t]), t), default=None)
        if best is not None and s & sets[best]:
            out[name] = best
    return out


def theme_baskets(themes: dict[str, list[str]], subthemes: dict[str, list[str]] | None,
                  max_shared=THEME_MAX_SHARED, home_n=THEME_HOME_N) -> dict[str, list[str]]:
    """PURE. Theme baskets with each stock counted in at most max(max_shared, home_n) themes.

    A stock in <= max_shared themes stays in all of them. A stock in more is kept only in its
    home_n home themes: the ones its Finviz sub-themes point to most (a sub-theme counts for
    the theme that holds most of its tickers), ties → the smaller theme. A stock with no
    sub-theme vote, or no sub-theme file at all, is dropped from every theme (the old rule).
    Order within each theme is kept.
    """
    if not subthemes:
        return dedupe_themes(themes, max_shared)
    count: dict[str, int] = {}
    for tickers in themes.values():
        for t in set(tickers):
            count[t] = count.get(t, 0) + 1
    sets = {k: set(v) for k, v in themes.items()}
    parent = subtheme_parents(themes, subthemes)
    votes: dict[str, dict[str, int]] = {}
    for name, tickers in subthemes.items():
        th = parent.get(name)
        for t in set(tickers):
            if th and t in sets[th]:
                votes.setdefault(t, {})[th] = votes.setdefault(t, {}).get(th, 0) + 1
    home: dict[str, set[str]] = {}
    for t, n in count.items():
        if n <= max_shared:
            continue
        v = votes.get(t, {})
        ranked = sorted((th for th in v if v[th] > 0), key=lambda th: (-v[th], len(sets[th]), th))
        home[t] = set(ranked[:home_n])
    return {k: [t for t in v if count[t] <= max_shared or k in home.get(t, ())] for k, v in themes.items()}


def load_subthemes(path: Path = THEME_SUBTHEMES_JSON) -> dict[str, list[str]] | None:
    """The sub-theme lists ({label: tickers}), or None when the file is missing/unreadable."""
    try:
        return json.loads(path.read_text())["subthemes"]
    except Exception:  # noqa: BLE001 — missing file → old drop rule, with a warning
        print("::warning::theme_breadth: no sub-theme file; stocks in 4+ themes dropped")
        return None


# ── Finviz fetching (I/O) ───────────────────────────────────────────────────
class PageFetcher:
    """Plain HTTP first; on a block, switch to headless Chromium for the rest of the run."""

    def __init__(self):
        self._pw = self._browser = self._page = None
        self.mode = "http"
        self.caps: dict[str, float] = {}   # Yahoo symbol → $M, from every screener page this run loaded
        self.industries: dict[str, str] = {}   # Yahoo symbol → Finviz industry, same pages (NARROW-NET-ZONE: the 40-a-basket cap)

    def get(self, url: str) -> str:
        page = self._get(url)
        try:
            rows = parse_screener_rows(page)
            self.caps.update({yahoo_symbol(r["ticker"]): r["market_cap_m"] for r in rows if r["market_cap_m"]})
            self.industries.update({yahoo_symbol(r["ticker"]): r["industry"] for r in rows if r.get("industry")})
        except Exception as e:  # noqa: BLE001 — caps are a side read, never worth a failed page
            print(f"[warn] market caps not read from a page: {e!r}")
        return page

    def _get(self, url: str) -> str:
        if self.mode == "blocked":
            raise RuntimeError("Finviz unreachable this run")
        if self.mode == "http":
            err = None
            for attempt in range(len(FINVIZ_429_BACKOFF_S) + 1):
                try:
                    req = urllib.request.Request(url, headers=UA)
                    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as r:
                        page = r.read().decode("utf-8", "ignore")
                    if '"key":"industry"' in page:
                        return page
                    err = "no screener content (likely a bot challenge)"
                    break
                except urllib.error.HTTPError as e:
                    err = e
                    if e.code != 429 or attempt == len(FINVIZ_429_BACKOFF_S):
                        break
                    print(f"[info] Finviz 429, waiting {FINVIZ_429_BACKOFF_S[attempt]}s")
                    time.sleep(FINVIZ_429_BACKOFF_S[attempt])
                except Exception as e:  # noqa: BLE001 — network error → browser
                    err = e
                    break
            if isinstance(err, urllib.error.HTTPError) and err.code == 429:
                # Rate limit, not a bot wall: a browser would be limited too. Stop here.
                self.mode = "blocked"
                raise RuntimeError(f"Finviz rate limit persisted ({err})")
            print(f"[info] plain HTTP to Finviz failed ({err}); switching to headless Chromium")
            self.mode = "browser"
        try:
            return self._browser_get(url)
        except Exception:
            if self._page is None:  # the browser never started: give up for this run
                self.mode = "blocked"
            raise

    def _browser_get(self, url: str) -> str:
        if self._page is None:
            from playwright.sync_api import sync_playwright  # lazy: optional dependency
            self._pw = sync_playwright().start()
            try:
                self._browser = self._pw.chromium.launch(headless=True)
                self._page = self._browser.new_context(ignore_https_errors=True).new_page()
            except Exception:
                self._pw.stop()
                self._pw = None
                raise
        self._page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        return self._page.content()

    def close(self):
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()


def fetch_members(get, delay_s=FINVIZ_DELAY_S, sleep=time.sleep) -> tuple[dict, list[str]]:
    """Fetch every industry's members. Returns ({label: [tickers]}, [failed labels])."""
    options = parse_industry_options(get(SCREENER_URL.format(value="semiconductors", offset=1)))
    if not options:
        raise RuntimeError("no industry filter options found on the screener page")
    out, failed = {}, []
    for value, label in options:
        rows = []
        try:
            for offset in range(1, MEMBER_TOP_N + 1, SCREENER_PAGE_SIZE):
                sleep(delay_s)
                page_rows = parse_screener_rows(get(SCREENER_URL.format(value=value, offset=offset)))
                rows += page_rows
                # Sorted by cap: stop once a page is short or dips under the cap floor.
                if (len(page_rows) < SCREENER_PAGE_SIZE
                        or any((r["market_cap_m"] or 0) < MEMBER_MIN_CAP_M for r in page_rows)):
                    break
        except Exception as e:  # noqa: BLE001
            print(f"[warn] {label}: {str(e).splitlines()[0]}")
            failed.append(label)
            if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
                break  # blocked: don't hammer the rest
            continue
        out[label] = select_members(rows)
    return out, failed


def fetch_theme_lists(get, delay_s=FINVIZ_DELAY_S, sleep=time.sleep) -> tuple[dict, list[str]]:
    """Fetch every Finviz theme's full ticker list. Returns ({label: [tickers]}, [failed labels])."""
    options = parse_theme_options(get(THEME_SCREENER_URL.format(value="cybersecurity", offset=1)))
    if not options:
        raise RuntimeError("no theme filter options found on the screener page")
    out, failed = {}, []
    for value, label in options:
        tickers: list[str] = []
        try:
            for page_no in range(THEME_MAX_PAGES):
                sleep(delay_s)
                page = get(THEME_SCREENER_URL.format(value=value, offset=1 + page_no * SCREENER_PAGE_SIZE))
                if '"rows":[' not in page:  # challenge/error page: a failure, not an empty theme
                    raise RuntimeError("no screener rows on the page")
                rows = parse_screener_rows(page)
                new = [r["ticker"] for r in rows if r["ticker"] not in tickers]
                tickers += new
                if len(rows) < SCREENER_PAGE_SIZE or not new:
                    break
        except Exception as e:  # noqa: BLE001
            print(f"[warn] theme {label}: {str(e).splitlines()[0]}")
            failed.append(label)
            if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
                break
            continue
        out[label] = tickers
    return out, failed


def subthemes_due(options: list[tuple[str, str]], current: dict | None, today: date,
                  max_age_days=SUBTHEME_MAX_AGE_DAYS) -> list[tuple[str, str]]:
    """PURE. The sub-theme options to refresh now: lists never fetched first, then the oldest,
    skipping any refreshed within max_age_days. `current` = theme_subthemes.json (its `dates`
    map, label → YYYY-MM-DD; a file without one counts every list as dated `fetched`)."""
    current = current or {}
    have = current.get("subthemes") or {}
    dates = current.get("dates") or {}
    base = current.get("fetched")
    cutoff = (today - timedelta(days=max_age_days)).isoformat()
    due = []
    for value, label in options:
        d = dates.get(label) or (base if label in have else None)
        if d is None or d <= cutoff:
            due.append(((d or ""), label, value))
    due.sort()
    return [(value, label) for _, label, value in due]


def merge_subthemes(current: dict | None, fetched: dict[str, list[str]], options: list[tuple[str, str]],
                    today: date, source: str) -> dict:
    """PURE. The new theme_subthemes.json: the fetched lists replace their old ones (dated today),
    lists not fetched this run keep their old content and date, and labels Finviz no longer
    offers are dropped (only when `options` came back non-empty)."""
    current = current or {}
    old = dict(current.get("subthemes") or {})
    dates = dict(current.get("dates") or {})
    base = current.get("fetched")
    for label in old:
        dates.setdefault(label, base)
    for label, tickers in fetched.items():
        if not tickers and old.get(label):
            continue  # an empty answer for a list that had names is not trusted; it stays due
        old[label] = list(tickers)
        dates[label] = today.isoformat()
    if options:
        offered = {label for _, label in options}
        old = {k: v for k, v in old.items() if k in offered}
        dates = {k: v for k, v in dates.items() if k in offered}
    known = [d for d in dates.values() if d]
    return {"fetched": min(known) if known else today.isoformat(),
            "note": "THEME-HOME: read by scripts/theme_breadth.theme_baskets to pick a widely shared "
                    "stock's home themes. Refreshed a slice per daily run (refresh_subthemes); "
                    "`dates` = when each list was fetched, `fetched` = the oldest.",
            "source": source, "dates": dict(sorted(dates.items())),
            "subthemes": dict(sorted(old.items()))}


def fetch_subtheme_lists(get, todo: list[tuple[str, str]], budget=SUBTHEME_REQUESTS_PER_RUN,
                         delay_s=FINVIZ_DELAY_S, sleep=time.sleep) -> tuple[dict, list[str]]:
    """Fetch sub-theme lists in `todo` order until `budget` pages are spent. A list is kept only
    when all its pages loaded. Returns ({label: [tickers]}, [failed labels])."""
    out, failed, used = {}, [], 0
    for value, label in todo:
        if used >= budget:
            break
        tickers: list[str] = []
        complete = False
        try:
            for page_no in range(SUBTHEME_MAX_PAGES):
                sleep(delay_s)
                used += 1
                page = get(SUBTHEME_SCREENER_URL.format(value=value, offset=1 + page_no * SCREENER_PAGE_SIZE))
                # A challenge or error page has no rows table: a failure, never an empty list
                # (the browser fallback returns whatever page it gets).
                if '"rows":[' not in page:
                    raise RuntimeError("no screener rows on the page")
                rows = parse_screener_rows(page)
                new = [r["ticker"] for r in rows if r["ticker"] not in tickers]
                tickers += new
                if len(rows) < SCREENER_PAGE_SIZE or not new:
                    complete = True
                    break
                if used >= budget:
                    break  # cut by the budget: leave this list due for the next run
        except Exception as e:  # noqa: BLE001
            print(f"[warn] sub-theme {label}: {str(e).splitlines()[0]}")
            failed.append(label)
            if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
                break
            continue
        if complete:
            out[label] = tickers
    return out, failed


# ── Prices (pure parsing) ───────────────────────────────────────────────────
def _et_dates(timestamps) -> pd.DatetimeIndex:
    ts = pd.to_datetime(pd.Series(timestamps, dtype="int64"), unit="s", utc=True)
    return pd.DatetimeIndex(ts.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize())


def _series(timestamps, closes) -> pd.Series | None:
    if not timestamps or not closes or len(timestamps) != len(closes):
        return None
    s = pd.Series([np.nan if c is None else float(c) for c in closes], index=_et_dates(timestamps))
    s = s[~s.index.duplicated(keep="last")].dropna()
    return s if len(s) else None


def spark_closes_filled(d: dict) -> list | None:
    """The spark close list with a null FINAL close filled from `fulldayPrice` (BREADTH-NULL-LAST).

    Yahoo leaves the last daily bar's close null for some names for hours after the close (the
    same gap LAST-CLOSE-PY fixed for chart payloads). `_series` drops nulls, so those names fell
    out of that session's count: on 2026-12-17 a later run priced 1,326 of 1,850 industry names
    and Participation hid every industry below Min stocks. Only the last bar is filled, only when
    `fulldayPrice` is a positive number. NOTE: `fulldayPrice` is Yahoo's latest price and can
    include after-hours trade (MSFT 440.75 vs close 439.20 seen 2026-12-18), so a filled close
    can be off by a few tenths of a percent; the next daily run rewrites the last
    `WRITE_SESSIONS`, and the % above 21EMA rarely moves on that gap.
    """
    closes = d.get("close")
    if not closes or closes[-1] is not None:
        return closes
    fill = d.get("fulldayPrice")
    if isinstance(fill, (int, float)) and fill > 0:
        return list(closes[:-1]) + [float(fill)]
    return closes


def closes_from_spark(payload: dict) -> dict[str, pd.Series]:
    """Spark payload → {symbol: close series indexed by ET session date}."""
    out = {}
    for sym, d in (payload or {}).items():
        if isinstance(d, dict):
            s = _series(d.get("timestamp"), spark_closes_filled(d))
            if s is not None:
                out[sym] = s
    return out


def closes_from_chart(payload: dict) -> pd.Series | None:
    """v8 chart payload (as cached by the research) → close series, or None."""
    try:
        res = payload["chart"]["result"][0]
        return _series(res.get("timestamp"), res["indicators"]["quote"][0].get("close"))
    except (KeyError, IndexError, TypeError):
        return None


def drop_unsettled(closes: pd.DataFrame, now_et: datetime) -> pd.DataFrame:
    """Drop today's bar when it is still an intraday partial (before SETTLED_ET)."""
    today = pd.Timestamp(now_et.date())
    if (now_et.hour, now_et.minute) < SETTLED_ET and today in closes.index:
        return closes.drop(index=today)
    return closes


# ── Prices (I/O) ────────────────────────────────────────────────────────────
def _get_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_closes(symbols: list[str], rng: str, get_json=_get_json, delay_s=SPARK_DELAY_S,
                 sleep=time.sleep) -> dict[str, pd.Series]:
    out = {}
    for i in range(0, len(symbols), SPARK_BATCH):
        batch = symbols[i:i + SPARK_BATCH]
        for attempt in range(3):
            try:
                out.update(closes_from_spark(get_json(SPARK_URL.format(syms=",".join(batch), rng=rng))))
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"[warn] spark batch {batch[0]}..: {e}")
                sleep(2 * (attempt + 1))
        sleep(delay_s)
    return out


def load_bars_cache(cache_dir: Path, symbols: list[str], before: pd.Timestamp) -> dict[str, pd.Series]:
    """Research cache ({SYM}.json v8 chart payloads) → closes dated before `before`."""
    out = {}
    for sym in symbols:
        p = cache_dir / f"{sym}.json"
        if p.exists():
            try:
                s = closes_from_chart(json.loads(p.read_text()))
            except ValueError:
                s = None
            if s is not None:
                s = s[s.index < before]
                if len(s):
                    out[sym] = s
    return out


# ── Breadth (pure) ──────────────────────────────────────────────────────────
def basket_breadth(C: pd.DataFrame) -> pd.DataFrame:
    """C: sessions × tickers closes → DataFrame[b10, b21, n] per session.

    A name counts toward a line only once that line's average exists for it (10 closes for
    the SMA, 21 for the EMA); a session with no valid name is NaN.
    """
    # SMA over each name's own closes: a missing bar (halt, Yahoo gap) skips that one day only.
    # A rolling window over the shared date index would make the SMA NaN for the next 10
    # sessions and drop the name from the 10SMA count (THEME-BREADTH-SMA-GAP: 23% of
    # basket-days were off, 3.6% by 5+ points). The EMA already skips NaN the same way.
    sma = pd.DataFrame({c: C[c].dropna().rolling(SMA_WINDOW, min_periods=SMA_WINDOW).mean()
                        for c in C.columns}, index=C.index, columns=C.columns)
    ema = C.ewm(span=EMA_SPAN, adjust=False, min_periods=EMA_SPAN).mean()
    v10 = sma.notna() & C.notna()
    v21 = ema.notna() & C.notna()
    n10, n21 = v10.sum(axis=1), v21.sum(axis=1)
    b10 = ((C > sma) & v10).sum(axis=1) / n10.replace(0, np.nan) * 100
    b21 = ((C > ema) & v21).sum(axis=1) / n21.replace(0, np.nan) * 100
    return pd.DataFrame({"b10": b10, "b21": b21, "n": n21})


def breadth_rows(members: dict[str, list[str]], closes: pd.DataFrame, dates=None,
                 min_names=MIN_NAMES, basket_type=BASKET_TYPE_INDUSTRY) -> list[dict]:
    """Long rows for breadth.csv for the given session dates (default: all after warmup)."""
    if closes.empty:
        return []
    if dates is None:
        dates = closes.index[EMA_WARMUP_BARS:]
    dates = pd.DatetimeIndex(dates)
    rows = []
    for basket, tickers in sorted(members.items()):
        cols = [yahoo_symbol(t) for t in tickers if yahoo_symbol(t) in closes.columns]
        if len(cols) < min_names:
            continue
        b = basket_breadth(closes[cols]).reindex(dates)
        for d, r in b.iterrows():
            if pd.isna(r.b21) or pd.isna(r.b10) or r.n < min_names:
                continue
            rows.append({"date": d.strftime("%Y-%m-%d"), "basket_type": basket_type,
                         "basket": basket, "pct_above_10sma": round(float(r.b10), 1),
                         "pct_above_21ema": round(float(r.b21), 1), "n": int(r.n)})
    return rows


def read_breadth(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame(columns=BREADTH_COLUMNS)
    return pd.read_csv(path, dtype={"date": str, "basket_type": str, "basket": str})


def written_today(members: dict | None, today: date) -> bool:
    """PURE. True when a member file was fetched today. A blocked refresh hands back the old
    file (older `fetched`), so keep_fuller_rows must stay on for that basket type."""
    return bool(members) and members.get("fetched") == today.isoformat()


def keep_fuller_rows(old: pd.DataFrame, new_rows: list[dict],
                     share=BREADTH_KEEP_N_SHARE, skip_types=()) -> tuple[list[dict], int]:
    """Drop new rows that would replace a stored row priced on far fewer names (BREADTH-NULL-LAST).

    A rewrite of a session already in breadth.csv is kept only when its `n` is at least `share`
    × the stored `n`; otherwise the stored row stays. New sessions always write. Rows of a
    `basket_type` in `skip_types` always write: the member list changed this run, so a smaller n
    is real (a basket that lost names), not a thin read. Returns the kept rows and how many were
    dropped.
    """
    if len(old) == 0 or not new_rows:
        return list(new_rows), 0
    stored = {(r.date, r.basket_type, r.basket): r.n for r in old.itertuples(index=False)}
    kept, dropped = [], 0
    for r in new_rows:
        prev = stored.get((r["date"], r["basket_type"], r["basket"]))
        if (r["basket_type"] not in skip_types and prev is not None and pd.notna(prev)
                and r["n"] < share * float(prev)):
            dropped += 1
            continue
        kept.append(r)
    return kept, dropped


def upsert_breadth(path: Path, new_rows: list[dict]) -> pd.DataFrame:
    """Last-write-wins on (date, basket_type, basket); file sorted by date, type, basket."""
    old = read_breadth(path)
    new = pd.DataFrame(new_rows, columns=BREADTH_COLUMNS)
    if len(old) == 0:
        df = new
    elif len(new) == 0:
        df = old
    else:
        df = pd.concat([old, new], ignore_index=True)
    key = ["date", "basket_type", "basket"]
    df = df.drop_duplicates(subset=key, keep="last").sort_values(key).reset_index(drop=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    df[BREADTH_COLUMNS].to_csv(path, index=False, quoting=csv.QUOTE_MINIMAL)
    return df


def recent_payload(df: pd.DataFrame, sessions=RECENT_SESSIONS, generated_at: str | None = None,
                   basket_type=BASKET_TYPE_INDUSTRY, members: dict[str, list[str]] | None = None) -> dict:
    """Wide, compact view of the last `sessions` dates for the PWA.

    Per basket: `n` = names measured on its last session, `nn` = names measured per session
    (BREADTH-NULL-LAST: the PWA's Min stocks filter reads the steady size, so one thin
    session can't hide a group), `b10`/`b21`, and with `members` the counted tickers `m`
    (THEME-HOME: which themes count a stock, for Lookup).
    """
    df = df[df.basket_type == basket_type]
    dates = sorted(df.date.unique())[-sessions:]
    df = df[df.date.isin(dates)]
    idx = {d: i for i, d in enumerate(dates)}
    baskets = {}
    for name, g in df.groupby("basket"):
        b10 = [None] * len(dates)
        b21 = [None] * len(dates)
        nn = [None] * len(dates)
        for d, x10, x21, n in zip(g.date, g.pct_above_10sma, g.pct_above_21ema, g.n):
            b10[idx[d]] = None if pd.isna(x10) else float(x10)
            b21[idx[d]] = None if pd.isna(x21) else float(x21)
            nn[idx[d]] = None if pd.isna(n) else int(n)
        last = g.sort_values("date").iloc[-1]
        baskets[name] = {"n": int(last.n), "nn": nn, "b10": b10, "b21": b21}
        if members is not None and name in members:
            baskets[name]["m"] = list(members[name])
    return {"schema": 1, "generated_at": generated_at, "basket_type": basket_type,
            "dates": list(dates), "baskets": baskets}


# ── Driver ──────────────────────────────────────────────────────────────────
def _now_et() -> datetime:
    import zoneinfo
    return datetime.now(zoneinfo.ZoneInfo("America/New_York")).replace(tzinfo=None)


def cap_session(now_et: datetime) -> str | None:
    """PURE. The day a Finviz cap read now belongs to: today from SETTLED_ET on, else the day before
    (the reader uses the last close on or before it, so weekends and holidays need no handling). None on a weekday from
    the open to SETTLED_ET: that cap holds part of today's move, which no close matches."""
    d = now_et.date()
    if d.weekday() < 5 and (9, 30) <= (now_et.hour, now_et.minute) < SETTLED_ET:
        return None
    return (d if (now_et.hour, now_et.minute) >= SETTLED_ET else d - timedelta(days=1)).isoformat()


def save_caps(seen: dict[str, float], now_et: datetime, path: Path | None = None, industries: dict[str, str] | None = None) -> int:
    """Merge the caps seen this run into MARKET_CAPS_JSON; stocks not seen keep their older number and date. Never fatal.
    industries: Finviz industry per symbol from the same pages, merged into the file's `industry` key the same way (NARROW-NET-ZONE:
    industry_members.json keeps 40 names an industry, the narrow-the-net rules count every $1B+ name)."""
    path = path or MARKET_CAPS_JSON
    if not seen or cap_session(now_et) is None:
        return 0
    try:
        old = json.loads(path.read_text()) if path.exists() else {}
        caps, ind = old.get("caps") or {}, old.get("industry") or {}
        day = cap_session(now_et)
        caps.update({t: [round(v), day] for t, v in seen.items()})
        ind.update(industries or {})
        out = {"source": "Finviz screener, $M, as of each date", "caps": dict(sorted(caps.items()))}
        if ind:
            out["industry"] = dict(sorted(ind.items()))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::theme_breadth: market caps not saved: {e!r}")
        return 0
    print(f"market caps: {len(seen)} read, {len(caps)} stored")
    return len(seen)


def refresh_members(path: Path, today: date) -> dict | None:
    """Fetch fresh members; on a block keep the old file. Returns the members dict in use."""
    old = json.loads(path.read_text()) if path.exists() else None
    fetcher = PageFetcher()
    try:
        inds, failed = fetch_members(fetcher.get)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::theme_breadth: Finviz member refresh failed ({e}); keeping the old member file")
        return old
    finally:
        fetcher.close()
        save_caps(fetcher.caps, _now_et(), industries=getattr(fetcher, "industries", None))
    if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
        print(f"::warning::theme_breadth: {len(failed)} industries failed to load; keeping the old member file")
        return old
    if old and failed:  # keep last week's list for an industry that failed this time
        for label in failed:
            if label in old.get("industries", {}):
                inds[label] = old["industries"][label]
    members = {"fetched": today.isoformat(), "source": SCREENER_URL.split("&r=")[0],
               "rule": {"min_cap_m": MEMBER_MIN_CAP_M, "top_n": MEMBER_TOP_N},
               "fetch_mode": fetcher.mode, "industries": dict(sorted(inds.items()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(members, indent=1) + "\n")
    print(f"members: {len(inds)} industries via {fetcher.mode}, "
          f"{sum(len(v) for v in inds.values())} slots, {len(failed)} failed")
    return members


def refresh_theme_members(path: Path, today: date) -> dict | None:
    """Fetch fresh raw theme lists; on a block keep the old file. Returns the dict in use."""
    old = json.loads(path.read_text()) if path.exists() else None
    fetcher = PageFetcher()
    try:
        themes, failed = fetch_theme_lists(fetcher.get)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::theme_breadth: Finviz theme refresh failed ({e}); keeping the old theme file")
        return old
    finally:
        fetcher.close()
        save_caps(fetcher.caps, _now_et(), industries=getattr(fetcher, "industries", None))
    if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
        print(f"::warning::theme_breadth: {len(failed)} themes failed to load; keeping the old theme file")
        return old
    if old and failed:
        for label in failed:
            if label in old.get("themes", {}):
                themes[label] = old["themes"][label]
    members = {"fetched": today.isoformat(), "source": THEME_SCREENER_URL.split("&r=")[0],
               "rule": "raw lists; a name in more than THEME_MAX_SHARED themes is counted only in its THEME_HOME_N home themes at compute time",
               "fetch_mode": fetcher.mode, "themes": dict(sorted(themes.items()))}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(members, indent=1) + "\n")
    print(f"theme members: {len(themes)} themes via {fetcher.mode}, {len(failed)} failed")
    return members


def refresh_subthemes(path: Path, today: date, budget=SUBTHEME_REQUESTS_PER_RUN) -> dict | None:
    """Refresh the oldest due sub-theme lists (THEME-HOME-REFRESH). On a block or too many
    failures keep the old file. Returns the dict in use."""
    old = json.loads(path.read_text()) if path.exists() else None
    fetcher = PageFetcher()
    try:
        options = parse_filter_options(fetcher.get(SCREENER_FILTERS_URL), "subtheme")
        if not options:
            print("::warning::theme_breadth: no sub-theme filter options found; keeping the old sub-theme file")
            return old
        todo = subthemes_due(options, old, today)
        if not todo:
            return old
        fetched, failed = fetch_subtheme_lists(fetcher.get, todo, budget=max(0, budget - 1))
    except Exception as e:  # noqa: BLE001
        print(f"::warning::theme_breadth: sub-theme refresh failed ({e}); keeping the old sub-theme file")
        return old
    finally:
        fetcher.close()
        save_caps(fetcher.caps, _now_et(), industries=getattr(fetcher, "industries", None))
    if len(failed) > FINVIZ_MAX_FAILED_INDUSTRIES:
        print(f"::warning::theme_breadth: {len(failed)} sub-themes failed to load; keeping the old sub-theme file")
        return old
    new = merge_subthemes(old, fetched, options, today, SUBTHEME_SCREENER_URL.split("&r=")[0])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(new, indent=1) + "\n")
    print(f"sub-themes: {len(fetched)} refreshed via {fetcher.mode}, {len(failed)} failed, "
          f"{len(todo) - len(fetched) - len(failed)} still due, oldest list {new['fetched']}")
    return new


def _load_json(path: Path):
    return json.loads(path.read_text()) if path.exists() else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh-members", action="store_true", help="refetch members even if fresh")
    ap.add_argument("--backfill", action="store_true", help=f"pull {SPARK_RANGE_BACKFILL} and write every session")
    ap.add_argument("--bars-cache", type=Path, help="dir of cached v8 chart JSONs ({SYM}.json) to reuse in --backfill")
    ap.add_argument("--cache-before", default=None, help="use cached bars only before this date (YYYY-MM-DD)")
    ap.add_argument("--types", default=f"{BASKET_TYPE_INDUSTRY},{BASKET_TYPE_THEME}",
                    help="comma-separated basket types to compute and write (industry, theme)")
    ap.add_argument("--dry-run", action="store_true", help="compute and print, write nothing")
    args = ap.parse_args(argv)
    types = [t.strip() for t in args.types.split(",") if t.strip()]

    now = _now_et()
    refreshed_industries = False
    refreshed_types: set[str] = set()   # member file rewritten this run → keep_fuller_rows skips it
    baskets: dict[str, dict[str, list[str]]] = {}
    if BASKET_TYPE_INDUSTRY in types:
        members = _load_json(MEMBERS_JSON)
        if (args.refresh_members or members_stale(members, now.date())) and not args.dry_run:
            members = refresh_members(MEMBERS_JSON, now.date())
            refreshed_industries = True
            if written_today(members, now.date()):  # a blocked refresh returns the old file
                refreshed_types.add(BASKET_TYPE_INDUSTRY)
        if members and members.get("industries"):
            baskets[BASKET_TYPE_INDUSTRY] = members["industries"]
        else:
            print("::warning::theme_breadth: no industry member file; industries skipped")
    if BASKET_TYPE_THEME in types:
        theme_members = _load_json(THEME_MEMBERS_JSON)
        fresh_enough = theme_members and not members_stale(
            {"fetched": theme_members.get("fetched"), "industries": theme_members.get("themes")}, now.date())
        # One member refresh per run at most (~160 industry + ~110 theme pages on one day drew
        # HTTP 429 from Finviz): if industries just refreshed, themes wait for the next run.
        refreshed_themes = False
        if (args.refresh_members or (not fresh_enough and not refreshed_industries)) and not args.dry_run:
            theme_members = refresh_theme_members(THEME_MEMBERS_JSON, now.date())
            refreshed_themes = True
            if written_today(theme_members, now.date()):
                refreshed_types.add(BASKET_TYPE_THEME)
        # THEME-HOME-REFRESH: a slice of the sub-theme lists, only on a run that fetched no
        # member file (same one-refresh-per-run rule as above).
        if not args.dry_run and not refreshed_industries and not refreshed_themes:
            refresh_subthemes(THEME_SUBTHEMES_JSON, now.date())
        if theme_members and theme_members.get("themes"):
            baskets[BASKET_TYPE_THEME] = theme_baskets(theme_members["themes"], load_subthemes())
        else:
            print("::warning::theme_breadth: no theme member file; themes skipped")
    if not baskets:
        print("::warning::theme_breadth: no member files; nothing to do")
        return 0
    symbols = sorted({yahoo_symbol(t) for b in baskets.values() for v in b.values() for t in v})

    series = {}
    if args.backfill and args.bars_cache:
        before = pd.Timestamp(args.cache_before or now.date().isoformat())
        series.update(load_bars_cache(args.bars_cache, symbols, before))
        print(f"cache: {len(series)} of {len(symbols)} symbols")
    if args.backfill:
        # Cached symbols only need recent bars; the rest need the full backfill range.
        uncached = [x for x in symbols if x not in series]
        fresh = fetch_closes(uncached, SPARK_RANGE_BACKFILL)
        fresh.update(fetch_closes([x for x in symbols if x in series], SPARK_RANGE_DAILY))
    else:
        fresh = fetch_closes(symbols, SPARK_RANGE_DAILY)
    for sym, s in fresh.items():  # fresh bars win on overlap with the cache
        series[sym] = s if sym not in series else s.combine_first(series[sym])
    missing = len(symbols) - len(series)
    print(f"prices: {len(series)} of {len(symbols)} symbols ({missing} missing)")
    if len(series) < 0.5 * len(symbols):
        print("::warning::theme_breadth: Yahoo returned under half the symbols; not writing")
        return 0
    closes = drop_unsettled(pd.DataFrame(series).sort_index(), now)

    dates = None if args.backfill else closes.index[-WRITE_SESSIONS:]
    rows = []
    for btype, members_of in baskets.items():
        r = breadth_rows(members_of, closes, dates, basket_type=btype)
        print(f"{btype} rows: {len(r)} across {len({x['date'] for x in r})} sessions, "
              f"{len({x['basket'] for x in r})} baskets")
        rows += r
    if args.dry_run:
        for r in rows[-5:]:
            print(r)
        return 0
    # A deliberate backfill (e.g. a basket rule change) rewrites history on purpose.
    rows, dropped = (rows, 0) if args.backfill else keep_fuller_rows(
        read_breadth(BREADTH_CSV), rows, skip_types=refreshed_types)
    if dropped:
        print(f"::warning::theme_breadth: kept the stored row for {dropped} basket-sessions "
              f"(new read priced under {BREADTH_KEEP_N_SHARE:.0%} of their names)")
    df = upsert_breadth(BREADTH_CSV, rows)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for btype, path in ((BASKET_TYPE_INDUSTRY, RECENT_JSON), (BASKET_TYPE_THEME, RECENT_THEME_JSON)):
        if btype in baskets:
            payload = recent_payload(df, generated_at=stamp, basket_type=btype,
                                     members=baskets[btype] if btype == BASKET_TYPE_THEME else None)
            path.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    print(f"breadth.csv: {len(df)} rows; latest {df.date.max() if len(df) else '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
