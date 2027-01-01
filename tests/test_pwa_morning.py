"""
Playwright functional tests for Watchlist → Picks live (PICKS-LIVE, 2026-12-29), on the stored 10:05 read
(the fallback when no live quote answers; the live path is tests/test_pwa_picks_live.py). Rendered by renderMorning().

Covered: one row per stock in its section, in order; ATR off the low as a number with the owner's colour and no
verdict words; "I took it" inside an open row; signed out it asks for sign-in; empty store; sorts, filters, folding;
the owner's off-the-low rule in the Focus sort; vs SPY; the marks and the full numbers in an open row.

Run: python3 -m pytest tests/test_pwa_morning.py -v
"""

import json
from pathlib import Path

import pytest
from tests.pw_waits import wait_app_ready, wait_html
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
MORNING_FIXTURE = ROOT / "tests" / "fixtures" / "morning_latest.csv"
RADAR_WAVES = {"schema": 5, "dates": ["2026-08-06"], "generated_at": "x", "baskets": {"industry": {}},
               "market": {"tt": [1], "tt_n": [2], "nh": [0], "rsl": [2], "rslp": [1]},
               "rsl_names": {"high": ["AXON", "VRT"], "lead": ["VRT"]}}
PORT = None  # set by the `server` fixture to a free port (tests/static_server.py)



def _launch_server():
    return start_static_server(ROOT / "docs")


def _wait_morning_rendered(page):
    """Wait until #morning-list shows rows or the empty state."""
    page.wait_for_function(
        "() => { const e = document.querySelector('#morning-list');"
        " return !!e && (!!e.querySelector('.lv-row') || e.innerHTML.includes('No picks to follow yet')); }")


def _no_live(page):
    """The live quotes answer 404, so the pane shows the stored read."""
    page.route(lambda u: "workers.dev" in u, lambda r: r.fulfill(status=404, body=""))


def _open_row(page, ticker):
    page.evaluate("t => { if (document.querySelector('#lv-' + t + ' .lv-detail') === null) __liveOpen(t); }", ticker)
    page.wait_for_selector(f"#lv-{ticker} .lv-detail", state="attached")


def _syms(page, sel="#morning-list"):
    return page.eval_on_selector_all(sel + " .lv-sum", "els => els.map(e => e.dataset.t)")


def _open_morning_tab(page, morning_body: str, bench=None):
    """Boot the PWA with stubbed CDNs + CSVs, intercept morning_latest.csv, open the tab.

    Route globs use the "**/filename.ext" form (literal "/" before the filename) — the
    "**domain**filename" form silently never matches (see
    knowledge/investigations/playwright-cloud-session-testing.md). CDN scripts must be
    stubbed or the app never boots where Chromium can't reach the real CDNs.
    """
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    _no_live(page)
    page.route("**/sessions/morning_latest.csv",
               lambda r: r.fulfill(body=morning_body, content_type="text/plain"))
    page.route("**/snapshots.csv",
               lambda r: r.fulfill(body="date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change\n", content_type="text/plain"))
    page.route("**/deltas.csv",
               lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/picks_latest.csv",
               lambda r: r.fulfill(body="date,ticker\n", content_type="text/plain"))
    # Morning tab fetches the pre-close read on first visit; without a stub Chromium hangs on
    # the unreachable domain in an offline sandbox (see playwright-cloud-session-testing.md).
    page.route("**/sessions/pre_close_latest.csv",
               lambda r: r.fulfill(body="date,session,collected_at,ticker,group,list_category,trigger,stop,atr,price,open,high,low,change,status,atr_from_lod\n", content_type="text/plain"))
    page.route("**/fetch_log.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/releases.json",
               lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
    page.route("**/finviz_sector_industry_map.json",
               lambda r: r.fulfill(body='{"sectors":{}}', content_type="application/json"))
    # RS-LINE-MORNING: the cards' RS line chip reads radar_waves.json.
    page.route("**/radar_waves.json",
               lambda r: r.fulfill(body=json.dumps(RADAR_WAVES), content_type="application/json"))
    # RS-TODAY: the session's SPY/QQQ read; none (404) unless a test passes one.
    page.route("**/sessions/*_bench.json",
               lambda r: r.fulfill(body=json.dumps(bench), content_type="application/json") if bench
               else r.fulfill(status=404, body=""))

    page.add_init_script("try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    page.click("[data-tab='morning']")
    page.locator("#morning-subtab-btn-picks").dispatch_event("click")
    _wait_morning_rendered(page)


@pytest.fixture(scope="module")
def server():
    global PORT
    proc = _launch_server()
    PORT = proc.port
    yield proc
    proc.terminate()
    proc.wait()


def _morning_body() -> str:
    return MORNING_FIXTURE.read_text(encoding="utf-8")


def test_each_stock_sits_in_its_section_in_order(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        secs = page.eval_on_selector_all("#morning-list .lv-sec", "els => els.map(e => e.id.replace('lv-sec-', ''))")
        assert secs == ["over", "failed", "inside", "under", "none"]
        assert _syms(page, "#lv-sec-over") == ["AXON", "VRT"] and _syms(page, "#lv-sec-failed") == ["FIX"]
        assert _syms(page, "#lv-sec-inside") == ["CLS"]
        assert _syms(page, "#lv-sec-under") == [] and _syms(page, "#lv-sec-none") == []     # folded until tapped
        page.click("#lv-sec-under > button")
        page.wait_for_selector("#lv-SMCI")
        said = page.inner_text("#morning-list")
        assert "Opened over 98.75" in said and "Went over 118.30, back under" in said
        for word in ("chase", "caution", "ok to act", "Gapped through", "provisional"):
            assert word not in page.inner_html("#morning-list"), word
        browser.close()


def test_a_stored_read_says_when_it_is_from(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        head = page.inner_text("#live-head")
        assert "Live" not in head and "10:05 AM ET prices" in head and "Fri" in head
        browser.close()


def test_atr_off_low_is_a_number_in_the_owners_colours(server):
    # The owner's bands (0.6 / 1.0) colour the number on every priced row; the words are gone (MORNING-NO-ADVICE, #606).
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        cls = lambda t: page.eval_on_selector(f"#lv-{t} .lv-sum", "e => [...e.querySelectorAll('span')].filter(s => !s.children.length && / off low$/.test(s.textContent)).map(s => [s.textContent, s.className])[0]")
        assert cls("AXON")[0] == "0.1 ATR off low" and "emerald" in cls("AXON")[1]
        assert cls("VRT")[0] == "0.3 ATR off low"
        assert cls("FIX") and cls("CLS")
        browser.close()


def test_i_took_it_is_inside_an_open_row(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        assert "I took it" not in page.inner_html("#morning-list")
        _open_row(page, "AXON")
        assert page.inner_html("#morning-list").count("I took it") == 1
        browser.close()


def test_i_took_it_requires_signin_when_signed_out(server):
    # WS5 phase 1 (#309) superseded the old localStorage-only "✓ Taken" marker: "I took it"
    # now creates a real, authenticated position. Signed out, tapping it must NOT write a
    # marker — it routes the user to sign in. The signed-in confirm+POST path is covered in
    # tests/test_pwa_positions.py (which mocks the worker). Here we only assert the gate.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        _open_row(page, "AXON")
        page.click("text=I took it →")
        wait_html(page, "#morning-list", "Sign in on the Positions tab to log trades")
        html = page.inner_html("#morning-list")
        assert "Sign in on the Positions tab to log trades" in html, "signed-out tap should show the sign-in note"
        assert "✓ Taken" not in html, "no marker flip when signed out"
        # No localStorage marker is written without a real (signed-in) log.
        val = page.evaluate("() => localStorage.getItem('taken:2026-08-07:AXON')")
        assert val is None, f"expected no taken marker when signed out, got {val!r}"
        browser.close()


RECLAIM_HEADER = ("date,session,collected_at,ticker,group,list_category,trigger,stop,atr,"
                  "price,open,high,low,change,status,atr_from_lod,reclaim_ref,reclaim_ref_value\n")


def _reclaim_body() -> str:
    # Two undercuts that came back: one over the prior low, one over the 50SMA (from the picks row, _reclaim_picks).
    return RECLAIM_HEADER + (
        "2026-08-27,morning,2026-08-27T14:00:00Z,RCLO,Group A,leaders,44,42.15,2,43,42.5,43.4,41.9,0.5%,reclaim,0.6,prior_low,42.15\n"
        "2026-08-27,morning,2026-08-27T14:00:00Z,RCMA,Group B,leaders,44,39,2,41,40,41.2,38.5,0.7%,reclaim,0.7,sma50,39.80\n"
    )


def test_an_undercut_that_came_back_names_the_level(server):
    picks = ("date,list_category,Ticker,High,Low,Price,ATR,SMA20,SMA50,SMA200,Avg Volume,52W High\n"
             "2026-08-26,leaders,RCMA,44,39,40.5,2,1.00%,1.76%,10.00%,5000000,-9.00%\n")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _reclaim_body(), picks)
        assert sorted(_syms(page, "#lv-sec-back")) == ["RCLO", "RCMA"]
        assert "Undercut prior low 42.15, back over" in page.inner_text("#lv-RCLO")
        assert "Undercut prior low 39.00, back over" in page.inner_text("#lv-RCMA")      # the prior low names it when both were undercut
        browser.close()


def test_empty_store_shows_empty_state(server):
    from playwright.sync_api import sync_playwright
    header_only = "date,session,collected_at,ticker,group,list_category,trigger,stop,atr,price,open,high,low,change,status,atr_from_lod\n"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, header_only)
        html = page.inner_html("#morning-list")
        assert "No picks to follow yet" in html
        assert page.locator(".lv-row").count() == 0
        browser.close()


# ── B-6 (issue #379 / A-2 seam): the shared "Volatility & setup" compression section on the
#    Morning family. B-1 raw cols (Vol W/M, Rel Volume, 52W High) come fresh from the A-1
#    scrape-wide morning store; B-2/B-3 sparkline cols come via a picks_latest cross-ref
#    (setupRowForCard → ws4FindPicksRow). Rendered by the shared volSetupSectionHtml(). ──

# Morning header WITH the A-1 SETUP_COLUMNS appended (matches collect_morning.STORE_COLUMNS order:
# the wide setup cols follow the 9-col status set, plus RSI).
_B6_MORNING_HEADER = ("date,session,collected_at,ticker,group,list_category,trigger,stop,atr,"
                      "price,open,high,low,change,status,atr_from_lod,"
                      "RSI,Volatility W,Volatility M,Rel Volume,52W High\n")


def _open_morning_with_picks(page, morning_body: str, picks_body: str):
    """Same as _open_morning_tab but serves a real picks_latest.csv for the B-6 cross-ref."""
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    _no_live(page)
    page.route("**/sessions/morning_latest.csv",
               lambda r: r.fulfill(body=morning_body, content_type="text/plain"))
    page.route("**/sessions/pre_close_latest.csv",
               lambda r: r.fulfill(body=_B6_MORNING_HEADER, content_type="text/plain"))
    page.route("**/snapshots.csv",
               lambda r: r.fulfill(body="date,collected_at,group_type,name,stocks,market_cap,pe,fwd_pe,perf_day,perf_week,perf_month,perf_quarter,perf_half,perf_year,perf_ytd,avg_volume,rel_volume,change\n", content_type="text/plain"))
    page.route("**/deltas.csv", lambda r: r.fulfill(body="date,name\n", content_type="text/plain"))
    page.route("**/picks_latest.csv", lambda r: r.fulfill(body=picks_body, content_type="text/plain"))
    # Hermetic ATRP: the live atrp_latest.json made the "as of last close" count depend on
    # whether the fixture ticker was in today's file. Stub CAH so the ATRP (Daily range) block
    # always renders: Range + Volume + ATRP = 3 caveats.
    page.route("**/picks/atrp_latest.json",
               lambda r: r.fulfill(body='{"date":"2026-09-01","tickers":{"CAH":{"atrp":2.1,"avg50":2.0,"ratio":1.05,"streak":3,"base_pre":1.9}}}', content_type="application/json"))
    page.route("**/fetch_log.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/releases.json",
               lambda r: r.fulfill(body='{"current":"","releases":[]}', content_type="application/json"))
    page.route("**/finviz_sector_industry_map.json",
               lambda r: r.fulfill(body='{"sectors":{}}', content_type="application/json"))
    page.add_init_script("try { localStorage.clear(); localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{PORT}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    page.click("[data-tab='morning']")
    page.locator("#morning-subtab-btn-picks").dispatch_event("click")
    _wait_morning_rendered(page)


def test_volatility_setup_section_on_morning_card(server):
    # A triggered morning card whose fresh scrape-wide setup cols say Vol W (1.7%) < Vol M (2.5%)
    # → the section shows the raw values + a "contracting" fact tint, and the picks cross-ref
    # (dated 2026-08-31) supplies the renamed "Volume over last 10 sessions" + range sparklines,
    # each (plus the ATRP block, #471) carrying an "as of last close 8/31" caveat (owner decision 2026-09-02) since that block
    # alone is a session behind the fresh B-1 values above it.
    from playwright.sync_api import sync_playwright
    morning = _B6_MORNING_HEADER + (
        "2026-09-01,morning,2026-09-01T14:05:00Z,CAH,Healthcare,leaders,236.97,230,5.4,"
        "238.48,236,239,237,1.65,triggered,0.45,58,1.70%,2.54%,0.31,-7.67%\n"
    )
    picks = ("date,Ticker,tight_range_7,range_atr_spark,atr_spark,relvol_spark\n"
             "2026-08-31,CAH,,0.67|1.07|0.71|0.64|0.87,5.13|5.16|5.15|5.40|5.45,1.10|1.13|0.61|0.76|0.61\n")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, morning, picks)
        _open_row(page, "CAH")
        assert "Volatility &amp; setup" not in page.inner_html("#morning-list"), "behind All numbers"
        page.evaluate("__liveMore()")
        html = page.inner_html("#morning-list")
        assert "Volatility &amp; setup" in html, "section header should render on the morning card"
        assert "1.7% / 2.5%" in html, "raw Vol W / M values shown"
        assert "contracting" in html, "Vol W < Vol M is a fact tint = contracting"
        assert "0.31×" in html, "Rel volume shown"
        assert "Volume over last 10 sessions" in html, "B-3 sub-block from the picks cross-ref, renamed 2026-09-02"
        assert "Range over last 10 sessions" in html, "B-2 sub-block from the picks cross-ref, renamed 2026-09-02"
        assert html.count("as of last close 8/31") == 3, "Range, Volume and ATRP sub-blocks each name the picks-row date"
        assert "<polyline" in html, "at least one sparkline rendered"
        browser.close()


def test_volatility_setup_section_hidden_for_orphan(server):
    # A morning name with blank setup cols AND no picks_latest row (a watchlist-add orphan) must
    # render NO section — graceful degrade, never a wall of dashes.
    from playwright.sync_api import sync_playwright
    morning = _B6_MORNING_HEADER + (
        "2026-09-01,morning,2026-09-01T14:05:00Z,ORPH,Group X,leaders,50,47,1.5,"
        "51,50,51.5,49.9,1.0,triggered,0.5,55,,,,\n"
    )
    picks = "date,Ticker,tight_range_7,range_atr_spark,atr_spark,relvol_spark\n"  # ORPH absent
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, morning, picks)
        _open_row(page, "ORPH")
        page.evaluate("__liveMore()")
        html = page.inner_html("#morning-list")
        assert "No more numbers for this stock." in html
        assert "Volatility &amp; setup" not in html, "no section when there's no data (graceful degrade)"
        browser.close()


# ── Sort / launch-ready filter / bucket collapse + mini-nav (owner decision 2026-09-03) —
#    see docs/CLAUDE.md § Morning tab sort/filter. Status-bucket grouping (order from
#    MORNING_STATUS_META) always applies; these options only choose the tiebreak WITHIN each
#    bucket, except Rel volume's optional 'global' scope which flattens grouping entirely. ──

def _sort_morning_body() -> str:
    # Three rows inside the prior day's range (distinct ATR off the low, change) and one over the high (DDD).
    return _B6_MORNING_HEADER + (
        "2026-09-03,morning,2026-09-03T14:05:00Z,AAA,Group A,leaders,50,47,1.5,49,48.8,49.4,48.25,1.0,setting_up,0.5,55,1.0%,1.0%,0.50,-3\n"
        "2026-09-03,morning,2026-09-03T14:05:00Z,BBB,Group B,leaders,50,47,1.5,49,48.8,49.4,47.65,-2.0,setting_up,0.9,55,1.0%,1.0%,2.50,-25\n"
        "2026-09-03,morning,2026-09-03T14:05:00Z,CCC,Group C,leaders,50,47,1.5,49,48.8,49.4,48.70,3.0,setting_up,0.2,55,1.0%,1.0%,1.20,-6\n"
        "2026-09-03,morning,2026-09-03T14:05:00Z,DDD,Group D,leaders,50,47,1.5,51,50,51.5,49.9,1.0,triggered,0.3,55,1.0%,1.0%,1.00,-4\n"
    )


def _sort_picks_body() -> str:
    # AAA is the only picks_latest row, so it's the sole Focus candidate (computeFocusScores'
    # n==1 branch always yields a real, non-null score) and its 52W High (-5 -> 5% below high)
    # + atr_ext_50 (1.5) land it in the Coiled launch-ready band (LAUNCH_NEAR_HIGH_PCT=8,
    # LAUNCH_CALM_EXT_MAX=3) with a tight range_atr_spark (Coiled also needs tightness since 2026-12-06) — one fixture row exercising both the Focus chip and the filter.
    header = ("date,list_category,Ticker,Price,ATR,SMA20,SMA50,SMA200,Market Cap,Earnings,"
              "Avg Volume,atr_ext_50,risk_20ma_pct,risk_50ma_pct,range_atr,grp_sum_mid_rank,52W High,range_atr_spark\n")
    row = "2026-09-02,leaders,AAA,51.00,1.5,2.00%,2.00%,10.00%,10,,5000000,1.5,0.03,0.05,1.0,50,-5,0.8|0.7|0.9|0.8|0.7\n"
    return header + row


def test_default_sort_is_focus_with_the_score_in_the_row(server):
    import re
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _sort_morning_body(), _sort_picks_body())
        assert page.eval_on_selector("#live-sort", "e => e.value") == "focus" and "Filters" in page.inner_html("#morning-list")
        _open_row(page, "AAA")
        assert re.search(r"Focus score\s*\d+", page.inner_text("#lv-AAA .lv-detail"))
        browser.close()


def test_sorts_reorder_inside_a_section(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _sort_morning_body(), _sort_picks_body())
        for sort, want in (("atr_lod", ["CCC", "AAA", "BBB"]), ("chg", ["CCC", "AAA", "BBB"]), ("az", ["AAA", "BBB", "CCC"])):
            page.select_option("#live-sort", sort)
            assert _syms(page, "#lv-sec-inside") == want, sort
            assert _syms(page, "#lv-sec-over") == ["DDD"]
        browser.close()


def test_pick_filter_chips_narrow_and_show_empty_state(server):
    # PICK-FILTERS (2026-12-09) replaced the single-select launch-ready "Setup:" row with the
    # shared multi-select chip group (OR within). Selecting Coiled alone = the old behaviour.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _sort_morning_body(), _sort_picks_body())
        page.click('button[onclick="__togglePickFiltersOpen()"]')
        page.wait_for_selector('button[onclick="__togglePickFilterChip(\'Coiled\')"]')
        page.click('button[onclick="__togglePickFilterChip(\'Coiled\')"]')
        wait_html(page, "#morning-list", "1 of 4 shown")
        html = page.inner_html("#morning-list")
        assert _syms(page) == ["AAA"], "only AAA (Coiled) should remain"
        assert "1 of 4 shown" in html

        # OR within the chip group: adding Overhead (nobody) keeps AAA.
        page.click('button[onclick="__togglePickFilterChip(\'Overhead\')"]')
        # Nobody is Overhead, so the list does not change: no DOM signal to wait on.
        page.wait_for_timeout(300)
        assert _syms(page) == ["AAA"]

        # AND across groups: a $ volume floor AAA can't meet empties the list.
        page.fill('input[onchange="__setPickFilter(\'minDolVolM\', this.value)"]', "100000")
        page.dispatch_event('input[onchange="__setPickFilter(\'minDolVolM\', this.value)"]', "change")
        wait_html(page, "#morning-list", "No picks match your filters")
        html2 = page.inner_html("#morning-list")
        assert "No picks match your filters" in html2
        page.click('button[onclick="__clearPickFilters()"]')
        page.wait_for_function("() => document.querySelectorAll('#morning-list .lv-row').length === 4")
        browser.close()


def test_a_section_folds_and_its_count_opens_it_again(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _sort_morning_body(), _sort_picks_body())
        assert len(_syms(page)) == 4
        page.click("#lv-sec-inside > button")
        assert _syms(page) == ["DDD"]
        page.click("#live-nav button:has-text('inside')")
        assert len(_syms(page)) == 4
        browser.close()


# ── R3 low-of-day chase demotion (owner's locked rule; line = ATR_FROM_LOD_CLEAN, lowered
#    0.8 → 0.6 on 2026-12-02 — knowledge/swing-style-rulings.md). Under the default Focus sort,
#    a name more than 0.6 ATR off its session low drops below every clean name in its bucket. ──

def _r3_morning_body(hot_low: str) -> str:
    return _B6_MORNING_HEADER + (
        f"2026-09-03,morning,2026-09-03T14:05:00Z,AHOT,Group A,leaders,50,47,1.5,49,48.8,49.4,{hot_low},1.0,setting_up,,55,1.0%,1.0%,1.00,-3\n"
        "2026-09-03,morning,2026-09-03T14:05:00Z,CALM,Group B,leaders,50,47,1.5,49,48.8,49.4,48.7,1.0,setting_up,,55,1.0%,1.0%,1.00,-3\n"
    )


def _r3_picks_body() -> str:
    # Two Focus candidates identical except group strength: AHOT (grp_sum_mid_rank 10) out-scores
    # CALM (90), so under a plain Focus sort AHOT would list first.
    header = ("date,list_category,Ticker,Price,ATR,SMA20,SMA50,SMA200,Market Cap,Earnings,"
              "Avg Volume,atr_ext_50,risk_20ma_pct,risk_50ma_pct,range_atr,grp_sum_mid_rank,52W High\n")
    return header + (
        "2026-09-02,leaders,AHOT,51.00,1.5,2.00%,2.00%,10.00%,10,,5000000,1.5,0.03,0.05,1.0,10,-5\n"
        "2026-09-02,leaders,CALM,51.00,1.5,2.00%,2.00%,10.00%,10,,5000000,1.5,0.03,0.05,1.0,90,-5\n"
    )


def test_r3_focus_sort_demotes_name_chasing_off_low(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _r3_morning_body("47.65"), _r3_picks_body())
        assert _syms(page) == ["CALM", "AHOT"], "AHOT is 0.9 ATR off its low → below CALM despite higher Focus"
        assert "0.9 ATR off low" in page.inner_text("#lv-AHOT")
        browser.close()


def test_r3_on_the_line_is_not_demoted(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _r3_morning_body("48.1"), _r3_picks_body())
        assert _syms(page) == ["AHOT", "CALM"], "0.6 is on the line (<=) → clean, keeps Focus order"
        assert "0.6 ATR off low" in page.inner_text("#lv-AHOT")
        browser.close()


def test_r3_only_applies_to_focus_sort(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_with_picks(page, _r3_morning_body("47.65"), _r3_picks_body())
        page.select_option("#live-sort", "az")
        assert _syms(page) == ["AHOT", "CALM"], "plain A–Z ignores the R3 demotion"
        browser.close()


def test_open_rows_show_the_rs_line_chip(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        for t, want in (("AXON", "RS line high"), ("VRT", "RS high before price")):
            _open_row(page, t)
            wait_html(page, "#morning-list", "pick-rsl-chip")
            assert page.eval_on_selector_all(f"#lv-{t} .pick-rsl-chip", "els => els.map(e => e.textContent)") == [want]
        browser.close()


def test_open_rows_show_vs_spy_today_and_sort_by_it(server):
    # RS-TODAY: SPY -1.0% in the same 10:05 scrape. AXON +0.9 -> +1.9 pts, VRT +4.2 -> +5.2.
    from playwright.sync_api import sync_playwright
    bench = {"date": "2026-08-07", "session": "morning", "collected_at": "2026-08-07T14:07:00Z",
             "tickers": {"SPY": {"change": -1.0, "price": 500}, "QQQ": {"change": -1.2, "price": 400}}}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body(), bench=bench)
        _open_row(page, "AXON")
        page.wait_for_function("() => /vs SPY\\s*\\+1\\.9 pts/.test(document.querySelector('#lv-AXON .lv-detail').innerText)")
        _open_row(page, "VRT")
        assert "+5.2 pts" in page.inner_text("#lv-VRT .lv-detail")
        page.select_option("#live-sort", "vs_spy")
        assert _syms(page, "#lv-sec-over") == ["VRT", "AXON"]
        browser.close()


def test_morning_without_a_bench_file_shows_no_vs_spy(server):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open_morning_tab(page, _morning_body())
        _open_row(page, "AXON")
        assert "vs SPY" not in page.inner_text("#lv-AXON .lv-detail")
        browser.close()
