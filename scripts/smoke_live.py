"""
smoke_live.py — after-merge check of what is actually live (CI-GATES).

Merging to the default branch is production: GitHub Pages serves docs/ and deploy-workers.yml
deploys the Cloudflare Workers. Tests check the code; this checks the running thing.

Checks:
  1. Pages is serving this commit: the live index.html is byte-identical to docs/index.html
     in the checkout (polls up to PAGES_WAIT_SECONDS while the Pages build finishes).
  2. The live app loads in Chromium with no uncaught page errors, every tab opens, and the
     Picks tab renders at least one row from the live data.
  3. Each Worker's /health answers 200 with ok:true, and the cron dispatcher's /last answers.

Exit 0 = all pass; 1 = any failure (smoke_live.yml then opens an alert issue).

Run locally: python scripts/smoke_live.py [--skip-browser] [--no-wait]
(needs network access to github.io and workers.dev; the Claude Code cloud sandbox has none).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent

# Live endpoints. The Pages URL is in README; worker hosts are `<wrangler name>.<account
# subdomain>.workers.dev` and match WORKER_URL / POSITIONS_API in docs/index.html.
PAGES_URL = "https://clarencelam2000.github.io/finviz-groups-tracker/"
WORKER_SUBDOMAIN = "salmonbaby8.workers.dev"
WORKERS = {
    "ticker-lookup": f"https://finviz-ticker-lookup.{WORKER_SUBDOMAIN}",
    "cron-dispatcher": f"https://finviz-cron-dispatcher.{WORKER_SUBDOMAIN}",
    "positions": f"https://finviz-positions.{WORKER_SUBDOMAIN}",
}
# How long to wait for the Pages build to serve the merged index.html (builds take ~1 min).
PAGES_WAIT_SECONDS = 600
PAGES_POLL_SECONDS = 20
# Tabs clicked in the browser check (data-tab values in docs/index.html).
TABS = ["today", "themes", "picks", "morning", "lookup", "vsmarket", "strength", "momentum", "movers", "oldpicks",
        "positions", "ai"]


def _get(url: str, timeout: int = 20) -> tuple[int, bytes]:
    req = Request(url, headers={"User-Agent": "finviz-groups-tracker-smoke", "Cache-Control": "no-cache"})
    try:
        with urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except HTTPError as e:
        return e.code, e.read()
    except URLError as e:
        return 0, str(e).encode()


def check_pages_serves_checkout(wait: bool) -> list[str]:
    want = (ROOT / "docs" / "index.html").read_bytes()
    deadline = time.time() + (PAGES_WAIT_SECONDS if wait else 0)
    while True:
        status, body = _get(f"{PAGES_URL}?smoke={int(time.time())}")
        if status == 200 and body == want:
            return []
        if time.time() >= deadline:
            why = f"HTTP {status}" if status != 200 else "content differs from this commit's docs/index.html"
            return [f"Pages is not serving this commit after {PAGES_WAIT_SECONDS if wait else 0}s ({why})"]
        time.sleep(PAGES_POLL_SECONDS)


def health_ok(status: int, body: str) -> bool:
    """worker-positions answers {ok: true}; worker and worker-cron answer {status: 'ok', kv_ok}.
    A KV read failure counts as down."""
    if status != 200:
        return False
    try:
        j = json.loads(body)
    except json.JSONDecodeError:
        return False
    if not isinstance(j, dict):
        return False
    return (j.get("ok") is True or j.get("status") == "ok") and j.get("kv_ok") is not False


def check_workers() -> list[str]:
    errors = []
    for name, base in WORKERS.items():
        status, body = _get(f"{base}/health")
        if not health_ok(status, body):
            errors.append(f"worker {name}: /health returned HTTP {status} {body[:120]!r}")
    status, body = _get(f"{WORKERS['cron-dispatcher']}/last")
    if status != 200:
        errors.append(f"worker cron-dispatcher: /last returned HTTP {status}")
    return errors


def intro_key(index_html: str | None = None) -> str:
    """INTRO_KEY from docs/index.html (the localStorage key for the Start Here carousel)."""
    import re
    src = index_html if index_html is not None else (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const INTRO_KEY\s*=\s*'([^']+)'", src)
    return m.group(1) if m else "fvt_intro_seen_v3"


def check_browser() -> list[str]:
    from playwright.sync_api import sync_playwright

    errors: list[str] = []
    page_errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Right after a deploy the app reloads itself for the new service worker, which broke a run mid-check (#709).
        page = browser.new_page(service_workers="block")
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        # Mark the first-run carousel seen, or it covers the tabs. Key read from the app.
        page.add_init_script(f"try {{ localStorage.setItem('{intro_key()}','true'); }} catch(e){{}}")
        page.goto(f"{PAGES_URL}?smoke={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(5000)
        for tab in TABS:
            sel = f"[data-tab='{tab}']"
            if page.locator(sel).count() == 0:
                errors.append(f"app: tab '{tab}' is missing")
                continue
            # LEGACY-TAB: the old tabs' buttons are hidden until the Legacy tab is open.
            if page.locator(f".legacy-btn{sel}").count():
                page.locator("#legacy-tab").click()
            page.locator(sel).first.click()
            page.wait_for_timeout(1500)
        page.locator("[data-tab='picks']").first.click()
        page.wait_for_timeout(2000)
        rows = page.locator("#tab-picks div[onclick*='__togglePickRow']").count()
        if rows == 0:
            errors.append("app: Picks tab rendered no rows from the live data")
        browser.close()
    errors += [f"app: uncaught page error: {e[:200]}" for e in page_errors[:5]]
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="After-merge check of the live app and workers.")
    ap.add_argument("--no-wait", action="store_true", help="don't wait for the Pages build")
    ap.add_argument("--skip-pages-match", action="store_true",
                    help="skip the 'Pages serves this commit' check (e.g. on a non-default branch)")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args(argv)

    errors: list[str] = []
    if not args.skip_pages_match:
        errors += check_pages_serves_checkout(wait=not args.no_wait)
    errors += check_workers()
    if not args.skip_browser:
        errors += check_browser()

    for e in errors:
        print(f"::error::{e}")
    print(f"smoke_live: {'FAIL' if errors else 'OK'} ({len(errors)} problems)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
