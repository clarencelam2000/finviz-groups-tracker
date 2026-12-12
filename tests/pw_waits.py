"""Shared wait helpers for the browser tests (CI-FAST-WAITS).

Use these instead of fixed `page.wait_for_timeout(N)` sleeps: wait for the thing the next
assertion reads. A timeout only costs time when a test is already failing, so the defaults are
generous (CI runners are slower than a laptop).
"""

# Default time (ms) to wait for a condition before giving up. Generous on purpose: it is only
# spent when the condition never comes true (the test is failing anyway).
WAIT_MS = 10000


def wait_app_ready(page, timeout=WAIT_MS):
    """Wait until the PWA finished its first load and render.

    docs/index.html: loadAndRender() calls setLoading(false), which removes `.spinning` from
    `#refresh-btn svg`, then render(). `ws5ConfirmTakeIt` is defined once the main script ran.
    Without this a late render() can wipe a form a test has just filled in.
    """
    page.wait_for_function(
        "() => typeof window.ws5ConfirmTakeIt === 'function'"
        " && !!document.querySelector('#refresh-btn svg')"
        " && !document.querySelector('#refresh-btn svg.spinning')",
        timeout=timeout)


def wait_html(page, selector, text, timeout=WAIT_MS):
    """Wait until `selector`'s innerHTML contains `text`."""
    page.wait_for_function(
        "([s, t]) => { const e = document.querySelector(s); return !!e && e.innerHTML.includes(t); }",
        arg=[selector, text], timeout=timeout)


def wait_until(page, cond, timeout=WAIT_MS):
    """Poll a Python-side condition (e.g. a list of captured requests) up to `timeout` ms.

    On expiry it just returns, so the caller's own assertion fails with its own message.
    """
    waited = 0
    while not cond() and waited < timeout:
        page.wait_for_timeout(25)
        waited += 25
