"""SPACING (2027-01-01): what a 320px and a 390px phone must show whole."""
import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_lookup_setup import _lookup_any, _run

# Tailwind is stubbed in this harness; these are the layout rules the checks depend on.
_CSS = (".flex{display:flex}.flex-1{flex:1 1 0%}.flex-auto{flex:1 1 auto}.flex-shrink-0{flex-shrink:0}.hidden{display:none!important}"
        ".whitespace-nowrap{white-space:nowrap}.overflow-x-auto{overflow-x:auto}.gap-2{gap:.5rem}.px-3{padding:0 .75rem}"
        ".w-16{width:4rem}.w-12{width:3rem}.w-4{width:1rem}.truncate{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}")

_ROW = """() => { const d = document.createElement('div'); d.id = 'probe'; d.style.width = (innerWidth - 24) + 'px';
  d.innerHTML = `<div class="pick-row flex gap-2 px-3"><div class="w-16 flex-shrink-0">MRNA</div><div class="w-12 flex-shrink-0">1.2×</div>
    <div class="w-12 flex-shrink-0">+48.1%</div><div class="flex-1 flex gap-2"><div>74</div><div>+12.1%</div><div class="mo">+57.9%</div></div>
    <svg class="w-4 flex-shrink-0"></svg></div>`;
  d.style.fontSize = '12px'; document.body.appendChild(d);
  return [d.querySelector('.mo').getBoundingClientRect().right, d.getBoundingClientRect().right,
          getComputedStyle(d.querySelector('svg')).display,
          getComputedStyle(d.firstElementChild).columnGap]; }"""


@pytest.mark.parametrize("width", [320, 390])
def test_the_picks_row_and_the_header_fit(width):
    def check(page, _):
        page.set_viewport_size({"width": width, "height": 700})
        page.add_style_tag(content=_CSS)
        mo, edge, arrow, gap = page.evaluate(_ROW)
        assert mo <= edge + 0.5
        assert (arrow == "none") == (width < 360)       # the arrow gives up its room only on a narrow phone
        assert (gap != "8px") == (width < 360)           # the narrow rules must beat the utilities, which load after them
        title = page.locator("#header h1")
        assert title.evaluate("e => getComputedStyle(e).whiteSpace") == "nowrap"

    _run(check, _lookup_any)
