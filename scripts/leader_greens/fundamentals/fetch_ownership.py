"""fetch_ownership.py - SEC bulk files on who owns and who buys (FUND-EARLY, 2026-12-25). All choices OURS.

Downloads from www.sec.gov (needs your own contact email in SEC_CONTACT_EMAIL, see fetch_sec.py; never commit it):
  13f/  Form 13F data sets, every quarterly / 3-month zip since 2015 (holdings of every manager with $100M+, with filing dates);
  ins/  insider transactions data sets (Forms 3/4/5) since 2015;
  ftd/  fails-to-deliver files, one per month since 2015: used only as a dated CUSIP -> ticker list.
Raw zips stay in $FUND_SCRATCH/own (about 5 GB); build_13f.py and build_insider.py reduce them. About 5 min.
Rerun:  python3 -I scripts/leader_greens/fundamentals/fetch_ownership.py     # skips what is already there
"""
import concurrent.futures as cf
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sec as s

DST = s.SCR / "own"
PAGES = {"13f": ("https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets", r'href="([^"]*form13f[^"]*\.zip)"'),
         "ins": ("https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets", r'href="([^"]*form345[^"]*\.zip)"'),
         "ftd": ("https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data", r'href="([^"]*cnsfails[^"]*b\.zip)"')}


def year(name):
    return int(re.search(r"(20\d\d)", name).group(1))


def one(job):
    kind, url = job
    p = DST / kind / url.rsplit("/", 1)[1]
    if p.exists():
        return 0
    b = s.get(url if url.startswith("http") else "https://www.sec.gov" + url)
    if b is None:
        print("404", url, flush=True)
        return 0
    tmp = p.with_suffix(".part")
    tmp.write_bytes(b)
    tmp.rename(p)
    return len(b)


def main():
    if not os.environ.get("SEC_CONTACT_EMAIL"):
        raise SystemExit("set SEC_CONTACT_EMAIL to your own contact email first")
    t0, jobs = time.time(), []
    for kind, (page, pat) in PAGES.items():
        (DST / kind).mkdir(parents=True, exist_ok=True)
        links = sorted(set(re.findall(pat, s.get(page).decode("utf8", "ignore"))))
        jobs += [(kind, u) for u in links if year(u.rsplit("/", 1)[1]) >= 2015]
    print(len(jobs), "files", flush=True)
    tot = 0
    with cf.ThreadPoolExecutor(3) as ex:
        for i, n in enumerate(ex.map(one, jobs)):
            tot += n
            if i % 20 == 0:
                print(int(time.time() - t0), i, round(tot / 1e6), "MB", flush=True)
    print("done", round(tot / 1e6), "MB", int(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
