"""CHART-SHARE (2026-12-23): ⇩ Image turns the chart as drawn into a PNG for the share sheet or a download."""
import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _lookup_any, _run


@pytest.mark.functional
def test_the_picture_is_the_chart_without_its_buttons():
    def check(page, _):
        _open(page)
        loc, tap, _legend = _tools(page)
        text = _ev(page, "(() => { const c = pcImageCard('pc-setup'), t = c.innerText + '|' + c.querySelectorAll('.pc-tools,.pc-range,.pc-img-btn,[id]').length; c.remove(); return t; })()")
        assert text.startswith("AVGO") and "6M" in text and "21EMA" in text and text.endswith("|0") and "slide to read" not in text
        tap(".pc-tool-ruler")
        entry = loc(".pc-rl-in >> nth=0").input_value()
        assert entry in _ev(page, "(() => { const c = pcImageCard('pc-setup'), t = c.innerText; c.remove(); return t; })()")   # typed prices are in it
        tap(".pc-tool-ruler")
        # size, and that candles and text really landed on it: many colours, not one flat fill
        page.evaluate("""() => { window.__shot = pcId => __ev(`(async () => { const c = pcImageCard('${pcId}'); try { const cv = await pcImageCanvas(c), g = cv.getContext('2d'), px = g.getImageData(0, 0, cv.width, cv.height).data, s = new Set();
          for (let i = 0; i < px.length; i += 4 * 7) s.add(px[i] >> 4 << 8 | px[i + 1] >> 4 << 4 | px[i + 2] >> 4); return [cv.width / c.getBoundingClientRect().width, s.size]; } finally { c.remove(); } })()`) }""")
        k, colours = page.evaluate("__shot('pc-setup')")
        assert k == pytest.approx(3, abs=0.02) and colours > 8   # the test page has no Tailwind, so greys only
        assert page.locator(".pc-img-card").count() == 0

        page.evaluate("() => { window.matchMedia = () => ({ matches: true }); navigator.canShare = () => true; navigator.share = async d => { window.__file = [d.files[0].name, d.files[0].type, d.files[0].size]; }; }")
        tap(".pc-img-btn")
        page.wait_for_function("window.__file")
        name, kind, size = page.evaluate("window.__file")
        assert name.startswith("AVGO-20") and name.endswith(".png") and kind == "image/png" and size > 5000

        page.evaluate("() => { navigator.canShare = () => false; }")                       # a computer, or no share sheet
        with page.expect_download() as d:
            tap(".pc-img-btn")
        assert d.value.suggested_filename == name
        page.evaluate("() => { HTMLCanvasElement.prototype.toBlob = f => f(null); }")
        tap(".pc-img-btn")
        page.wait_for_function("document.querySelector('#pc-setup .pc-img-btn').textContent.includes('Couldn')")
        assert page.locator(".pc-img-card").count() == 0
    _run(check, _lookup_any)
