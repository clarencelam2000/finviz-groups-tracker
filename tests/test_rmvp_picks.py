"""RMVP-PICKS (2026-12-16) + LAST-CLOSE-PY.

- price_history.rmvp_read / write_rmvp_json: the owner's locked RMVP levels (scripts/rmvp.py) on the
  picks run's own 1y Yahoo pull → DERIVED data/picks/rmvp_latest.json, live levels only.
- fetch_price_reads(..., rmvp=dict): filled from the same payload, never touches close_spark/ATRP.
- yahoo_splits.last_bar_close: Yahoo's null final daily close filled from meta.regularMarketPrice
  (same rule as the worker's lastBarClose), so a run made after the close keeps that session.
- PWA (Node): rmvpNearest / rmvpAwayText / rmvpChipHtml / rmvpRowsHtml.
"""
import copy
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import price_history as ph  # noqa: E402
import rmvp  # noqa: E402
import yahoo_splits as ys  # noqa: E402

INDEX = ROOT / "docs" / "index.html"
BARS = json.loads((ROOT / "tests" / "fixtures" / "rmvp" / "bars.json").read_text())
ET = -18000


def _tuples(sym, n=None):
    b = BARS[sym]
    rows = list(zip(b["d"], b["h"], b["l"], b["c"]))
    return rows[:n] if n else rows


def _ts(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) + 14 * 3600 + 1800


def _payload(sym, n=None, last_close_null=False, meta=None):
    rows = _tuples(sym, n)
    q = {"open": [r[3] for r in rows], "high": [r[1] for r in rows], "low": [r[2] for r in rows],
         "close": [r[3] for r in rows], "volume": [1_000_000] * len(rows)}
    if last_close_null:
        q["close"][-1] = None
    m = {"gmtoffset": ET, "dataGranularity": "1d"}
    m.update(meta or {})
    return {"chart": {"result": [{"meta": m, "timestamp": [_ts(r[0]) for r in rows],
                                  "indicators": {"quote": [q]}}]}}


# ── rmvp_read ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("sym", list(BARS))
def test_rmvp_read_is_the_live_levels_of_rmvp_levels(sym):
    bars = _tuples(sym)
    got = ph.rmvp_read(bars, bars[-1][0])
    want = [L for L in rmvp.rmvp_levels([b[1] for b in bars], [b[2] for b in bars], [b[3] for b in bars],
                                        dates=[b[0] for b in bars]) if L["live"]]
    assert got is not None and len(got) == len(want)
    for g, w in zip(got, want):
        assert g["p"] == pytest.approx(w["price"], abs=1e-4)
        assert g["low"] == pytest.approx(w["coil_low"], abs=1e-4)
        assert g["age"] == w["age"] and g["forming"] == w["forming"] and g["end"] == w["end"]
        assert g["pct"] == pytest.approx(w["pct_away"], abs=0.01)


def test_rmvp_read_none_when_stale_or_short():
    bars = _tuples("AAPL")
    assert ph.rmvp_read(bars, "2099-01-01") is None      # last bar isn't the picks date
    assert ph.rmvp_read(bars[:10], bars[9][0]) is None    # too few bars for ADR(20)
    assert ph.rmvp_read([], "2026-12-15") is None


def test_rmvp_read_cut_points_include_empty_lists():
    # Somewhere along a year of real bars a ticker has no live level: that's [] (a read), not None.
    seen = set()
    for sym in BARS:
        for n in range(40, len(BARS[sym]["d"]), 7):
            r = ph.rmvp_read(_tuples(sym, n), BARS[sym]["d"][n - 1])
            assert r is not None
            seen.add(bool(r))
    assert seen == {True, False}


def test_write_rmvp_json_keeps_empty_drops_none(tmp_path):
    path = tmp_path / ph.RMVP_JSON_NAME
    lv = [{"p": 10.0, "low": 9.0, "pct": 1.0, "atr": 0.5, "age": 0, "forming": True,
           "ema21": False, "stale": False, "start": "2026-12-01", "end": "2026-12-15"}]
    n = ph.write_rmvp_json(path, "2026-12-15", {"A": lv, "B": [], "C": None}, generated_at="x")
    doc = json.loads(path.read_text())
    assert n == 2 and doc["tickers"] == {"A": lv, "B": []}
    assert doc["date"] == "2026-12-15" and doc["max_levels"] == rmvp.RMVP_MAX_LEVELS


def test_fetch_price_reads_fills_rmvp_from_the_same_request():
    calls = []
    last = BARS["ARM"]["d"][-1]

    def fetch(sym):
        calls.append(sym)
        return _payload("ARM")
    out = {}
    sparks, atrp = ph.fetch_price_reads(["ARM", "ARM"], last, fetch=fetch, delay_s=0, rmvp=out)
    assert calls == ["ARM"]
    assert sparks["ARM"] and atrp["ARM"]
    assert out["ARM"] == ph.rmvp_read(_tuples("ARM"), last)


def test_rmvp_error_keeps_close_spark_and_atrp(monkeypatch):
    def boom(*a, **k):
        raise ValueError("odd")
    monkeypatch.setattr(ph, "rmvp_read", boom)
    out = {}
    last = BARS["ARM"]["d"][-1]
    sparks, atrp = ph.fetch_price_reads(["ARM"], last, fetch=lambda s: _payload("ARM"), delay_s=0, rmvp=out)
    assert sparks["ARM"] and atrp["ARM"] and out == {"ARM": None}


def test_atrp_error_keeps_rmvp(monkeypatch):
    def boom(*a, **k):
        raise ValueError("odd")
    monkeypatch.setattr(ph, "atrp_stats", boom)
    out = {}
    last = BARS["ARM"]["d"][-1]
    sparks, atrp = ph.fetch_price_reads(["ARM"], last, fetch=lambda s: _payload("ARM"), delay_s=0, rmvp=out)
    assert sparks["ARM"] and atrp["ARM"] is None
    assert out["ARM"] == ph.rmvp_read(_tuples("ARM"), last)


def test_fetch_failure_leaves_rmvp_none():
    def fetch(sym):
        raise OSError("down")
    out = {}
    ph.fetch_price_reads(["BAD"], "2026-12-15", fetch=fetch, delay_s=0, rmvp=out)
    assert out == {"BAD": None}


# ── last_bar_close (LAST-CLOSE-PY) ───────────────────────────────────────────
def _null_last(sym="AAPL", price=None, when_day=None, **meta):
    rows = _tuples(sym)
    d, h, l, c = rows[-1]
    p = c if price is None else price
    when = _ts(when_day or d) + 5 * 3600  # 16:00 ET that day
    return _payload(sym, last_close_null=True,
                    meta={"regularMarketPrice": p, "regularMarketTime": when, **meta}), (h, l, c)


def test_null_final_close_is_filled_from_the_quote():
    p, (h, l, c) = _null_last()
    assert ys.last_bar_close(p) == pytest.approx(c)
    before = copy.deepcopy(p)
    out, info = ys.clean_chart(p)
    assert out["chart"]["result"][0]["indicators"]["quote"][0]["close"][-1] == pytest.approx(c)
    assert p == before                        # input not mutated
    assert info == {"splits": [], "cut": None}
    # Every reader keeps the session: ATRP/close_spark/RMVP now end on that date.
    last = BARS["AAPL"]["d"][-1]
    assert ph.ohlc_from_chart(p, last)[-1][0] == last
    assert ph.closes_from_chart(p, last)


def test_no_fill_when_quote_is_another_day_out_of_range_or_not_daily():
    rows = _tuples("AAPL")
    assert ys.last_bar_close(_null_last(when_day=rows[-2][0])[0]) is None        # older quote
    h = rows[-1][1]
    assert ys.last_bar_close(_null_last(price=h * 1.01)[0]) is None               # above the high
    assert ys.last_bar_close(_null_last(price=h * 1.0005)[0]) == pytest.approx(h * 1.0005)  # rounding
    assert ys.last_bar_close(_null_last(dataGranularity="30m")[0]) is None        # intraday
    full = _payload("AAPL", meta={"regularMarketPrice": 1.0, "regularMarketTime": _ts(rows[-1][0])})
    assert ys.last_bar_close(full) is None                                         # close present
    assert ys.last_bar_close({}) is None
    p, _ = _null_last()
    p["chart"]["result"][0]["meta"].pop("regularMarketPrice")
    assert ys.last_bar_close(p) is None


# ── PWA helpers (Node) ───────────────────────────────────────────────────────
_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const a = s.indexOf('    // ── RMVP-PICKS (2026-12-16)'), b = s.indexOf('    // atrpFor(ticker)');
if (a < 0 || b < 0) throw new Error('block');
const [fn, args, data] = JSON.parse(process.argv[2]);
const state = { rmvpData: data, picksData: (JSON.parse(process.argv[2])[3] || null), pickFilters: (JSON.parse(process.argv[2])[4] || null) };
const ecd = s.match(/const EARNINGS_CAUTION_DAYS\s*= [^;]+;/)[0];
const api = eval(ecd + grabFn('escapeHtml') + grabFn('posFmtDate') + grabFn('pickLevelsText') + s.slice(a, b)
  + ';({rmvpFor, rmvpNearest, rmvpAwayText, rmvpChipHtml, rmvpRowsHtml, pickLevelsText, rmvpFilterDist})');
console.log(JSON.stringify(api[fn](...args)));
"""


def _js(fn, *args, data=None, picks=None, filters=None):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), data, picks, filters])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _L(p, pct, atr, **k):
    return {"p": p, "low": p * 0.9, "pct": pct, "atr": atr, "age": k.get("age", 0),
            "forming": k.get("forming", True), "ema21": k.get("ema21", False), "stale": False}


def test_nearest_prefers_the_closest_level_above():
    lv = [_L(110, 10, 2.0), _L(103, 3, 0.6), _L(97, -3, -0.6)]
    assert _js("rmvpNearest", lv)["L"]["p"] == 103


def test_nearest_falls_back_to_the_closest_below():
    lv = [_L(90, -10, -2.0), _L(97, -3, -0.6)]
    assert _js("rmvpNearest", lv)["L"]["p"] == 97


def test_nearest_uses_the_live_price_when_given():
    lv = [_L(103, 3, 0.6), _L(110, 10, 2.0)]
    d = _js("rmvpNearest", lv, 105, 2)       # price moved over 103 → 110 is the next one up
    assert d["L"]["p"] == 110 and d["atr"] == pytest.approx(2.5) and d["pct"] == pytest.approx((110 / 105 - 1) * 100)
    assert _js("rmvpNearest", [], 100, 1) is None


def test_away_text_signs_and_fallback():
    assert _js("rmvpAwayText", {"atr": 0.44, "pct": 1.1}) == "+0.4 ATR"
    assert _js("rmvpAwayText", {"atr": -0.62, "pct": -1.5}) == "−0.6 ATR"
    assert _js("rmvpAwayText", {"atr": None, "pct": 2.34}) == "+2.3%"


def test_chip_and_rows_from_the_file():
    data = {"date": "2026-12-15", "tickers": {"AAA": [_L(103, 3, 0.62, ema21=True), _L(110, 10, 2.0, forming=False, age=6)],
                                              "BBB": []}}
    chip = _js("rmvpChipHtml", "aaa", data=data)
    assert "pick-rmvp-chip" in chip and "RMVP +0.6 ATR" in chip and "on the 21EMA" in chip and "Dec 15" in chip
    assert _js("rmvpChipHtml", "BBB", data=data) == ""      # read, nothing live
    assert _js("rmvpChipHtml", "ZZZ", data=data) == ""      # no read
    assert _js("rmvpChipHtml", "AAA", data=None) == ""      # file didn't load
    rows = _js("rmvpRowsHtml", "AAA", None, None, "", data=data)
    assert rows.count("rmvp-level") == 2 and rows.index("103.00") < rows.index("110.00")
    assert "6d ago" in rows and "coil low 92.70" in rows
    assert _js("rmvpRowsHtml", "BBB", None, None, "", data=data) == ""


def test_copy_levels_adds_the_rmvp_line():
    near = {"L": _L(103, 3, 0.62), "pct": 3, "atr": 0.62}
    lv = [{"ticker": "AAA", "trigger": 101, "stop": 99, "riskAtr": 1.0, "riskPct": 2.0, "earnDays": None, "rmvp": near},
          {"ticker": "BBB", "trigger": 51, "stop": 50, "riskAtr": 0.5, "riskPct": 2.0, "earnDays": None, "rmvp": None}]
    txt = _js("pickLevelsText", lv, "12/15").split("\n")
    assert txt[1].endswith("RMVP 103.00 (+0.6 ATR, coil low 92.70)")
    assert "RMVP" not in txt[2]


def test_a_file_older_than_the_picks_is_ignored():
    data = {"date": "2026-12-15", "tickers": {"AAA": [_L(103, 3, 0.62)]}}
    assert _js("rmvpChipHtml", "AAA", data=data, picks=[{"date": "2026-12-15"}])
    assert _js("rmvpChipHtml", "AAA", data=data, picks=[{"date": "2026-12-16"}]) == ""
    assert _js("rmvpFor", "AAA", data=data, picks=[{"date": "2026-12-14"}])["date"] == "2026-12-15"  # newer is fine


# RMVP-FILTER: rmvpNearest's side option, the chip following the filter, rmvpFilterDist.
def test_nearest_by_side():
    lv = [_L(110, 10, 2.0), _L(103, 3, 0.6), _L(99, -1, -0.2)]
    assert _js("rmvpNearest", lv, None, None, "under")["L"]["p"] == 103
    assert _js("rmvpNearest", lv, None, None, "over")["L"]["p"] == 99
    assert _js("rmvpNearest", lv, None, None, "abs")["L"]["p"] == 99
    assert _js("rmvpNearest", [_L(103, 3, 0.6)], None, None, "over") is None
    assert _js("rmvpNearest", lv)["L"]["p"] == 103, "no side = nearest above first, as before"


def test_chip_follows_the_rmvp_filter():
    data = {"date": "2026-12-15", "tickers": {"AAA": [_L(103, 3, 0.6), _L(99, -1, -0.2)]}}
    assert "+0.6 ATR" in _js("rmvpChipHtml", "AAA", data=data)
    assert "+0.6 ATR" in _js("rmvpChipHtml", "AAA", {"rmvpMaxAtr": None, "rmvpSide": "over"}, data=data)
    assert "−0.2 ATR" in _js("rmvpChipHtml", "AAA", {"rmvpMaxAtr": 0.5, "rmvpSide": "over"}, data=data)
    assert "−0.2 ATR" in _js("rmvpChipHtml", "AAA", {"rmvpMaxAtr": 0.5, "rmvpSide": "any"}, data=data)
    assert "+0.6 ATR" in _js("rmvpChipHtml", "AAA", {"rmvpMaxAtr": 0.5, "rmvpSide": "under"}, data=data)


def test_filter_dist():
    lv = [_L(103, 3, 0.6), _L(99, -1, -0.2), {"p": 0, "low": 0}]
    assert _js("rmvpFilterDist", lv, None, None, "any") == pytest.approx(0.2)
    assert _js("rmvpFilterDist", lv, None, None, "under") == pytest.approx(0.6)
    assert _js("rmvpFilterDist", lv, 100, 2, "under") == pytest.approx(1.5)   # live price: (103-100)/2
    assert _js("rmvpFilterDist", lv, 104, 2, "under") is None                 # both levels now below
    assert _js("rmvpFilterDist", [], 100, 2, "any") is None
    assert _js("rmvpFilterDist", lv, 104, None, "any") is None                # live price, no ATR: unmeasured


def test_chip_filter_is_passed_in_not_read_from_saved_state():
    """RMVP-CHIP-CTX: Lookup rows (no filter passed) keep the nearest-above level even when a
    saved Picks filter asks for 'over'; Picks rows pass the filter and measure from the row's
    own Price/ATR, the same basis as the filter."""
    data = {"date": "2026-12-15", "tickers": {"AAA": [_L(103, 3, 0.62), _L(95, -5, -1.0, forming=False, age=4)]}}
    saved = {"rmvpMaxAtr": 1.5, "rmvpSide": "over"}
    lookup = _js("rmvpChipHtml", "AAA", data=data, filters=saved)
    assert "RMVP +0.6 ATR" in lookup
    picks = _js("rmvpChipHtml", "AAA", saved, 100, 5, data=data)
    assert "RMVP −1.0 ATR" in picks and "the row price" in picks
