"""WHATS-NEW-2 (2026-12-22): What's New tags, partial-NEW logic, pictures on tap, the live demo,
the topic filter and Catch me up. Copy rules are in tests/test_guide_releases.py."""
import base64
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
# A 1x1 webp, served for every picture, so the test needs none of the files in docs/whatsnew/.
WEBP = base64.b64decode("UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA")
SHOT = {"src": "whatsnew/a.webp", "before": "whatsnew/b.webp", "w": 780, "h": 1688, "cap": "Before and after"}
OLD_NOTES = ["Picks: old one", "Charts: old two"]
DOC = {"current": "2026.12.03", "releases": [
    {"version": "2026.12.03", "date": "2026-12-03", "title": "Pictures", "tag": "feature", "why": "A <b>pitch</b>.",
     "go": "#themes/leaders", "shots": [SHOT], "demo": "chart-tools", "notes": ["Charts: fresh", "Morning → Watchlist: w"]},
    {"version": "2026.12.02", "date": "2026-12-02", "title": "Grew", "tag": "feature", "tab": "picks",
     "notes": OLD_NOTES[:1] + ["Picks, Morning: added"]},
    {"version": "2026.12.01.5", "date": "2026-12-01", "title": "Only moved", "tag": "fix", "notes": OLD_NOTES[1:]},
    {"version": "2026.12.01", "date": "2026-12-01", "title": "Seen", "tag": "fix", "notes": ["Fixes: x"]}]}


def _note_hash(text):
    """releaseNoteHash() in docs/index.html: djb2-xor, 32-bit, base 36."""
    h = 5381
    for ch in text:
        h = (h * 33 ^ ord(ch)) & 0xFFFFFFFF
    out = ""
    while h:
        h, d = divmod(h, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[d] + out
    return out


@pytest.fixture(scope="module")
def browser_url():
    srv = start_static_server(ROOT / "docs")
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b, srv.url
        b.close()
    srv.terminate()
    srv.wait()


@pytest.fixture
def page(browser_url):
    b, url = browser_url
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, service_workers="block")
    pg = ctx.new_page()
    pg.pics = []
    pg.on("request", lambda r: pg.pics.append(r.url) if ".webp" in r.url else None)
    pg.route(re.compile(r"^https?://(?!localhost)"), lambda r: r.abort())
    pg.route("**/releases.json", lambda r: r.fulfill(body=json.dumps(DOC), content_type="application/json"))
    pg.route("**/whatsnew/*.webp", lambda r: r.fulfill(body=WEBP, content_type="image/webp"))
    n = 60
    bars = {"d": [f"2026-{9 + i // 28:02d}-{i % 28 + 1:02d}" for i in range(n)], "o": [100 + i for i in range(n)],
            "h": [102 + i for i in range(n)], "l": [99 + i for i in range(n)], "c": [101 + i for i in range(n)], "v": [1e6] * n}
    pg.route("**/bars?t=*", lambda r: r.fulfill(body=json.dumps({"bars": bars}), content_type="application/json",
                                              headers={"access-control-allow-origin": "*"}))
    # The user last looked at 2026.12.01 and had seen OLD_NOTES then.
    seen = {"fvt_intro_seen_v3": "true", "fvt_seen_release_v1": "2026.12.01",
            "fvt_seen_notes_v1": json.dumps([_note_hash(n) for n in OLD_NOTES + ["Fixes: x"]])}
    pg.add_init_script(f"if (location.protocol !== 'about:') Object.entries({json.dumps(seen)}).forEach(([k, v]) => localStorage.setItem(k, v))")
    pg.goto(url)
    pg.wait_for_selector("#hub-dot:not(.hidden)", state="attached")
    pg.locator("#hub-btn").click()
    pg.wait_for_selector(".wn-entry")
    yield pg
    ctx.close()


def test_new_badges_count_added_bullets_and_ignore_moves(page):
    badges = [page.locator(f".wn-entry[data-version='{r['version']}'] .wn-badge").all_inner_texts() for r in DOC["releases"]]
    assert badges == [["NEW"], ["+1 NEW"], [], []]
    assert "2 updates since you last looked" in page.locator("#hub-body").inner_text()
    assert page.locator(".wn-entry[data-version='2026.12.02'] li:has(.wn-fresh)").all_text_contents() == ["NEWPicksMorningadded"]


def test_pictures_load_only_on_tap_and_compare_slides(page):
    assert page.pics == []
    page.locator("[data-wn-shots]").click()
    page.wait_for_function("[...document.querySelectorAll('.wn-shots img')].length === 2 && [...document.querySelectorAll('.wn-shots img')].every(i => i.naturalWidth)")
    assert len(page.pics) == 2
    page.locator(".wn-cmp-in").fill("20")
    assert page.locator(".wn-cmp").evaluate("e => e.style.getPropertyValue('--wn-cut')") == "20%"


def test_pitch_is_escaped_and_open_goes_to_the_exact_view(page):
    assert page.locator(".wn-why").inner_text() == "A <b>pitch</b>."
    page.locator("button:has-text('Open Themes → Leaders')").click()
    page.wait_for_selector("#tab-themes:not(.hidden)", state="attached")
    assert page.evaluate("location.hash") == "#themes/leaders"


def test_topic_filter_lists_matching_bullets_only(page):
    page.locator("[data-wn-area='Charts']").click()
    assert page.locator(".wn-entry li").all_inner_texts() == ["fresh", "old two"]
    assert "2 changes in 2 updates" in page.locator("#hub-body").inner_text()
    page.locator("[data-wn-area='all']").click()
    assert page.locator(".wn-entry").count() == 4


def test_demo_is_the_real_chart_with_the_ruler_open(page):
    page.locator("[data-wn-demo]").click()
    page.wait_for_selector("#wn-demo-chart .pc-rl-h", timeout=8000)
    page.locator("#wn-demo-chart .pc-rl-in[data-k='s']").fill("150")
    page.wait_for_function("document.querySelector('#wn-demo-chart .pc-rl-sum').textContent.includes('Risk $10.00')")


def test_catch_me_up_shows_only_what_is_new_and_back_closes_it(page):
    page.locator("[data-tab='picks']").evaluate("e => e.click()")  # a screen for Back to go to
    page.locator("[data-wn-story]").click()
    story = page.locator("#wn-story")
    assert "1 of 2" in story.inner_text() and "Pictures" in story.inner_text()
    page.keyboard.press("ArrowRight")
    assert "Grew" in story.inner_text() and "added" in story.inner_text() and "old one" not in story.inner_text()
    page.keyboard.press("ArrowLeft")
    assert "1 of 2" in story.inner_text()
    page.go_back()
    page.wait_for_selector("#wn-story", state="detached")
    assert page.locator("#hub-overlay:not(.hidden)").count() == 1
    page.locator("[data-wn-story]").click()
    story.locator("[data-st='1']").click()
    story.locator("[data-st='1']").click()  # Done
    assert story.count() == 0


def _swipe(page, x0, x1, y):
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y}]})
    for k in range(1, 9):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * k / 8, "y": y}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def test_swipe_on_the_slide_body_changes_the_slide(page):
    # Tailwind is blocked here, so set by hand what matters: full-screen (touches need on-screen
    # points) and the slide body as its own scroller (that is what made the browser take the swipe).
    page.add_style_tag(content="#wn-story { position: fixed; inset: 0; z-index: 99; }"
                               "#wn-story .overflow-y-auto { height: 60vh; overflow-y: auto; }")
    page.locator("[data-wn-story]").click()
    body = page.locator("#wn-story h2").bounding_box()
    y = body["y"] + body["height"] / 2
    _swipe(page, 300, 60, y)
    page.wait_for_function("document.getElementById('wn-story').innerText.includes('2 of 2')", timeout=5000)
    _swipe(page, 60, 300, y)
    page.wait_for_function("document.getElementById('wn-story').innerText.includes('1 of 2')")


def test_story_keeps_focus_and_search_stays_shut(page):
    page.locator("[data-wn-story]").click()
    page.keyboard.press("/")
    assert page.locator("#qs-overlay.hidden").count() == 1
    page.locator("#wn-story [data-st='1']").focus()
    page.keyboard.press("Enter")
    assert "2 of 2" in page.locator("#wn-story").inner_text()
    page.keyboard.press("Enter")
    assert page.locator("#wn-story").count() == 0


def test_replay_demo_buys_sells_and_shows_what_if(page):
    """The practice trade's own buttons, on the real full-screen Replay."""
    doc = json.loads(json.dumps(DOC))
    doc["releases"][0]["demo"] = "replay"
    page.route("**/releases.json", lambda r: r.fulfill(body=json.dumps(doc), content_type="application/json"))
    n = 130
    bars = {"d": [str(date(2026, 1, 1) + timedelta(days=i)) for i in range(n)], "v": [1e6] * n,
            **{k: [x + i for i in range(n)] for k, x in {"o": 100, "h": 102, "l": 99, "c": 101}.items()}}
    page.route("**/bars?t=*", lambda r: r.fulfill(body=json.dumps({"bars": bars}), content_type="application/json",
                                                headers={"access-control-allow-origin": "*"}))
    page.reload()
    page.locator("#hub-btn").evaluate("e => e.click()")
    page.locator("[data-wn-demo]").first.evaluate("e => e.click()")
    page.locator(".wn-replay-practice").evaluate("e => e.click()")
    full = lambda sel: page.locator("#chart-full " + sel)
    tap = lambda sel: full(sel).first.evaluate("e => e.click()")
    text = lambda: full(".pc-replay-trade").inner_text()
    assert "tap Buy at close" in text()
    tap(".pc-practice-buy")
    assert "bought" in text() and "0 sessions" in text() and full(".pc-practice-sell").is_disabled()
    tap(".pc-replay-next")
    assert "1 session " in text()
    page.evaluate("window.__same = 1; navigator.serviceWorker && navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {type: 'SW_RELOAD'}}))")
    tap(".pc-practice-some")
    assert full(".pc-practice-part").all_inner_texts() == ["15%", "25%", "33%", "50%"]
    tap(".pc-practice-part")
    assert "15% sold early" in text()
    tap(".pc-practice-sell")
    sold = text()
    assert "sold" in sold and full(".pc-practice-buy").count() == 1
    tap(".pc-replay-next")
    assert text() == sold
    page.evaluate("__pcReplayStep(-1);__pcReplayStep(-1)")
    assert "sold" not in text() and "bought" in text()
    page.wait_for_timeout(1700)
    assert page.evaluate("window.__same") == 1                      # a new version waits for the replay
    page.evaluate("__pcFullClose()")
    if page.evaluate("!!navigator.serviceWorker"):
        page.wait_for_function("window.__same === undefined", timeout=6000)


def test_what_if_demo_runs_on_a_sample_trade(page):
    page.locator("[data-wn-demo]").click()                          # loads the prices the sample is built on
    page.wait_for_selector("#wn-demo-chart .pc-rl-h", timeout=8000)
    page.evaluate("wnReplayDemo('what')")
    page.locator("#chart-full .pc-what-skip").evaluate("e => e.click()")
    text = page.locator("#chart-full .pc-what-text").inner_text()
    assert "no sale" in text and "whole trade" in text


def test_a_new_version_never_stores_the_browsers_old_page():
    assert "new Request(u, { cache: 'reload' })" in (ROOT / "docs" / "sw.js").read_text()


def test_practice_back_buying_again_and_a_nudged_entry(page):
    text = lambda: page.locator("#chart-full .pc-replay-trade").inner_text()
    n = 130
    bars = {"d": [str(date(2026, 1, 1) + timedelta(days=i)) for i in range(n)], "v": [1e6] * n,
            **{k: [x + (i if i < 100 else 200 - i * 1.0) for i in range(n)] for k, x in {"o": 100, "h": 102, "l": 99, "c": 101}.items()}}
    page.route("**/bars?t=*", lambda r: r.fulfill(body=json.dumps({"bars": bars}), content_type="application/json",
                                                headers={"access-control-allow-origin": "*"}))
    page.reload()
    page.locator("#hub-btn").evaluate("e => e.click()")
    page.locator("[data-wn-demo]").evaluate("e => e.click()")
    page.wait_for_selector("#wn-demo-chart .pc-rl-h", state="attached", timeout=8000)
    page.evaluate("wnReplayDemo('practice')")
    # Undone with Back: no order is left behind for Next to place.
    page.evaluate("__pcPracticeBuy();__pcReplayStep(-1);__pcReplayStep(1)")
    assert "tap Buy at close" in text() and page.locator("#chart-full .pc-rl-h").count() == 0
    # The button follows a typed price; on its own day the order can still be re-priced.
    lo, hi = page.evaluate("(() => { const r = document.querySelector('#chart-full .pc-practice-buy').textContent.match(/[\\d.]+$/)[0]; return [r - 1, +r + 0.5]; })()")
    page.evaluate("__pcRulerToggle('pc-full')")
    page.evaluate(f"__pcRulerSet('pc-full', 'e', {lo});__pcRulerSet('pc-full', 's', {lo - 9})")
    assert page.locator("#chart-full .pc-practice-buy").inner_text() == f"Buy at {lo:.2f}"
    page.evaluate("__pcReplayStep(1);__pcReplayStep(-1)")
    assert f"at {lo:.2f} during the day" in text()
    page.evaluate(f"__pcRulerSet('pc-full', 'e', {hi}, true);__pcReplayStep(1)")
    assert f"at {hi:.2f} during the day" in text()
    page.locator("#chart-full .pc-practice-sell").evaluate("e => e.click()")
    page.evaluate("for (let i = 0; i < 3; i++) __pcReplayStep(-1)")        # before the trade: it is gone
    # A nudged Entry handle doesn't throw the trade away.
    page.evaluate("__pcPracticeBuy();__pcReplayStep(1)")
    held = text()
    page.evaluate("__pcRulerSet('pc-full', 'e', 150.5, true);__pcReplayStep(1);__pcReplayStep(-1)")
    assert text() == held and "bought" in held
    # Stopped out on the way down; the next buy gets its own stop.
    page.evaluate("for (let i = 0; i < 27; i++) __pcReplayStep(1)")
    assert "stopped" in text()
    page.evaluate("__pcReplayStep(-3)") if "latest" in page.locator("#chart-full .pc-replay-read").inner_text() else None
    old = page.locator("#chart-full .pc-rl-in[data-k='s']").input_value()
    page.evaluate("__pcPracticeBuy()")
    assert page.locator("#chart-full .pc-rl-in[data-k='s']").input_value() != old


def test_a_new_version_waits_for_an_open_form(page):
    """The Log a trade form, typed in and then left: reloading would lose the draft."""
    if not page.evaluate("!!navigator.serviceWorker"):
        pytest.skip("no service worker here")
    page.evaluate("manualOpenFromLookup('NVDA')")
    page.wait_for_selector("text=/log (it|a|this)/i", state="attached", timeout=8000)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.evaluate("window.__same = 1; navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {type: 'SW_RELOAD'}}))")
    page.wait_for_timeout(2000)
    assert page.evaluate("window.__same") == 1
    page.evaluate("manualCloseForm()")
    page.wait_for_function("window.__same === undefined", timeout=6000)


def test_replay_on_a_phone_with_a_year_of_uneven_prices_settles(page):
    """#675: the Buy button's label update made the bar and the chart height redraw each other forever."""
    n = 251
    c = [round(500 + 60 * ((i * 37 % 101) / 101) + i * 0.7, 4) for i in range(n)]
    bars = {"d": [str(date(2026, 1, 1) + timedelta(days=i)) for i in range(n)], "v": [5e7 + i * 1e5 for i in range(n)], "c": c,
            "o": [x - 2.1 for x in c], "h": [x + 4.03 for x in c], "l": [x - 5.02 for x in c]}
    page.route("**/bars?t=*", lambda r: r.fulfill(body=json.dumps({"bars": bars}), content_type="application/json",
                                                headers={"access-control-allow-origin": "*"}))
    page.set_viewport_size({"width": 393, "height": 800})
    page.set_default_timeout(8000)
    page.reload()
    page.locator("#hub-btn").evaluate("e => e.click()")
    page.locator("[data-wn-demo]").evaluate("e => e.click()")
    page.wait_for_selector("#wn-demo-chart .pc-rl-h", state="attached")
    page.evaluate("wnReplayDemo('practice')")
    page.evaluate("window.__n = 0; new MutationObserver(() => { window.__n++; }).observe(document.querySelector('#chart-full .pc-replay-bar'), { childList: true })")
    page.wait_for_timeout(600)
    # A redraw with nothing changed must not rebuild the bar: with the real styles each rebuild asks for another redraw.
    page.evaluate("__pcRulerToggle('pc-full');__pcRulerToggle('pc-full')")
    page.wait_for_timeout(100)
    page.evaluate("window.__n = 0; __pcRulerToggle('pc-full'); __pcRulerToggle('pc-full')")
    page.wait_for_timeout(100)
    assert page.evaluate("window.__n") == 0
    page.evaluate("__pcReplayStep(1);__pcRulerToggle('pc-full')")
    buy = page.locator("#chart-full .pc-practice-buy")
    e = float(buy.inner_text().split()[-1]) - 1
    page.evaluate(f"__pcRulerSet('pc-full', 'e', {e})")
    assert buy.inner_text() == f"Buy at {e:.2f}"
    page.evaluate("__pcRulerToggle('pc-full')")                      # ruler closed: the close again
    assert buy.inner_text().startswith("Buy at close")
