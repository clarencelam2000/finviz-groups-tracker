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
eval(grab('    const VARS_DAYS_HISTORY', '    // Thresholds for the Rotation').replace('const ', 'var ')
  + grab('    function varsData()', '    // The "M40 #k" chip').replace(/^    const /gm, '    var '));
console.log(JSON.stringify(process.argv.slice(3).map(t => varsCardHtml(t))));
"""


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
