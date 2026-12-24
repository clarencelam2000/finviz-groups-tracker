"""LEADER-HEALTH (2026-12-24) PWA helpers in Node, no browser: the Picks chip, the card (flags, the tops study's later
signs, the tested entry's state, the backtest by green count with its payoff shape and the hourly correction, the live
line), Today's card and the chart deck, and the leader-health score (LEADER_HEALTH_SCORE from the score study's card
table, the score block on the card, the chip, Today's counts). Items come from scripts/leader_health.py on the study's bars
(tests/fixtures/leader_health_block.json, scripts/leader_greens/make_lh_block_fixture.py)."""
import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
BLOCK = json.loads((ROOT / "tests" / "fixtures" / "leader_health_block.json").read_text())["block"]
NUMBERS = json.loads((ROOT / "knowledge" / "leader_greens" / "card_numbers.json").read_text())
sys.path.insert(0, str(ROOT / "scripts" / "leader_greens"))
import lh_score_constant  # noqa: E402

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── LEADER-HEALTH (owner yes, 2026-12-24)');
const b = s.indexOf('    // ── RECLAIM-CARD (owner yes, 2026-12-23)');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const [fn, args, ctx] = JSON.parse(process.argv[2]);
const state = { radarWaves: ctx.waves || null, radarData: ctx.full || null, tab: 'x' };
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
function loadRadarWaves() { return Promise.resolve(); }
const api = eval(grabFn('escapeHtml') + grabFn('_rlPx') + grabFn('_rlDay') + s.slice(a, b) + ';({leaderHealthChipHtml, leaderHealthCardHtml, leaderHealthTodayHtml, leaderHealthLiveHtml, leaderHealthDeck, leaderHealthChartLevels, leaderHealthMark, leaderHealthScoreHtml, leaderHealthEntryHtml, leaderHealthGoneHtml, LEADER_HEALTH_HISTORY, LEADER_HEALTH_SCORE})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


WAVES = {"schema": 9, "leader_health": BLOCK}
ITEMS = BLOCK["items"]
BANNED = re.compile(r"\b(sell|skip|avoid|hold off|size down|fewer shares|reduce)\b", re.I)


def _text(h):
    return re.sub(r"<[^>]+>", " ", h)


def test_history_constant_equals_the_study_numbers():
    H = _js("LEADER_HEALTH_HISTORY")
    assert H["events"] == NUMBERS["events"] == 4989
    for k in range(5):
        b, n = H["by"][k], NUMBERS["by_greens"][str(k)]
        assert (b["n"], b["nh"], b["fin"], b["r"], b["win"], b["tr"]) == (n["n"], n["nh120"], n["final250"], n["e5"]["r"], n["e5"]["win"], n["e5_tight"]["r"])
    assert H["tight3"]["r"] == NUMBERS["three_plus"]["e5_tight"]["r"] == 1.63 and H["hourly"]["r"] == 1.36


def test_chip_on_listed_names_only_and_neutral():
    h = _js("leaderHealthChipHtml", "SMMT", waves=WAVES)
    assert "15% pullback · health +3 · 4/4 green" in h and "bg-slate-800" in h and "emerald" not in h and "rose" not in h
    assert "nmmt" not in h and _js("leaderHealthChipHtml", "smmt", waves=WAVES) == h       # case-insensitive
    assert _js("leaderHealthChipHtml", "NOPE", waves=WAVES) == ""
    assert _js("leaderHealthChipHtml", "SMMT", waves={**WAVES, "schema": 8}) == ""        # older radar: nothing


def test_card_shows_flags_signs_entry_history_and_no_advice():
    h = _js("leaderHealthCardHtml", "AMN", waves=WAVES)
    it = ITEMS["AMN"]
    assert f"{it['n']} green · {4 - it['n']} red" in h
    assert h.count('class="lh-flag ') == 4
    assert "Heavy-volume break" in h and "Failed 50-day retest" in h       # this name has both
    assert "Closed under the 50-day" in h and "Tested entry" in h
    assert "about 15–30% less than the daily read" in h and "+1.36R" in h   # the hourly correction wherever R shows
    assert "lost about 1R" in h and "Without the best 3 trades" in h and "years positive" in h   # never the average alone
    assert "lh-row-on" in h and "openLab('leader-greens')" in h and "says nothing about size" in h
    assert not BANNED.search(_text(h)), BANNED.search(_text(h))


def test_card_entry_states():
    w = _js("leaderHealthEntryHtml", ITEMS["NET"])
    assert "Not triggered yet" in w and f"${ITEMS['NET']['ur']['lv']:.2f}" in w
    o = _js("leaderHealthEntryHtml", ITEMS["SMMT"])
    assert "Still open" in o and f"${ITEMS['SMMT']['ur']['s']:.2f}" in o
    st = _js("leaderHealthEntryHtml", ITEMS["AAMI"])
    assert "Stopped" in st and "−1.70R" in st
    none = copy.deepcopy(ITEMS["AAMI"])
    none["ur"] = {"st": "none"}
    assert "No such session came" in _js("leaderHealthEntryHtml", none)


def test_card_without_signs_says_so_and_gone_line():
    h = _js("leaderHealthCardHtml", "SMMT", waves=WAVES)
    assert "None of the tops study's later signs so far" in h
    g = _js("leaderHealthCardHtml", "CDNA", waves=WAVES)
    assert "Left the 15% pullback list" in g and "closed above its old high" in g
    a = _js("leaderHealthCardHtml", "ARCB", waves=WAVES)
    assert "126 sessions passed" in a
    assert _js("leaderHealthCardHtml", "NOPE", waves=WAVES) == ""


def test_score_constant_equals_the_study_card_table():
    S = _js("LEADER_HEALTH_SCORE")
    assert S == lh_score_constant.compact()
    card = json.loads((ROOT / "knowledge" / "leader_greens" / "lh_score_card_table.json").read_text())
    p3 = card["moments"]["depth15_during_pullback"]["levels"]["3"]
    assert S["pull"]["lv"]["3"]["r"]["m"] == round(p3["R"]["mean"], 2) == 1.09 and S["pull"]["lv"]["-2"]["r"]["m"] == 0.35
    assert round(S["pull"]["lv"]["3"]["nh"], 2) == 0.77 and round(S["pull"]["lv"]["-2"]["nh"], 2) == 0.19
    assert S["brk"]["lv"]["3"]["r"]["m"] == 1.29 and S["tape"]["down"]["r3"] == 0.03 and S["tape"]["up"]["r3"] == 1.37
    assert S["pull"]["neg"] == ["2022", "2024", "2026"] and S["auc"]["pull"] == 0.725 and S["auc"]["pullG"] == 0.56


def test_score_block_on_the_card():
    it = ITEMS["SMMT"]
    h = _js("leaderHealthCardHtml", "SMMT", waves=WAVES)
    t = _text(h)
    S = _js("LEADER_HEALTH_SCORE")
    L = S["pull"]["lv"][str(it["sc"])]
    assert "Health score now" in t and f"(at the break +{it['sb']})" in t and f'data-score="{it["sc"]}"' in h
    assert h.count('class="lh-in ') == 5
    assert f"{round(L['nh'] * 100)}%" in t and f"all sessions {round(S['pull']['base']['nh'] * 100)}%" in t
    assert "+1.09R a trade" in t and "typical trade lost about 1R" in t and "Without the best 3 trades +0.74R" in t
    assert "Halves +1.26R (2018–21) / +1.02R (2022–26)" in t and "6 of 9 years positive" in t and "60-session exit" in t
    assert "with QQQ under its 200-day, sessions at +3 made +0.03R" in t and "3 of 9 years (2022, 2024 and 2026)" in t
    assert "R by score is not in order below +3" in t and "picked on these same years" in t
    assert "lh-sc-on" in h and "15–30% lower" in t
    assert "emerald" not in h.split("lh-flags")[0] and "rose" not in h.split("lh-flags")[0]   # no good/bad colours
    assert not BANNED.search(t), BANNED.search(t)


def test_score_inputs_follow_the_item():
    it = {**ITEMS["ACLS"]}
    h = _js("leaderHealthScoreHtml", it)
    assert it["si"] == [0, 0, 1, 1, 1] and it["sc"] == -1
    assert "under the 200-day" in _text(h) and f"RS {it['rs']}" in _text(h)
    marks = re.findall(r'data-in="(\d)" data-on="(\w+)"', h)
    assert [int(on) for _, on in marks] == it["si"]
    assert _js("leaderHealthScoreHtml", {k: v for k, v in it.items() if k != "sc"}) == ""   # an older radar file
    assert _js("leaderHealthScoreHtml", {**it, "sc": 80}) == ""                             # not a level


def test_score_on_chip_today_and_gone():
    it = ITEMS["NET"]
    c = _js("leaderHealthChipHtml", "NET", waves=WAVES)
    assert f"health +{it['sc']}" in c and f'data-score="{it["sc"]}"' in c and "bg-slate-800" in c
    old = copy.deepcopy(WAVES)
    for x in old["leader_health"]["items"].values():
        for k in ("sc", "sb", "si", "sv"):
            x.pop(k, None)
    assert "health" not in _js("leaderHealthChipHtml", "NET", waves=old)                     # no score: as before
    h = _js("leaderHealthTodayHtml", BLOCK, False)
    assert "By health score" in h and "chips show score · green flags" in _text(h) and "+1.09R" in h
    assert "By health score" not in _js("leaderHealthTodayHtml", old["leader_health"], False)
    g = _js("leaderHealthGoneHtml", BLOCK["gone"]["ARCB"])
    assert "health score +3 at the break, −2 when last listed" in g


def test_live_line_says_when_the_count_is_small():
    none = _js("leaderHealthLiveHtml", None, BLOCK["rules"])
    assert "Live record" in none and "Dec 24" in none and "None yet" in none
    live = {"from": "2026-12-24", "breaks": 3, "by": {"4": {"n": 2, "hit": 1, "miss": 0, "open": 1, "final": 0, "not_final": 1},
                                                      "1": {"n": 1, "hit": 0, "miss": 1, "open": 0, "final": 0, "not_final": 0}},
            "trades": {"closed": {"n": 2, "mean": 0.4, "win": 0.5}, "open": 1, "open_r": [0.3]}}
    h = _js("leaderHealthLiveHtml", live, BLOCK["rules"])
    assert "Live since Dec 24" in h and "1 of 2 decided" in h and "backtest 57%" in h and "Too few to read yet" in h
    assert "1 open" in h and "+0.40R" in h and "0 at 10R+" in h and "35% won" in h
    live["by_lh"] = {"2": {"n": 2, "hit": 1, "miss": 1, "open": 0, "final": 0, "not_final": 1}}
    g = _js("leaderHealthLiveHtml", live, BLOCK["rules"], 2)
    assert "Breaks that scored +2 at the break: 2" in g and "1 of 2 decided (50%" in g
    assert "scored" not in _js("leaderHealthLiveHtml", live, BLOCK["rules"], 3)


def test_today_card_groups_and_counts():
    b = copy.deepcopy(BLOCK)
    b["items"]["CBRL"]["ur"] = {**b["items"]["CBRL"]["ur"], "d": b["date"], "st": "open"}   # one triggered at this close
    h = _js("leaderHealthTodayHtml", b, False)
    assert f"in a 15% pullback: {len(b['items'])}" in h and "By green flags" in h
    assert "Broke 15% in the last 5 sessions" in h and "Tested entry triggered at this close: 1" in h
    assert "Left the list in the last 5 sessions" in h and "ALKS" in h
    assert "+0.96R" in h and "+0.27R" in h and "Live record" in h and "openLab('leader-greens')" in h
    assert not BANNED.search(_text(h))
    assert _js("leaderHealthTodayHtml", None, False) == ""


def test_deck_and_levels():
    d = _js("leaderHealthDeck", BLOCK)
    assert d and all("15% pullback" in x["badge"] for x in d)
    lv = _js("leaderHealthChartLevels", ITEMS["SMMT"])
    assert [x["label"] for x in lv] == ["Old high", "Tested fill", "Tested stop", "50-day"]
    assert [x["label"] for x in _js("leaderHealthChartLevels", ITEMS["NET"])][:2] == ["Old high", "Prior-day low"]


def test_leaders_mark():
    assert "↘4" in _js("leaderHealthMark", "SMMT", full=WAVES)
    assert _js("leaderHealthMark", "NOPE", full=WAVES) == ""
