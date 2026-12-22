"""CHART-TOGGLES / PC-CLOSE (2026-12-22): the price chart's 1M range, its candle-first scale,
the off-scale legend note and the legend switches (docs/index.html), run in node."""
import json
import shutil
import subprocess

import pytest

from tests.test_pwa_group_etf import CONSTS, FUNCS, HTML, _HARNESS, _bars


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    funcs = FUNCS + ["pcOffScale", "ovToggle"]
    pre = "const escapeHtml = x => x, guideInfoBtn = id => `<i>${id}</i>`;"
    r = subprocess.run(["node", "-e", _HARNESS.replace("let code = '';", f"let code = {json.dumps(pre)};"),
                        str(HTML), json.dumps([funcs, CONSTS + ["PRICE_CHART_RANGES"], call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_one_month_range_is_offered():
    assert _js("(() => PRICE_CHART_RANGES)")[0] == {"key": "1M", "n": 21}


def test_far_average_does_not_stretch_one_month_but_still_fits_longer_ranges():
    b = _bars(250)                                  # closes 100..349; 200MA sits ~100 below price
    m = _js("priceChartModel", b, 21)
    # candles 328..350 (range 22, slack 5.5): only the averages within 5.5 count
    assert m["hi"] == 350 and 328 - 5.5 <= m["lo"] <= 328
    assert _js("priceChartModel", b, 63)["lo"] == pytest.approx(199.5)


def test_near_average_still_widens_one_month():
    b = _bars(250)
    for k, step in (("o", 0), ("h", 1), ("l", -1), ("c", 0)):
        b[k] = [200 + step] * 250
    b["h"][-1] = 220
    b["c"] = [198.8] * 229 + [200] * 21             # averages just under the candles' low
    m = _js("priceChartModel", b, 21)
    assert m["lo"] == pytest.approx(198.8, abs=0.1)


def test_off_scale_note():
    assert _js("pcOffScale", [None, 90, 97.2], 100, 120) == " ↓ 97.20"
    assert _js("pcOffScale", [140, 146], 100, 120) == " ↑ 146"
    assert _js("pcOffScale", [99, 101], 100, 120) == ""
    assert _js("pcOffScale", [None], 100, 120) == ""


@pytest.mark.parametrize("key", ["ema9", "rsi", "macd", "gaps"])
def test_every_switch_looks_the_same_when_off(key):
    off = _js("ovToggle", "c", key, False, "text-x", "L")
    on = _js("ovToggle", "c", key, True, "text-x", "L")
    assert "line-through" in off and 'aria-pressed="false"' in off
    assert "line-through" not in on and 'aria-pressed="true"' in on and "text-x" in on
    assert _js("ovToggle", "c", key, True, "text-x", "L", "g").endswith("<i>g</i></span>")
