"""Share one Chromium across a pytest run (CI-FAST-SHARED-BROWSER, 2026-12-12).

Every browser test does::

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        ...
        browser.close()

Starting the Playwright driver and Chromium for each test costs ~0.6 s; a fresh browser
context in an already-running Chromium costs ~0.07 s (measured 2026-12-12). With ~155
launches that was ~85 s of CI time across the browser shards. `install()` (called from
tests/conftest.py) swaps `playwright.sync_api.sync_playwright` for a stand-in that starts
the real driver + Chromium once and hands each `with` block a handle whose
`chromium.launch()` returns a wrapper around the shared browser. Isolation is kept: every
`new_page()` / `new_context()` makes a NEW browser context (own storage, cookies, routes,
init scripts, service workers), and those contexts are closed on `browser.close()` or when
the `with` block exits (even if the test failed first).

Only a plain launch is shared (no args, or headless=True). Any other launch option falls
through to a real, separate Chromium. Opt out entirely with PW_SHARED_BROWSER=0.
"""
import atexit
import os

_real_sync_playwright = None
_state = {"pw_cm": None, "pw": None, "browser": None}


def _shared_browser():
    if _state["browser"] is None or not _state["browser"].is_connected():
        if _state["pw"] is None:
            _state["pw_cm"] = _real_sync_playwright()
            _state["pw"] = _state["pw_cm"].__enter__()
        _state["browser"] = _state["pw"].chromium.launch(headless=True)
    return _state["browser"]


def _shutdown():
    try:
        if _state["browser"] is not None:
            _state["browser"].close()
        if _state["pw_cm"] is not None:
            _state["pw_cm"].__exit__(None, None, None)
    except Exception:
        pass  # interpreter is exiting; nothing useful to do with a teardown error
    _state.update(pw_cm=None, pw=None, browser=None)


class _BrowserHandle:
    """What a test sees as `browser`: new contexts in the shared Chromium."""

    def __init__(self, owner):
        self._owner = owner

    def new_context(self, **kw):
        ctx = _shared_browser().new_context(**kw)
        self._owner.contexts.append(ctx)
        return ctx

    def new_page(self, **kw):
        return self.new_context(**kw).new_page()

    def close(self):
        self._owner.close_contexts()

    def is_connected(self):
        return _shared_browser().is_connected()

    @property
    def contexts(self):
        return list(self._owner.contexts)

    def __getattr__(self, name):
        return getattr(_shared_browser(), name)


class _Chromium:
    def __init__(self, owner, real):
        self._owner, self._real = owner, real

    def launch(self, headless=True, **kw):
        if kw or headless is not True:
            return self._real().chromium.launch(headless=headless, **kw)
        return _BrowserHandle(self._owner)

    def __getattr__(self, name):
        return getattr(self._real().chromium, name)


class _Playwright:
    """Stand-in for the object `with sync_playwright() as p` yields."""

    def __init__(self):
        self.contexts = []
        self.chromium = _Chromium(self, self._real)

    def _real(self):
        _shared_browser()
        return _state["pw"]

    def close_contexts(self):
        while self.contexts:
            ctx = self.contexts.pop()
            try:
                ctx.close()
            except Exception:
                pass  # already closed by the test

    def __getattr__(self, name):
        return getattr(self._real(), name)


class _SharedSyncPlaywright:
    def __enter__(self):
        self._p = _Playwright()
        return self._p

    def __exit__(self, *exc):
        self._p.close_contexts()
        return False


def install():
    global _real_sync_playwright
    if os.environ.get("PW_SHARED_BROWSER", "1") == "0":
        return
    try:
        import playwright.sync_api as api
    except ImportError:
        return
    if _real_sync_playwright is not None:
        return
    _real_sync_playwright = api.sync_playwright
    api.sync_playwright = lambda: _SharedSyncPlaywright()
    atexit.register(_shutdown)
