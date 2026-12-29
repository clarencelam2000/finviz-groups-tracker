"""VARS-DAYS in the browser: Leaders → Stocks sort, column and mark, the saved choice, an older radar file, and the Lookup card."""
import json
import shutil
import subprocess

import pytest
from playwright.sync_api import sync_playwright

from tests.test_pwa_leaders import INDEX, _padded, _page

VARS = {"date": "2026-12-11", "n": 170, "sessions": 126, "min_rs": 90, "few": 59, "items": {"BBB": [71, 12, 5], "AAA": [58, 166, 1]}}


def _syms(page):
    return page.eval_on_selector_all(".leader-stock .leader-chip, .leader-stock button[data-sym]", "els => [...new Set(els.map(e => e.dataset.sym))]")


def test_sort_column_mark_and_saved_choice(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), "vars": VARS})
        page.wait_for_selector(".leader-row")
        assert page.locator(".leader-by").count() == 0                       # groups view keeps its own sorts
        page.click(".leader-mode[data-mode='stocks']")
        assert _syms(page) == ["AAA", "DDD", "BBB"] and page.locator(".leader-vars").count() == 0
        assert page.locator(".leader-few").count() == 1 and "58 of 126" in page.inner_text(".leader-few")   # shown in RS order too
        page.click(".leader-by[data-by='vars']")
        assert _syms(page) == ["BBB", "AAA", "DDD"]                          # most days first, unranked last
        assert page.locator(".leader-vars").all_inner_texts() == ["71", "58", "—"]
        assert "+1.7%" in page.inner_text(".leader-vars-note") and "−3.9%" in page.inner_text(".leader-vars-note")
        assert json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))["by"] == "vars"
        assert errors == []
        b.close()


def test_an_older_radar_file_keeps_rs_order(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, _padded())
        page.wait_for_selector(".leader-row")
        page.evaluate("localStorage.setItem('fvt_leaders_prefs_v1', JSON.stringify({mode: 'stocks', by: 'vars'}))")   # chosen on a newer file
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-stock")
        assert _syms(page) == ["AAA", "DDD", "BBB"]
        assert page.locator(".leader-by, .leader-few, .leader-vars").count() == 0 and errors == []
        b.close()


_CARD = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); if (i < 0 || j < 0) throw new Error(a); return s.slice(i, j); };
const state = JSON.parse(process.argv[2]);
const escapeHtml = String, guideInfoBtn = () => '', _rlDay = String;
const templateRadarData = () => state.radarData;
const radarName = (d, t) => { const r = (d.names || {})[t]; return r ? Object.fromEntries(d.name_fields.map((k, i) => [k, r[i]])) : null; };
eval(grab('    const VARS_DAYS_HISTORY', '    // Thresholds for the Rotation').replace('const ', 'var ')
  + grab('    function varsData()', '    // The "M40 #k" chip').replace(/^    const /gm, '    var '));
console.log(JSON.stringify(process.argv.slice(3).map(t => varsCardHtml(t))));
"""


def _with(fields):
    """_padded() with extra name fields: {field: {ticker: value}}."""
    d = _padded()
    d["name_fields"] = d["name_fields"] + list(fields)
    d["names"] = {t: row + [fields[k].get(t) for k in fields] for t, row in d["names"].items()}
    return d


def test_every_stock_has_a_count_and_only_the_tested_ones_are_bright(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_with({"vd": {"AAA": 58, "BBB": 71, "DDD": 64}}), "vars": VARS})
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        page.click(".leader-by[data-by='vars']")
        assert _syms(page) == ["BBB", "DDD", "AAA"] and page.locator(".leader-vars").all_inner_texts() == ["71", "64", "58"]
        assert ["text-slate-500" in c for c in page.eval_on_selector_all(".leader-vars", "e => e.map(x => x.className)")] == [False, True, False]
        assert "Grey counts" in page.inner_text(".leader-vars-note")
        page.click(".leader-more-screens summary")
        page.fill(".scr-range[data-k='vd'] input >> nth=0", "60")
        page.dispatch_event(".scr-range[data-k='vd'] input >> nth=0", "change")
        assert _syms(page) == ["BBB", "DDD"] and errors == []
        b.close()


def test_market_cap_filter_and_sort(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, _with({"mc": {"AAA": 850, "BBB": 4721}}))
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        assert page.locator(".leader-cap-note").count() == 0                # says nothing until the number decides something
        page.click(".leader-by[data-by='cap']")
        assert _syms(page) == ["BBB", "AAA", "DDD"] and page.locator(".leader-mcap").all_inner_texts() == ["$4.7B", "$850M", "—"]
        assert "listed last" in page.inner_text(".leader-cap-note")
        page.click(".leader-by[data-by='capup']")                            # the same button again: smallest first
        assert _syms(page) == ["AAA", "BBB", "DDD"]
        page.fill(".leader-cap input >> nth=0", "1")
        page.dispatch_event(".leader-cap input >> nth=0", "change")
        assert _syms(page) == ["BBB"] and "left out" in page.inner_text(".leader-cap-note")
        assert not page.evaluate("document.querySelector('.leader-more-screens').open")   # it isn't in there
        saved = json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))
        assert saved["by"] == "capup" and saved["scr"]["rr"]["mc"] == {"min": 1, "max": None} and errors == []
        b.close()


def test_a_radar_without_caps_ignores_a_saved_cap_filter(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, _padded())
        page.wait_for_selector(".leader-row")
        assert page.locator(".leader-cap").count() == 0
        page.evaluate("localStorage.setItem('fvt_leaders_prefs_v1', JSON.stringify({mode: 'stocks', by: 'cap', scr: {ttMin: 8, rr: {mc: {min: 5, max: null}}}}))")
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-stock")
        assert _syms(page) == ["AAA", "DDD", "BBB"] and page.locator(".leader-cap").count() == 1 and errors == []   # still there to clear
        b.close()


def _cards(state, *tickers):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _CARD, str(INDEX), json.dumps(state), *tickers], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_lookup_card():
    few, many, none = _cards({"radarWaves": {"vars": VARS}, "radarData": None}, "AAA", "bbb", "ZZZ")
    assert "58 of the last 126" in few and "#166 of 170" in few and "34% of these fell 30%+" in few and "stocks 23%" in few
    assert "−3.9%" in few.split('data-on="1"')[1].split("</div></div>")[0]
    assert "few big days" not in many and "+1.7%" in many.split('data-on="1"')[1].split("</div></div>")[0]
    assert none == ""
    assert _cards({"radarWaves": {"schema": 10}, "radarData": None}, "AAA") == [""]          # older file
    assert _cards({"radarWaves": False, "radarData": {"vars": VARS}}, "AAA") != [""]         # waves failed, full file loaded


def test_lookup_shows_the_count_alone_outside_the_tested_set():
    d = {"vars": VARS, "name_fields": ["rs", "vd"], "names": {"LOW": [62, 55], "THIN": [95, 70], "NEW": [62, None]}}
    low, thin, new = _cards({"radarWaves": None, "radarData": d}, "LOW", "THIN", "NEW")
    assert "55 of the last 126" in low and "this one is RS 62" in low and "%" not in low
    assert "70 of the last 126" in thin and "$20M+ a day" in thin and new == ""


# VARS-SWITCH (2026-12-29, radar schema 14): the big-company switch line, the $5B+ top-third sort and mark, and the Lookup line.
SWITCH = {"date": "2026-12-11", "state": "fading", "mega": 2.98, "p_mega": 0.822, "mega_names": 2053, "fast": -0.23, "p_fast": 0.343,
          "lists": 13, "floor_m": 5000, "mega_low": 0.333, "fast_on": 0.0, "n_big": 2, "big": {"BBB": 3, "AAA": 1}}


def test_big_company_switch_line_sort_and_mark(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), "vars": VARS, "vars_switch": SWITCH})
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        assert page.get_attribute(".vars-switch", "data-state") == "fading"
        t = page.inner_text(".vars-switch")
        assert "Fading" in t and "82nd of its past" in t and "−0.2 pts" in t and "2.7 points" in t and "12.7 since 2024" in t
        assert page.locator(".leader-bigtop").count() == 1                   # the mark shows in RS order too
        page.click(".leader-by[data-by='big']")
        assert _syms(page) == ["BBB"] and "(1 of 2)" in page.inner_text(".leader-big-note")
        assert json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))["by"] == "big" and errors == []
        b.close()


def test_without_the_switch_there_is_no_big_sort(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), "vars": VARS})
        page.wait_for_selector(".leader-row")
        page.evaluate("localStorage.setItem('fvt_leaders_prefs_v1', JSON.stringify({mode: 'stocks', by: 'big'}))")
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-stock")
        assert _syms(page) == ["AAA", "DDD", "BBB"] and page.locator(".vars-switch, .leader-by[data-by='big'], .leader-bigtop").count() == 0
        assert errors == []
        b.close()


def test_lookup_card_names_the_third_and_the_switch():
    top, low = _cards({"radarWaves": {"vars": VARS, "vars_switch": SWITCH}, "radarData": None}, "BBB", "AAA")
    assert "Top third" in top and "of tonight's 2 $5B+ RS 90+ stocks" in top and 'data-state="fading"' in top
    assert "Bottom third" in low
    alone, = _cards({"radarWaves": {"vars": VARS}, "radarData": None}, "BBB")
    assert "vars-switch" not in alone and "vars-big" not in alone
