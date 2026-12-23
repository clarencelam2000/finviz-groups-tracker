"""CHART-DOUBLE-TAP (2026-12-23): two quick taps on one spot = 1M and back; sliding and single taps only read."""
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests import test_pwa_chart_weekly as weekly
from tests.test_pwa_lookup_setup import _lookup_any, _run, _search

# Presses on one plot: [x share, y share, hold ms, gap ms before, slide px]. Events carry their own clock.
_PRESS = """([id, presses]) => {
  let t = window.__t || 1e6;
  for (const [fx, fy, hold, gap, slide] of presses) {
    const el = document.querySelector('#' + id + ' .pc-plot'), b = el.getBoundingClientRect(), x = b.left + b.width * fx, y = b.top + b.height * fy;
    const send = (type, at, dx) => {
      const e = new PointerEvent(type, { bubbles: true, pointerType: 'touch', pointerId: 7, isPrimary: true, buttons: type === 'pointerup' ? 0 : 1, clientX: x + dx, clientY: y });
      Object.defineProperty(e, 'timeStamp', { value: at });
      el.dispatchEvent(e);
    };
    t += gap; send('pointerdown', t, 0);
    if (slide) { send('pointermove', t + 5, slide); send('pointermove', t + 9, 0); }
    t += hold; send('pointerup', t, 0);
  }
  window.__t = t;
}"""
TAP, AGAIN = [0.4, 0.4, 60, 1000, 0], [0.4, 0.4, 60, 120, 0]


def test_double_tap_goes_to_1m_and_back_and_reading_is_untouched():
    def check(page, _):
        weekly._serve(page, {"ok": True}, [])
        loc = lambda sel: page.locator("#pc-setup " + sel)
        press = lambda *p, cid="pc-setup": (page.evaluate(_PRESS, [cid, list(p)]), page.wait_for_timeout(200))
        # The last label under the chart says how many bars are drawn.
        at = lambda text: text in loc(".pc-legend").locator("xpath=..").inner_text()
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("__priceChartRange('pc-setup','3M')")
        assert at("63 sessions") and at("double-tap: 1M")
        newest = loc(".pc-read").inner_text()

        press(TAP)
        assert at("63 sessions") and loc(".pc-read").inner_text() != newest       # one tap reads its bar
        press(TAP, [0.4, 0.4, 60, 600, 0])                                        # too slow
        press(TAP, [0.6, 0.4, 60, 120, 0])                                        # another bar
        press(TAP, [0.4, 0.4, 500, 120, 0])                                       # held
        press([0.4, 0.4, 60, 1000, 40], [0.4, 0.4, 60, 120, 40])                  # two short slides
        press([0.4, 0.4, 60, 1000, 40], AGAIN)                                    # a slide, then a tap
        press([0.4, 0.4, 90, 1000, 14], [0.4, 0.4, 90, 120, 14])                  # two flicks shorter than a 1M bar
        press(TAP, [0.4, 0.4, 90, 120, 12])                                       # a tap, then a short slide
        assert at("63 sessions")

        press(TAP, AGAIN)
        assert at("21 sessions") and at("double-tap: 3M")
        w = loc(".pc-plot").evaluate("e => e.getBoundingClientRect().width")
        bar = (w - loc(".pc-plot").evaluate("e => parseFloat(getComputedStyle(e).paddingRight)")) / 21 / w
        press(*[[0.4 + k * bar, 0.4, 60, 120, 0] for k in range(4)])              # walking bar by bar, fast
        assert at("21 sessions")
        assert page.evaluate("JSON.parse(localStorage.getItem('fvt_price_chart_back_v1'))") == {"d": "3M"}
        press(TAP, AGAIN, AGAIN)                                                  # a third tap doesn't flip it again
        assert at("63 sessions")

        loc(".pc-tool-ruler").dispatch_event("click")                             # handles out: taps only read
        assert "double-tap" not in loc(".pc-legend").locator("xpath=..").inner_text()
        press(TAP, AGAIN)
        assert at("63 sessions")
        loc(".pc-tool-ruler").dispatch_event("click")

        loc(".pc-week").dispatch_event("click")
        page.wait_for_selector("#pc-setup .pc-svg[aria-label='Weekly price chart']", state="attached")
        assert at("104 weeks") and at("double-tap: 1Y")
        press(TAP, AGAIN)
        assert at("52 weeks")
        press(TAP, AGAIN)
        assert at("104 weeks")
        loc(".pc-week").dispatch_event("click")
        assert at("63 sessions")
    _run(check, _lookup_any)


def test_double_tap_works_in_replay():
    def check(page, _):
        _search(page, "AVGO", "vs 50MA")
        page.evaluate("__priceChartRange('pc-setup','6M');__pcFull('pc-setup');__pcReplay()")
        read = page.locator("#chart-full .pc-replay-read").inner_text()
        for n in ("21 sessions", "126 sessions"):
            page.evaluate(_PRESS, ["pc-full", [TAP, AGAIN]])
            page.wait_for_function(f"document.querySelector('#chart-full').innerText.includes('{n}')")
        assert page.locator("#chart-full .pc-replay-read").inner_text() == read
    _run(check, _lookup_any)
