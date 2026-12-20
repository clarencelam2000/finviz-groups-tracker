"""POS-WEEKLY-CARD (2026-12-19): the "Your week" card for the last completed trading week.
Pure functions run in Node; one Playwright test covers the Positions "Last week" <details>."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"
FUNCS = ["posEtDay", "posWeekRange", "posWeekCardShowToday", "posDerive", "posSummaryModel",
         "posClosedOutcome", "posEtDate", "posRecordStats", "posWeekModel"]

# A trimmed holiday set is enough: Thanksgiving + Christmas 2026 + MLK 2027.
_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [names, call, args] = JSON.parse(process.argv[2]);
let code = 'const NYSE_HOLIDAYS = new Set(["2026-11-26","2026-12-25","2027-01-01","2027-01-18"]);\n';
code += 'const WEEK_CARD_TODAY_OPEN_MIN = 570;\n';
for (const n of names) {
  const i = src.indexOf('\n    function ' + n + '(');
  if (i < 0) throw new Error('missing ' + n);
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7) + '\n';
}
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _range(iso_utc):
    return _js("(s => posWeekRange(new Date(s)))", iso_utc)


# 2026-12-19 is a Saturday; the week of Dec 14–18 (Mon–Fri is Dec 14–18).
def test_range_saturday_and_sunday_are_the_week_just_ended():
    r = _range("2026-12-19T15:00:00Z")
    assert (r["from"], r["to"]) == ("2026-12-14", "2026-12-18")
    r = _range("2026-12-20T15:00:00Z")
    assert (r["from"], r["to"]) == ("2026-12-14", "2026-12-18")


def test_range_monday_pre_open_and_midweek_use_previous_full_week():
    r = _range("2026-12-21T12:00:00Z")      # Mon 07:00 ET
    assert (r["from"], r["to"]) == ("2026-12-14", "2026-12-18")
    r = _range("2026-12-23T17:00:00Z")      # Wed
    assert (r["from"], r["to"]) == ("2026-12-14", "2026-12-18")
    r = _range("2026-12-18T17:00:00Z")      # Fri: previous full week = Dec 7–11
    assert (r["from"], r["to"]) == ("2026-12-07", "2026-12-11")


def test_range_uses_et_not_utc_for_the_day():
    # Sun 2026-12-20 23:30 ET = Mon 04:30 UTC: still Sunday in New York.
    r = _range("2026-12-21T04:30:00Z")
    assert (r["from"], r["to"]) == ("2026-12-14", "2026-12-18")


def test_range_holiday_week_ends_on_last_trading_day():
    r = _range("2026-12-27T15:00:00Z")      # Sun after Christmas week (Fri Dec 25 closed)
    assert (r["from"], r["to"], r["monday"]) == ("2026-12-21", "2026-12-24", "2026-12-21")
    r = _range("2027-01-24T15:00:00Z")      # week of MLK Monday Jan 18
    assert (r["from"], r["to"], r["monday"]) == ("2027-01-19", "2027-01-22", "2027-01-18")


def test_show_today_window():
    f = lambda s: _js("(s => posWeekCardShowToday(new Date(s)))", s)
    assert f("2026-12-19T15:00:00Z") is True            # Sat
    assert f("2026-12-20T15:00:00Z") is True            # Sun
    assert f("2026-12-21T13:00:00Z") is True            # Mon 08:00 ET
    assert f("2026-12-21T14:29:00Z") is True            # Mon 09:29 ET
    assert f("2026-12-21T14:30:00Z") is False           # Mon 09:30 ET
    assert f("2026-12-23T13:00:00Z") is False           # Wed


RANGE = {"from": "2026-12-14", "to": "2026-12-18", "monday": "2026-12-14"}


def _closed(tid, tkr, entry, exit_, entry_date, closed_at, stop=None, qty=100, events=None):
    stop = stop if stop is not None else entry - 1
    return {"trade_id": tid, "ticker": tkr, "state": "closed", "entry_price": entry, "initial_stop": stop,
            "current_stop": stop, "initial_qty": qty, "remaining_qty": qty, "exit_price": exit_,
            "entry_date": entry_date, "closed_at": closed_at, **({"events": events} if events is not None else {})}


def _model(closed, live):
    return _js("posWeekModel", closed, live, RANGE)


def test_model_empty_has_no_nan_and_nulls():
    m = _model([], [])
    assert (m["opened"], m["closed"], m["openN"]) == (0, 0, 0)
    for k in ("totalR", "usd", "best", "worst", "avgHoldDays", "stopsRaised", "openPnl"):
        assert m[k] is None


def test_model_mixed_wins_and_losses():
    closed = [
        _closed("a", "WIN", 10, 12, "2026-12-14", "2026-12-17T21:00:00Z"),      # +2R, +$200, 3d
        _closed("b", "LOS", 20, 19, "2026-12-15", "2026-12-18T21:00:00Z"),      # -1R, -$100, 3d
        _closed("c", "OLD", 10, 15, "2026-12-01", "2026-12-11T21:00:00Z"),      # last week: out
    ]
    m = _model(closed, [])
    assert (m["opened"], m["closed"], m["wins"], m["losses"]) == (2, 2, 1, 1)
    assert m["totalR"] == pytest.approx(1.0)
    assert m["usd"] == pytest.approx(100)
    assert m["best"]["ticker"] == "WIN" and m["worst"]["ticker"] == "LOS"
    assert m["avgHoldDays"] == pytest.approx(3.0)


def test_model_open_only_counts_opened_open_and_pnl():
    live = [{"trade_id": "o1", "ticker": "OPN", "state": "open", "entry_price": 10, "initial_stop": 9,
             "current_stop": 9, "initial_qty": 100, "remaining_qty": 100, "last_close": 11,
             "entry_date": "2026-12-16"}]
    m = _model([], live)
    assert (m["opened"], m["closed"], m["openN"]) == (1, 0, 1)
    assert m["openPnl"] == pytest.approx(100)
    assert m["totalR"] is None and m["best"] is None


def test_model_null_fields_stay_null_not_nan():
    closed = [{"trade_id": "n", "ticker": "NUL", "state": "closed", "entry_date": "2026-12-14",
               "closed_at": "2026-12-16T21:00:00Z"}]
    m = _model(closed, [{"trade_id": "o", "ticker": "X", "state": "open", "entry_date": "2026-12-01"}])
    assert m["closed"] == 1 and m["totalR"] is None and m["usd"] is None
    assert m["openPnl"] is None and m["avgHoldDays"] == pytest.approx(2.0)


def test_model_counts_stops_raised_in_range_when_events_exist():
    ev = [{"event_type": "stop_moved", "trade_date": "2026-12-16", "payload": {"from": 9, "to": 9.5}},
          {"event_type": "stop_moved", "trade_date": "2026-12-17", "payload": {"from": 9.5, "to": 9.2}},
          {"event_type": "stop_moved", "trade_date": "2026-12-10", "payload": {"from": 8, "to": 9}},
          {"event_type": "entered", "trade_date": "2026-12-14"}]
    live = [{"trade_id": "o", "ticker": "X", "state": "managing", "entry_date": "2026-12-01", "events": ev}]
    assert _model([], live)["stopsRaised"] == 1
    assert _model([], [{"trade_id": "o", "ticker": "X", "state": "managing"}])["stopsRaised"] is None


def test_model_counts_closes_on_their_et_date_including_weekend():
    # closed_at is ISO-UTC. Fri 21:00 ET = Sat 02:00 UTC; a close confirmed Sat or Sun ET still
    # belongs to the Mon–Sun week, and a Mon 01:00 UTC stamp (Sun 20:00 ET) too.
    closed = [
        _closed("f", "FRI", 10, 12, "2026-12-14", "2026-12-19T02:00:00Z"),     # Fri 21:00 ET
        _closed("s", "SAT", 10, 12, "2026-12-15", "2026-12-19T15:00:00Z"),     # Sat 10:00 ET
        _closed("u", "SUN", 10, 12, "2026-12-16", "2026-12-21T01:00:00Z"),     # Sun 20:00 ET
        _closed("m", "MON", 10, 12, "2026-12-16", "2026-12-14T03:00:00Z"),     # Sun Dec 13 ET: prior week
    ]
    m = _model(closed, [])
    assert m["closed"] == 3
    assert m["totalR"] == pytest.approx(6.0)


def test_model_counts_a_weekend_log_as_opened_that_week():
    live = [{"trade_id": "w", "ticker": "WKD", "state": "open", "entry_date": "2026-12-20"},   # Sunday
            {"trade_id": "n", "ticker": "NXT", "state": "open", "entry_date": "2026-12-21"}]   # next Mon
    assert _model([], live)["opened"] == 1


def test_model_dedupes_trade_ids_across_closed_and_live():
    row = _closed("a", "WIN", 10, 12, "2026-12-14", "2026-12-17T21:00:00Z")
    assert _model([row, row], [])["closed"] == 1


# ---- Playwright: the Positions "Last week" <details> --------------------------------------
def test_positions_last_week_details_lazy_loads_and_renders():
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright
    import tests.test_pwa_positions as tp  # reuse the stubbing helpers
    proc = tp._launch_server()
    tp.PORT = proc.port
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            tp._base_routes(page)
            tp._mock_worker(page, positions_rows=[])
            tp._boot(page, signed_in=True)
            page.click("[data-tab='positions']")
            page.wait_for_selector("#pos-week-details", state="attached")
            assert page.get_attribute("#pos-week-details", "open") is None
            page.click("#pos-week-details > summary")
            page.wait_for_function("document.getElementById('pos-week-card').innerText.includes('Week of')")
            txt = page.inner_text("#pos-week-card")
            assert "No trades opened or closed" in txt
            assert "NaN" not in txt and "undefined" not in txt
            browser.close()
    finally:
        proc.terminate()
        proc.wait()


def test_today_card_on_a_saturday_loads_history_and_dismisses():
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright
    import tests.test_pwa_positions as tp
    proc = tp._launch_server()
    tp.PORT = proc.port
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            tp._base_routes(page)
            tp._mock_worker(page, positions_rows=[{
                "trade_id": "z", "ticker": "ZZZ", "state": "closed", "entry_price": 10, "initial_stop": 9,
                "current_stop": 9, "initial_qty": 100, "remaining_qty": 100, "exit_price": 12,
                "entry_date": "2026-12-14", "closed_at": "2026-12-17T21:00:00Z", "sessions_since_close": 1}])
            # Saturday 2026-12-19 10:00 ET: the week of Dec 14–18 is "last week".
            page.add_init_script("(() => { const D = Date, t = D.parse('2026-12-19T15:00:00Z');"
                                 " window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(t); }"
                                 " static now() { return t; } }; })();")
            tp._boot(page, signed_in=True)
            page.wait_for_function("document.getElementById('today-week-body') && document.getElementById('today-week-body').innerText.includes('Week of')")
            txt = page.inner_text("#today-week")
            assert "Week of Dec 14" in txt and "ZZZ" in txt and "+2.00R" in txt
            assert "NaN" not in txt
            page.click("#today-week button[aria-label]")
            assert page.inner_text("#today-week").strip() == ""
            browser.close()
    finally:
        proc.terminate()
        proc.wait()


def test_week_card_closed_history_error_has_a_retry():
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright
    import tests.test_pwa_positions as tp
    proc = tp._launch_server()
    tp.PORT = proc.port
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            tp._base_routes(page)
            tp._mock_worker(page, positions_rows=[])
            calls = []

            def closed(route):
                calls.append(1)
                if len(calls) == 1:
                    route.fulfill(status=500, body="{}", content_type="application/json")
                else:
                    route.fulfill(status=200, body=json.dumps({"positions": []}), content_type="application/json")
            # Registered last, so it wins for the 60-session closed history only.
            page.route(lambda url: "state=closed&" in url, closed)
            tp._boot(page, signed_in=True)
            page.click("[data-tab='positions']")
            page.wait_for_selector("#pos-week-details", state="attached")
            page.click("#pos-week-details > summary")
            page.wait_for_selector("#pos-week-card .pos-week-retry")
            page.click("#pos-week-card .pos-week-retry")
            page.wait_for_function("document.getElementById('pos-week-card').innerText.includes('Week of')")
            assert len(calls) == 2
            browser.close()
    finally:
        proc.terminate()
        proc.wait()
