"""WHATS-NEW-2 (2026-12-22): What's New tags, partial-NEW logic, pictures on tap, the live demo,
the topic filter and Catch me up. Copy rules are in tests/test_guide_releases.py."""
import base64
import json
import re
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
