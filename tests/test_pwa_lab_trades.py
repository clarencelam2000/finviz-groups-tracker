"""LAB-LIVE pure PWA helpers (Node, no browser): the same rows and averages as scripts/lab_trades.py, who meets a
finding now, and a past trade's entry / stop / exit read off its bars."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import lab_trades as lt  # noqa: E402

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync('docs/index.html', 'utf8');
const cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); if (i < 0 || j < 0) throw new Error(a); return s.slice(i, j); };
const pcSigned = (v, d = 1) => `${v < 0 ? '-' : '+'}${Math.abs(v).toFixed(d)}`;
const _setupFmtD = d => `${+d.slice(5, 7)}/${+d.slice(8, 10)}`;
const src = cut('    // ── LAB-LIVE (owner ask', '    // ── data ──') + cut('    function labStory(', '    // The point-in-time facts of a row,')
  + cut('    function labNet(', '    // Add this setup to the score') + cut('    const LAB_SLIP_ATR', '    // The point-in-time facts of a row,') + cut('    function labScoreAdd(', '    function labScoreHtml(') + cut('    function labBands(', '    // The cutoffs: each cell is') + cut('    function labPickRows(', '    function labTradeRow(');
const read = f => JSON.parse(fs.readFileSync(f));
const files = () => labJoin(read('data/research/lab_trades.json'), read('data/research/lab_live.json'));
eval(src.replace(/^    (const|let) /gm, '    var ') + '\nconsole.log(JSON.stringify((' + process.argv[1] + ')(...JSON.parse(process.argv[2]))));');
"""


def _js(expr, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, expr, json.dumps(args)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def test_every_line_you_can_tap_counts_the_same_trades_as_python():
    """Each finding, its prior-day-high twin and every table row / chart bar with a rule: same n and R both sides."""
    lab = json.loads(lt.LAB_JSON.read_text())
    tabs = {"ur": lt.unpack(json.loads(lt.TRADES_JSON.read_text())), "pdh": lt.unpack(json.loads(lt.PDH_JSON.read_text()))}
    doors = [d for s in lab["sections"] if s.get("trades") for d in lt.doors(s)]
    got = _js("""(doors) => { const D = { ur: labJoin(read('data/research/lab_trades.json'), null), pdh: labJoin(read('data/research/lab_pdh.json'), null) };
              return doors.map(([, tab, where, one, ex]) => { const T = labExit(D[tab], ex), e = labEv(T, labRows(T, { where, one })); return [e.n, e.r]; }); }""", doors)
    for (name, tab, where, one, ex, _said), (n, r) in zip(doors, got):
        d = tabs[tab][lt.match(tabs[tab], where)]
        d = d.assign(r=d["r" + ex], hold=d["hold" + ex])
        d = d[d["r"].notna()]
        d = lt.positions(d) if one else d
        assert n == len(d) and r == pytest.approx(d["r"].mean(), abs=1e-6), name


def test_added_up_finds_the_deepest_fall():
    T = {"d": [f"2020-01-0{k}" for k in range(1, 8)], "c": {"j": [0, 1, 2, 3, 4, 5], "hold": [1] * 6, "r": [5, -1, -1, 4, -1, 9], "why": [1, 0, 0, 1, 0, 3]}}
    z = _js("(T) => labSum(T, [0, 1, 2, 3, 4, 5])", T)
    assert z["total"] == 6 and z["fall"] == -2 and (z["from"], z["to"]) == ("2020-01-02", "2020-01-04") and len(z["pts"]) == 5


def test_bands_cover_every_value_once():
    for k in ("rs", "rk1"):
        bands = _js("(k) => labBands(k, LAB_F[k].o).map(b => b.w)", k)
        for v in (1, 5, 10, 20, 95, 97.4, 99):
            hit = _js("(k, v, bs) => bs.map(w => w.every(([, op, x]) => LAB_OPS[op](v, x)))", k, v, bands)
            assert sum(hit) == 1, (k, v)


def test_break_waits_for_the_high_with_its_stop_known():
    f = "(row, where, t) => labNowHit(row, { mkt: 0, tape: 1 }, where, t, true)"
    row = {**ROW, "ph": 102}
    assert _js(f, row, [["rk1", "<=", 30]], None)["wait"] == ["over 102.00"]
    assert _js(f, row, [["rk1", "<=", 30]], {"br": True})["wait"] == []
    assert _js(f, row, [["stp", ">=", 5]], None) is None                  # 102 to 98 is 3.9%


def test_joined_files_keep_dates_and_split_at_the_cut():
    n, live, first, last, sorted_ = _js("() => { const T = files(), k = T.c.j; return [T.n, T.live, T.d[k[T.live]], T.d[T.d.length - 1], T.d.every((d, i) => !i || d > T.d[i - 1])]; }")
    P, Q = json.loads(lt.TRADES_JSON.read_text()), json.loads(lt.LIVE_JSON.read_text())
    assert n == P["n"] + Q["n"] and live == P["n"]
    assert first == Q["dates"][Q["cols"]["j"][0]] and last == Q["dates"][-1] and sorted_


def test_files_from_two_different_nights_fall_back_to_the_history():
    n = _js("() => labJoin(read('data/research/lab_trades.json'), { ...read('data/research/lab_live.json'), cut: '2020-01-01' }).n")
    assert n == json.loads(lt.TRADES_JSON.read_text())["n"]
    assert _js("() => labJoin(null, null)") is None


def test_ev_leaves_open_trades_out_and_reads_the_shape():
    T = {"d": ["2020-01-02", "2023-01-03"], "sym": list("ABCD"), "c": {"j": [0, 0, 1, 1], "r": [12, -1, -1, 3], "why": [1, 0, 0, 3], "hold": [1, 1, 1, 1]}}
    e = _js("(T) => labEv(T, [0, 1, 2, 3])", T)
    assert (e["n"], e["open"], e["big"], e["worst"]) == (3, 1, 1, 2)
    assert e["r"] == pytest.approx(10 / 3) and e["h1"] == 5.5 and e["h2"] == -1 and e["years"]["2020"]["n"] == 2


ROW = {"sym": "AAA", "up": 1, "c": 100, "atr": 5, "pl": 98, "l9": 97, "l10": 96, "l21": 90, "l50": 80, "gz": [95, 97.5, 0],
       "rk1": 3, "rs": 99, "dv": 300, "adr": 5, "e21": 2, "pk": 3, "tch": 1, "clus": 1, "days": 4, "tts": 10, "brt": 2}
MKT = {"mkt": 0, "q200": 1, "twin": 0, "br50": 60, "brt": 2}


def _bars(o, h, low, c, d="2026-12-23"):
    return {"d": ["2026-12-22", d], "o": [99, o], "h": [101, h], "l": [98, low], "c": [100, c], "v": [1, 1]}


def test_today_reads_an_undercut_only_when_price_is_back_above():
    f = "(row, b) => labToday(row, b, '2026-12-22')"
    t = _js(f, ROW, _bars(99, 101, 97.4, 99))
    assert t["ur"] and t["su"] == 1 and t["sta"] == pytest.approx(0.32)
    assert not _js(f, ROW, _bars(99, 101, 97.4, 97.8))["ur"]            # still under the prior low
    assert not _js(f, ROW, _bars(99, 101, 92, 99))["ur"]                # low more than 1 ATR away
    assert _js(f, ROW, _bars(99, 101, 97, 99, "2026-12-22")) is None    # no newer bar
    assert _js(f, {**ROW, "c": 50}, _bars(99, 101, 97, 99)) is None     # prices on another scale (a split)


def test_now_says_what_the_entry_day_still_has_to_do():
    f = "(row, mkt, where, t) => labNowHit(row, mkt, where, t)"
    where = [["rk1", "<=", 30], ["mkt", "==", 0], ["pts", ">=", 6], ["tb", ">=", 2]]
    assert _js(f, ROW, MKT, where, None) == {"wait": ["stop 1%+ away"]}
    assert _js(f, {**ROW, "tts": 60}, {**MKT, "brt": 0}, where, None) == {"wait": ["stop 3.4%+ away"]}
    assert _js(f, {**ROW, "dv": 40}, MKT, where, None) is None
    assert _js(f, ROW, {**MKT, "mkt": 4}, where, None) is None
    assert _js(f, {**ROW, "up": 0}, MKT, where, None) is None
    # 6/6 only through the first-pullback point: the 21EMA has to be the line
    near = {**ROW, "e21": 0.3, "pk": 3, "tch": 0}
    assert _js(f, near, MKT, where, None) == {"wait": ["undercuts its 21EMA, not its 10EMA", "stop 1%+ away"]}
    gap = [["gap", "==", 1]]
    assert _js(f, ROW, MKT, gap, None)["wait"] == ["low inside the gap 95–97.5"]
    assert _js(f, {**ROW, "gz": None}, MKT, gap, None) is None
    # doing it now: the real stop decides
    t = {"ur": True, "su": 1, "sta": 0.1, "stp": 0.5, "chg": 1, "lo": 98.5, "px": 99}
    assert _js(f, ROW, MKT, where, t) is None
    assert _js(f, ROW, MKT, where, {**t, "stp": 1.6}) == {"wait": []}


def test_story_reads_entry_stop_and_exit_off_the_bars():
    T = {"d": ["2020-01-02", "2020-01-03", "2020-01-06"], "c": {"j": [0], "hold": [2], "why": [0], "r": [-2.0]}}
    b = {"d": T["d"], "o": [10, 10, 7], "h": [11, 11, 8], "l": [9, 9.5, 6], "c": [10, 10, 7]}
    x = _js("(T, b) => labStory(T, 0, b)", T, b)
    assert x["story"]["entry"] == 10 and x["story"]["r"] == 1 and x["story"]["exit"]["p"] == 7 and x["r"] == -3   # gapped under the stop
    T["c"]["why"] = [1]
    assert _js("(T, b) => labStory(T, 0, b).r", T, {**b, "c": [10, 10, 12]}) == 2
    assert _js("(T, b) => labStory(T, 0, b)", T, {**b, "d": ["2021-01-01", "2021-01-02", "2021-01-03"]}) is None


def test_changed_prices_are_told_from_slippage():
    # -1R at a 0.12 ATR stop: slippage makes the table's figure (-0.12 - 0.04) / 0.14 = -1.14
    assert _js("() => [labOff(-1, 0.12, -1.14), labOff(3, 0.5, 9), labOff(null, 0.5, 1)]") == [False, True, False]


def test_practice_score_keeps_takes_and_passes_apart():
    s = _js("() => labScoreAdd(labScoreAdd(labScoreAdd(null, 'A', 2, 1), 'B', null, -1), 'C', -1, 3)")
    assert s["took"] == {"n": 2, "r": 1, "rule": 4} and s["passed"] == {"n": 1, "rule": -1} and s["seen"] == ["A", "B", "C"]
    assert _js("(s) => labScoreText(s)", s) == "Took 2: +0.50R each, the rule +2.00R · Passed 1: the rule made −1.00R each"


def test_picks_split_winners_losers_and_random_is_a_full_shuffle():
    T = {"d": ["2020-01-02"], "c": {"j": [0] * 6, "r": [3, -1, 9, -0.5, 1, None], "why": [1] * 6}}
    f = "(T, pick, seed) => labPickRows(T, [0, 1, 2, 3, 4, 5], { pick, seed, year: null })"
    assert _js(f, T, "best", 1) == [2, 0, 4] and _js(f, T, "worst", 1) == [1, 3]
    a, b = _js(f, T, "random", 1), _js(f, T, "random", 2)
    assert sorted(a) == sorted(b) == [0, 1, 2, 3, 4] and a == _js(f, T, "random", 1)


def test_copying_the_rule_scores_the_same_as_the_rule():
    # entry 100, stop 99, ATR 5 (0.2 ATR risk), exit 103: the table's R = (3 - 2 * 0.1) / (1 + 0.1)
    assert _js("() => labNet(3, 1, 5)") == pytest.approx(2.8 / 1.1)
