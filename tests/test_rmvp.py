"""RMVP-CHART: the owner's RMVP levels and MA tag / daily U&R reads.

scripts/rmvp.py + scripts/ma_tags.py are ports of the owner's locked specs; docs/index.html
rmvpLevels() / maTagEvents() are their JS twins. Parity runs on real Yahoo bars
(tests/fixtures/rmvp/bars.json, 260 sessions of ARM, CRWD, ALAB, AAPL as of 2026-12-15),
cut at several points so forming, frozen and merged levels all get compared.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ma_tags  # noqa: E402
import rmvp  # noqa: E402

HTML = ROOT / "docs" / "index.html"
BARS = json.loads((ROOT / "tests" / "fixtures" / "rmvp" / "bars.json").read_text())

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [cases] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const grab = f => { const i = src.indexOf('\n    function ' + f + '('); return src.slice(i, src.indexOf('\n    }\n', i) + 7); };
const a = src.indexOf('    const RMVP = {'), b = src.indexOf('    const _overlayCache');
const code = src.match(/\n    const SETUP_EMA_MIN_BARS = [^\n]*/)[0] + src.match(/\n    const SETUP_EMA50_MIN_BARS = [^\n]*/)[0] + '\n' + grab('_setupSma') + grab('_setupEmaSeries')
  + src.slice(a, b) + ';({ rmvpLevels, maTagEvents })';
const api = eval(code);
console.log(JSON.stringify(cases.map(bars => ({ lv: api.rmvpLevels(bars, null), lv2: api.rmvpLevels(bars), tags: api.maTagEvents(bars) }))));
"""


def _js(cases):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML)], input=json.dumps([cases]),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _cut(b, n):
    return {k: v[:n] for k, v in b.items()}


CASES = [(t, n) for t in sorted(BARS) for n in (260, 230, 200, 150)]


def test_python_and_js_agree_on_real_bars():
    cases = [_cut(BARS[t], n) for t, n in CASES]
    js = _js(cases)
    n_lv = n_tag = n_under = n_e50 = 0
    for (t, n), b, out in zip(CASES, cases, js):
        for key, mx in (("lv", None), ("lv2", rmvp.RMVP_MAX_LEVELS)):
            py = rmvp.rmvp_levels(b["h"], b["l"], b["c"], max_levels=mx)
            assert len(py) == len(out[key]), (t, n, key)
            for p, j in zip(py, out[key]):
                n_lv += 1
                assert (p["run_start"], p["run_end"], p["span_start"], p["freeze"], p["live"], p["stale"],
                        p["forming"], p["ema21_compressed"]) == \
                       (j["runStart"], j["runEnd"], j["spanStart"], j["freeze"], j["live"], j["stale"],
                        j["forming"], j["ema21Compressed"]), (t, n, p, j)
                assert p["price"] == pytest.approx(j["price"]) and p["coil_low"] == pytest.approx(j["coilLow"])
                assert p["pct_away"] == pytest.approx(j["pctAway"]) and p["atr_away"] == pytest.approx(j["atrAway"])
        py_t = ma_tags.ma_tag_events(b["h"], b["l"], b["c"])
        assert [(x["i"], x["ma"], x["kind"], x["under"], x["days_below"]) for x in py_t] == \
               [(x["i"], x["ma"], x["kind"], x["under"], x["daysBelow"]) for x in out["tags"]], (t, n)
        for p, j in zip(py_t, out["tags"]):
            n_tag += 1
            n_under += p["under"]
            n_e50 += p["ma"] == "ema50"
            if p["kind"] == "ur":
                assert p["depth_atr"] == pytest.approx(j["depthAtr"]) and p["stop"] == pytest.approx(j["stop"])
            elif p["under"]:
                assert p["depth_atr"] == pytest.approx(j["depthAtr"]) and p["pierce_low"] == j["pierceLow"]
    assert n_lv > 50 and n_tag > 50 and n_under > 10   # the fixture exercises both reads + undercuts
    assert n_e50 > 10   # MA-TAG-50EMA: the 50EMA tags agree too


def _bars(h, l, c):
    return np.array(h, float), np.array(l, float), np.array(c, float)


def _coil_series():
    """25 choppy warm-up bars (range 4, mid swinging +-5, never tight), then 8 tight bars
    (range 0.5) at ~100 with the coil high 100.5 on the last bar."""
    h, l, c = [], [], []
    for i in range(25):
        mid = 95 + (5 if i % 2 else -5)
        h.append(mid + 2); l.append(mid - 2); c.append(mid)
    for i in range(8):
        h.append(100.4 + (0.1 if i == 7 else 0)); l.append(99.9); c.append(100.2)
    return h, l, c


def test_coil_level_is_tight_bar_high_and_low():
    h, l, c = _coil_series()
    lv = rmvp.rmvp_levels(*_bars(h, l, c))
    assert len(lv) == 1
    L = lv[0]
    assert L["price"] == pytest.approx(100.5) and L["coil_low"] == pytest.approx(99.9)
    assert L["live"] and L["forming"] and L["age"] == 0


def test_level_freezes_on_close_above_level_plus_adr_mult():
    h, l, c = _coil_series()
    a = rmvp.adr(*_bars(h, l, c)[:2])[-1]
    # a close just inside the buffer keeps it live; past it freezes it
    h2, l2, c2 = h + [101.0], l + [100.0], c + [100.5 + rmvp.RMVP_UP_FREEZE * a * 0.5]
    assert rmvp.rmvp_levels(*_bars(h2, l2, c2))[0]["live"]
    h3, l3, c3 = h + [110.0], l + [100.0], c + [109.0]
    L = rmvp.rmvp_levels(*_bars(h3, l3, c3))[0]
    assert not L["live"] and L["freeze"] == len(c3) - 1


def test_no_levels_on_empty_or_short_history():
    assert rmvp.rmvp_levels([], [], []) == []
    assert rmvp.rmvp_levels([1, 2], [0.5, 1], [1, 1.5]) == []


def test_ma_tag_and_undercut_rally():
    # 70 flat-ish bars at 100 (EMA/SMA ~100), then 2 closes below, then a tag back above.
    h = [100.5] * 70; l = [99.5] * 70; c = [100.0] * 70
    h += [99.6, 99.4, 100.6]; l += [98.8, 98.5, 100.01]; c += [99.0, 98.9, 100.5]
    ev = [e for e in ma_tags.ma_tag_events(h, l, c) if e["i"] == 72]
    assert {e["ma"] for e in ev} == {"ema21", "sma50"}   # no 50EMA before EMA50_MIN_BARS (100) closes
    assert all(e["kind"] == "ur" and e["days_below"] == 2 for e in ev)
    e = next(x for x in ev if x["ma"] == "sma50")
    assert e["pierce_low"] == pytest.approx(98.5)
    assert e["stop"] < 98.5


def test_undercut_reclaim_bar_counts_in_app_rule_only():
    # 2 closes below, then a reclaim bar that trades under the MA and closes back above it.
    h = [100.5] * 70; l = [99.5] * 70; c = [100.0] * 70
    h += [99.6, 99.4, 100.6]; l += [98.8, 98.5, 97.9]; c += [99.0, 98.9, 100.5]
    app = [e for e in ma_tags.ma_tag_events(h, l, c) if e["i"] == 72 and e["ma"] == "sma50"]
    assert len(app) == 1 and app[0]["kind"] == "ur" and app[0]["under"]
    assert app[0]["pierce_low"] == pytest.approx(97.9)   # the reclaim bar's own low counts
    assert not [e for e in ma_tags.ma_tag_events(h, l, c, rule="locked") if e["i"] == 72]


def test_undercut_and_hold_is_an_undercut_tag():
    h = [100.5] * 70; l = [99.5] * 70; c = [100.0] * 70
    h += [100.6]; l += [99.0]; c += [100.3]     # prior close at the MA, dips under, closes above
    ev = [e for e in ma_tags.ma_tag_events(h, l, c) if e["i"] == 70 and e["ma"] == "sma50"]
    assert len(ev) == 1 and ev[0]["kind"] == "tag" and ev[0]["under"] and ev[0]["depth_atr"] > 0
    assert not [e for e in ma_tags.ma_tag_events(h, l, c, rule="locked") if e["i"] == 70]
    with pytest.raises(ValueError):
        ma_tags.ma_tag_events(h, l, c, rule="nope")


def test_gap_up_above_zone_is_not_a_tag():
    h = [100.5] * 70; l = [99.5] * 70; c = [100.0] * 70
    h += [99.6, 104.0]; l += [98.8, 103.0]; c += [99.0, 103.5]   # low far above MA + 0.25 ATR
    for rule in ("app", "locked"):
        assert not [e for e in ma_tags.ma_tag_events(h, l, c, rule=rule) if e["i"] >= 70]


def test_last_bar_still_trading_guard():
    """Tags read closed bars only: a last bar dated today before 16:00 ET is still trading."""
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    js = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const i = src.indexOf('    function barsLastIsOpen('), j = src.indexOf('\n    }\n', i) + 7;
eval(src.slice(i, j));
console.log(JSON.stringify([
  barsLastIsOpen('2026-12-15', new Date('2026-12-15T18:00:00Z')),   // 13:00 ET, trading
  barsLastIsOpen('2026-12-15', new Date('2026-12-15T21:30:00Z')),   // 16:30 ET, closed
  barsLastIsOpen('2026-12-12', new Date('2026-12-15T15:00:00Z')),   // last bar is Friday's
  barsLastIsOpen('2026-07-01', new Date('2026-07-01T19:59:00Z')),   // 15:59 EDT
]));
"""
    r = subprocess.run(["node", "-e", js, str(HTML)], capture_output=True, text=True, check=True)
    assert json.loads(r.stdout) == [True, False, False, True]


def test_ema50_has_no_value_before_min_bars_and_tags_after():
    assert ma_tags.EMA50_MIN_BARS == 100 and "ema50" in ma_tags.MA_TAG_MAS
    c = [100.0] * 130
    m = ma_tags.ma_series(c)["ema50"]
    assert np.isnan(m[:99]).all() and m[99] == pytest.approx(100.0)
    h = [100.5] * 120; l = [99.5] * 120; c = [100.0] * 120
    h += [99.6, 100.6]; l += [98.8, 99.7]; c += [99.0, 100.5]
    ev = [e for e in ma_tags.ma_tag_events(h, l, c) if e["i"] == 121]
    assert {e["ma"] for e in ev} == {"ema21", "ema50", "sma50"}
    assert [e["ma"] for e in ev] == sorted(e["ma"] for e in ev)
