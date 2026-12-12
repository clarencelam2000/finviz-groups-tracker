"""tests/pw_shared.py (CI-FAST-SHARED-BROWSER): one Chromium for the run, but each test
still gets isolated browser contexts that are closed when it ends."""
from playwright.sync_api import sync_playwright

from tests import pw_shared


def _shared_installed():
    return pw_shared._real_sync_playwright is not None


def test_storage_does_not_leak_between_with_blocks():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("about:blank")
        page.context.add_cookies([{"name": "k", "value": "v", "url": "http://example.test/"}])
        assert page.context.cookies("http://example.test/")
        browser.close()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        assert page.context.cookies("http://example.test/") == []
        browser.close()


def test_contexts_closed_on_exit_even_without_browser_close():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        browser.new_page()
        ctx = browser.new_context()
        handle = p
    # The with block closed both contexts the test opened and forgot to close.
    if _shared_installed():
        assert handle.contexts == []
        assert ctx not in pw_shared._shared_browser().contexts


def test_one_chromium_is_reused_across_tests():
    if not _shared_installed():
        return
    with sync_playwright() as p:
        p.chromium.launch(headless=True).new_page()
        first = pw_shared._shared_browser()
    with sync_playwright() as p:
        p.chromium.launch(headless=True).new_page()
        assert pw_shared._shared_browser() is first


def test_non_default_launch_gets_its_own_browser():
    if not _shared_installed():
        return
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--disable-gpu"])
        assert b is not pw_shared._shared_browser()
        b.close()
