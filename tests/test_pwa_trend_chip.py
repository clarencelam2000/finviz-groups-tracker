"""TREND-PICKS / MARKET-STATE PWA helpers (Node, no browser): the Top-RS U&R chip on Picks and
Morning, and the Today market-state line text. Facts only: no verdict words."""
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
const [fn, args, trend, market, picks] = JSON.parse(process.argv[2]);
const state = { trendData: trend, marketState: market, picksData: picks };
const ecd = s.match(/const EARNINGS_CAUTION_DAYS\s*= [^;]+;/)[0];
const api = eval(ecd + grabFn('_pF') + grabFn('escapeHtml') + grabFn('posFmtDate') + s.slice(a, b)
  + ';({trendChipHtml, morningUarChipHtml, marketStateText, trendEmaParts})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args, trend=None, market=None, picks=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), trend, market, picks])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _trend(**k):
    t = {"e9": 10, "e9_up": True, "e21": 9, "e21_up": True, "atr": 1.0, "low": 9.0, "close": 9.8,
         "prior_low": 9.2, "uar_pdl": True, "stop_atr": 0.8}
    t.update(k)
    return {"date": "2026-12-16", "tickers": {"AAA": t}}


def test_picks_chip_only_for_top_rs_with_uar():
    row = {"ticker": "AAA", "list_category": "top_rs"}
    assert "U&amp;R prior low · 9/21 rising · stop 0.80 ATR" in _js("trendChipHtml", row, trend=_trend())
    assert _js("trendChipHtml", {**row, "list_category": "leaders"}, trend=_trend()) == ""
    assert _js("trendChipHtml", row, trend=_trend(uar_pdl=False)) == ""
    assert _js("trendChipHtml", row, trend=None) == ""


def test_picks_chip_names_the_falling_emas():
    row = {"ticker": "AAA", "list_category": "top_rs"}
    vis = lambda h: h.split(">", 1)[1].rsplit("</span>", 1)[0]   # visible text, not the tooltip
    h = vis(_js("trendChipHtml", row, trend=_trend(e9_up=False)))
    assert "9EMA ↓" in h and "21EMA ↓" not in h and "9/21 rising" not in h
    h = vis(_js("trendChipHtml", row, trend=_trend(e9_up=False, e21_up=False)))
    assert "9EMA ↓ · 21EMA ↓" in h


def test_stale_trend_file_is_ignored():
    row = {"ticker": "AAA", "list_category": "top_rs"}
    assert _js("trendChipHtml", row, trend=_trend(), picks=[{"date": "2026-12-17"}]) == ""
    assert _js("trendChipHtml", row, trend=_trend(), picks=[{"date": "2026-12-16"}]) != ""


def test_morning_chip_only_for_prior_low_reclaim_and_live_stop():
    r = {"ticker": "AAA", "list_category": "top_rs", "status": "reclaim", "reclaim_ref": "prior_low",
         "price": "10.0", "low": "9.5", "atr": "0.5"}
    h = _js("morningUarChipHtml", r, trend=_trend())
    assert "9/21 rising" in h and "stop 1.00 ATR" in h
    assert _js("morningUarChipHtml", {**r, "reclaim_ref": "ema21"}, trend=_trend()) == ""
    assert _js("morningUarChipHtml", {**r, "status": "triggered"}, trend=_trend()) == ""
    assert _js("morningUarChipHtml", {**r, "list_category": "rotation"}, trend=_trend()) == ""
    assert "stop" not in _js("morningUarChipHtml", {**r, "atr": ""}, trend=_trend())


@pytest.mark.parametrize("rec,want", [
    ({"uptrend": True, "state": "ftd", "ftd_day": 12, "ftd_date": "2026-11-11", "drawdown_pct": -2.0},
     "SPY uptrend: yes (close > rising 21EMA > rising 50SMA) · Follow-through: follow-through day on Nov 11 (session 12 of its 40-session window)"),
    ({"uptrend": False, "state": "none", "ftd_day": None, "ftd_date": None, "drawdown_pct": -3.2},
     "SPY uptrend: no · Follow-through: none · 3.2% below the 52-week closing high"),
    ({"uptrend": False, "state": "correction", "ftd_day": None, "ftd_date": None, "drawdown_pct": -9.1},
     "SPY uptrend: no · Follow-through: in correction, 9.1% below the high, no follow-through yet"),
    ({"uptrend": True, "state": "none", "ftd_day": None, "ftd_date": None, "drawdown_pct": 0.0},
     "SPY uptrend: yes (close > rising 21EMA > rising 50SMA) · Follow-through: none · at the 52-week closing high"),
])
def test_market_state_text(rec, want):
    assert _js("marketStateText", "SPY", rec, market={"ftd": {"window": 40}}) == want
