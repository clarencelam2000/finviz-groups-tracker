import os

import pandas as pd
import pytest

from tests import pw_shared

# One Chromium for the whole run; each test still gets its own browser context.
# See tests/pw_shared.py (CI-FAST-SHARED-BROWSER). PW_SHARED_BROWSER=0 turns it off.
pw_shared.install()


def pytest_addoption(parser):
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Regenerate golden prompt snapshots in tests/fixtures/ai/prompts/",
    )

SNAPSHOT_COLS = [
    "date", "collected_at", "group_type", "name", "stocks", "market_cap",
    "pe", "fwd_pe", "perf_day", "perf_week", "perf_month", "perf_quarter",
    "perf_half", "perf_year", "perf_ytd", "avg_volume", "rel_volume", "change",
]


@pytest.fixture
def minimal_snapshot_df():
    return pd.DataFrame([
        {
            "date": "2026-06-09", "collected_at": "2026-06-09T22:00:00Z",
            "group_type": "sector", "name": "Technology",
            "stocks": 100, "market_cap": 10000.0, "pe": 25.0, "fwd_pe": 22.0,
            "perf_day": 1.5, "perf_week": 3.2, "perf_month": 5.1,
            "perf_quarter": 8.0, "perf_half": 12.0, "perf_year": 20.0, "perf_ytd": 15.0,
            "avg_volume": 5000000, "rel_volume": None, "change": 1.5,
        },
        {
            "date": "2026-06-09", "collected_at": "2026-06-09T22:00:00Z",
            "group_type": "sector", "name": "Energy",
            "stocks": 50, "market_cap": 2000.0, "pe": 15.0, "fwd_pe": 14.0,
            "perf_day": -0.5, "perf_week": 1.0, "perf_month": 2.0,
            "perf_quarter": 3.0, "perf_half": 4.0, "perf_year": 5.0, "perf_ytd": None,
            "avg_volume": 2000000, "rel_volume": None, "change": -0.5,
        },
        {
            "date": "2026-06-09", "collected_at": "2026-06-09T22:00:00Z",
            "group_type": "sector", "name": "Utilities",
            "stocks": 30, "market_cap": 500.0, "pe": 20.0, "fwd_pe": 19.0,
            "perf_day": 0.2, "perf_week": None, "perf_month": 0.5,
            "perf_quarter": 1.0, "perf_half": 2.0, "perf_year": 3.0, "perf_ytd": 1.5,
            "avg_volume": 1000000, "rel_volume": None, "change": 0.2,
        },
    ])


@pytest.fixture
def empty_snapshot_df():
    return pd.DataFrame(columns=SNAPSHOT_COLS)


@pytest.fixture
def tmp_snapshot_csv(tmp_path, minimal_snapshot_df):
    path = tmp_path / "snapshots.csv"
    minimal_snapshot_df.to_csv(path, index=False)
    return path


@pytest.fixture
def static_server():
    """Factory for a free-port static server (#512): `srv = static_server(dir)`; `srv.url` is the
    base URL. Servers are stopped at teardown. See tests/static_server.py."""
    from tests.static_server import start_static_server

    started = []

    def _start(directory):
        srv = start_static_server(directory)
        started.append(srv)
        return srv

    yield _start
    for srv in started:
        srv.terminate()


def pytest_sessionfinish(session, exitstatus):
    # Close the shared Chromium (tests/pw_shared.py) while pytest is still running; the
    # atexit hook there is only a fallback.
    pw_shared._shutdown()


@pytest.fixture(autouse=True, scope="session")
def _no_real_live_quotes():
    """PICKS-LIVE: the Watchlist tab asks the ticker worker for live prices, so a browser test run in market hours would show real
    quotes over its fixtures. Every new page answers /ext with no quotes; a test that registers its own route wins (last one first)."""
    try:
        from playwright.sync_api import Browser, BrowserContext
    except ImportError:
        yield
        return
    empty = {"body": '{"quotes":{}}', "content_type": "application/json", "headers": {"Access-Control-Allow-Origin": "*"}}
    saved = [(c, c.new_page) for c in (Browser, BrowserContext)]
    for cls, orig in saved:
        def new_page(self, *a, _orig=orig, **kw):
            page = _orig(self, *a, **kw)
            page.route(lambda u: "workers.dev/ext?" in u, lambda r: r.fulfill(**empty))
            return page
        cls.new_page = new_page
    yield
    for cls, orig in saved:
        cls.new_page = orig


@pytest.fixture(autouse=True, scope="session")
def _no_live_repo_data():
    """TEST-LIVE-DATA: the app reads its data from raw.githubusercontent.com, so a file a test didn't stub used to come from the live
    repo, and a green PR turned red once the nightly files changed (#731, #772, #790). Here such a file answers 404, as if not written
    yet. Routes sit on the context and are added first, so any route a test registers wins."""
    try:
        from playwright.sync_api import Browser
    except ImportError:
        yield
        return
    saved_context, saved_page = Browser.new_context, Browser.new_page

    def block(ctx):
        ctx.route(lambda u: u.startswith("https://raw.githubusercontent.com/"), _not_stubbed)
        return ctx

    def new_page(self, *a, **kw):
        page = saved_page(self, *a, **kw)
        block(page.context)
        return page

    Browser.new_context = lambda self, *a, **kw: block(saved_context(self, *a, **kw))
    Browser.new_page = new_page
    yield
    Browser.new_context, Browser.new_page = saved_context, saved_page


def _not_stubbed(route):
    log = os.environ.get("PW_LOG_UNSTUBBED")   # a file path: lists each test and the data file it didn't stub
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"{os.environ.get('PYTEST_CURRENT_TEST', '?')}\t{route.request.url}\n")
    route.fulfill(status=404, body="not stubbed", headers={"Access-Control-Allow-Origin": "*"})
