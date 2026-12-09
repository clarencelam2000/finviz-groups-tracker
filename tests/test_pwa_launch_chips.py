"""
Launch-ready tightness + position chips (owner yes 2026-12-06).

Runs the page's own computeLaunchReady() / launchIsTight() / computePositionChips() and their
constants under Node, extracted verbatim from docs/index.html (same approach as
test_pwa_opening_range.py), so no browser is needed. Skipped when `node` isn't on PATH.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); return s.slice(i, s.indexOf(end, i)); };
const [lr, chips, consts] = eval(
    grab('function _pPct', 'function _pCapB').replace(/\n    function _pCapB[\s\S]*/, '')
  + grab('const LAUNCH_NEAR_HIGH_PCT', '// ── Guide')
  + grab('function launchIsTight', '    function _pCapB')
  + ';[computeLaunchReady, computePositionChips, {LAUNCH_NEAR_HIGH_PCT, LAUNCH_CALM_EXT_MAX, LAUNCH_OVERHEAD_PCT, LAUNCH_TIGHT_RANGE_ATR, LAUNCH_TIGHT_RANGE_BARS, LAUNCH_TIGHT_MIN_BARS, LAUNCH_TIGHT_VOL_RATIO, CHIP_AT_20MA_ATR, CHIP_NEAR_50MA_ATR}]');
const cases = JSON.parse(process.argv[2]);
const out = { consts };
for (const [k, r] of Object.entries(cases)) {
  const l = lr(r);
  out[k] = { launch: l ? l.label : null, chips: chips(r).map(c => c.label) };
}
console.log(JSON.stringify(out));
"""


def _run(cases):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(cases)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


# Near the high (-5%), calm extension (1.5), tight 5-day range -> Coiled.
BASE = {"52W High": "-5.00%", "atr_ext_50": "1.5", "range_atr_spark": "1.2|1.1|0.9|0.8|0.7|0.9|0.8|0.7|0.9|0.8"}


def test_constants():
    c = _run({})["consts"]
    assert (c["LAUNCH_NEAR_HIGH_PCT"], c["LAUNCH_CALM_EXT_MAX"], c["LAUNCH_OVERHEAD_PCT"]) == (8, 3, 20)
    assert (c["LAUNCH_TIGHT_RANGE_ATR"], c["LAUNCH_TIGHT_RANGE_BARS"], c["LAUNCH_TIGHT_MIN_BARS"]) == (1.0, 5, 3)
    assert c["LAUNCH_TIGHT_VOL_RATIO"] == 0.9
    assert (c["CHIP_AT_20MA_ATR"], c["CHIP_NEAR_50MA_ATR"]) == (0.5, 1.0)


def test_coiled_needs_tight_range():
    out = _run({
        "tight": BASE,
        "loose": dict(BASE, range_atr_spark="1.4|1.3|1.2|1.5|1.1|1.6|1.2|1.3|1.4|1.2"),
    })
    assert out["tight"]["launch"] == "Coiled"
    assert out["loose"]["launch"] is None, "near high + calm ext but wide range = no chip"


def test_tight_uses_last_5_bars_and_ignores_zero_bars():
    # A 0.00 (missing) bar is dropped, so the window is the last 5 POSITIVE bars.
    # last-5 positive = 0.8,0.9,0.7,1.0,1.1 -> mean 0.90 < 1.0 -> Coiled, even though the older
    # bars are wide (full-series mean 1.38) and the raw last 5 incl. the zero would differ.
    tight = "2.0|2.0|2.0|2.0|0.8|0.9|0.00|0.7|1.0|1.1"
    # same shape but last-5 positive = 2.0,0.9,1.1,1.0,1.2 -> mean 1.24 -> not Coiled
    wide = "2.0|2.0|2.0|2.0|2.0|0.9|0.00|1.1|1.0|1.2"
    out = _run({"tight": dict(BASE, range_atr_spark=tight), "wide": dict(BASE, range_atr_spark=wide)})
    assert out["tight"]["launch"] == "Coiled"
    assert out["wide"]["launch"] is None


def test_volatility_ratio_fallback_when_no_history():
    nohist = {"52W High": "-5.00%", "atr_ext_50": "1.5"}
    out = _run({
        "calm": dict(nohist, **{"Volatility W": "2.0%", "Volatility M": "3.0%"}),    # 0.67 < 0.9
        "flat": dict(nohist, **{"Volatility W": "3.0%", "Volatility M": "3.1%"}),    # 0.97
        "short": dict(BASE, range_atr_spark="0.5|0.5", **{"Volatility W": "2.0%", "Volatility M": "3.0%"}),  # <3 bars -> ratio
        "none": nohist,
    })
    assert out["calm"]["launch"] == "Coiled"
    assert out["flat"]["launch"] is None
    assert out["short"]["launch"] == "Coiled"
    assert out["none"]["launch"] is None, "no tightness data readable = not Coiled"


def test_extended_label_renamed_and_ignores_tightness():
    out = _run({"a": {"52W High": "-3.00%", "atr_ext_50": "3.6"},
                "far": {"52W High": "-12.00%", "atr_ext_50": "3.6"},
                "over": {"52W High": "-25.00%", "atr_ext_50": "1.0"}})
    assert out["a"]["launch"] == "Near high, extended"
    assert out["far"]["launch"] is None, "extended but not near the high gets no Launch-ready chip"
    assert out["over"]["launch"] == "Overhead"


def test_at_high():
    out = _run({"at": {"52W High": "0.00%"}, "above": {"52W High": "1.20%"}, "below": {"52W High": "-0.01%"},
                "missing": {"52W High": "-"}})
    assert "At high" in out["at"]["chips"] and "At high" in out["above"]["chips"]
    assert "At high" not in out["below"]["chips"] and out["missing"]["chips"] == []


# Price 100, ATR 2. SMA% = % price is above that MA. 20MA at 99.5 -> s20 = +0.5025%.
def _row(s20, s50, s200, px="100", atr="2"):
    return {"Price": px, "ATR": atr, "SMA20": f"{s20}%", "SMA50": f"{s50}%", "SMA200": f"{s200}%"}


def test_at_20ma_and_near_50ma_boundaries():
    out = _run({
        # 20MA = 100/1.01 = 99.0099 -> 0.495 ATR away (inside 0.5); above 50MA
        "in20": _row(1.0, 8, 20),
        # 20MA = 100/1.0101 = 99.0 -> 0.5 ATR... use 1.2% -> 0.593 ATR (outside)
        "out20": _row(1.2, 8, 20),
        # price below the 20MA by 0.4 ATR (s20 = -0.8%) still counts (absolute distance)
        "below20": _row(-0.8, 8, 20),
        # not above the 50MA -> no At 20MA
        "no50": _row(0.5, -1, 20),
        # 50MA = 100/1.04 = 96.15 -> 1.92 ATR; use s50 = 1.5 -> 0.74 ATR inside, above 200MA
        "in50": _row(5, 1.5, 10),
        "out50": _row(5, 4, 10),
        # at the 50MA but below the 200MA -> no Near 50MA
        "no200": _row(5, 1.5, -2),
    })
    assert "At 20MA" in out["in20"]["chips"]
    assert "At 20MA" not in out["out20"]["chips"]
    assert "At 20MA" in out["below20"]["chips"]
    assert "At 20MA" not in out["no50"]["chips"]
    assert "Near 50MA" in out["in50"]["chips"]
    assert "Near 50MA" not in out["out50"]["chips"]
    assert "Near 50MA" not in out["no200"]["chips"]


def test_missing_atr_or_price_no_ma_chips():
    out = _run({"a": {"Price": "100", "SMA20": "0.1%", "SMA50": "1%", "SMA200": "5%"},
                "b": {"Price": "100", "ATR": "0", "SMA20": "0.1%", "SMA50": "1%", "SMA200": "5%"}})
    assert out["a"]["chips"] == [] and out["b"]["chips"] == []


def test_morning_and_watch_chips_use_live_merged_row():
    # Morning/Watch cards must build chips from setupRowForCard (live this-morning Price/ATR/SMA/
    # 52W High over the EOD picks row), not the stale picks_latest row. SMA200 is not in the
    # morning store, so it still comes from the picks row (only its sign is used).
    src = INDEX.read_text(encoding="utf-8")
    assert "positionChipsHtml(setupRowForCard(ticker, pub))" in src        # watchCardHtml
    # renderMorning: setupRow is built once and shared by the chips and the pick filters.
    assert "const setupRow = setupRowForCard(r.ticker, r0);" in src
    assert "posChips: positionChipsHtml(setupRow)" in src
    assert "positionChipsHtml(picksRow)" not in src
