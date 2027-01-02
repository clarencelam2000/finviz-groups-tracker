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
const state = { taxonomy: JSON.parse(process.argv[2]).taxonomy || null };
const _rmvp = JSON.parse(process.argv[2]).rmvp || {};
const rmvpFor = t => (t in _rmvp ? { date: '2026-12-15', levels: _rmvp[t] } : null);
const _radar = JSON.parse(process.argv[2]).radar || {};
const pickRadarName = t => _radar[t] || null;
const _rdate = JSON.parse(process.argv[2]).radarDate || null;
const pickRadarDate = () => _rdate;
const NYSE_HOLIDAYS = new Set(['2026-12-25']);
const isoLocalDate = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const [passes, norm, count] = eval(
    grab('    // ── SCREEN core', '    // ── end SCREEN core') +
    grab('function rmvpFilterDist', '    // Pick row chip') +
    grab('function _pPct', 'function _pCapB').replace(/\n    function _pCapB[\s\S]*/, '')
  + grab('const LAUNCH_NEAR_HIGH_PCT', '// ── Guide')
  + grab('function launchIsTight', '    function _pCapB')
  + grab('function _pVolRaw', '    function fmtDollarVol')
  + grab('function focusDollarVol', '    // ATR as % of price')
  + grab('const EARNINGS_MONTH_ABBR', '    // Color only upcoming dates')
  + grab('function deriveRiskMetrics', '    // __buildRiskBasisContent')
  + grab('const PICK_FILTERS_KEY', '    function loadPickFilters')
  + ';[passesPickFilters, normalizePickFilters, pickFiltersActiveCount]');
const { cases, filters } = JSON.parse(process.argv[2]);
const out = {};
for (const [k, c] of Object.entries(cases)) {
  const f = norm(filters[c.f]);
  out[k] = { pass: passes(c.row, f, c.launch, c.focus), active: count(f) };
}
out.__norm = norm({ minDolVolM: '-5', adrMin: 'abc', adrMax: '8', chips: ['At 20MA', 'Bogus'] });
console.log(JSON.stringify(out));
"""

# Price 100, Avg Volume 2M -> $200M/day. Volatility M 4% (ADR). 20MA ~0.2 ATR below price
# (SMA20 +0.6%, ATR 3) and above the 50MA -> "At 20MA". 52W High -5% (not "At high").
ROW = {"Price": "100", "Avg Volume": "2.00M", "Volatility M": "4.00%", "ATR": "3",
       "SMA20": "0.60%", "SMA50": "5.00%", "SMA200": "20.00%", "52W High": "-5.00%",
       "atr_ext_50": "1.6"}


def _run(cases, filters, rmvp=None, radar=None, radar_date=None):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps({"cases": cases, "filters": filters, "rmvp": rmvp or {}, "radar": radar or {}, "radarDate": radar_date})],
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
    assert n == {"minDolVolM": None, "adrMin": None, "adrMax": 8, "earnDays": None, "ext": {}, "rr": {},
                 "lists": [], "tested": [], "minFocus": None, "priceMin": None, "priceMax": None,
                 "maxOffHigh": None, "sectors": [], "group": None, "buckets": [], "chips": ["At 20MA"],
                 "rsl": [], "minVsSpy": None, "vsSpyTf": "month", "rmvpMaxAtr": None, "rmvpSide": "any", "rmvpEma21": False, "flags": [], "narrow": None, "narrowStep": "full"}


def _earn_in(days):
    import datetime as dt
    d = dt.date.today() + dt.timedelta(days=days)
    return d.strftime("%b ") + str(d.day) + "/a"


def test_earnings_hides_names_reporting_within_n_days():
    f = {"5": {"earnDays": 5}, "0": {"earnDays": 0}}
    out = _run({
        "in3": {"row": dict(ROW, Earnings=_earn_in(3)), "f": "5"},
        "today": {"row": dict(ROW, Earnings=_earn_in(0)), "f": "0"},
        "in9": {"row": dict(ROW, Earnings=_earn_in(9)), "f": "5"},
        "past": {"row": dict(ROW, Earnings=_earn_in(-20)), "f": "5"},
        "none": {"row": dict(ROW, Earnings="-"), "f": "5"},
    }, f)
    assert not out["in3"]["pass"] and not out["today"]["pass"]
    assert out["in9"]["pass"], "earnings beyond N days passes"
    assert out["past"]["pass"] and out["none"]["pass"], "no upcoming date isn't 'within N days'"


def test_max_atr_distance_from_20ma_and_50ma():
    # Raw row (no overlay): derived from Price/SMA%/ATR. 20MA ext ~0.2, 50MA ext ~1.6.
    f = {"20ok": {"ext": {"s20": {"max": 1}}}, "20tight": {"ext": {"s20": {"max": 0.1}}},
         "50ok": {"ext": {"s50": {"max": 2}}}, "50tight": {"ext": {"s50": {"max": 1.5}}}}
    out = _run({k: {"row": ROW, "f": k} for k in f}, f)
    assert out["20ok"]["pass"] and out["50ok"]["pass"]
    assert not out["20tight"]["pass"] and not out["50tight"]["pass"]
    # Overlaid row (Picks basis / Morning live merge): its atr_ext_* values win.
    hod = dict(ROW, atr_ext_20="2.5", atr_ext_50="3.9")
    out = _run({"hod": {"row": hod, "f": "20ok"}, "missing": {"row": {"Price": "10"}, "f": "50ok"}}, f)
    assert not out["hod"]["pass"]
    assert not out["missing"]["pass"], "unknown distance can't confirm the cap -> hidden"


def test_saved_max_ext_moves_to_the_sma_max_in_atr():
    out = _run({"old": {"row": ROW, "f": "old"}, "tight": {"row": ROW, "f": "tight"}},
               {"old": {"maxExt20": 1, "maxExt50": 2}, "tight": {"maxExt50": 1.5}})
    assert out["old"] == {"pass": True, "active": 2}
    assert out["tight"]["pass"] is False


def test_ext_min_max_and_percent_on_the_smas():
    # 50 SMA = 100 / 1.05 = 95.24 -> +5.0 % and (100 - 95.24) / 3 = 1.59 ATR above it.
    f = {"band": {"ext": {"s50": {"min": 1, "max": 2}}}, "above2": {"ext": {"s50": {"min": 2}}},
         "pct_ok": {"ext": {"s50": {"min": 4.9, "max": 5.1, "unit": "pct"}}},
         "pct_low": {"ext": {"s50": {"max": 4, "unit": "pct"}}},
         "below": {"ext": {"s20": {"max": -0.1}}}}
    out = _run({k: {"row": ROW, "f": k} for k in f}, f)
    assert out["band"]["pass"] and out["pct_ok"]["pass"]
    assert not out["above2"]["pass"] and not out["pct_low"]["pass"]
    assert not out["below"]["pass"], "20 SMA sits below the price, so 'at least 0.1 ATR below' fails"


def test_ema_distance_reads_the_radar_levels():
    radar = {"AAA": {"e21": 96, "e9": 99, "atr": 2.5, "c": 100}}
    row = dict(ROW, Ticker="AAA")              # Finviz ATR 3 wins over the radar's 2.5
    f = {"e21_atr": {"ext": {"e21": {"min": 1.3, "max": 1.4}}},      # (100 - 96) / 3 = 1.33
         "e21_pct": {"ext": {"e21": {"min": 4.1, "max": 4.2, "unit": "pct"}}},   # 4.17 %
         "e9_tight": {"ext": {"e9": {"max": 0.4}}}, "e9_far": {"ext": {"e9": {"min": 1}}}}
    out = _run({k: {"row": row, "f": k} for k in f}
               | {"nor": {"row": dict(ROW, Ticker="ZZZ"), "f": "e21_atr"}}, f, radar=radar)
    assert out["e21_atr"]["pass"] and out["e21_pct"]["pass"] and out["e9_tight"]["pass"]
    assert not out["e9_far"]["pass"]
    assert not out["nor"]["pass"], "not in the radar -> no 21 EMA level -> hidden"
    # Overlaid row: its basis price (P) is what's measured.
    hod = dict(row, P=104.5)
    out = _run({"hod": {"row": hod, "f": "e21_atr"}}, f, radar=radar)
    assert not out["hod"]["pass"]


def test_ema_rolls_one_session_forward_when_the_radar_is_a_day_older():
    # 21 EMA 96 at the radar's 12/16 close; picks dated 12/17 at price 100, ATR 3.
    # Rolled: 96 + 2/22 * (100 - 96) = 96.364 -> (100 - 96.364) / 3 = 1.21 ATR (unrolled: 1.33).
    radar = {"AAA": {"e21": 96, "e9": 99, "s10": 97, "s200": 80, "atr": 2.5, "c": 100}}
    f = {"rolled": {"ext": {"e21": {"min": 1.2, "max": 1.22}}},
         "unrolled": {"ext": {"e21": {"min": 1.33, "max": 1.34}}},
         "s10": {"ext": {"s10": {"min": 0.99, "max": 1.01}}},          # SMAs never roll: (100-97)/3
         "s200": {"ext": {"s200": {"min": 24.9, "max": 25.1, "unit": "pct"}}}}
    row = dict(ROW, Ticker="AAA", date="2026-12-17")
    one = _run({k: {"row": row, "f": k} for k in f}, f, radar=radar, radar_date="2026-12-16")
    assert one["rolled"]["pass"] and not one["unrolled"]["pass"]
    assert one["s10"]["pass"] and one["s200"]["pass"]
    same = _run({k: {"row": row, "f": k} for k in f}, f, radar=radar, radar_date="2026-12-17")
    assert same["unrolled"]["pass"] and not same["rolled"]["pass"], "same date: no roll"
    two = _run({k: {"row": row, "f": k} for k in f}, f, radar=radar, radar_date="2026-12-15")
    assert two["unrolled"]["pass"], "two sessions old: one roll would be wrong, so none"
    # Morning rows carry their session date in _pxDate; a weekend between counts as one session.
    mon = dict(ROW, Ticker="AAA", _pxDate="2026-12-21", date="2026-12-18")
    out = _run({"mon": {"row": mon, "f": "rolled"}}, f, radar=radar, radar_date="2026-12-18")
    assert out["mon"]["pass"]


def test_last_bar_flags_and_days_since_high():
    radar = {"AAA": {"stk": 1, "ins": 1, "nr7": 0, "dh": 3}, "BBB": {"stk": 0, "ins": 1, "nr7": 1, "dh": None}}
    a, b = dict(ROW, Ticker="AAA"), dict(ROW, Ticker="BBB")
    f = {"stk_ins": {"flags": ["ins", "stk"]}, "nr7": {"flags": ["nr7"]}, "dh": {"rr": {"dh": {"max": 5}}}}
    out = _run({f"{t}_{k}": {"row": a if t == "a" else b, "f": k} for k in f for t in "ab"}, f, radar=radar)
    assert out["a_stk_ins"]["pass"] and not out["b_stk_ins"]["pass"], "all of the last-bar facts"
    assert out["b_nr7"]["pass"] and not out["a_nr7"]["pass"]
    assert out["a_dh"]["pass"] and not out["b_dh"]["pass"], "no year of prices -> no days-since -> hidden"
    assert out["a_stk_ins"]["active"] == 1


def test_radar_ranges_and_lists():
    radar = {"AAA": {"rs": 91, "tt": 8, "tts": 3, "rsl": 0, "r3": 5.2, "r10": 12, "vr": 2.4, "list": "L"},
             "BBB": {"rs": 60, "tt": 5, "tts": None, "rsl": -7.5, "r3": -1, "r10": 2, "vr": 0.8, "list": "G"}}
    a, b = dict(ROW, Ticker="AAA"), dict(ROW, Ticker="BBB")
    f = {"rs85": {"rr": {"rs": {"min": 85}}}, "fresh": {"rr": {"tts": {"max": 5}}},
         "rsl5": {"rr": {"rsloff": {"max": 5}}}, "lead": {"lists": ["L", "M"]},
         "vol": {"rr": {"vr": {"min": 2}, "r3": {"min": 4, "max": 6}}}}
    cases = {f"{t}_{k}": {"row": a if t == "a" else b, "f": k} for k in f for t in "ab"}
    out = _run(cases, f, radar=radar)
    for k in f:
        assert out[f"a_{k}"]["pass"], k
        assert not out[f"b_{k}"]["pass"], k
    assert out["a_vol"]["active"] == 2
    out = _run({"none": {"row": dict(ROW, Ticker="ZZZ"), "f": "lead"}}, f, radar=radar)
    assert not out["none"]["pass"], "not in the radar -> hidden while a radar filter is on"


def test_min_focus_score():
    f = {"60": {"minFocus": 60}}
    out = _run({
        "above": {"row": ROW, "f": "60", "focus": 0.72},
        "edge": {"row": ROW, "f": "60", "focus": 0.6},
        "below": {"row": ROW, "f": "60", "focus": 0.41},
        "not_candidate": {"row": ROW, "f": "60", "focus": None},
    }, f)
    assert out["above"]["pass"] and out["edge"]["pass"]
    assert not out["below"]["pass"] and not out["not_candidate"]["pass"]


# PICK-FILTERS-NEXT (owner yes 2026-12-10): price, % off 52W high, sector, group, bucket.
TAX = {"Technology": ["Semiconductors", "Software - Application"], "Healthcare": ["Biotechnology"]}


def _run_tax(cases, filters):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX),
                          json.dumps({"cases": cases, "filters": filters, "taxonomy": TAX})],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def test_price_band():
    f = {"band": {"priceMin": 50, "priceMax": 150}, "lo": {"priceMin": 120}, "hi": {"priceMax": 80}}
    out = _run({
        "in": {"row": ROW, "f": "band"},
        "below": {"row": ROW, "f": "lo"},
        "above": {"row": ROW, "f": "hi"},
        "missing": {"row": dict(ROW, Price=""), "f": "band"},
    }, f)
    assert out["in"]["pass"] and out["in"]["active"] == 1, "min+max count as one group"
    assert not out["below"]["pass"] and not out["above"]["pass"]
    assert not out["missing"]["pass"]


def test_within_pct_of_52w_high():
    f = {"10": {"maxOffHigh": 10}, "3": {"maxOffHigh": 3}}
    out = _run({
        "near": {"row": ROW, "f": "10"},                                    # 5% below
        "far": {"row": ROW, "f": "3"},
        "above": {"row": dict(ROW, **{"52W High": "2.00%"}), "f": "3"},     # new high
        "missing": {"row": dict(ROW, **{"52W High": ""}), "f": "10"},
    }, f)
    assert out["near"]["pass"] and not out["far"]["pass"]
    assert out["above"]["pass"], "at/above the 52W high has no overhead -> passes"
    assert not out["missing"]["pass"]


def test_sector_group_bucket():
    semi = dict(ROW, group="Semiconductors", Industry="Semiconductors", list_category="leaders")
    bio = dict(ROW, group="Biotechnology", Industry="Biotechnology", list_category="rotation")
    unknown = dict(ROW, group="Not An Industry", list_category="leaders")
    f = {"tech": {"sectors": ["Technology"]},
         "tech_or_hc": {"sectors": ["Technology", "Healthcare"]},
         "grp": {"group": "Semiconductors"},
         "bkt": {"buckets": ["rotation", "accel", "bogus"]},
         "all3": {"sectors": ["Technology"], "group": "Semiconductors", "buckets": ["leaders"]}}
    out = _run_tax({
        "semi_tech": {"row": semi, "f": "tech"},
        "bio_tech": {"row": bio, "f": "tech"},
        "bio_or": {"row": bio, "f": "tech_or_hc"},
        "unknown_tech": {"row": unknown, "f": "tech"},
        "semi_grp": {"row": semi, "f": "grp"},
        "bio_grp": {"row": bio, "f": "grp"},
        "semi_bkt": {"row": semi, "f": "bkt"},
        "bio_bkt": {"row": bio, "f": "bkt"},
        "semi_all3": {"row": semi, "f": "all3"},
    }, f)
    assert out["semi_tech"]["pass"] and not out["bio_tech"]["pass"]
    assert out["bio_or"]["pass"], "sectors combine with OR"
    assert not out["unknown_tech"]["pass"], "industry missing from the taxonomy -> hidden"
    assert out["semi_grp"]["pass"] and not out["bio_grp"]["pass"]
    assert out["bio_bkt"]["pass"] and not out["semi_bkt"]["pass"]
    assert out["semi_all3"] == {"pass": True, "active": 3}


_PERSIST_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); const j = s.indexOf(end, i); if (i < 0 || j < 0) throw new Error(start); return s.slice(i, j); };
const store = {};
const localStorage = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
const state = { taxonomy: null, pickFilters: null };
eval(grab('    // ── SCREEN core', '    // ── end SCREEN core') + grab('const PICK_FILTERS_KEY', '    function rerenderPickFilterTabs')
     + ';globalThis.__api = { norm: normalizePickFilters, load: loadPickFilters, save: savePickFilters, KEY: PICK_FILTERS_KEY };');
const { norm, load, save, KEY } = globalThis.__api;
state.pickFilters = norm({ group: 'Semiconductors', priceMin: 20 });
save();
const saved = JSON.parse(store[KEY]);
store[KEY] = JSON.stringify({ group: 'Gambling', priceMin: 30 });   // older save that still has a group
load();
console.log(JSON.stringify({ saved, loaded: state.pickFilters, live: true }));
"""


def test_group_filter_is_session_only():
    res = subprocess.run(["node", "-e", _PERSIST_HARNESS, str(INDEX)], capture_output=True, text=True, check=True)
    out = json.loads(res.stdout)
    assert out["saved"]["group"] is None and out["saved"]["priceMin"] == 20, "group is not written to storage"
    assert out["loaded"]["group"] is None and out["loaded"]["priceMin"] == 30, "a stored group is ignored on load"


# PICK-FILTERS-COUNTS (owner yes 2026-12-10): section headers read "X of Y names" while any
# filter is on, plain "Y names" otherwise.
_COUNT_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (a, b) => { const i = s.indexOf(a); const j = s.indexOf(b, i); if (i < 0 || j < 0) throw new Error(a); return s.slice(i, j); };
const state = { pickFilters: null };
const [norm, label] = eval(grab('    // ── SCREEN core', '    // ── end SCREEN core') + grab('const PICK_FILTER_CHIPS', '    // A pick\'s industry group')
  + grab('function pickSectionCount', '    function pickFilterChipCounts')
  + ';[normalizePickFilters, pickSectionCount]');
const out = [];
state.pickFilters = norm({});
out.push(label(2, 2, ['name', 'names']), label(1, 1, ['name', 'names']), label(7, 7, null));
state.pickFilters = norm({ priceMin: 20 });
out.push(label(1, 2, ['name', 'names']), label(2, 2, ['name', 'names']), label(0, 1, ['name', 'names']), label(3, 7, null));
console.log(JSON.stringify(out));
"""


def test_section_count_label():
    res = subprocess.run(["node", "-e", _COUNT_HARNESS, str(INDEX)], capture_output=True, text=True, check=True)
    assert json.loads(res.stdout) == ["2 names", "1 name", "7",
                                      "1 of 2 names", "2 of 2 names", "0 of 1 name", "3 of 7"]


# RMVP-FILTER (owner yes 2026-12-16): a live RMVP pivot within N ATR of the row's Price, on a side.
# ROW: Price 100, ATR 3. AAA: pivot 101.5 (+0.5 ATR, above) and 97 (−1 ATR, below).
def test_rmvp_filter_distance_and_side():
    rmvp = {"AAA": [{"p": 101.5, "low": 98, "pct": 1.5, "atr": 0.5}, {"p": 97, "low": 94, "pct": -3, "atr": -1}],
            "BBB": [], "CCC": [{"p": 110, "low": 104, "pct": 10, "atr": 3.3}]}
    a = dict(ROW, Ticker="AAA")
    f = {"any06": {"rmvpMaxAtr": 0.6}, "any04": {"rmvpMaxAtr": 0.4},
         "under06": {"rmvpMaxAtr": 0.6, "rmvpSide": "under"}, "over06": {"rmvpMaxAtr": 0.6, "rmvpSide": "over"},
         "over1": {"rmvpMaxAtr": 1, "rmvpSide": "over"}, "bad_side": {"rmvpMaxAtr": 0.6, "rmvpSide": "x"}}
    out = _run({
        "any06": {"row": a, "f": "any06"}, "any04": {"row": a, "f": "any04"},
        "under06": {"row": a, "f": "under06"}, "over06": {"row": a, "f": "over06"},
        "over1": {"row": a, "f": "over1"}, "bad_side": {"row": a, "f": "bad_side"},
        "live_price": {"row": dict(a, Price="101.3"), "f": "any04"},   # 0.07 ATR under 101.5 live
        "no_live_level": {"row": dict(ROW, Ticker="BBB"), "f": "any06"},
        "no_read": {"row": dict(ROW, Ticker="ZZZ"), "f": "any06"},
        "far": {"row": dict(ROW, Ticker="CCC"), "f": "any06"},
        "stored_dist": {"row": dict(ROW, Ticker="AAA", Price="", ATR=""), "f": "under06"},
    }, f, rmvp)
    assert out["any06"] == {"pass": True, "active": 1}
    assert not out["any04"]["pass"], "nearest pivot is 0.5 ATR away"
    assert out["under06"]["pass"] and not out["over06"]["pass"] and out["over1"]["pass"]
    assert out["bad_side"]["pass"], "an unknown side falls back to either side"
    assert out["live_price"]["pass"], "distance is measured vs the row's (live) price"
    assert not out["no_live_level"]["pass"] and not out["no_read"]["pass"] and not out["far"]["pass"]
    assert out["stored_dist"]["pass"], "no price/ATR -> the stored EOD distance"


def test_rmvp_filter_on_21ema_only():
    rmvp = {"AAA": [{"p": 101.5, "low": 98, "pct": 1.5, "atr": 0.5},
                    {"p": 102.4, "low": 99, "pct": 2.4, "atr": 0.8, "ema21": True}]}
    a = dict(ROW, Ticker="AAA")
    f = {"e06": {"rmvpMaxAtr": 0.6, "rmvpEma21": True}, "e1": {"rmvpMaxAtr": 1, "rmvpEma21": True},
         "plain06": {"rmvpMaxAtr": 0.6}, "e_only": {"rmvpEma21": True}}
    out = _run({k: {"row": a, "f": k} for k in f}, f, rmvp)
    assert not out["e06"]["pass"], "the 0.5-ATR pivot isn't on the 21EMA; the 21EMA one is 0.8 away"
    assert out["e1"]["pass"] and out["plain06"]["pass"]
    assert out["e_only"] == {"pass": True, "active": 0}, "the checkbox alone filters nothing"


def test_tested_lists_must_all_hold():
    radar = {"APP": {"on": {"early": 1, "health3": 1}}, "NVDA": {"on": {"health3": 1}}}
    f = {"one": {"tested": ["health3"]}, "both": {"tested": ["early", "health3"]}, "bad": {"tested": ["nope"]}}
    row = lambda t: dict(ROW, Ticker=t)
    out = _run({"a": {"row": row("APP"), "f": "both"}, "b": {"row": row("NVDA"), "f": "both"}, "c": {"row": row("NVDA"), "f": "one"},
                "off_radar": {"row": row("ZZZ"), "f": "one"}, "unknown": {"row": row("ZZZ"), "f": "bad"}}, f, radar=radar)
    assert [out[k]["pass"] for k in ("a", "b", "c", "off_radar", "unknown")] == [True, False, True, False, True]
    assert out["a"]["active"] == 1 and out["unknown"]["active"] == 0
