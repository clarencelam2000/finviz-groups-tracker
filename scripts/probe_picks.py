"""
probe_picks.py — ONE-SHOT Phase-1 validation probe for the stock-picks pipeline.

Run this via GitHub Actions (probe_picks.yml) on an Azure IP to:
  1. Confirm all 84 columns return populated on a headless/anonymous client.
  2. Count pages and rows for Semiconductors under the VP-supplied wide-net filters.
  3. Extrapolate to the ~20-group daily cap and report the projected fetch budget.
  4. Emit a golden-header fixture to tests/fixtures/probe_header_84col.txt.

NEVER run this from the cloud (Google Cloud IPs get cf-mitigated: challenge).
Must run on GitHub Actions (Azure IPs pass Cloudflare).

Usage:
  python scripts/probe_picks.py [--group INDUSTRY_NAME]
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

from bs4 import BeautifulSoup

# Matches the `t=SYMBOL` query param on a Finviz quote/screener link
# (`quote.ashx?t=HSBC`, `screener.ashx?...&t=HSBC`). Used by _extract_ticker
# (issue #252) to find the real ticker anchor among decorative markup.
_QUOTE_T_RE = re.compile(r"[?&]t=([A-Za-z0-9.\-]+)", re.IGNORECASE)


def _extract_ticker(cell) -> str:
    """Extract the ticker symbol from a Finviz screener Ticker <td>.

    Robust to decorative markup (a single-letter avatar placeholder that is
    itself an <a> and precedes the real ticker link — the 2026-07-16
    corruption, issue #252). Strategy, most-reliable first:
      1. The canonical quote link's `t=` query param (`quote.ashx?t=SYMBOL`) —
         works whether the avatar is a <span> or an <a>, since only the real
         ticker anchor carries a `t=` param.
      2. Fall back to the anchor text of the last <a> (avatars precede the
         ticker link).
      3. Fall back to the whole cell text.
    """
    for a in cell.find_all("a"):
        href = a.get("href") or ""
        m = _QUOTE_T_RE.search(href)
        if m:
            return m.group(1).strip()
    anchors = cell.find_all("a")
    if anchors:
        return anchors[-1].get_text(strip=True)
    return cell.get_text(strip=True)


# ---------------------------------------------------------------------------
# Config — document all constants per house rules
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
PICKS_DIR = DATA_DIR / "picks"
CONFIG_PATH = PICKS_DIR / "screener_config.json"
SLUGS_PATH = PICKS_DIR / "finviz_industry_slugs.csv"

# Fixture file committed after a successful probe run — used as golden header
GOLDEN_HEADER_PATH = BASE_DIR / "tests" / "fixtures" / "probe_header_84col.txt"

# Groups whose size exercises multi-page pagination; used as the probe target
DEFAULT_PROBE_GROUP = "Semiconductors"

# Polite inter-page delay in seconds (prevent rate-limit hammering)
# Set PROBE_PAGE_DELAY=0 in env to skip delays during debugging.
PAGE_DELAY_S = float(__import__("os").environ.get("PROBE_PAGE_DELAY", "2"))

# How many rows Finviz returns per screener page
PAGE_SIZE = 20

# Expected column count from screener_config.json.
# The exact label names are provisional until the probe run writes the golden header —
# Finviz may abbreviate (e.g. "EPS Q/Q" vs "EPS growth qtr over qtr"). Only position 0
# (c=1 = Ticker) is safe to assert by name independent of Elite gating or label drift.
EXPECTED_COL_COUNT = 84
EXPECTED_COL_0 = "Ticker"

# Scraped header label -> canonical screener_config.json/golden-header label.
# Finviz renamed these two on 2026-08-07 (appended " %"); picks.csv's on-disk
# schema keeps the pre-rename names ("Change", "Change from Open") since
# write_picks() fully rewrites the file each run keyed by the *current* config
# labels (extrasaction="ignore") — renaming the canonical label instead of
# aliasing it here would blank every historical row's value for that column on
# the next write (see scripts/CLAUDE.md § Header-drift guard). Mirrors the
# same alias pattern used for collect.py's HEADER_MAP/BENCH_LABEL_MAP.
HEADER_LABEL_ALIASES = {
    "Change %": "Change",
    "Change from Open %": "Change from Open",
}

SCREENER_BASE = "https://finviz.com/screener.ashx"

# CSS selector for the screener results table. Verified against live Finviz
# (v=151 custom view). Must be waited-for before reading page.content() — see
# _scrape_group. If Finviz renames this class the probe will time out and
# _dump_diagnostics will print the page title/snippet to identify the new class.
SCREENER_TABLE_SELECTOR = "table.screener_table"

# Selector the scrapers WAIT on before reading page.content(). Matches either the
# legacy results table or a row of the redesigned grid (issue: 2026-10 Finviz
# screener redesign — `/screener.ashx` now redirects to `/screener/stocks`, the
# <table> is gone, and rows render as `div.fv-table_row` in a virtualized canvas
# grid). Parsing does NOT use the grid DOM (only ~22 of 84 cells are rendered);
# _parse_table reads the server-rendered JSON in <script data-ssr-props> instead.
SCREENER_READY_SELECTOR = "table.screener_table, div.fv-table_row[data-row-key]"
# SCREENER_READY_STATE — wait for the selector to be ATTACHED, not visible (FINVIZ-GRID-WAIT,
# 2026-12-10). The grid rows are virtualized and report zero size to headless Chromium, so
# Playwright's default state="visible" never resolves: every morning / pre-close / held page
# waited the full 30 s timeout (6 pages = 3 min on the 2026-12-10 10:05 run) and then parsed
# fine anyway. Parsing reads the embedded JSON, so presence in the DOM is the real readiness
# signal. Verified live 2026-12-10: attached in 0.1 s, visible never.
SCREENER_READY_STATE = "attached"

# Where raw page HTML is dumped on a parse failure, for upload as a CI artifact.
# probe_picks.yml has an `if: failure()` upload step pointed here. Inspect these
# files to see exactly what Finviz returned when the probe can't be debugged
# from the cloud env (Cloudflare blocks Google Cloud IPs).
DEBUG_HTML_DIR = BASE_DIR / "data" / "picks" / "debug_html"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify_industry(name: str) -> str:
    """Convert an industry name to the Finviz ind_<slug> token."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _build_url(config: dict, ind_slug: str, offset: int = 1) -> str:
    """
    Build a screener URL from the wide config block.
    offset is the &r= parameter (1-based; page 2 = r=21, page 3 = r=41 ...).
    """
    wide = config["wide"]
    filters = wide["base_filters"] + [f"ind_{ind_slug}"]
    f_str = ",".join(filters)
    col_ids = ",".join(str(c["id"]) for c in wide["columns"])
    url = (
        f"{SCREENER_BASE}"
        f"?v={wide['v']}"
        f"&f={f_str}"
        f"&ft={wide['ft']}"
        f"&o={wide['sort']}"
        f"&c={col_ids}"
        f"&r={offset}"
    )
    return url



# ---------------------------------------------------------------------------
# Redesigned-screener (2026-10) JSON parsing
# ---------------------------------------------------------------------------
# The redesigned page embeds the full result page as JSON in
# <script type="application/json" data-ssr-props=...>: data.rows[i] has
# "text" (strings) and "numbers" (raw floats). To keep picks.csv / sessions /
# held quotes byte-compatible with the legacy table, each value is rendered back
# into the legacy display string under the legacy header label. Legacy formats
# were verified against stored picks.csv rows (e.g. NVDA 2026-10-09).
#
# (legacy header label, JSON key, format). Formats:
#   text  — data.rows[i].text passthrough     f2  — 2-decimal float
#   pct   — 2-decimal float + "%"             int — comma-grouped integer
#   money — input in $ millions -> "1.23B" / "187.90M"
#   count — raw units -> "4.77M" / "429.77K"  earn — ISO datetime -> "Aug 26/a"
SSR_COLUMN_MAP = [
    ("Ticker", "ticker", "text"), ("Company", "company", "text"),
    ("Industry", "industry", "text"), ("Country", "country", "text"),
    ("Market Cap", "marketCap", "money"), ("P/E", "PE", "f2"),
    ("Volume", "volume", "int"), ("Price", "price", "f2"),
    ("Change", "change", "pct"), ("Earnings", "earningsDate", "earn"),
    ("Index", "index", "text"), ("Forward P/E", "forwardPE", "f2"),
    ("PEG", "PEG", "f2"), ("P/S", "PS", "f2"), ("P/FCF", "PFCF", "f2"),
    ("EV/EBITDA", "evEbitda", "f2"), ("EV/Sales", "evSales", "f2"),
    ("ROE", "roe", "pct"), ("ROA", "roa", "pct"), ("ROIC", "roi", "pct"),
    ("LTDebt/Eq", "ltdebtEq", "f2"), ("Debt/Eq", "debtEq", "f2"),
    ("Dividend Gr. 5Y", "dividend5y", "pct"), ("EPS", "eps", "f2"),
    ("EPS next Q", "estQ1", "f2"), ("EPS This Y", "epsYoY", "pct"),
    ("EPS Next Y", "epsYoY1", "pct"), ("EPS Past 3Y", "eps3Years", "pct"),
    ("EPS Past 5Y", "eps5Years", "pct"), ("EPS Next 5Y", "estLTGrowth", "pct"),
    ("Sales Past 3Y", "sales3Years", "pct"), ("Sales Past 5Y", "sales5Years", "pct"),
    ("Sales Q/Q", "salesQoQ", "pct"), ("EPS Q/Q", "epsQoQ", "pct"),
    ("EPS YoY TTM", "epsYoYTTM", "pct"), ("Sales YoY TTM", "salesYoYTTM", "pct"),
    ("Gross M", "grossMargin", "pct"), ("Oper M", "operMargin", "pct"),
    ("Profit M", "netMargin", "pct"), ("Insider Trans", "insiderTrans", "pct"),
    ("Inst Trans", "instTrans", "pct"), ("Perf Week", "perf1w", "pct"),
    ("Perf Month", "perf4w", "pct"), ("Perf Quart", "perf13w", "pct"),
    ("Perf Half", "perf26w", "pct"), ("Perf YTD", "perfYtd", "pct"),
    ("Perf Year", "perf52w", "pct"), ("Perf 3Y", "perf3y", "pct"),
    ("ATR", "averageTrueRange", "f2"), ("Volatility M", "volatility4w", "pct"),
    ("Beta", "beta", "f2"), ("SMA20", "sma20", "pct"), ("SMA50", "sma50", "pct"),
    ("SMA200", "sma200", "pct"), ("RSI", "rsi", "f2"),
    ("Avg Volume", "averageVolume", "count"), ("Rel Volume", "relativeVolume", "f2"),
    ("Prev Close", "prevClose", "f2"), ("Open", "open", "f2"),
    ("High", "high", "f2"), ("Low", "low", "f2"), ("Recom", "recom", "f2"),
    ("Target Price", "targetPrice", "f2"), ("News Time", "newsTime", "text"),
    ("News Title", "newsTitle", "text"), ("News URL", "newsUrl", "text"),
    ("Daily Digest", "wiimDailyDigest", "text"), ("Sector", "sector", "text"),
    ("P/C", "PC", "f2"), ("Enterprise Value", "enterpriseValue", "money"),
    ("Curr R", "curRatio", "f2"), ("Quick R", "quickRatio", "f2"),
    ("Sales", "sales", "money"), ("Income", "income", "money"),
    ("Inst Own", "instOwn", "pct"), ("Perf 5Y", "perf5y", "pct"),
    ("Volatility W", "volatility1w", "pct"), ("52W High", "high52w", "pct"),
    ("52W Low", "low52w", "pct"), ("Change from Open", "changeopen", "pct"),
    ("Gap", "gap", "pct"), ("Dividend Gr. 3Y", "dividend3y", "pct"),
    ("EPS Surprise", "epsSurprise", "pct"), ("Revenue Surprise", "revenueSurprise", "pct"),
]
_SSR_LABEL_TO_SPEC = {label: (key, fmt) for label, key, fmt in SSR_COLUMN_MAP}
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _fmt_ssr_value(value, fmt: str) -> str:
    """Render one SSR JSON value in the legacy screener display format ("-" = missing)."""
    if value is None or value == "":
        return "-"
    if fmt == "text":
        return str(value)
    if fmt == "earn":
        # "2026-08-26T16:30:00" -> "Aug 26/a" (a = after close, b = before open)
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}))?", str(value))
        if not m:
            return "-"
        day = f"{_MONTHS[int(m.group(2)) - 1]} {m.group(3)}"
        if m.group(4) is None:  # date-only: session unknown, so no /b or /a suffix
            return day
        return f"{day}/{'b' if int(m.group(4)) < 12 else 'a'}"
    try:
        x = float(value)
    except (TypeError, ValueError):
        return "-"
    if x != x:  # NaN
        return "-"
    if fmt == "f2":
        return f"{x:.2f}"
    if fmt == "pct":
        return f"{x:.2f}%"
    if fmt == "int":
        return f"{int(round(x)):,}"
    if fmt == "money":  # $ millions; legacy never used "T" (NVDA = "5114.26B")
        if abs(x) >= 1000:
            return f"{x / 1000:.2f}B"
        return f"{x:.2f}M"
    if fmt == "count":  # raw units
        for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if abs(x) >= div:
                return f"{x / div:.2f}{suf}"
        return f"{x:.2f}"
    raise ValueError(f"unknown SSR format {fmt!r}")


def _parse_ssr_json(soup) -> tuple[list[str], list[dict]]:
    """Parse the redesigned screener's <script data-ssr-props> JSON → (headers, rows).

    Headers are the legacy labels (SSR_COLUMN_MAP order) so downstream code that
    keys rows by label (picks.csv columns, morning/held quote fields) is unchanged.
    Every row carries all mapped labels; the requested column set (`c=` param) is
    selected later by label exactly as with the legacy table.
    """
    for tag in soup.select("script[data-ssr-props]"):
        try:
            props = json.loads(tag.string or "")
        except ValueError:
            continue
        data = props.get("data") if isinstance(props, dict) else None
        if not isinstance(data, dict) or not isinstance(data.get("rows"), list):
            continue
        headers = [label for label, _k, _f in SSR_COLUMN_MAP]
        out = []
        for r in data["rows"]:
            text = r.get("text") or {}
            nums = r.get("numbers") or {}
            if not text.get("ticker"):
                continue
            row = {}
            for label, key, fmt in SSR_COLUMN_MAP:
                raw = text.get(key) if fmt in ("text", "earn") else nums.get(key)
                row[label] = _fmt_ssr_value(raw, fmt)
            out.append(row)
        return (headers, out) if out else ([], [])
    return [], []

def _parse_table(html: str) -> tuple[list[str], list[dict]]:
    """
    Parse Finviz screener HTML → (header_labels, rows).
    Returns ([], []) if the screener table is absent or empty.
    """
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one(SCREENER_TABLE_SELECTOR)
    if not table:
        # Redesigned screener (2026-10): no <table>; data lives in SSR JSON.
        # Returns ([], []) when that is absent too (wrong slug / 0 results / block).
        return _parse_ssr_json(soup)

    rows = table.find_all("tr")
    if not rows:
        return [], []

    # First <tr> is the header row. Finviz renders header cells as <th> (the
    # data cells below are <td>), so accept both — extracting only <td> here
    # yields an empty header, which then drops every data row via the
    # len(cells)==len(headers) guard below. This was the real cause of the
    # "0 rows / 0 cols" probe failure (collect.parse_table uses ["th","td"] too).
    headers = [c.get_text(strip=True) for c in rows[0].find_all(["th", "td"])]
    headers = [HEADER_LABEL_ALIASES.get(h, h) for h in headers]

    data_rows = []
    for tr in rows[1:]:
        cell_tags = tr.find_all(["th", "td"])
        if len(cell_tags) != len(headers):
            continue
        cells = []
        for label, tag in zip(headers, cell_tags):
            if label == "Ticker":
                # issue #252 (2026-07-16 corruption, superseding the 2026-07-15
                # incident's fix): Finviz's Ticker cell carries a decorative
                # avatar placeholder that is ITSELF an <a> and comes first, so
                # a naive tag.find("a") (first anchor) returns the avatar's
                # single-letter text instead of the real ticker ("HSBC" -> "H").
                # _extract_ticker() instead prefers the canonical quote link's
                # `t=` query param, which only the real ticker anchor carries.
                # See knowledge/investigations/picks-ticker-duplication-2026-07-15.md.
                cells.append(_extract_ticker(tag))
            else:
                cells.append(tag.get_text(strip=True))
        data_rows.append(dict(zip(headers, cells)))

    return headers, data_rows


def _save_debug_html(html: str, ind_slug: str) -> None:
    """Write the raw page HTML to DEBUG_HTML_DIR for CI-artifact inspection.

    The probe can't reach Finviz from the cloud dev env (Cloudflare blocks
    Google Cloud IPs), so when a parse fails on Azure the only way to see what
    Finviz actually returned is to capture the HTML and upload it as a workflow
    artifact. probe_picks.yml uploads this dir on failure.
    """
    try:
        DEBUG_HTML_DIR.mkdir(parents=True, exist_ok=True)
        out = DEBUG_HTML_DIR / f"page1_{ind_slug}.html"
        out.write_text(html, encoding="utf-8")
        print(f"  [diag] raw HTML ({len(html)} bytes) saved to {out}")
    except Exception as exc:
        print(f"  [diag] failed to save debug HTML: {exc}")


def _dump_diagnostics(page) -> None:
    """Print page diagnostics when the screener table can't be found.

    Distinguishes the three common failure modes — Cloudflare challenge,
    wrong/renamed selector, and a genuine 0-result page — which otherwise all
    surface identically as "no table found".
    """
    try:
        html = page.content()
        soup = BeautifulSoup(html, "html.parser")
        title = (soup.title.get_text(strip=True) if soup.title else "(no title)")
        print(f"  [diag] page title: {title!r}")
        print(f"  [diag] content length: {len(html)} bytes")
        text = soup.get_text(" ", strip=True).lower()
        for marker in ("just a moment", "checking your browser",
                       "cloudflare", "cf-mitigated", "verify you are human"):
            if marker in text:
                print(f"  [diag] Cloudflare challenge marker detected: {marker!r}")
                break
        # List a sample of <table> classes present to spot a renamed selector.
        classes = []
        for tbl in soup.find_all("table"):
            cls = tbl.get("class")
            if cls:
                classes.append(".".join(cls))
        print(f"  [diag] tables present ({len(classes)}): {classes[:10]}")
    except Exception as exc:
        print(f"  [diag] failed to gather diagnostics: {exc}")


def _scrape_group(page, config: dict, ind_slug: str) -> tuple[list[str], list[dict]]:
    """
    Paginate through all screener pages for one industry slug.
    Returns (header_labels, all_rows).
    Prints page-level diagnostics to stdout.
    """
    all_rows: list[dict] = []
    header: list[str] = []
    offset = 1
    page_num = 0

    while True:
        page_num += 1
        url = _build_url(config, ind_slug, offset=offset)
        print(f"  [page {page_num}] GET {url}")
        page.goto(url, wait_until="domcontentloaded", timeout=30_000)

        # The screener table is rendered after domcontentloaded fires, so reading
        # page.content() immediately captures HTML before the table exists. Wait
        # for the table selector to appear first — same pattern collect.py uses
        # for .groups_table. Without this wait the probe sees 0 rows / 0 cols
        # even though the URL renders fine in a real browser.
        try:
            page.wait_for_selector(SCREENER_READY_SELECTOR, state=SCREENER_READY_STATE, timeout=30_000)
        except Exception as exc:
            # Selector never appeared — dump diagnostics so the failure is
            # debuggable from CI logs (Cloudflare challenge vs. wrong selector
            # vs. 0 results all look like "no table" without this context).
            print(f"  WARNING: '{SCREENER_TABLE_SELECTOR}' not found after 30s: {exc}")
            _dump_diagnostics(page)

        html = page.content()

        hdrs, rows = _parse_table(html)

        if page_num == 1:
            if not hdrs:
                print("  WARNING: No screener table found — slug may be wrong or 0 results")
                # Parse failed even though the page loaded: dump diagnostics and
                # save the raw HTML so the actual Finviz response can be inspected
                # from the CI artifact (we can't reach Finviz from the cloud env).
                _dump_diagnostics(page)
                _save_debug_html(html, ind_slug)
                return [], []
            header = hdrs
            print(f"  [page 1] Header ({len(header)} cols): {header[:5]}...")

        if not rows:
            print(f"  [page {page_num}] 0 data rows — done paginating")
            break

        all_rows.extend(rows)
        print(f"  [page {page_num}] {len(rows)} rows (cumulative: {len(all_rows)})")

        if len(rows) < PAGE_SIZE:
            break  # last page

        offset += PAGE_SIZE
        if PAGE_DELAY_S > 0:
            time.sleep(PAGE_DELAY_S)

    return header, all_rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--group",
        default=DEFAULT_PROBE_GROUP,
        help=f"Industry name to probe (default: {DEFAULT_PROBE_GROUP!r})",
    )
    args = parser.parse_args()

    config = json.loads(CONFIG_PATH.read_text())
    expected_col_count = len(config["wide"]["columns"])  # must equal EXPECTED_COL_COUNT

    ind_slug = slugify_industry(args.group)
    print(f"\n=== Phase-1 Probe: {args.group!r} (slug: ind_{ind_slug}) ===\n")

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            ignore_https_errors=True,
        )
        page = ctx.new_page()

        header, all_rows = _scrape_group(page, config, ind_slug)
        browser.close()

    # --------------- Validation -------------------------------------------

    print(f"\n=== Results ===")
    print(f"  Group:         {args.group!r}")
    print(f"  Slug:          ind_{ind_slug}")
    print(f"  Total rows:    {len(all_rows)}")
    print(f"  Header cols:   {len(header)} (expected {expected_col_count})")

    ok = True

    # 1. Column count — must be exactly EXPECTED_COL_COUNT (84).
    # A lower count means Finviz withheld Elite-gated columns; higher is unexpected.
    if len(header) != EXPECTED_COL_COUNT:
        print(f"  FAIL: col count mismatch — got {len(header)}, expected {EXPECTED_COL_COUNT}")
        ok = False
    else:
        print(f"  PASS: col count == {EXPECTED_COL_COUNT}")

    # 2. Position-0 sanity check — c=1 is always Ticker regardless of Elite gating.
    if header:
        if header[0] != EXPECTED_COL_0:
            print(f"  FAIL: header[0] == {header[0]!r}, expected {EXPECTED_COL_0!r}")
            ok = False
        else:
            print(f"  PASS: header[0] == {EXPECTED_COL_0!r}")

    # 3. At least some rows returned
    if len(all_rows) == 0:
        print(f"  FAIL: 0 rows — wrong slug or Cloudflare block")
        ok = False
    else:
        print(f"  PASS: {len(all_rows)} rows captured")

    # 4. Full column map: position × c_id × scraped_label × config_label.
    # DRIFT means Finviz renders a different string than screener_config.json documents.
    # These are expected for abbreviated labels (e.g. "EPS Q/Q" vs long-form names) —
    # the golden header written below becomes the authoritative source after this probe.
    if header:
        col_ids = [c["id"] for c in config["wide"]["columns"]]
        config_labels = [c["label"] for c in config["wide"]["columns"]]
        print(f"\n=== Column map (pos, c_id, scraped, config) ===")
        print(f"  {'pos':>3}  {'c_id':<5}  {'':5}  {'scraped':<35}  config")
        drifted = 0
        for i, (scraped, cid, cfglabel) in enumerate(zip(header, col_ids, config_labels)):
            if scraped == cfglabel:
                status = "MATCH"
            else:
                status = "DRIFT"
                drifted += 1
            print(f"  {i:>3}  {cid:<5}  {status:<5}  {scraped!r:<35}  {cfglabel!r}")
        if drifted:
            print(f"\n  {drifted} DRIFT(s) above — update screener_config.json labels to match scraped values.")
        else:
            print(f"\n  All {len(header)} labels match config exactly.")

    # --------------- Fetch-budget projection ------------------------------

    print(f"\n=== Fetch-budget projection ===")
    if len(all_rows) > 0:
        import math
        pages_for_group = math.ceil(len(all_rows) / PAGE_SIZE)
        # ~20 groups/day; scale by the Semis ratio vs a "median" group (~40 rows / 2 pages)
        # We report the actual Semis page count and ask VP to extrapolate
        print(f"  {args.group}: {len(all_rows)} rows → {pages_for_group} page(s)")
        print(f"  Median-group estimate: ~40 rows → 2 pages")
        print(f"  20-group daily cap extrapolation (if all were Semis-sized): "
              f"{pages_for_group * 20} fetches/day")
        print(f"  20-group daily cap extrapolation (mixed, ~15 avg-sized + 5 large): "
              f"{2 * 15 + pages_for_group * 5} fetches/day")
        print(f"\n  >>> VP: please review the row count above and sign off on the "
              f"daily fetch volume before the daily job (Phase 2) turns on. <<<")

    # --------------- Golden-header fixture --------------------------------

    if header and ok:
        GOLDEN_HEADER_PATH.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN_HEADER_PATH.write_text("\n".join(header) + "\n")
        print(f"\n  Golden header written to {GOLDEN_HEADER_PATH}")
        print(f"  Commit this file; the schema test will guard against future drift.")

    # --------------- Exit -------------------------------------------------

    print(f"\n=== {'PROBE PASSED' if ok else 'PROBE FAILED'} ===\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
