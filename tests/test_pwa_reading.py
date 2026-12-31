"""LAB-READING in the browser: the list, a write-up with tables and a chart, Back, links between write-ups, a failed file, and text that tries to be HTML."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from tests.static_server import start_static_server
from tests.test_pwa_lab_tab import LAB, _page

ROOT = Path(__file__).resolve().parent.parent
INDEX = {"schema": 1, "items": [
    {"id": "story", "kind": "dossier", "title": "The story", "added": "2026-12-30", "topic": "entries", "lead": "A lead line", "mins": 4, "path": "dossiers/story.md", "lab": "a"},
    {"id": "gap-2026-12", "kind": "study", "title": "Gap study", "added": "2026-12-30", "topic": "entries", "lead": "", "mins": 9, "path": "gap-2026-12.md"},
    {"id": "vars-2026-12", "kind": "study", "title": "VARS study", "added": "2026-12-28", "topic": "leaders", "lead": "", "mins": 9, "path": "vars-2026-12.md"}]}
STORY = """---
title: The story
---

## One

First **bold** line
continues with *slant* and 2 * 3 * 4. <img src=x onerror=alert(1)> [bad](javascript:alert(1)) `a_b_c`

| What | R |
|---|---|
| **Near** | +0.22R |
| a \\| b | −0.05R |

- item one
  goes on
- item two

3. third
4. fourth

## Two

```chart
{"type":"bar","title":"T","labels":["x","y"],"values":[1,-1],"unit":"R"}
```

```bash
echo <hi>
```

> quoted

### Small

See [the study](../gap-2026-12.md), `gap-2026-12.md`, [`code`](../code.md), [rules](../alpha-study-working-agreement.md) and [web](https://example.com/a).

## Three

x

## Four

y
"""


def _open(p, port, story=None):
    lab = {**LAB, "schema": 2, "sections": [{**LAB["sections"][0], "topic": "entries", "study": "gap-2026-12"}]}
    b, page, errors = _page(p, port, lambda r: r.fulfill(body=json.dumps(lab), content_type="application/json"))
    page.route("**/research/reading.json*", lambda r: r.fulfill(body=json.dumps(INDEX), content_type="application/json"))
    page.route("**/knowledge/dossiers/story.md*", story or (lambda r: r.fulfill(body=STORY, content_type="text/plain")))
    page.route("**/knowledge/gap-2026-12.md*", lambda r: r.fulfill(body="# Gap study (X, 2026-12-30)\n\nThe gap text", content_type="text/plain"))
    page.click("[data-tab='lab']")
    page.locator("[data-lab-tab='reading']").dispatch_event("click")
    page.wait_for_selector(".read-item")
    return b, page, errors


def test_read_a_write_up_and_come_back():
    server = start_static_server(ROOT / "docs")
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port)
            assert page.locator(".read-item").count() == 3 and page.evaluate("location.hash") == "#lab/reading"
            page.fill("#read-find", "vars")
            assert page.locator(".read-item").count() == 1
            page.fill("#read-find", "")
            page.locator(".read-topic[data-topic='leaders']").click()
            assert page.locator(".read-item").count() == 1
            page.locator(".read-topic[data-topic='all']").click()
            page.locator(".read-item[data-read='story']").click()
            page.wait_for_selector(".read-article")
            assert page.evaluate("location.hash") == "#lab/reading/story"
            art = page.locator(".read-article")
            txt = art.inner_text()
            assert "First bold line continues with slant and 2 * 3 * 4." in txt and "<img src=x" in txt and "a_b_c" in txt and "echo <hi>" in txt
            assert art.locator("img, script, a[href^='javascript']").count() == 0
            assert art.locator("table tbody tr").count() == 2 and "a | b" in txt
            assert art.locator("ul li").count() == 2 and "item one goes on" in txt and art.locator("ol").get_attribute("start") == "3"
            assert art.locator(".lab-bar").count() == 2 and art.locator("blockquote").count() == 1
            assert page.locator(".read-jump").count() == 4
            assert art.locator("a", has_text="rules").get_attribute("href").endswith("/knowledge/alpha-study-working-agreement.md")
            assert art.locator("button button").count() == 0
            assert art.locator("[data-read='gap-2026-12']").count() == 2
            art.locator("[data-read='gap-2026-12']").first.click()
            page.wait_for_function("document.querySelector('.read-article')?.textContent.includes('The gap text')")
            assert page.locator(".read-article h3").count() == 0          # the file's own title isn't repeated
            page.go_back()
            page.wait_for_function("document.querySelector('.read-title')?.textContent === 'The story'")
            page.go_back()
            page.wait_for_selector(".read-item")
            assert "read" in page.inner_text(".read-item[data-read='story']").split("min")[-1]
            page.evaluate("openLab('a')")
            page.wait_for_function("location.hash === '#lab/entries'")
            page.locator(".lab-study").click()
            page.wait_for_function("location.hash === '#lab/reading/gap-2026-12'")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()


def test_a_file_that_fails_can_be_retried():
    server, ok = start_static_server(ROOT / "docs"), {"on": False}
    try:
        with sync_playwright() as p:
            b, page, errors = _open(p, server.port, lambda r: r.fulfill(body=STORY, content_type="text/plain") if ok["on"] else r.fulfill(status=404))
            page.locator(".read-item[data-read='story']").click()
            page.wait_for_selector(".read-retry")
            ok["on"] = True
            page.locator(".read-retry").click()
            page.wait_for_selector(".read-article")
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
