"""GROUP-ETF / PRICE-CHART / LOOKUP-THEME (2026-12-15): Lookup's group ETF card, price chart
and theme search (Node, no browser).

rsLineSeries() — RS line = close ÷ SPY close by date, with 1-year new-high flags;
priceChartModel() — the last n daily bars with 21EMA / 50MA / 200MA cut from a full-year calc;
groupEtfChoices() — the ETF shown on a group lookup (industry/theme from basket_etfs.json,
sector from SECTOR_ETFS); SECTOR_ETFS must match the Select Sector SPDR rows of data/etf_overrides.csv.
"""
import csv
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

FUNCS = ["_setupSma", "_setupEmaSeries", "priceChartModel", "basketEtfFit", "groupEtfChoices", "rsLineSeries", "rsLineChange", "rsLineEma", "rsBenchChoices", "rsBenchPick", "rsBenchNext", "chartPivotsInView"]
CONSTS = ["SETUP_EMA_MIN_BARS", "SETUP_EMA50_MIN_BARS", "BASKET_ETF_MIN_R", "SECTOR_ETFS", "RS_LINE_MIN_SESSIONS", "RS_LINE_EMA"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [funcs, consts, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of consts) {
  const i = src.indexOf('\n    const ' + c + ' = ');
  const j = src.indexOf(';\n', i);
  code += src.slice(i, j + 2);
}
for (const f of funcs) {
  const i = src.indexOf('\n    function ' + f + '(');
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7);
}
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, CONSTS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _bars(n):
    c = [100 + i for i in range(n)]
    return {"d": [f"d{i}" for i in range(n)], "o": [x - 0.5 for x in c], "h": [x + 1 for x in c],
            "l": [x - 1 for x in c], "c": c, "v": [1000 + i for i in range(n)]}


def test_price_chart_cuts_the_window_but_keeps_mas_from_the_full_year():
    m = _js("priceChartModel", _bars(250), 63)
    assert m["n"] == 63 and m["d"][0] == "d187" and m["d"][-1] == "d249"
    # 50MA of closes 100..: at bar i it is the mean of c[i-49..i] = 100 + i - 24.5
    assert m["sma50"][0] == pytest.approx(100 + 187 - 24.5)
    assert m["sma200"][0] is None                                   # 200MA needs 200 bars
    assert m["sma200"][12] == pytest.approx(100 + 199 - 99.5)       # bar 199 is the first with one
    assert all(v is not None for v in m["ema21"])
    assert m["pct"][0] == pytest.approx((287 / 286 - 1) * 100)      # vs the close before the window
    assert m["hi"] == pytest.approx(350) and m["lo"] == pytest.approx(199.5)
    assert m["chg"] == pytest.approx((349 / 287 - 1) * 100)
    assert m["vmax"] == 1249


def test_price_chart_50ema_needs_100_closes_and_widens_the_range():
    # MA-TAG-50EMA: the 50EMA line is recursive (seed = first close), none before 100 closes.
    m = _js("priceChartModel", _bars(250), 63)
    assert all(v is not None for v in m["ema50"])
    m = _js("priceChartModel", _bars(100), 100)
    assert m["ema50"][:99] == [None] * 99 and m["ema50"][99] is not None
    # on a steadily rising series the EMA trails below the close
    assert m["ema50"][99] < m["c"][99]
    assert _js("priceChartModel", _bars(99), 99)["ema50"] == [None] * 99


def test_price_chart_short_history_and_missing_ohlc():
    m = _js("priceChartModel", {"d": ["a", "b", "c"], "c": [10, 11, 9]}, 126)
    assert m["n"] == 3 and m["o"] == [10, 11, 9] and m["h"] == [10, 11, 9]   # o/h/l fall back to the close
    assert m["sma50"] == [None, None, None] and m["ema21"] == [None, None, None]
    assert m["pct"][0] is None
    assert _js("priceChartModel", {"c": [10]}, 63) is None


DATA = {"sessions": 60, "etfs": {"JETS": {"r1m": -2.7}},
        "baskets": {"industry": {
            "Airlines": {"spy_r": 0.61, "etfs": [["JETS", 0.98, 0.82], ["XTN", 0.8, 0.45], ["VCR", 0.76, 0.39]]},
            "Advertising Agencies": {"spy_r": 0.5, "etfs": [["XLC", 0.67, 0.56]]},
            "Big Tech": {"spy_r": 0.95, "etfs": [["QQQ", 0.9, 1.0]]}},
            "theme": {"Space Tech": {"spy_r": 0.7, "etfs": [["UFO", 0.91, 0.59]]}}}}


def test_group_etf_choices_industry_theme_sector_and_none():
    a = _js("groupEtfChoices", DATA, "industry", "Airlines")
    assert [e["t"] for e in a["etfs"]] == ["JETS", "XTN"] and a["why"] == "fit"   # VCR under 0.8
    assert a["sessions"] == 60 and a["spyR"] == 0.61
    assert [e["t"] for e in _js("groupEtfChoices", DATA, "theme", "Space Tech")["etfs"]] == ["UFO"]
    s = _js("groupEtfChoices", None, "sector", "Technology")
    assert s["etfs"] == [{"t": "XLK", "r": None, "beta": None}] and s["why"] == "sector"
    n = _js("groupEtfChoices", DATA, "industry", "Advertising Agencies")
    assert n["etfs"] == [] and n["near"] == {"t": "XLC", "r": 0.67, "spyR": 0.5}
    assert _js("groupEtfChoices", DATA, "industry", "Big Tech")["etfs"] == []     # SPY fits better
    assert _js("groupEtfChoices", DATA, "industry", "Nope") == {"etfs": [], "why": "none", "near": None}


def test_sector_etfs_match_etf_overrides_csv():
    src = HTML.read_text(encoding="utf-8")
    block = src[src.index("const SECTOR_ETFS = {"):]
    block = block[:block.index("};")]
    js = dict(re.findall(r"'([^']+)': '([A-Z]+)'", block))
    with open(ROOT / "data" / "etf_overrides.csv", newline="") as f:
        csv_map = {r["finviz_sector"]: r["ticker"] for r in csv.DictReader(f) if r["kind"] == "sector" and "Select Sector SPDR" in r["etf_name"]}
    assert js == csv_map
    sectors = json.loads((ROOT / "data" / "finviz_sector_industry_map.json").read_text())["sectors"]
    assert set(js) == set(sectors)


def test_rs_line_divides_by_spy_on_the_same_date_and_flags_new_highs():
    bars = {"d": ["a", "b", "c", "d", "e"], "c": [10, 12, 11, 15, 14]}
    spy = {"d": ["a", "b", "d", "e"], "c": [100, 100, 100, 200]}          # no SPY bar on "c"
    out = _js("rsLineSeries", bars, spy, 1)
    assert out["rs"] == [0.1, 0.12, None, 0.15, 0.07]
    # first value can't be a high (minSessions=1); "b" and "d" set new highs; "e" falls
    assert out["nh"] == [False, True, False, True, False]
    assert _js("rsLineSeries", bars, spy, 5)["nh"] == [False] * 5          # not enough history yet
    assert _js("rsLineSeries", bars, None) is None
    assert _js("rsLineSeries", bars, {"d": ["x"], "c": [1]}) is None       # no date in common


def test_rs_line_lead_marks_rs_highs_while_price_is_below_its_high():
    # price peaks on "b" (12) then dips; SPY falls harder, so the RS line keeps making highs.
    bars = {"d": list("abcde"), "c": [10, 12, 11, 11.5, 13]}
    spy = {"d": list("abcde"), "c": [100, 100, 80, 70, 70]}
    out = _js("rsLineSeries", bars, spy, 1)
    assert out["nh"] == [False, True, True, True, True]
    # "c" and "d": RS high with the close below 12 → before price; "e": price at a new high too.
    assert out["lead"] == [False, False, True, True, False]


def test_rs_line_change_from_first_value_in_view():
    assert _js("rsLineChange", [None, 0.1, 0.12], 2) == pytest.approx(20)
    assert _js("rsLineChange", [0.2, 0.1], 1) == pytest.approx(-50)
    assert _js("rsLineChange", [None, None], 1) is None
    assert _js("rsLineChange", [0.1, None], 1) is None


def test_rs_line_ema_skips_gaps_and_waits_for_span_values():
    out = _js("rsLineEma", [1, None, 1, 4], 3)
    # a = 0.5: 1, gap (null), 1, then 0.5·4 + 0.5·1 = 2.5 on the 3rd value
    assert out == [None, None, None, 2.5]
    assert _js("rsLineEma", [], 3) == []
    assert _js("rsLineEma", [2, 2], 21) == [None, None]


ETF_FITS = {"baskets": {"industry": {
    "Semiconductors": {"spy_r": 0.84, "etfs": [["SOXX", 0.99, 0.98], ["SMH", 0.98, 1.0]]},
    "Airlines": {"spy_r": 0.9, "etfs": [["JETS", 0.85, 1.1]]},          # under SPY's r → no fit
}}}


def test_rs_bench_choices_spy_then_sector_then_group_etf():
    ch = _js("rsBenchChoices", "NVDA", {"industry": "Semiconductors", "sector": "Technology"}, ETF_FITS)
    assert ch == [{"kind": "spy", "t": "SPY"}, {"kind": "sector", "t": "XLK"}, {"kind": "group", "t": "SOXX"}]
    # no ETF passes the r rule, unknown sector → SPY only
    assert _js("rsBenchChoices", "DAL", {"industry": "Airlines", "sector": None}, ETF_FITS) == [{"kind": "spy", "t": "SPY"}]
    # nothing known, or ETF data not loaded yet
    assert _js("rsBenchChoices", "X", {"industry": None, "sector": None}, None) == [{"kind": "spy", "t": "SPY"}]
    # the symbol itself is never its own benchmark; SPY has none
    assert [c["t"] for c in _js("rsBenchChoices", "SOXX", {"industry": "Semiconductors", "sector": "Technology"}, ETF_FITS)] == ["SPY", "XLK"]
    assert [c["t"] for c in _js("rsBenchChoices", "XLK", {"industry": None, "sector": "Technology"}, None)] == ["SPY"]
    assert _js("rsBenchChoices", "SPY", {"industry": None, "sector": None}, None) == []


def test_rs_bench_pick_and_cycle():
    ch = [{"kind": "spy", "t": "SPY"}, {"kind": "group", "t": "SOXX"}]
    assert _js("rsBenchPick", ch, "group")["t"] == "SOXX"
    assert _js("rsBenchPick", ch, "sector")["t"] == "SPY"      # saved kind not available → SPY
    assert _js("rsBenchPick", [], "spy") is None
    assert _js("rsBenchNext", ch, "spy") == "group"
    assert _js("rsBenchNext", ch, "group") == "spy"
    assert _js("rsBenchNext", [], "group") == "spy"


def _lvl(price, run_start, freeze=None, live=False):
    return {"price": price, "runStart": run_start, "freeze": freeze, "live": live}


def test_chart_pivots_old_frozen_level_does_not_stretch_the_range():
    # RMVP-CHART-RANGE: window starts at bar 100 of 200; candles span 50..60.
    levels = [_lvl(90, 40, freeze=120),            # frozen, coil before the window, far above
              _lvl(58, 50, freeze=130),            # frozen, coil before the window, inside range
              _lvl(65, 150, freeze=170),           # frozen, coil inside the window
              _lvl(61, 180, live=True),            # live
              _lvl(30, 10, freeze=60)]             # ended before the window
    r = _js("chartPivotsInView", levels, 100, 200, 50, 60)
    assert (r["lo"], r["hi"]) == (50, 65)
    assert sorted(L["price"] for L in r["piv"]) == [58, 61, 65]
    assert _js("chartPivotsInView", None, 0, 10, 1, 2) == {"piv": [], "lo": 1, "hi": 2}
