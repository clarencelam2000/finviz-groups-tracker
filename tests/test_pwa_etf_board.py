"""ETF-BOARD: the PWA's pure ETF board helpers (Node, no browser).

etfTracks() — the groups one ETF tracks (basket_etfs.json schema 2 `tracks`, same r rule as
basketEtfFit); closestEtfSet() — every ETF listed as a Closest ETF; etfBoardRows() — the
Themes → ETFs ranking over etf_board.json closes.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "docs" / "index.html"

FUNCS = ["basketEtfFit", "etfTracks", "closestEtfSet", "basketRankSeries", "basketRankRows", "etfBoardRows", "etfRsState"]
CONSTS = ["BASKET_ETF_MIN_R", "THEME_RANK_WINDOWS", "THEME_RANK_BACKS", "THEME_RANK_MIN_NAMES"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [funcs, consts, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const c of consts) {
  const m = src.match(new RegExp('\\n    const ' + c + ' = [^\\n]*'));
  code += m[0] + '\n';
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


ETF_DATA = {
    "schema": 2, "sessions": 60,
    "etfs": {
        "SMH": {"tracks": [["industry", "Semis", 0.98], ["theme", "Hardware", 0.85], ["industry", "Banks", 0.81]]},
        "XLK": {"tracks": [["industry", "Semis", 0.7]]},
        "OLD": {},
    },
    "baskets": {"industry": {"Semis": {"spy_r": 0.84, "etfs": [["SMH", 0.98, 1.1], ["XLK", 0.86, 0.7]]},
                             "Banks": {"spy_r": 0.9, "etfs": [["KRE", 0.95, 1.0]]}},
                "theme": {"Hardware": {"spy_r": 0.6, "etfs": [["SMH", 0.85, 1.2]]}}},
}


def test_etf_tracks_applies_floor_and_spy_rule():
    out = _js("etfTracks", ETF_DATA, "SMH")
    assert out == [{"kind": "industry", "name": "Semis", "r": 0.98},
                   {"kind": "theme", "name": "Hardware", "r": 0.85}]   # Banks: .81 < SPY's .9
    assert _js("etfTracks", ETF_DATA, "XLK") == []                       # under the 0.8 floor
    assert _js("etfTracks", ETF_DATA, "OLD") == []                       # schema 1: no tracks
    assert _js("etfTracks", None, "SMH") == []


def test_closest_set_is_every_listed_etf():
    assert sorted(_js("(d) => [...closestEtfSet(d)]", ETF_DATA)) == ["KRE", "SMH", "XLK"]


def _board(n=30):
    dates = [f"2026-11-{d:02d}" for d in range(1, n + 1)]
    up = [100 * 1.01 ** i for i in range(n)]
    flat = [100.0] * n
    down = [100 * 0.99 ** i for i in range(n)]
    late = [None] * 20 + [100 + i for i in range(n - 20)]          # priced only recently
    etfs = {"SMH": {"kind": "industry", "name": "Semis Fund", "c": up, "a21": 1, "a50": 1, "a200": 0, "h52": 0.0},
            "SPY": {"kind": "market", "c": flat},
            "XLE": {"kind": "sector", "c": down},
            "NEW": {"kind": "sector", "c": late},
            "BAD": {"kind": "sector", "c": up[:-1]}}                 # misaligned → left out
    return {"dates": dates, "market": "SPY", "etfs": etfs}


def test_board_ranks_and_vs_spy():
    m = _js("etfBoardRows", _board(), ETF_DATA, {"kind": "all", "win": "1w", "back": 5, "sort": "rank"})
    assert [r["t"] for r in m["rows"]] == ["SMH", "NEW", "SPY", "XLE"]
    assert m["n"] == 4 and m["spyRet"] == pytest.approx(0.0)
    smh = m["rows"][0]
    assert smh["rank"] == 1 and smh["ret"] == pytest.approx((1.01 ** 5 - 1) * 100)
    assert smh["vsSpy"] == pytest.approx(smh["ret"])
    assert smh["track"] == {"kind": "industry", "name": "Semis", "r": 0.98}
    assert smh["name"] == "Semis Fund" and smh["a21"] == 1 and smh["h52"] == 0.0
    assert len(smh["ranks"]) == 30 and smh["ranks"][-1] == 1
    new = m["rows"][1]
    assert new["prev"] is None and new["delta"] is None                  # no rank 5 sessions ago


def test_board_filters_and_sorts():
    sec = _js("etfBoardRows", _board(), ETF_DATA, {"kind": "sector", "win": "1w", "back": 5, "sort": "rank"})
    assert [r["t"] for r in sec["rows"]] == ["NEW", "XLE"] and sec["n"] == 2   # ranks within the set
    close = _js("etfBoardRows", _board(), ETF_DATA, {"kind": "closest", "win": "1w", "back": 5, "sort": "rank"})
    assert [r["t"] for r in close["rows"]] == ["SMH"]
    up = _js("etfBoardRows", _board(), ETF_DATA, {"kind": "all", "win": "1w", "back": 5, "sort": "up"})
    assert "NEW" not in [r["t"] for r in up["rows"]]                    # no Δ → left out of Climbers


def test_board_empty_and_short():
    assert _js("etfBoardRows", {"dates": [], "etfs": {}}, None, {"kind": "all", "win": "1m", "back": 5, "sort": "rank"})["rows"] == []
    m = _js("etfBoardRows", _board(10), None, {"kind": "all", "win": "1m", "back": 5, "sort": "rank"})
    assert m["rows"] == [] and m["spyRet"] is None                       # 10 sessions < 21


def test_board_kinds_match_script_groups():
    src = HTML.read_text()
    keys = set(re.findall(r"\{ key: '(\w+)', label:", src[src.index("const ETF_BOARD_KINDS"):src.index("const ETF_BOARD_PREFS_KEY")]))
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import basket_etfs as be
    assert keys - {"all", "closest"} == set(be.ETF_GROUPS)


def test_board_rs_sort_and_state():
    b = _board()
    b["etfs"]["XLE"].update({"rsl": 0.0, "rse": 1, "h52": 12.0})     # RS high while price is 12% off its high
    b["etfs"]["NEW"].update({"rsl": 3.5, "rse": 0})
    b["etfs"]["SMH"].update({"rsl": 0.0, "rse": 1})                   # h52 0.0 → price at its high too
    m = _js("etfBoardRows", b, ETF_DATA, {"kind": "all", "win": "1w", "back": 5, "sort": "rs"})
    # at the RS high first (by return rank: SMH #1, XLE #4), then 3.5% off, then unknown (SPY)
    assert [r["t"] for r in m["rows"]] == ["SMH", "XLE", "NEW", "SPY"]
    assert m["rows"][0]["rse"] == 1 and m["rows"][3]["rsl"] is None
    assert _js("etfRsState", {"rsl": 0, "h52": 12.0}) == "lead"
    assert _js("etfRsState", {"rsl": 0, "h52": 0}) == "high"
    assert _js("etfRsState", {"rsl": 0, "h52": None}) == "high"
    assert _js("etfRsState", {"rsl": 0.1, "h52": 5}) is None
    assert _js("etfRsState", {"rsl": None}) is None
