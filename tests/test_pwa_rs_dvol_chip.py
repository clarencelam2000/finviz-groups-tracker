"""TOP-RS-CHIP-FACTS PWA helpers (Node, no browser): "RS 98 · $312M/day" on Picks rows + Morning cards.
Facts only: neutral slate chip, no verdict words."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const a = s.indexOf('    // ── TREND-PICKS (2026-12-17)'), b = s.indexOf('    // atrpFor(ticker)');
if (a < 0 || b < 0) throw new Error('block');
const [fn, args, trend, picks] = JSON.parse(process.argv[2]);
const state = { trendData: trend, picksData: picks };
const ecd = s.match(/const EARNINGS_CAUTION_DAYS\s*= [^;]+;/)[0];
const api = eval(ecd + grabFn('_pF') + grabFn('_pVolRaw') + grabFn('focusDollarVol') + grabFn('escapeHtml') + grabFn('posFmtDate')
  + s.slice(a, b) + ';({rsDvolText, rsDvolFmt, rsDvolChipHtml, morningRsDvolHtml, morningUarChipHtml})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args, trend=None, picks=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), trend, picks])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _trend(**k):
    t = {"rs": 98, "dvol20_m": 312.4}
    t.update(k)
    return {"date": "2026-12-16", "rs_date": "2026-12-15", "tickers": {"AAA": t}}


def _vis(h):   # visible text, not the tooltip
    return h.split(">", 1)[1].rsplit("</span>", 1)[0]


def test_text_joins_rs_and_dollar_volume():
    assert _js("rsDvolText", 98, 312.4) == "RS 98 · $312M/day"
    assert _js("rsDvolText", 98.4, 1240) == "RS 98 · $1.2B/day"
    assert _js("rsDvolText", 71, 8.26) == "RS 71 · $8.3M/day"


def test_each_half_hides_when_missing_and_both_missing_is_empty():
    assert _js("rsDvolText", None, 312.4) == "$312M/day"
    assert _js("rsDvolText", 98, None) == "RS 98"
    assert _js("rsDvolText", None, None) == ""


def test_picks_chip_shows_on_every_bucket():
    for cat in ("top_rs", "leaders", "rotation", ""):
        h = _js("rsDvolChipHtml", {"Ticker": "AAA", "list_category": cat}, trend=_trend())
        assert _vis(h) == "RS 98 · $312M/day"
        assert "bg-slate-700/60" in h and "emerald" not in h and "red-" not in h
        assert "RS rating 1–99 vs the ~2,300 radar stocks (prior session)" in h
        assert "RS as of 2026-12-15" in h


def test_dollar_volume_falls_back_to_price_times_avg_volume():
    row = {"Ticker": "AAA", "Price": "10.00", "Avg Volume": "5.00M"}
    h = _js("rsDvolChipHtml", row, trend=_trend(dvol20_m=None))
    assert _vis(h) == "RS 98 · $50M/day"
    # no trend entry at all: fallback only
    h = _js("rsDvolChipHtml", row, trend=None)
    assert _vis(h) == "$50M/day"
    assert _js("rsDvolChipHtml", {"Ticker": "AAA"}, trend=None) == ""


def test_stale_trend_file_is_ignored():
    row = {"Ticker": "AAA", "Price": "10.00", "Avg Volume": "5.00M"}
    h = _js("rsDvolChipHtml", row, trend=_trend(), picks=[{"date": "2026-12-17"}])
    assert _vis(h) == "$50M/day"      # RS half gone with the stale file; the row's own volume stays


def test_morning_line_has_no_row_fallback_and_hides_when_empty():
    assert "RS 98 · $312M/day" in _js("morningRsDvolHtml", {"ticker": "AAA"}, trend=_trend())
    assert _js("morningRsDvolHtml", {"ticker": "ZZZ"}, trend=_trend()) == ""


def test_morning_u_and_r_chip_ignores_entries_without_ema_keys():
    r = {"ticker": "AAA", "list_category": "top_rs", "status": "reclaim", "reclaim_ref": "prior_low",
         "price": "10.0", "low": "9.5", "atr": "0.5"}
    h = _js("morningUarChipHtml", r, trend=_trend())
    assert "9EMA" not in h and "stop 1.00 ATR" in h
