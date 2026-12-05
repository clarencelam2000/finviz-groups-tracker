"""
Opening-range rows on Morning/Watch cards (OR-FLAG, issue #453, owner yes 2026-12-05).

Runs the page's own `morningOrInfo()` / `morningOrRows()` (and the OR_* constants) under
Node, extracted verbatim from docs/index.html, so no browser is needed. Skipped when `node`
isn't on PATH (GitHub's ubuntu runners have it).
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
// const/let declared inside eval stay in the eval's scope, so the eval hands back the
// constants and the render function explicitly.
const [TIGHT, TOL, renderOr] = eval(grab('const OR_TIGHT_ATR', '\n') + grab('const OR_BREAK_TOL_ATR', '\n')
     + grab('function morningOrInfo', '    // "I took it"') + ';[OR_TIGHT_ATR, OR_BREAK_TOL_ATR, morningOrRows]');
const cases = JSON.parse(process.argv[2]);
const out = {};
for (const [k, r] of Object.entries(cases)) {
  const html = renderOr(r);
  out[k] = { text: html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim(),
             green: html.includes('emerald'), consts: [TIGHT, TOL] };
}
console.log(JSON.stringify(out));
"""


def _run(cases):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(cases)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


BASE = {"or_high": "52.10", "or_low": "51.40", "atr": "1.75", "high": "52.10", "low": "51.40"}


def test_constants_are_owner_values():
    out = _run({"a": dict(BASE, price="51.6")})
    assert out["a"]["consts"] == [0.6, 0.02]


def test_tight_range_below_high():
    out = _run({"a": dict(BASE, price="51.60")})["a"]
    assert "52.10–51.40 · 0.4 ATR tight" in out["text"]
    assert "Now 0.3 ATR below OR high" in out["text"]
    assert out["green"]


def test_wide_range_not_green():
    out = _run({"a": {"or_high": "55", "or_low": "51", "atr": "2", "high": "55", "low": "51",
                      "price": "53"}})["a"]
    assert "2.0 ATR" in out["text"] and "tight" not in out["text"]
    assert not out["green"]


def test_breaks_and_tolerance():
    out = _run({
        "broke": dict(BASE, high="52.50", price="52.40"),
        "noise": dict(BASE, high="52.12", low="51.39", price="52.11"),  # within 0.02 ATR
        "lost": dict(BASE, low="51.00", price="51.10"),
        "both": dict(BASE, high="53", low="51.00", price="52"),
    })
    assert "Broke OR high · now 0.2 ATR above OR high" in out["broke"]["text"]
    assert "Broke" not in out["noise"]["text"] and "Lost" not in out["noise"]["text"]
    assert "Lost OR low" in out["lost"]["text"]
    assert "Broke OR high and lost OR low" in out["both"]["text"]


def test_missing_candle_or_atr():
    out = _run({
        "blank": {"or_high": "", "or_low": "", "atr": "2", "price": "5"},
        "flat": {"or_high": "5", "or_low": "5", "atr": "2", "price": "5"},
        "noatr": dict(BASE, atr="", high="52.5", price="52"),
    })
    assert out["blank"]["text"] == "" and out["flat"]["text"] == ""
    assert "52.10–51.40" in out["noatr"]["text"] and "ATR" not in out["noatr"]["text"]
    assert "Broke OR high" in out["noatr"]["text"]


def test_watch_card_both_layouts_render_opening_range():
    """Regression (follow-up to #465): the Watch card's reclaim layout and its trigger
    layout must both include the opening-range rows, not only the trigger layout."""
    s = INDEX.read_text(encoding="utf-8")
    assert s.count("atrRow + morningOrRows(pub) + rvolRow") == 2
