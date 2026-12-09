"""
Pick filters (PICK-FILTERS, owner yes 2026-12-09): AND between groups, OR within the chip group.

Runs the page's own passesPickFilters() / normalizePickFilters() / pickFiltersActiveCount() under
Node, extracted verbatim from docs/index.html (same approach as test_pwa_launch_chips.py), so no
browser is needed. Skipped when `node` isn't on PATH.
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
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const [passes, norm, count] = eval(
    grab('function _pPct', 'function _pCapB').replace(/\n    function _pCapB[\s\S]*/, '')
  + grab('const LAUNCH_NEAR_HIGH_PCT', '// ── Guide')
  + grab('function launchIsTight', '    function _pCapB')
  + grab('function _pVolRaw', '    function fmtDollarVol')
  + grab('function focusDollarVol', '    // ATR as % of price')
  + grab('const PICK_FILTERS_KEY', '    function loadPickFilters')
  + ';[passesPickFilters, normalizePickFilters, pickFiltersActiveCount]');
const { cases, filters } = JSON.parse(process.argv[2]);
const out = {};
for (const [k, c] of Object.entries(cases)) {
  const f = norm(filters[c.f]);
  out[k] = { pass: passes(c.row, f, c.launch), active: count(f) };
}
out.__norm = norm({ minDolVolM: '-5', adrMin: 'abc', adrMax: '8', chips: ['At 20MA', 'Bogus'] });
console.log(JSON.stringify(out));
"""

# Price 100, Avg Volume 2M -> $200M/day. Volatility M 4% (ADR). 20MA ~0.2 ATR below price
# (SMA20 +0.6%, ATR 3) and above the 50MA -> "At 20MA". 52W High -5% (not "At high").
ROW = {"Price": "100", "Avg Volume": "2.00M", "Volatility M": "4.00%", "ATR": "3",
       "SMA20": "0.60%", "SMA50": "5.00%", "SMA200": "20.00%", "52W High": "-5.00%",
       "atr_ext_50": "1.6"}


def _run(cases, filters):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps({"cases": cases, "filters": filters})],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def test_no_filters_passes_everything():
    out = _run({"a": {"row": ROW, "f": "none"}, "nodata": {"row": {}, "f": "none"}}, {"none": {}})
    assert out["a"] == {"pass": True, "active": 0}
    assert out["nodata"]["pass"] is True


def test_dollar_volume_floor_in_millions():
    out = _run({
        "ok": {"row": ROW, "f": "100"},
        "edge": {"row": ROW, "f": "200"},
        "fail": {"row": ROW, "f": "250"},
        "missing": {"row": dict(ROW, **{"Avg Volume": ""}), "f": "100"},
    }, {"100": {"minDolVolM": 100}, "200": {"minDolVolM": 200}, "250": {"minDolVolM": 250}})
    assert out["ok"]["pass"] and out["edge"]["pass"], "$200M passes a >= $100M / $200M floor"
    assert not out["fail"]["pass"]
    assert not out["missing"]["pass"], "unknown $ volume can't confirm the floor -> hidden"


def test_adr_band_uses_volatility_month():
    f = {"band": {"adrMin": 3, "adrMax": 8}, "lo": {"adrMin": 5}, "hi": {"adrMax": 3.5}}
    out = _run({
        "in": {"row": ROW, "f": "band"},
        "below_min": {"row": ROW, "f": "lo"},
        "above_max": {"row": ROW, "f": "hi"},
        "missing": {"row": dict(ROW, **{"Volatility M": "-"}), "f": "band"},
    }, f)
    assert out["in"]["pass"]
    assert not out["below_min"]["pass"] and not out["above_max"]["pass"]
    assert not out["missing"]["pass"]


def test_chips_are_or_within_group():
    f = {"20": {"chips": ["At 20MA"]}, "20or50": {"chips": ["Near 50MA", "At 20MA"]},
         "50": {"chips": ["Near 50MA"]}, "coiled": {"chips": ["Coiled"]}}
    out = _run({
        "has20": {"row": ROW, "f": "20"},
        "or": {"row": ROW, "f": "20or50"},
        "lacks": {"row": ROW, "f": "50"},
        # Morning passes the EOD launch label in explicitly; it wins over the merged row.
        "launch_override": {"row": ROW, "f": "coiled", "launch": "Coiled"},
        "launch_none": {"row": ROW, "f": "coiled", "launch": None},
    }, f)
    assert out["has20"]["pass"] and out["or"]["pass"]
    assert not out["lacks"]["pass"]
    assert out["launch_override"]["pass"] and not out["launch_none"]["pass"]


def test_groups_combine_with_and():
    f = {"both_ok": {"minDolVolM": 100, "chips": ["At 20MA"]},
         "dv_fails": {"minDolVolM": 500, "chips": ["At 20MA"]},
         "chip_fails": {"minDolVolM": 100, "adrMin": 3, "chips": ["At high"]}}
    out = _run({k: {"row": ROW, "f": k} for k in f}, f)
    assert out["both_ok"] == {"pass": True, "active": 2}
    assert not out["dv_fails"]["pass"]
    assert out["chip_fails"] == {"pass": False, "active": 3}


def test_normalize_drops_bad_values_and_unknown_chips():
    n = _run({}, {})["__norm"]
    assert n == {"minDolVolM": None, "adrMin": None, "adrMax": 8, "chips": ["At 20MA"]}
