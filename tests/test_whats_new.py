"""WHATS-NEW-2 (2026-12-22): What's New tags, partial-NEW logic, pictures on tap, the live demo,
the topic filter and Catch me up. Copy rules are in tests/test_guide_releases.py."""
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
SHOT = json.loads((ROOT / "docs/releases.json").read_text())["releases"][0]["shots"][0]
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
    ctx = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    pg = ctx.new_page()
    pg.pics = []
    pg.on("request", lambda r: pg.pics.append(r.url) if ".webp" in r.url else None)
    pg.route(re.compile(r"^https?://(?!localhost)"), lambda r: r.abort())
    pg.route("**/releases.json", lambda r: r.fulfill(body=json.dumps(DOC), content_type="application/json"))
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


@pytest.mark.parametrize("note,labels,text", [
    ("Picks: a", ["Picks"], "a"), ("Today and Picks: a", ["Today", "Picks"], "a"),
    ("Picks, Morning, Lookup: a: b", ["Picks", "Morning", "Lookup"], "a: b"),
    ("Morning → Watchlist: a", ["Morning → Watchlist"], "a"),
    ("Lab → Stockbee v2 and the harness: a", ["Lab"], "Stockbee v2 and the harness: a"),
    ("Picks, Nowhere: a", [], "Picks, Nowhere: a"), ("no lead", [], "no lead"),
    ("constructor: a", [], "constructor: a")])
def test_note_tags(note, labels, text):
    html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    code = "".join(re.search(rf"    {p}.*?\n    \}};?\n", html, re.S).group(0) for p in ("const NAV_VIEWS = ", "function releaseNoteParts"))
    code += "".join(re.search(rf"    const {c} = .*?;[^\n]*\n", html, re.S).group(0) for c in ("RELEASE_NOTE_TABS", "RELEASE_NOTE_AREAS", "WN_SUB_MAX"))
    r = subprocess.run(["node", "-e", f"{code}\nconsole.log(JSON.stringify(releaseNoteParts({json.dumps(note)})))"],
                       capture_output=True, text=True, check=True)
    got = json.loads(r.stdout)
    assert [t["label"] for t in got["tags"]] == labels and got["text"] == text


def test_tidy_tool_reports_moves_and_rewordings():
    spec = importlib.util.spec_from_file_location("whatsnew", ROOT / "scripts/dev/whatsnew.py")
    wn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wn)
    base = {"releases": [{"title": "A", "date": "2026-12-20", "notes": ["Picks: one", "Charts: slide to read a day"]},
                         {"title": "B", "date": "2026-12-01", "notes": ["Lab: z"]}]}
    head = {"releases": [{"title": "C", "date": "2026-12-21", "notes": ["Charts: slide to read any day", "Picks: one"]},
                         {"title": "B", "date": "2026-12-01", "notes": ["Lab: z"]}]}
    moved, gone = wn.compare(base, head)
    assert moved == 1 and [(a, b) for a, b, _ in gone] == [("Charts: slide to read a day", "Charts: slide to read any day")]
    assert [r["title"] for r in wn.recent(head)] == ["C"]
