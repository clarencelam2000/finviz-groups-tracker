"""LEADER-EDGES (2026-12-24) PWA helpers in Node, no browser: the early-emergence chip, card and Today card; the ex-leader
comeback chip, card and Today card; the 200-day trend rank's row read, pop-up and take-off block on Themes → Ranks.
Blocks come from scripts/leader_edges.py on the study's panel (tests/fixtures/leader_edges_blocks.json,
scripts/leader_greens/edges/make_edges_fixture.py). LEADER_EDGES must equal knowledge/leader_greens/edges/card_numbers.json
(scripts/leader_greens/edges/edge_card_numbers.py). Every string is checked for facts-only copy (no sell / skip / avoid / size /
chase / wait) and neutral colours (no emerald / rose / red / green classes on these cards)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
FX = json.loads((ROOT / "tests" / "fixtures" / "leader_edges_blocks.json").read_text())
NUMBERS = json.loads((ROOT / "knowledge" / "leader_greens" / "edges" / "card_numbers.json").read_text())
sys.path.insert(0, str(ROOT / "scripts" / "leader_greens" / "edges"))

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── LEADER-EDGES (2026-12-24)');
const b = s.indexOf('    // ── RECLAIM-CARD (owner yes, 2026-12-23)');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const [fn, args, ctx] = JSON.parse(process.argv[2]);
const state = { radarWaves: ctx.waves || null, radarData: ctx.full || null, tab: 'x', marketState: ctx.ms || null };
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
function loadRadarWaves() { return Promise.resolve(); }
const api = eval(grabFn('escapeHtml') + grabFn('_rlPx') + grabFn('_rlDay') + grabFn('restedQqqOn') + s.slice(a, b) + ';({emergenceChipHtml, emergenceCardHtml, emergenceTodayHtml, emergenceDeck, emergenceMark, emergenceInputsHtml, emergenceHistoryHtml, fallenChipHtml, fallenCardHtml, fallenTodayHtml, fallenDeck, fallenMark, fallenHistoryHtml, groupSlopeFor, groupSlopeRowHtml, groupSlopePopHtml, groupTakeoffHtml, groupTakeoffFor, radarLeftOutHtml, LEADER_EDGES})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _R(v):
    """A trade result as the app writes it."""
    return f"{'' if abs(v) < .005 else '−' if v < 0 else '+'}{abs(v):.2f}R"


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


WAVES = {"schema": 10, "emergence": FX["emergence"], "fallen": FX["fallen"]}
FULL = {"schema": 10, **{k: FX[k] for k in ("emergence", "fallen", "group_slope")}}
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce|don't chase|chase|wait for|buy now)\b", re.I)
COLOURS = re.compile(r"\b(text|bg|border)-(emerald|green|rose|red)-\d")
EM = FX["emergence"]["items"]
FLAG = sorted(t for t, it in EM.items() if it["p"] >= 5)
WATCH = sorted(t for t, it in EM.items() if it["p"] == 4)
FIRED = sorted(FX["fallen"]["items"])
ARMED = sorted(FX["fallen"]["armed"])


def _text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def _clean(h):
    t = _text(h)
    assert not BANNED.search(t), BANNED.search(t).group(0)
    assert not COLOURS.search(h), COLOURS.search(h).group(0)
    return t


def test_constant_equals_the_study_numbers():
    import edge_card_numbers
    assert _js("LEADER_EDGES") == NUMBERS == json.loads(json.dumps(edge_card_numbers.build()))
    # companies as they were (2026-12-25); on today's names these read 0.99 (7,352), 0.32 and 0.11
    assert NUMBERS["em"]["e"]["pdh"]["flag"]["r"] == 0.72 and NUMBERS["em"]["e"]["pdh"]["flag"]["n"] == 7736
    assert NUMBERS["fl"]["t"]["ma200"]["pdh_pl"]["exl"]["r"] == 0.17 and NUMBERS["fl"]["noise"]["ma200"] == 0.12
    # take-offs since the 2026-12-25 rule fix (every one of the 63 sessions before ranked)
    assert NUMBERS["gs"]["to"]["top3"]["pdh"] == -0.14 and NUMBERS["gs"]["to"]["rest"]["pdh"] == 0.08
    assert NUMBERS["gs"]["to"]["top3"]["ev"] == 237


# ── early emergence ──
def test_emergence_chip_neutral_on_listed_names_only():
    assert FLAG and WATCH
    h = _js("emergenceChipHtml", FLAG[0], waves=WAVES)
    assert f"⇡ early {EM[FLAG[0]]['p']}/6" in h and "watch" not in _text(h) and "bg-slate-800" in h
    _clean(h)
    assert "· watch" in _js("emergenceChipHtml", WATCH[0], waves=WAVES)
    assert _js("emergenceChipHtml", FLAG[0].lower(), waves=WAVES) == h
    assert _js("emergenceChipHtml", "NOPE", waves=WAVES) == ""
    assert _js("emergenceChipHtml", FLAG[0], waves={**WAVES, "schema": 9}) == ""      # older radar: nothing


def test_emergence_card_has_inputs_results_floors_and_no_advice():
    t = FLAG[0]
    h = _js("emergenceCardHtml", t, waves=WAVES)
    txt = _clean(h)
    it = EM[t]
    assert h.count('class="em-in ') == 6 and h.count("✓") >= it["p"]
    E = NUMBERS["em"]
    f, r = E["e"]["pdh"]["flag"], E["e"]["pdh"]["rest"]
    ahead = sum(a > b for _, a, b in E["years"])
    for s in (f"{E['flag']['big']:.1f}%", f"{E['base']['big']}%", f"{E['flag']['x2']}%", f"{_R(f['r'])} a trade", f"{f['n']:,}", _R(r["r"]), f"{_R(f['m'])} more", f"Without the best 3 trades {_R(f['t3'])}",
              f"{_R(f['h1'])} (2020–21) / {_R(f['h2'])} (2022–26)", f"{ahead} of 7 years", f"p {E['noise']['p']}", "years partial", "pieces partial",
              "On companies as they were", "typical trade lost about 1R", _R(f["aw"])):
        assert s in txt, s
    (_, hi, a, n), (lo, _, b, m) = E["sw"][0], E["sw"][-1]
    assert f"0–{hi:g} ATR {_R(a)} ({n:,})" in txt and f"{lo:g}+ ATR {_R(b)} ({m:,})" in txt
    assert "2017–21" not in txt                                            # the entries start in 2020
    assert "$20M+ a day over 50 sessions, $5+" in txt
    assert f"Chance of a 2× model-book leader by the study's in-sample fit (2018–25) on the same inputs: {it['pr'] * 100:.1f}%, base 1.7%" in txt
    assert "logistic" not in txt
    assert f"next entry tested: a break of ${it['h']:.2f} (tonight's high)" in txt
    w = _clean(_js("emergenceCardHtml", WATCH[0], waves=WAVES))
    assert "watch tier" in w and f"Names at exactly 4 points (the watch tier): {E['dose'][4]['big']:g}% became 2× model-book leaders" in w
    assert f"Counting 4 or more points (median {E['watch']['night']:g} a night): {E['watch']['big']}% and {E['watch']['x2']}%" in w
    assert "exactly 4 points (the watch tier, median" not in w                   # the median is the 4-or-more count
    noh = {**WAVES, "emergence": {**FX["emergence"], "items": {t: {k: v for k, v in EM[t].items() if k != "h"}}}}
    assert "next entry tested" not in _js("emergenceCardHtml", t, waves=noh)     # older file: no tonight's high
    assert _js("emergenceCardHtml", "NOPE", waves=WAVES) == ""


def test_emergence_today_card_counts_and_show_all():
    h = _js("emergenceTodayHtml", FX["emergence"], False)
    txt = _clean(h)
    assert f"Early leaders: {len(FLAG)} score 5+ of 6" in txt and f"Watch tier (4 points): {len(WATCH)}" in txt
    assert "$20M+ a day, $5+, RS 40–89, not RS 90 in 63 sessions: 764 names" in txt
    top = sorted(FLAG, key=lambda t: (-EM[t]["p"], -(EM[t]["pr"] or 0), t))[0]
    assert f"{top} {EM[top]['p']}/6 · RS {EM[top]['x'][0]} · over ${EM[top]['h']:.2f}" in txt
    assert h.count('class="today-em-name') == min(len(FLAG), 10)
    allh = _js("emergenceTodayHtml", FX["emergence"], True)
    assert allh.count('class="today-em-name') == len(FLAG) + len(WATCH)
    E, f = NUMBERS["em"], NUMBERS["em"]["e"]["pdh"]["flag"]
    assert f"{_R(f['r'])} a trade ({f['n']:,})" in txt and ", ".join(str(y) for y, a, b in E["years"] if a > b) + ")" in txt
    deck = _js("emergenceDeck", FX["emergence"])
    assert [d["ticker"] for d in deck][:1] and len(deck) == len(FLAG)
    assert _js("emergenceTodayHtml", None, False) == ""


# ── ex-leader comebacks ──
def test_fallen_chip_and_card_fired_and_armed():
    assert FIRED and ARMED
    t = FIRED[0]
    it = FX["fallen"]["items"][t]
    h = _js("fallenCardHtml", t, waves=WAVES)
    txt = _clean(h)
    assert f"fell {it['dep']}%" in txt and "RS dropped under 50" in txt
    F = NUMBERS["fl"]
    x, y80 = F["t"]["ma200"]["pdh_pl"], F["years"]["rs80"]
    y25 = next(y for y in y80 if y[0] == 2025)
    for s in (f"{_R(x['exl']['r'])} a trade", f"{x['exl']['n']:,}", f"{sum(a > b for _, a, b, _ in F['years']['ma200'])} of 9 years", "noise test", f"RS 80 ✓ ({round(F['noise']['rs80'] * 100)}%)", f"{round(F['noise']['ma200'] * 100)}% of the time",
              f"2025 alone made {_R(y25[1])} a trade ({y25[3]} trades)", f"positive in {sum(y[1] > 0 for y in y80)} of 9 years", "leaving out 2025,", "Not tested: slower comebacks"):
        assert s.lower() in txt.lower(), s
    if it["ma200"]:
        assert "closed back over its 200-day on" in txt
    if it["rs80"]:
        assert "(stage 2)" in txt
    a = ARMED[0]
    ah = _clean(_js("fallenCardHtml", a, waves=WAVES))
    assert "Not back over its 200-day since the low" in ah and "The tested signal is the first close over it" in ah
    assert "about flat" not in txt
    assert "↺ ex-leader" in _js("fallenChipHtml", t, waves=WAVES) and "under 200-day" in _js("fallenChipHtml", a, waves=WAVES)
    _clean(_js("fallenChipHtml", t, waves=WAVES))
    assert _js("fallenChipHtml", "NOPE", waves=WAVES) == "" and _js("fallenMark", a, waves=WAVES) == ""
    assert "↺" in _js("fallenMark", t, waves=WAVES)


def test_rs80_only_shows_inside_the_card():
    I = FX["fallen"]["items"]
    rs_only = [t for t in FIRED if I[t]["rs80"] and not I[t]["ma200"]]
    ma = [t for t in FIRED if I[t]["ma200"]]
    assert rs_only and ma
    for t in rs_only:
        c = _text(_js("fallenChipHtml", t, waves=WAVES))
        assert c.strip() == "↺ ex-leader" and "RS 80" not in _js("fallenChipHtml", t, waves=WAVES)
        assert "(stage 2)" in _text(_js("fallenCardHtml", t, waves=WAVES))           # the card explains
    for t in ma:
        assert _text(_js("fallenChipHtml", t, waves=WAVES)).strip() == "↺ ex-leader 200-day"
    today = _js("fallenTodayHtml", FX["fallen"], False, None)
    assert "RS 80" not in today and "RS crossing 80" not in today and "stage 2" not in today
    tip = _js("fallenChipHtml", rs_only[0], waves=WAVES)
    assert "RS 80" not in tip


def test_fallen_tested_entry_and_tonights_high():
    I = FX["fallen"]["items"]
    came = next(t for t in FIRED if I[t]["pe"] and I[t]["pe"][0])
    open_ = next(t for t in FIRED if I[t]["pe"] and not I[t]["pe"][0] and I[t]["pe"][1] is not None)
    pe = I[came]["pe"]
    cc = _text(_js("fallenCardHtml", came, waves=WAVES))
    assert "the next prior-day-high break, which came" in cc and f"${pe[1]:.2f}" in cc
    po = I[open_]["pe"]
    oc = _text(_js("fallenCardHtml", open_, waves=WAVES))
    assert f"next entry tested: a break of ${po[1]:.2f} (tonight's high), {po[2]} sessions left" in oc
    assert po[1] == I[open_]["h"]
    today = _text(_js("fallenTodayHtml", FX["fallen"], False, None))
    assert f"{open_} 200-day" in today and f"over ${po[1]:.2f}" in today
    assert f"over ${pe[1]:.2f}" not in today.split(came)[1].split("·")[1]           # entry already came: no price
    none_ = {**I[came], "pe": [None, None, 0]}
    w = {**WAVES, "fallen": {**FX["fallen"], "items": {came: none_}}}
    assert "No prior-day-high break came in the 20 sessions after it" in _text(_js("fallenCardHtml", came, waves=w))
    a = ARMED[0]
    assert "the tested entry then the first break of a prior day's high within 20 sessions" in _text(_js("fallenCardHtml", a, waves=WAVES))
    assert "tape_up" not in FX["fallen"]


def test_left_out_line_only_for_a_new_enough_file_without_the_block():
    h = _js("radarLeftOutHtml", {"schema": 10, "fallen": FX["fallen"]}, 10, "emergence", "⇡ Early leaders")
    assert "⇡ Early leaders: left out tonight (radar step failed)." in _text(h) and 'data-key="emergence"' in h
    assert _js("radarLeftOutHtml", {"schema": 9}, 10, "emergence", "x") == ""              # older file: nothing
    assert _js("radarLeftOutHtml", WAVES, 10, "emergence", "x") == ""                       # block there: nothing
    assert _js("radarLeftOutHtml", None, 10, "emergence", "x") == ""
    assert "left out tonight" in _js("radarLeftOutHtml", {"schema": 9}, 9, "leader_health", "↘ Leaders")
    s = INDEX.read_text()
    for key, mn in (("'emergence'", "LE_MIN_SCHEMA"), ("'fallen'", "LE_MIN_SCHEMA"), ("'leader_health'", "LH_MIN_SCHEMA")):
        assert f"radarLeftOutHtml(state.radarWaves, {mn}, {key}," in s


def test_fallen_depth_bin_is_marked():
    h = _js("fallenHistoryHtml", 50)
    _, n, r = NUMBERS["fl"]["dose"]["ma200"][1]
    assert f"<b>45–55% {_R(r)} ({n})</b>" in h and "<b>35–45%" not in h


def test_fallen_today_card():
    h = _js("fallenTodayHtml", FX["fallen"], False, True)
    txt = _clean(h)
    n200 = sum(1 for t in FIRED if FX["fallen"]["items"][t]["ma200"])
    assert f"Ex-leaders back over the 200-day, last 10 sessions: {n200}" in txt and "QQQ over its 200-day" in txt
    assert '"ex-leader" = on the list in the last 10 sessions without a 200-day close yet' in txt
    none = _clean(_js("fallenTodayHtml", {**FX["fallen"], "items": {}, "rules": {**FX["fallen"]["rules"], "recent": 7}}, False, None))
    assert "None in the last 7 sessions." in none
    assert h.count('class="today-fl-name') == len(FIRED) + min(len(ARMED), 8)
    assert f"{FX['fallen']['n_armed']} (the {len(ARMED)} nearest shown)" in txt
    assert f"Did not pass the noise test (p {NUMBERS['fl']['noise']['ma200']})" in txt
    assert _js("fallenTodayHtml", FX["fallen"], True, None).count('class="today-fl-name') == len(FIRED) + len(ARMED)
    assert len(_js("fallenDeck", FX["fallen"])) == len(FIRED)


# ── group 200-day slope rank ──
def test_group_slope_row_read_and_takeoff():
    gs = FX["group_slope"]
    name = sorted(gs["kinds"]["industry"])[0]
    v = _js("groupSlopeFor", FULL, "industry", name)
    assert v == gs["kinds"]["industry"][name]
    h = _js("groupSlopeRowHtml", [1.2, 0.92], None)
    assert "200-day trend 92nd" in h and "take-off" not in h
    assert "⤴ take-off" in _js("groupSlopeRowHtml", [1.2, 0.95], {"d": "2026-12-17"})
    assert "11th" in _js("groupSlopeRowHtml", [0, 0.11], None) and "1st" in _js("groupSlopeRowHtml", [0, 0.01], None)
    assert _js("groupSlopeFor", {**FULL, "schema": 9}, "industry", name) is None
    to = gs["takeoff"][0]
    assert _js("groupTakeoffFor", FULL, "industry", to["g"])["d"] == to["d"]
    assert _js("groupTakeoffFor", FULL, "theme", to["g"]) is None


def test_group_slope_popup_dose_and_failures():
    i = _clean(_js("groupSlopePopHtml", "industry"))
    G = NUMBERS["gs"]
    K, to, m = G["ind"], G["to"], G["mem"]["rs90"]["r"]
    for s in (f"+{K['ic']:.3f}", f"t {K['t']}", f"{round(K['pos'] * 100)}% of dates", f"+{K['ic126']:.3f}", f"+{K['dec'][9]:.2f}", f"−{abs(K['dec'][0]):.2f}", f"{K['yp']} of 9 years",
              f"9: {_R(m[8])}", f"10: {_R(m[9])}", f"best in decile {m.index(max(m)) + 1}", "t was about 2", _R(to["top3"]["pdh"]), _R(to["rest"]["pdh"]), f"{to['top3']['rs90']}% vs {to['rest']['rs90']}%",
              f"{to['top3']['x2']}% vs {to['rest']['x2']}%", f"{to['top3']['ev']} events", "Take-offs were tested on industries only"):
        assert s in i, s
    t = _clean(_js("groupSlopePopHtml", "theme"))
    H = NUMBERS["gs"]["th"]
    assert f"+{H['ic']:.3f}" in t and "upper bound" in t and f"{round(H['pos'] * 100)}% of dates" in t and f"+{H['dec'][9]:.2f}" in t and f"−{abs(H['dec'][0]):.2f}" in t


def test_takeoff_block_lists_top3_with_facts():
    h = _js("groupTakeoffHtml", FULL)
    txt = _clean(h)
    to = FX["group_slope"]["takeoff"]
    assert h.count('class="gs-to-row"') == len(to) and all(e["top"][0][0] in txt for e in to)
    T = NUMBERS["gs"]["to"]
    a, b = T["top3"], T["rest"]
    assert f"entries on the top 3 by RS in the first 20 sessions made {_R(a['pdh'])} a trade vs {_R(b['pdh'])} for the group's other members" in txt
    assert f"{a['rs90']}% vs {b['rs90']}%" in txt and f"{a['x2']}% vs {b['x2']}%" in txt and f"{a['ev']} take-offs" in txt
    assert h.index('class="gs-to-r') < h.index('class="gs-to-row"')                  # the R line before the names
    assert _js("groupTakeoffHtml", {**FULL, "group_slope": {**FX["group_slope"], "takeoff": []}}) == ""


def test_index_wiring():
    s = INDEX.read_text()
    assert '<div id="today-emergence"></div>' in s and '<div id="today-fallen"></div>' in s
    assert "renderTodayEmergence();" in s and "renderTodayFallen();" in s
    assert "${emergenceChipHtml(ticker)}${fallenChipHtml(ticker)}" in s
    assert "emergenceCardHtml(symbol) + fallenCardHtml(symbol)" in s and "${emergenceCardHtml(ticker)}" in s
    assert "'slope'].includes(p.sort)" in s and "groupSlopeRowHtml(gsOf(r.name)" in s
