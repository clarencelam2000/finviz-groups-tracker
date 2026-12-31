"""EDGE-BOARD (2026-12-25) PWA: Today's Live edges section and its live record, in Node, no browser (that part: test_pwa_edge_board_browser.py).
The board is made by scripts/edge_board.py's own shapes; tested numbers must be the ones on each edge's own card."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
sys.path.insert(0, str(ROOT / "scripts"))

import edge_board as eb  # noqa: E402

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RESTED-LEG (owner ask 2026-12-20)'), b = s.indexOf('    // ── RS-TODAY (2026-12-16)');
const gct = s.slice(s.indexOf('    const GAP_CHECKS_TESTED = {'), s.indexOf('    // Pure: gap_checks.json'));   // the gap trade's checks, defined with the Billboard signs
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const window = {}, state = { edgeBoard: null };
const _obPct = v => Math.abs(v).toFixed(1) + '%';
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
const [fn, args] = JSON.parse(process.argv[2]);
const api = eval(grabFn('escapeHtml') + gct + s.slice(a, b) + ';({EDGE_DATED, WEEK_HISTORY, ebEdgesRaw: ebEdges, edgeBoardHtml, edgeScoreHtml, edgeDeck, ebScoreText, ebRows, ebAlso, ebData, ebEdges: () => { const G = ebEdges(); return Object.fromEntries(Object.keys(G).map(k => [k, { ...G[k], six: G[k].mark("6"), box: G[k].mark("lead10|with") }])); }, LEADER_EDGES, LEADER_HEALTH_SCORE, STACK_GRID, RECLAIM_HISTORY, RESTED_HISTORY})');
api.week30 = () => { const g = api.ebEdgesRaw().w30; return [g.res, g.mark('90'), g.mark('75|50'), g.vs('90|50'), g.vs('75'), g.won('75')]; };
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _row(t, e, gap=0.2, **k):
    r = {"t": t, "e": e, "tag": "5", "d": "2026-12-24", "c": 10.0, "st": "wait", "lv": 10.5, "left": 3, "gap": gap}
    return {**r, **k}


def _score(**k):
    s = {"sig": 0, "wait": 0, "none": 0, "open": 0, "closed": 0, "lost": 0, "n": 0, "r": None, "win": None, "usual": None, "bt": {"n": 5000, "r": 0.74, "win": 0.18, "years": "2020–26"}}
    return {**s, **k}


BOARD = {
    "schema": eb.SCHEMA, "date": "2026-12-24", "from": "2026-12-18", "sessions": 4, "small_n": eb.SMALL_N,
    "edges": {e: {"name": v["name"], "entry": v["entry"]} for e, v in eb.EDGES.items()},
    "rows": [_row(f"EM{k}", "em", gap=0.9 - k / 10) for k in range(8)]
    + [_row("ONN", "rl", on="2026-12-21"), _row("BOX", "st_b", tag="lead10|with", s=9.8), _row("BOX", "st_u", tag="lead10|with", lv=9.9), _row("BOX", "lh3", tag="3", lv=9.9),
       _row("RCL", "rc", st="in", lv=10.0, s=9.7, r=-0.1, x=0, tag="e9", gap=None), _row("TOP", "gs", tag="Some Industry"),
       _row("<b>X", "fl", tag="ma200", d="2026-12-22", s=9.9)],
    "score": {e: _score() for e in eb.EDGES} | {"em": _score(sig=11, wait=8, open=1, lost=2, n=1, r=0.4, usual=[0.25, -1.0, 1.6])},
    "trades": [{"e": "em", "t": "OLD", "d": "2026-12-21", "st": "open", "fd": "2026-12-22", "p": 9.0, "s": 8.5, "xd": None, "why": None, "r": 0.4}],
}
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|chase|wait for|buy now)\b", re.I)
COLOURS = re.compile(r"\b(text|bg|border)-(emerald|green|rose|red)-\d")


def _html(open_=None, behind=False, board=BOARD, qqq=None, zone=None):
    q = None if zone is None else {"date": board["date"], "below": 11.2 if zone else 1.0, "zone": zone}
    return _js("edgeBoardHtml", board, open_ or {}, "2026-12-28", behind, qqq, q)


def _text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_groups_names_and_prices():
    h, t = _html(), _text(_html())
    assert "Live edges for Mon, Dec 28" in t and "11 stocks with a tested entry still ahead, 1 whose entry came last session" in t
    assert re.findall(r'eb-group[^>]*data-edge="(\w+)"', h) == ["lh3", "em", "st_u", "st_b", "fl", "rl", "rc"], "best-tested first; take-offs aren't listed"
    assert "TOP" not in t.split("Live record")[0]
    em = h.split('eb-group mt-2 pt-2 border-t border-slate-700/60" data-edge="em">')[1].split("eb-more")[0]
    assert re.findall(r'data-sym="(\w+)"', em) == ["EM7", "EM6", "EM5", "EM4", "EM3", "EM2"], "nearest first, six shown"
    assert "2 more, distances and stops" in t and "over $10.50" in t and "under $9.90" in t and "in at $10.00" in t
    assert "On more than one list: BOX" in t
    assert "<b>X" not in h, "tickers are escaped"
    assert "behind the newest group data" in _html(behind=True) and "behind the newest group data" not in h


def test_an_open_list_shows_distance_stop_and_the_other_list():
    t = _text(_html({"em": True, "st_b": True, "fl": True, "rl": True}))
    assert "0.2 ATR away" in t and "Close the list" in t and all(f"EM{k}" in t for k in range(8))
    assert "over $10.50, stop $9.80" in t and "also Leader pullback" in t and "since Dec 22" in t
    assert "live trade open since Dec 21" in t


def test_numbers_are_the_ones_on_each_edges_card():
    G, E, S, K = _js("ebEdges"), _js("LEADER_EDGES"), _js("LEADER_HEALTH_SCORE"), _js("STACK_GRID")
    assert set(G) == set(eb.EDGES)
    f = E["em"]["e"]["pdh"]
    assert f"+{f['flag']['r']:.2f}R a trade ({f['flag']['n']:,}), all other stocks +{f['rest']['r']:.2f}R" in G["em"]["res"]
    assert G["em"]["six"] == f"6 of 6 points: +{f['six']['r']:.2f}R ({f['six']['n']:,})"
    s = S["pull"]["lv"]["3"]["r"]
    assert f"+{s['m']:.2f}R a trade ({s['n']:,}), every leader in a 15% pullback +{S['pull']['base']['r']['m']:.2f}R" in G["lh3"]["res"]
    assert all(y in G["lh3"]["res"] for y, r in s["by"].items() if r < 0)
    r, n = K["undercuts"]["lead10"]["with"]
    assert G["st_u"]["box"] == f"#1, RS top 10 · With SPY: +{r:.2f}R ({n:,})"
    assert "+0.80R a trade (2,521), 0–2 flags +0.31R" in G["lhg"]["res"]
    boxes = [K["breaks"][p][m][0] for p, m in eb.MAP_BOXES]
    assert f"+{min(boxes):.2f}R to +{max(boxes):.2f}R" in G["st_b"]["res"]


def test_the_30_week_edge_states_its_own_rs_group():
    H = _js("WEEK_HISTORY")
    out = _js("week30")
    s75 = H["steps"][2]
    assert f"RS 90+ +{H['top']['r']:.2f}R a trade ({H['top']['n']:,})" in out[0] and out[1] == "RS 90+"
    assert out[2] == f"RS 75–89, and broke a resisting 50-day: +{H['midBoth']['r']:.2f}R ({H['midBoth']['n']:,})"
    assert out[3][:2] == [H["top"]["r"], H["topRest"]["r"]] and out[4][:2] == [s75[1]["r"], s75[2]["r"]] and out[5] == ["21%", s75[1]["aw"]]
    assert s75[0] == eb.char_read.WEEK_RS and H["steps"][3][0] == eb.char_read.WEEK_RS_TOP


def test_cards_named_for_a_tap_exist():
    src = INDEX.read_text()
    for k, g in _js("ebEdges").items():
        if g["card"]:
            assert f'class="{g["card"][1:]} ' in src, k


def test_live_record_compares_at_the_same_age_and_says_when_its_too_young():
    t = _text(_html())
    assert "11 signals, 1 trade since Dec 18" in t and "+0.40R a trade over 1 (1 open), 8 waiting for an entry, 2 with no prices any more, left out" in t
    assert "Past records 4 sessions old averaged +0.25R, usually −1.00R to +1.60R." in t and "2020–26 +0.74R" in t and "Under 30 trades is too few to judge" in t
    assert "OLD Early leader, in Dec 22 at $9.00" in t and "usual range." not in t
    big = {"n": 40, "sig": 40, "open": 0, "wait": 0, "usual": [0.3, -0.2, 0.9]}
    assert _js("ebScoreText", {**big, "r": 1.2}, 30, 90)["read"].endswith("Above its usual range.")
    assert _js("ebScoreText", {**big, "r": -0.5}, 30, 90)["read"].endswith("Below its usual range.")
    assert _js("ebScoreText", {**big, "r": 0.1}, 30, 90)["read"].endswith("Inside its usual range.")


def test_facts_only_and_neutral_colours():
    h = _html({e: True for e in eb.EDGES})
    assert not BANNED.search(_text(h)) and not COLOURS.search(h) and "—" not in _text(h)


def test_each_list_shows_its_result_in_this_market_on_companies_as_they_were():
    D = _js("EDGE_DATED")
    f = lambda v: f"{'+' if v >= 0 else '−'}{abs(v):.2f}R"  # noqa: E731
    on, off, none = _text(_html(zone=True)), _text(_html(zone=False)), _text(_html())
    em = D["e"]["em"]
    assert f"in its zone, as now: {f(em['on'][0])} a trade since 2018, outside it {f(em['off'][0])}" in on
    assert f"outside its zone, as now: {f(em['off'][0])} a trade since 2018, in it {f(em['on'][0])}" in off
    assert f"{f(em['all'][0])} a trade since 2018, {f(em['all'][1])} in 2008–17" in none and "zone" not in none


def test_the_market_line_uses_the_zone_and_the_200_day():
    D = _js("EDGE_DATED")
    t = _text(_html(zone=True, qqq=False))
    assert "Nasdaq 11.2% below its high, under its 200-day." in t and f"+{D['by200']['under']['on'][0]:.2f}R" in t and f"−{-D['by200']['under']['off'][0]:.2f}R" in t
    stale = _js("edgeBoardHtml", BOARD, {}, "2026-12-28", False, False, {"date": "2026-12-23", "below": 9, "zone": True})
    assert "below its high" not in _text(stale), "another evening's market read isn't tonight's"


def test_lists_stand_in_the_order_of_their_dated_r_in_the_zone():
    E, D = list(_js("ebEdges")), _js("EDGE_DATED")["e"]
    on = [D[k]["on"][0] for k in E if k in D and k not in ("rl", "rc")]
    assert on == sorted(on, reverse=True) and set(D) == set(eb.EDGES) - {"gp", "gs"} and E.index("rl") > E.index("cc")


def test_empty_or_unknown_board():
    assert _js("edgeBoardHtml", {"schema": 0}, {}, "2026-12-28", False) == "" and _js("ebData", False) is None and _js("ebData", {**BOARD, "edges": None}) is None
    assert "No stock has a tested entry tonight." in _text(_html(board={**BOARD, "rows": []}))


def test_the_section_says_which_numbers_read_high():
    assert "On today's companies, which reads high" in _text(_html({"em": True})) and "reads high" not in _text(_html({"rl": True}))
    assert "On companies as they were: Quiet rest with QQQ over its 200-day +1.06R" in _text(_html({"rl": True}))
    assert "reads high" not in _text(_html(board={**BOARD, "rows": []}))


def test_deck_has_each_name_once_with_its_entry_line():
    d = _js("edgeDeck", BOARD)
    assert [x["ticker"] for x in d][:2] == ["BOX", "EM7"] and len(d) == 12
    assert next(x for x in d if x["ticker"] == "BOX")["levels"][0]["label"] in ("Undercut", "Dip under") and next(x for x in _js("edgeDeck", {**BOARD, "rows": [r for r in BOARD["rows"] if r["e"] == "st_u"]}) if x["ticker"] == "BOX")["levels"] == [{"p": 9.9, "label": "Undercut", "cls": "text-slate-200"}]


def test_todays_real_board_renders():
    """The committed nightly file through the same code."""
    real = json.loads(eb.BOARD_JSON.read_text())
    t = _text(_html(board=real))
    assert "undefined" not in t and "NaN" not in t and "null" not in t


def test_the_200_day_counts_only_from_the_lists_own_evening():
    """Review of #780: market_state.json lands before the board, so for a while it is a day ahead."""
    src = INDEX.read_text()
    cut = lambda f: src[src.index(f"    function {f}("):].split("\n    }\n")[0] + "\n    }"  # noqa: E731
    one = src[src.index("    function qqqOnAsOf("):].split("\n")[0]
    js = cut("restedQqqOn") + one + "; const ms = {indices: {QQQ: {last_date: '2026-12-30', above_sma200: true}}}; console.log(JSON.stringify([qqqOnAsOf(ms, '2026-12-30'), qqqOnAsOf(ms, '2026-12-29'), qqqOnAsOf(null, 'x')]))"
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == [True, None, None]


def test_a_calm_reclaim_is_read_from_its_own_atr():
    """CALM-RECLAIMS: `a` on the radar's reclaim items; a file from before it says nothing."""
    src = INDEX.read_text()
    one = lambda f: src[src.index(f"    function {f}("):].split("\n")[0]  # noqa: E731
    js = one("reclaimData") + one("ebCalm") + """
      const EDGE_DATED = {calm: {rc: 1}}, gapCalm = a => a > 0 ? a <= 4 : null, stackRadar = () => null, stackItem = () => null;
      const state = {radarWaves: {reclaims: {watch: {}, items: {A: {a: 3.4}, B: {a: 6}, C: {}}}}};
      console.log(JSON.stringify(['A', 'B', 'C', 'X'].map(t => ebCalm('rc', t))))"""
    assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == [True, False, False, False]
