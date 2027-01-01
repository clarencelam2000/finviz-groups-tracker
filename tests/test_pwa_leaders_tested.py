"""SCREEN-TESTED-LISTS in the browser: the nightly lists as Leaders switches, saved in a scan, and what a missing list does."""
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.test_pwa_leaders import _padded, _page

ROOT = Path(__file__).resolve().parents[1]
BLOCKS = {"emergence": {"items": {"AAA": {"p": 5}, "CCC": {"p": 6}, "BBB": {"p": 4}}},
          "fallen": {"items": {}, "armed": {"CCC": {}}},
          "character": {"date": "2026-12-11", "rules": {"held": 3, "rs": 60, "sessions": 5, "turn": 10}, "broke": {"AAA": {"d": "2026-12-09", "held": 4, "days": 2, "c": 50}},
                        "turn": {"s50": {"up": {"BBB": 1}, "down": {"CCC": 3}}, "e21": {"up": {}, "down": {}}}},
          "vars": {"date": "2026-12-11", "n": 170, "sessions": 126, "min_rs": 90, "few": 59, "items": {"AAA": [58, 166, 1]}}}


def _syms(page):
    return page.eval_on_selector_all(".leader-stock > button[data-sym]", "els => els.map(e => e.dataset.sym)")


def _chip(page, k):
    return page.locator(f".scr-tested-btn[data-tested={k}]")


def test_lists_filter_combine_and_save(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), **BLOCKS})
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        assert _chip(page, "early").inner_text().endswith("1 of 2")            # AAA passes 8/8, CCC doesn't; 4 of 6 isn't on the list
        assert "Early leader" in page.inner_text(".leader-tested")             # named on its row before any filter
        _chip(page, "early").click()
        assert _syms(page) == ["AAA"] and _chip(page, "early").get_attribute("aria-pressed") == "true"
        _chip(page, "few").click()
        assert _syms(page) == ["AAA"]                                          # on both lists
        saved = json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))["scr"]
        assert saved["tested"] == ["early", "few"]
        _chip(page, "early").click()
        _chip(page, "few").click()
        assert "tested" not in json.loads(page.evaluate("localStorage.getItem('fvt_leaders_prefs_v1')"))["scr"]
        assert errors == []
        b.close()


def test_a_list_the_template_hides_offers_any_and_a_missing_list_says_so(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), **BLOCKS})
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        _chip(page, "armed").click()
        assert _syms(page) == [] and page.inner_text(".leader-tested-hint").startswith("1 match without Trend template ≥ 8/8")
        page.click(".leader-tested-hint button")
        assert _syms(page) == ["CCC"] and page.locator(".leader-tested-hint").count() == 0
        _chip(page, "few").click()
        page.click(".leader-choice[data-key=ttMin][data-v='8']")
        assert _syms(page) == [] and page.locator(".leader-tested-hint").count() == 0   # on no list pair: Any wouldn't help
        _chip(page, "few").click()
        _chip(page, "armed").click()
        _chip(page, "rested").click()                                          # this file has no rested block
        assert "no list tonight" in _chip(page, "rested").inner_text() and _syms(page) == []
        page.evaluate("localStorage.setItem('fvt_leader_scans_v1', JSON.stringify([{id: 's1', name: 'Rested', scr: {ttMin: 0, tested: ['rested']}, seen: {date: '2026-12-01', syms: []}}]))")
        page.evaluate("switchTab('today', true)")
        page.wait_for_selector(".today-scan")
        assert "no list" in page.inner_text(".today-scan") and "new" not in page.inner_text(".today-scan")
        assert errors == []
        b.close()


def test_change_of_character_filters_leaders_and_has_its_card_in_lookup(static_server):
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), **BLOCKS})
        # without this the checkout's own nightly waves file, with the real list, wins over the made-up one
        page.route("**/radar_waves.json", lambda r: r.fulfill(status=404, body=""))
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        _chip(page, "broke50").click()
        assert _syms(page) == ["AAA"]
        assert _chip(page, "cc_s50_up").inner_text().split()[-3:] == ["1", "of", "1"]                # what the second step brings, not what's already shown
        _chip(page, "cc_s50_up").click()
        assert sorted(_syms(page)) == ["AAA", "BBB"]                           # either stage
        note = page.inner_text(".scr-two-step")
        assert "+0.34R" in note and "+0.67R" in note and "345 trades" in note
        _chip(page, "broke50").click()
        _chip(page, "cc_s50_up").click()
        assert page.locator(".scr-two-step").count() == 0
        _chip(page, "cc_s50_down").click()
        assert "AAA" not in _syms(page)
        page.evaluate("__lookupSym('AAA')")
        page.wait_for_selector(".char-card")
        t = " ".join(page.inner_text(".char-card").split())
        assert "had held it down 4 times" in t and "broke above on Dec 9 and is above it now" in t
        H = json.loads((ROOT / "knowledge/character_change/card_numbers.json").read_text())
        assert f"+{H['flag']['r']:.2f}R" in t and f"+{H['rest']['r']:.2f}R" in t and f"{H['flag']['n']:,} trades" in t
        assert "in 9 of 9 years; lost money in 2018, 2021, 2022, 2026" in t
        assert errors == []
        b.close()


def test_the_stated_numbers_are_the_studys():
    js = re.search(r"const CC_HISTORY = (.*?);\n", (ROOT / "docs/index.html").read_text())[1]
    assert json.loads(js) == json.loads((ROOT / "knowledge/character_change/card_numbers.json").read_text())
    for const, name in (("WEEK_HISTORY", "week_numbers"), ("CC_BREADTH", "early_numbers")):
        js = re.search(rf"const {const} = (.*?);\n", (ROOT / "docs/index.html").read_text())[1]
        assert json.loads(js) == json.loads((ROOT / f"knowledge/character_change/{name}.json").read_text())


def test_back_over_the_30_week_filters_marks_and_has_its_card(static_server):
    blocks = json.loads(json.dumps(BLOCKS))
    blocks["character"] |= {"above200": 43.5, "w30": {"BBB": {"d": "2026-12-11", "under": 5, "rs": 85, "days": 0, "c": 50, "both": 1}}, "week": {"ma": 30, "rs": 75, "top": 90, "sessions": 5}}
    H = json.loads((ROOT / "knowledge/character_change/week_numbers.json").read_text())
    with sync_playwright() as p:
        b, page, errors = _page(p, static_server, {**_padded(), **blocks})
        page.route("**/radar_waves.json", lambda r: r.fulfill(status=404, body=""))
        page.reload(wait_until="domcontentloaded")
        page.click('.tab-btn[data-tab="themes"]')
        page.wait_for_selector(".leader-row")
        page.click(".leader-mode[data-mode='stocks']")
        _chip(page, "w30").click()
        assert _syms(page) == ["BBB"]
        page.evaluate("__lookupSym('BBB')")
        page.wait_for_selector(".w30-card")
        t = " ".join(page.inner_text(".w30-card").split())
        s = H["steps"][2]
        assert f"after 5 weeks under. RS 85 that week. A 50-day that had held it down broke just before: +{H['midBoth']['r']:.2f}R a trade at this RS" in t
        assert f"RS 75–89 · this stock +{s[1]['r']:.2f}R ({s[1]['n']:,}) vs −{-s[2]['r']:.2f}R" in t
        assert errors == []
        page.evaluate("__lookupSym('AAA')")
        page.wait_for_selector(".char-breadth")
        assert page.locator(".w30-card").count() == 0
        assert "(tonight 44%)" in page.inner_text(".char-breadth") and "35–50% · tonight" in page.inner_text(".char-breadth")
        b.close()


def test_the_gap_trades_names_are_two_switches_with_their_prices(static_server):
    """GAP-SURFACES: the names on Today's gap card, calm and not, and "no list" when the checks are from another evening."""
    it = {"k": 1, "ind": "X", "pl": 1, "n": 5, "corr": .5, "p": "rest", "l": "mid", "c": 100.0, "ext": 1.0, "hi": 102.5, "lo": 97.25, "up": 1}
    radar = {**_padded(), "stack": {"date": "2026-12-11", "rules": {"ext_max_atr": 4}, "names": {"AAA": {**it, "atr": 2.0}, "CCC": {**it, "atr": 6.0}}}}
    k = {"ext": 1.0, "etf": "XBI", "r": 0.6, "x": 1.0}
    gc = {"schema": 1, "date": "2026-12-11", "qqq": {"date": "2026-12-11", "below": 9.0, "worst": 12.0, "zone": True, "out": True, "on_sessions": 3, "last_on": None},
          "names": {"AAA": {**k, "n": 2, "k": [1, 1, 0]}, "CCC": {**k, "n": 3, "k": [1, 1, 1]}}}
    for date, now, want in (("2026-12-11", "2026-12-12T15:00:00Z", True), ("2026-12-10", "2026-12-12T15:00:00Z", False), ("2026-12-11", "2026-12-14T23:00:00Z", False)):   # the last one: that session has closed
        with sync_playwright() as p:
            b, page, errors = _page(p, static_server, radar, gap={**gc, "date": date}, now=now)
            page.wait_for_selector(".leader-row")
            page.click(".leader-mode[data-mode='stocks']")
            if not want:
                assert "no list tonight" in _chip(page, "gapcalm").inner_text()
            else:
                _chip(page, "gapcalm").click()
                assert _syms(page) == ["AAA"]
                _chip(page, "gapcalm").click()
                _chip(page, "gapbig").click()
                page.click(".leader-choice[data-key=ttMin][data-v='0']")
                assert _syms(page) == ["CCC"]
            assert errors == []
            b.close()
