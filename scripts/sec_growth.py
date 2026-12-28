#!/usr/bin/env python3
"""sec_growth.py — each radar company's latest reported sales growth and share count, from SEC filings (GROWTH-LIST, 2026-12-25).

Feeds the growth watch list on Today (scripts/growth_list.py) and the new-shares red flag. Study: knowledge/leader-fundamentals-2026-12.md
(FUND-EARLY); the quarter rules below are its build_fund.py's, so the app reads the numbers the way they were tested. Cut-offs are ours.

  1. One request per recent quarter end lists every filer's balance sheet (frames API, total assets): that shows who has a newer quarter
     on file than we do.
  2. Only those companies' full fact files are fetched (a handful a night, a few hundred on the busiest days of earnings season).
  3. Growth compares a quarter with the year-ago quarter as the same filing shows both, so splits and restatements match on both sides.

Reads   data/themes/sec_companies.json   {ticker: [SEC company number, 1 if a bank, broker or insurer]}
Writes  data/themes/growth_facts.json    DERIVED: {ticker: [quarter end, filed, sales growth %, the quarter before's, share count change %,
                                         1 when this is the first profit after four losing quarters, basic share count change %]}
SEC's data site answers without a contact address. www.sec.gov (the ticker list, --refresh-companies) wants one: SEC_CONTACT_EMAIL in the
environment, never in the repo.

  python3 scripts/sec_growth.py                       # nightly (theme_breadth.yml, after the radar)
  python3 scripts/sec_growth.py --all                 # refetch every company (~15 min)
  python3 scripts/sec_growth.py --refresh-companies   # add new tickers to sec_companies.json (needs SEC_CONTACT_EMAIL)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "data" / "themes"
COMPANIES_JSON = THEMES / "sec_companies.json"
FACTS_JSON = THEMES / "growth_facts.json"
MEMBERS_JSON = THEMES / "industry_members.json"
DATA = "https://data.sec.gov"
SCHEMA = 1

# ── Constants (ours) ───────────────────────────────────────────────────────
REQUESTS_A_SECOND = 5       # SEC allows 10
WORKERS = 4
GIVE_UP_AFTER = 5           # tries per request
MAX_FAILED_SHARE = 0.1      # more failed companies than this: keep the old file and exit 1
QUARTER_ENDS_BACK = 4       # balance-sheet lists read each night, this quarter's first (a fiscal quarter that ended in November is in it)
STOP_AFTER_S = 360          # stop asking after this long and save what came; the rest is read the next night
MIN_YEAR_AGO_SALES = 1e6    # $: growth on less than this means nothing
SHARE_FALL_BREAK = -40.0    # %: a bigger "fall" in a year is a data break, left blank
FORMS = {"10-Q", "10-K", "10-KT", "10-QT", "20-F", "40-F", "6-K", "10-K405"}
SALES_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax",
              "SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "RevenuesNetOfInterestExpense",
              "RegulatedAndUnregulatedOperatingRevenue", "OilAndGasRevenue", "RealEstateRevenueNet", "HealthCareOrganizationRevenue",
              "RevenueMineralSales", "OperatingLeasesIncomeStatementLeaseRevenue", "ContractsRevenue", "ElectricUtilityRevenue", "FoodAndBeverageRevenue"]
BANK_TAGS = {"Revenues", "RevenuesNetOfInterestExpense"}    # banks, brokers, insurers: these first (gross interest isn't sales)
TAGS = {"sales": SALES_TAGS,
        "shares": ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"],
        "profit": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]}
TAG_OF = {t: (k, i) for k, ts in TAGS.items() for i, t in enumerate(ts)}


# ── reading one company (pure) ─────────────────────────────────────────────
def _day(s: str) -> int:
    return date.fromisoformat(s).toordinal()


class Book:
    """What one company had on file so far: quarter values and year-to-date values per (kind, tag)."""

    def __init__(self):
        self.q: dict = {}
        self.ytd: dict = {}

    def add(self, key, s, e, v):
        d = e - s
        if 75 <= d <= 105:
            self.q.setdefault(key, {})[e] = v
        if 75 <= d <= 105 or 160 <= d <= 380:
            self.ytd.setdefault(key, {})[(s, e)] = v

    def quarter(self, key, e, tol=12):
        """The three months ending at e: as filed, or this year-to-date minus the one a quarter shorter."""
        got = self.q.get(key, {})
        near = min((x for x in got if abs(x - e) <= tol), key=lambda x: abs(x - e), default=None)
        if near is not None:
            return got[near]
        y = self.ytd.get(key, {})
        if key[0] == "shares":      # an average, not a sum
            c = [(x[1] - x[0], v) for x, v in y.items() if abs(x[1] - e) <= tol]
            return min(c)[1] if c else None
        for (s, x), v in y.items():
            if abs(x - e) <= tol and x - s > 105:
                for (s2, x2), v2 in y.items():
                    if abs(s2 - s) <= 5 and 75 <= x - x2 <= 105:
                        return v - v2
        return None

    def pair(self, kind, e, bank=False):
        """(this quarter, year-ago quarter) from the best tag: one with both, then the largest sales / the first tag in the list."""
        c = []
        for i, tag in enumerate(TAGS[kind]):
            a = self.quarter((kind, tag), e)
            if a is None:
                continue
            b = self.quarter((kind, tag), e - 364)
            c.append((b is not None, a if kind == "sales" else -i, a, b, tag))
        if bank and kind == "sales" and any(x[0] and x[4] in BANK_TAGS for x in c):
            c = [x for x in c if x[4] in BANK_TAGS]
        if not c:
            return None, None
        best = max(c, key=lambda x: (x[0], x[1]))
        return best[2], best[3]


    def basic(self, e):
        """(this quarter, year-ago quarter) of the basic share count: shares really out there. The diluted count also jumps when a company
        turns profitable, because options are left out of it while it loses money."""
        for tag in TAGS["shares"][1:]:
            a, b = self.quarter(("shares", tag), e), self.quarter(("shares", tag), e - 364)
            if a is not None and b is not None:
                return a, b
        return None, None


def growth(a, b, floor=0.0):
    return (a / b - 1) * 100 if a is not None and b is not None and b > floor else None


def history(facts: dict, bank: bool = False) -> list[dict]:
    """PURE. SEC company facts → one row per quarter, as its filing told it: end, filed (day numbers), g sales growth, sh diluted and bs basic
    share change (%), ni profit. Filings are read in the order they were filed, each with only what was public by then.
    scripts/leader_greens/fundamentals/filed.py tests the rules on these same rows."""
    filings: dict = {}
    for tag, body in ((facts or {}).get("facts", {}).get("us-gaap", {}) or {}).items():
        if tag not in TAG_OF:
            continue
        kind = TAG_OF[tag][0]
        for unit, rows in body["units"].items():
            if unit != ("shares" if kind == "shares" else "USD"):
                continue
            for x in rows:
                if x.get("start"):
                    s, e, f = _day(x["start"]), _day(x["end"]), _day(x["filed"])
                    if f - 1300 <= e <= f:
                        filings.setdefault((f, x["accn"]), []).append((x.get("form"), (kind, tag), s, e, float(x["val"])))
    book, rows, last = Book(), [], -10**9
    for (filed, _), g in sorted(filings.items()):
        for _form, key, s, e, v in g:
            book.add(key, s, e, v)
        ends = [e for _f, key, s, e, v in g if key[0] in ("sales", "profit") and filed - 200 <= e < filed]
        if g[0][0] not in FORMS or not ends or max(ends) <= last + 45:
            continue
        last = max(ends)
        a, b = book.pair("sales", last, bank)
        sh, bs = (x if x is not None and x > SHARE_FALL_BREAK else None for x in (growth(*book.pair("shares", last)), growth(*book.basic(last))))
        rows.append({"end": last, "filed": filed, "g": growth(a, b, MIN_YEAR_AGO_SALES) if a is not None and a > 0 else None,
                     "sh": sh, "bs": bs, "ni": book.pair("profit", last)[0]})
    return rows


def read_company(facts: dict, bank: bool = False) -> list | None:
    """PURE. SEC company facts → [quarter end, filed, sales growth, the quarter before's, diluted share change, first profit, basic share
    change] of the newest quarter on file, or None."""
    rows = history(facts, bank)
    if not rows:
        return None
    back = {round((rows[-1]["end"] - r["end"]) / 91.3): r for r in rows}
    z = rows[-1]
    was = [back[i]["ni"] if i in back else None for i in range(1, 5)]
    first = z["ni"] is not None and z["ni"] > 0 and all(n is not None and n <= 0 for n in was)
    rd = lambda v: None if v is None else round(max(-100.0, min(v, 1000.0)), 1)  # noqa: E731
    iso = lambda d: date.fromordinal(d).isoformat()  # noqa: E731
    return [iso(z["end"]), iso(z["filed"]), rd(z["g"]), rd(back[1]["g"]) if 1 in back else None, rd(z["sh"]), int(first), rd(z["bs"])]


def quarter_ends(today: date, n: int = QUARTER_ENDS_BACK) -> list[str]:
    """PURE. The running calendar quarter and the ones before it, n in all, as the frames API names their balance-sheet dates, newest first."""
    q = today.year * 4 + (today.month - 1) // 3
    return [f"CY{(q - i) // 4}Q{(q - i) % 4 + 1}I" for i in range(n)]


def who_changed(lists: list[list[dict]], ciks: dict[str, int], have: dict[str, list]) -> list[str]:
    """PURE. Tickers whose newest balance sheet at SEC is later than the quarter we hold (or that we hold nothing for)."""
    newest: dict[int, str] = {}
    for rows in lists:
        for x in rows:
            newest[x["cik"]] = max(newest.get(x["cik"], ""), x["end"])
    late = lambda t, c: c in newest and (t not in have or have[t][0] < (date.fromisoformat(newest[c]) - timedelta(days=20)).isoformat())  # noqa: E731
    return sorted(t for t, c in ciks.items() if late(t, c))


# ── network ────────────────────────────────────────────────────────────────
_lock, _next = threading.Lock(), [0.0]


def get_json(url: str, stop_at: float = float("inf")):
    """Rate-limited GET. None on 404; raises after GIVE_UP_AFTER tries, or once stop_at (time.monotonic) has passed."""
    err = ""
    for k in range(GIVE_UP_AFTER):
        if time.monotonic() > stop_at:
            raise RuntimeError(f"{url.split('/')[-1]}: out of time")
        with _lock:
            now = time.time()
            at = max(now, _next[0])
            _next[0] = at + 1 / REQUESTS_A_SECOND
        time.sleep(at - now)
        try:
            r = requests.get(url, headers={"User-Agent": f"stock-research-script/1.0 {os.environ.get('SEC_CONTACT_EMAIL', '')}".strip()}, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, ValueError) as x:
            err = type(x).__name__
        time.sleep(5 * (k + 1))
    raise RuntimeError(f"{url.split('/')[-1]}: {err}")


def norm(t: str) -> str:
    return t.upper().replace(".", "-").replace("/", "-")


def refresh_companies(companies: dict, wanted: list[str]) -> dict:
    """Adds tickers missing from sec_companies.json, from SEC's own list."""
    if not os.environ.get("SEC_CONTACT_EMAIL"):
        raise SystemExit("set SEC_CONTACT_EMAIL (your own contact address) first: www.sec.gov refuses requests without one")
    sec = {norm(x["ticker"]): int(x["cik_str"]) for x in get_json("https://www.sec.gov/files/company_tickers.json").values()}
    for t in wanted:
        if t not in companies and norm(t) in sec:
            s = get_json(f"{DATA}/submissions/CIK{sec[norm(t)]:010d}.json") or {}
            companies[t] = [sec[norm(t)], int(6000 <= int(s.get("sic") or 0) < 6500)]
    return dict(sorted(companies.items()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--all", action="store_true", help="refetch every company")
    ap.add_argument("--refresh-companies", action="store_true", help="add new tickers to sec_companies.json (needs SEC_CONTACT_EMAIL)")
    ap.add_argument("--dry-run", action="store_true", help="compute and print, write nothing")
    a = ap.parse_args(argv)
    companies = json.loads(COMPANIES_JSON.read_text()) if COMPANIES_JSON.exists() else {}
    members = sorted({t for ms in json.loads(MEMBERS_JSON.read_text())["industries"].values() for t in ms})
    if a.refresh_companies:
        companies = refresh_companies(companies, members)
        COMPANIES_JSON.write_text(json.dumps(companies, separators=(",", ":")) + "\n")
    missing = [t for t in members if t not in companies]
    if missing:
        print(f"::warning::sec_growth: {len(missing)} radar names have no SEC company number, so no sales numbers: {' '.join(missing[:20])}")
    have = json.loads(FACTS_JSON.read_text())["names"] if FACTS_JSON.exists() else {}
    stop_at = float("inf") if a.all else time.monotonic() + STOP_AFTER_S
    if a.all:
        todo = sorted(companies)
    else:
        lists = [(get_json(f"{DATA}/api/xbrl/frames/us-gaap/Assets/USD/{q}.json", stop_at) or {}).get("data") or [] for q in quarter_ends(datetime.now(timezone.utc).date())]
        if not any(lists):
            print("::error::sec_growth: SEC's balance-sheet lists came back empty; keeping the stored numbers")
            return 1
        todo = sorted(who_changed(lists, {t: c[0] for t, c in companies.items()}, have), key=lambda t: (have.get(t) or [""])[0])      # longest out of date first
    failed, got = [], {}

    late: list = []

    def one(t):
        if time.monotonic() > stop_at:
            late.append(t)
            return t, None
        try:
            return t, read_company(get_json(f"{DATA}/api/xbrl/companyfacts/CIK{companies[t][0]:010d}.json", stop_at), bool(companies[t][1]))
        except RuntimeError as x:
            failed.append(f"{t} ({x})")
            return t, None

    with ThreadPoolExecutor(WORKERS) as ex:
        for t, r in ex.map(one, todo):
            if r:
                got[t] = r
    if failed:
        print(f"::warning::sec_growth: {len(failed)} of {len(todo)} companies failed, tried again tomorrow: {'; '.join(failed[:5])}")
    if late:
        print(f"::warning::sec_growth: out of time with {len(late)} companies unread, first in line tomorrow")
    names = dict(sorted({**{t: v for t, v in have.items() if t in companies}, **got}.items()))
    print(f"sec_growth: {len(todo)} companies with a newer quarter, {len(got)} read; {len(names)} names on file, "
          f"{sum(v[2] is not None for v in names.values())} with sales growth, {sum(v[4] is not None for v in names.values())} with a share count")
    if len(failed) > max(5, MAX_FAILED_SHARE * len(todo)):
        print("::error::sec_growth: too many failures; keeping the stored file")
        return 1
    if a.dry_run or names == have:
        return 0
    body = ",\n".join(f"{json.dumps(t)}:{json.dumps(v, separators=(',', ':'))}" for t, v in names.items())   # a line per name: small nightly diffs
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    FACTS_JSON.write_text(f'{{"schema":{SCHEMA},"generated_at":"{stamp}","fields":["end","filed","g0","g1","sh","first","bs"],"names":{{\n{body}\n}}}}\n')
    print(f"wrote {FACTS_JSON.relative_to(ROOT)} ({FACTS_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
