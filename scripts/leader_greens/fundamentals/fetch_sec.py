"""fetch_sec.py - SEC EDGAR fundamentals by filing date for the radar names (FUND-EARLY, 2026-12-25). All choices OURS.

SEC asks automated clients to give a contact: set your own contact email in the environment variable SEC_CONTACT_EMAIL before
running (never write it into a file in this repo). www.sec.gov answers 403 without one; data.sec.gov works either way.
  1. www.sec.gov/files/company_tickers.json -> ticker to company number (CIK), today's list;
  2. submissions API for each -> SIC code and the filing index (form, filing date, acceptance time, 8-K items);
  3. companyfacts API for each -> all XBRL facts with their filing dates.
Point in time: `filed` is the day SEC received the filing; every fact keeps it. Values restated later appear again with a
later `filed` and never overwrite the first one.
Outputs ($FUND_ROOT, default /mnt/project-files/fundamentals): cik_map.csv, filings.parquet (index of all their filings),
facts/part_*.parquet (chosen tags only, see TAGS). Raw gz files stay in $FUND_SCRATCH (default /home/claude/fund_scratch).
Speed: at most RPS requests a second over all workers (SEC's own limit is 10). About 15 min.
Rerun:  python3 -I scripts/leader_greens/fundamentals/fetch_sec.py            # resumes from the scratch folder
"""
import concurrent.futures as cf
import gzip
import json
import os
import threading
import time
from pathlib import Path

import pandas as pd
import requests

LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
SCR = Path(os.environ.get("FUND_SCRATCH", "/home/claude/fund_scratch"))
UA = {"User-Agent": ("research-script " + os.environ.get("SEC_CONTACT_EMAIL", "")).strip(), "Accept-Encoding": "gzip, deflate"}
RPS = 8.0
MAX_INDEX_FILES = 25
BASE = "https://data.sec.gov"
TAGS = {
    "rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax",
            "SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "RevenuesNetOfInterestExpense",
            "RegulatedAndUnregulatedOperatingRevenue", "OilAndGasRevenue", "RealEstateRevenueNet", "HealthCareOrganizationRevenue",
            "RevenueMineralSales", "InterestAndDividendIncomeOperating", "OperatingLeasesIncomeStatementLeaseRevenue",
            "RevenueNotFromContractWithCustomer", "ContractsRevenue", "ElectricUtilityRevenue", "FoodAndBeverageRevenue"],
    "gp": ["GrossProfit"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices",
             "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"],
    "op": ["OperatingIncomeLoss"],
    "ni": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "eps": ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
              "PaymentsForCapitalImprovements"],
    "rd": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "sga": ["SellingGeneralAndAdministrativeExpense", "SellingAndMarketingExpense"],
    "sbc": ["ShareBasedCompensation"],
    "shw": ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic",
            "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"],
    "shs": ["EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"],
    "defrev": ["ContractWithCustomerLiability", "ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent", "DeferredRevenue"],
    "rpo": ["RevenueRemainingPerformanceObligation"],
    "inv": ["InventoryNet"], "ar": ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"],
    "assets": ["Assets"], "eq": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "debt": ["LongTermDebt", "LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleNotesPayable"],
    "buyback": ["PaymentsForRepurchaseOfCommonStock"],
}
TAG2 = {t: (k, i) for k, v in TAGS.items() for i, t in enumerate(v)}
_lock, _next = threading.Lock(), [0.0]
_loc = threading.local()


def get(url):
    """Rate-limited GET; None on 404. Backs off on 403/429 and stops the run after 6 in a row."""
    if not hasattr(_loc, "s"):
        _loc.s = requests.Session()
        _loc.s.headers.update(UA)
    for k in range(6):
        with _lock:
            now = time.time()
            wait = max(0.0, _next[0] - now)
            _next[0] = max(now, _next[0]) + 1 / RPS
        time.sleep(wait)
        try:
            r = _loc.s.get(url, timeout=300)
        except requests.RequestException:
            time.sleep(2 * (k + 1))
            continue
        if r.status_code == 200:
            return r.content
        if r.status_code == 404:
            return None
        time.sleep(15 * (k + 1))
    raise RuntimeError(f"gave up on {url}: {r.status_code}")


def cached(url, path):
    if path.exists():
        b = gzip.decompress(path.read_bytes())
        return json.loads(b) if b else None
    b = get(url)
    tmp = path.with_suffix(".tmp%d" % threading.get_ident())
    tmp.write_bytes(gzip.compress(b or b"", 5))
    tmp.rename(path)
    return json.loads(b) if b else None


def tickers():
    """{ticker: cik} from SEC's own list (one CIK can have several share classes)."""
    p = SCR / "company_tickers.json"
    if not p.exists():
        b = get("https://www.sec.gov/files/company_tickers.json")
        if not b:
            raise SystemExit("company_tickers.json not reachable")
        p.write_bytes(b)
    return {norm(x["ticker"]): int(x["cik_str"]) for x in json.loads(p.read_text()).values()}


def sub_row(cik):
    d = cached(f"{BASE}/submissions/CIK{cik:010d}.json", SCR / "sub" / f"{cik}.gz")
    if not d:
        return None
    return dict(cik=cik, name=d["name"], tickers="|".join(d.get("tickers") or []), exchanges="|".join(x or "" for x in d.get("exchanges") or []),
                sic=d.get("sic"), sic_desc=d.get("sicDescription"), fye=d.get("fiscalYearEnd"), category=d.get("category"))


def norm(t):
    return t.upper().replace(".", "-").replace("/", "-")


def filings(cik):
    d = cached(f"{BASE}/submissions/CIK{cik:010d}.json", SCR / "sub" / f"{cik}.gz")
    parts = [d["filings"]["recent"]]
    old = [f for f in d["filings"]["files"] if f["filingTo"] >= "2014-01-01"]
    for f in (old if len(old) <= MAX_INDEX_FILES else []):  # banks file thousands of note prospectuses: recent index only
        x = cached(f"{BASE}/submissions/{f['name']}", SCR / "sub" / (f["name"] + ".gz"))
        if x:
            parts.append(x)
    cols = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items"]
    t = pd.concat([pd.DataFrame({c: p[c] for c in cols}) for p in parts], ignore_index=True)
    t["cik"] = cik
    return t


def facts(cik):
    d = cached(f"{BASE}/api/xbrl/companyfacts/CIK{cik:010d}.json", SCR / "facts" / f"{cik}.gz")
    rows = []
    for tax in ("us-gaap", "dei"):
        for tag, body in ((d or {}).get("facts", {}).get(tax, {}) or {}).items():
            if tag not in TAG2:
                continue
            k, pr = TAG2[tag]
            for unit, L in body["units"].items():
                if not (unit in ("shares", "USD", "USD/shares")):
                    continue
                for x in L:
                    rows.append((cik, k, pr, tag, x.get("start"), x["end"], float(x["val"]), x["accn"], x.get("form"), x["filed"], x.get("fy"), x.get("fp")))
    return pd.DataFrame(rows, columns=["cik", "k", "pr", "tag", "start", "end", "val", "accn", "form", "filed", "fy", "fp"])


def main():
    for s in ("sub", "facts"):
        (SCR / s).mkdir(parents=True, exist_ok=True)
    (OUT / "facts").mkdir(parents=True, exist_ok=True)
    sec = tickers()
    names = [t for t in pd.read_parquet(LG / "panel/c.parquet").columns if t not in ("SPY", "QQQ")]
    m = pd.DataFrame(dict(ticker=names, cik=[sec.get(norm(t)) for t in names]))
    print("mapped", int(m.cik.notna().sum()), "of", len(m), "missing", m.ticker[m.cik.isna()].tolist()[:80], flush=True)
    m = m.dropna().astype({"cik": int})
    t0 = time.time()
    with cf.ThreadPoolExecutor(8) as ex:
        s = pd.DataFrame([r for r in ex.map(sub_row, sorted(m.cik.unique())) if r])
    m = m.merge(s, on="cik")
    m.to_csv(OUT / "cik_map.csv", index=False)
    print(int(time.time() - t0), "submissions", len(s), flush=True)
    ciks = sorted(m.cik.unique())
    with cf.ThreadPoolExecutor(8) as ex:
        fl = pd.concat(ex.map(filings, ciks), ignore_index=True)
        fl.to_parquet(OUT / "filings.parquet")
        print(int(time.time() - t0), "filings", len(fl), flush=True)
        for b in range(0, len(ciks), 300):
            t = pd.concat(ex.map(facts, ciks[b:b + 300]), ignore_index=True)
            for c in ("k", "tag", "form", "fp", "accn"):
                t[c] = t[c].astype("category")
            t.to_parquet(OUT / "facts" / f"part_{b // 300:02d}.parquet")
            print(int(time.time() - t0), "facts", b, len(t), flush=True)


if __name__ == "__main__":
    main()
