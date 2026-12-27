"""LEADER-HEALTH (2026-12-24) PWA helpers in Node, no browser: the Picks chip, the card (flags, the tops study's later
signs, the tested entry's state, the backtest by green count with its payoff shape and the hourly correction, the live
line), Today's card and the chart deck, and the leader-health score (LEADER_HEALTH_SCORE from the score study's card
table, the score block on the card, the chip, Today's counts). Items come from scripts/leader_health.py on the study's bars
(tests/fixtures/leader_health_block.json, scripts/leader_greens/make_lh_block_fixture.py). The stop-width block under the
tested entry (issue #716): LEADER_HEALTH_STOP_WIDTH from knowledge/leader_greens/stop_width.json."""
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
import stop_width_numbers  # noqa: E402



def _R(v):
    """A trade result as the app writes it."""
    return f"{'' if abs(v) < .005 else '−' if v < 0 else '+'}{abs(v):.2f}R"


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
const api = eval(grabFn('escapeHtml') + grabFn('_rlPx') + grabFn('_rlDay') + s.slice(a, b) + ';({leaderHealthChipHtml, leaderHealthCardHtml, leaderHealthTodayHtml, leaderHealthLiveHtml, leaderHealthDeck, leaderHealthChartLevels, leaderHealthMark, leaderHealthScoreHtml, leaderHealthEntryHtml, leaderHealthGoneHtml, leaderHealthHistoryHtml, leaderHealthFlagsHtml, leaderHealthStopWidthHtml, LEADER_HEALTH_AT_CLOSE, LEADER_HEALTH_HISTORY, LEADER_HEALTH_SCORE, LEADER_HEALTH_STOP_WIDTH})');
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
    assert H["events"] == NUMBERS["events"] == 6024
    for k in range(5):
        b, n = H["by"][k], NUMBERS["by_greens"][str(k)]
        assert (b["n"], b["nh"], b["fin"], b["r"], b["win"], b["tr"]) == (n["n"], n["nh120"], n["final250"], n["e5"]["r"], n["e5"]["win"], n["e5_tight"]["r"])
        assert b["md"] == n["e5"]["median"]
    assert H["all"]["md"] == NUMBERS["all"]["e5"]["median"]
    assert H["tight3"]["r"] == NUMBERS["three_plus"]["e5_tight"]["r"] and H["hourly"]["r"] == 1.36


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
    assert S["pull"]["lv"]["3"]["r"]["m"] == round(p3["R"]["mean"], 2) == 0.6 and S["pull"]["lv"]["-2"]["r"]["m"] == 0.32      # companies as they were; 1.09 and 0.35 on today's names
    # full-window labels (review fix 2026-12-24): rates read only on rows with the whole window after them
    assert round(S["pull"]["lv"]["3"]["nh"], 2) == 0.69 and round(S["pull"]["lv"]["-2"]["nh"], 2) == 0.17
    lv = [S["pull"]["lv"][k] for k in ("-2", "-1", "0", "1", "2", "3")]
    assert [x["nh"] for x in lv] == sorted(x["nh"] for x in lv) and [x["fin"] for x in lv] == sorted((x["fin"] for x in lv), reverse=True)      # each step up: more new highs, fewer final tops
    assert S["pull"]["neg"] == [y for y, v in S["pull"]["lv"]["3"]["r"]["by"].items() if v < S["pull"]["lv"]["-2"]["r"]["by"][y]] and S["auc"]["pull"] > .7
    # the card's two "all breaks" reads (green-flag table and score table) now count the same way and agree
    H = _js("LEADER_HEALTH_HISTORY")
    assert round(S["brk"]["base"]["nh"], 3) == H["all"]["nh"] and round(S["brk"]["base"]["fin"], 3) == H["all"]["fin"]


def test_score_block_on_the_card():
    it = ITEMS["SMMT"]
    h = _js("leaderHealthCardHtml", "SMMT", waves=WAVES)
    t = _text(h)
    S = _js("LEADER_HEALTH_SCORE")
    L = S["pull"]["lv"][str(it["sc"])]
    assert "Health score now" in t and f"(at the break +{it['sb']})" in t and f'data-score="{it["sc"]}"' in h
    assert h.count('class="lh-in ') == 5
    assert f"{round(L['nh'] * 100)}%" in t and f"all sessions {round(S['pull']['base']['nh'] * 100)}%" in t
    r, neg, C = L["r"], S["pull"]["neg"], _js("LEADER_HEALTH_AT_CLOSE")["score"]
    assert f"{_R(r['m'])} a trade" in t and "typical trade lost about 1R" in t and f"Without the best 3 trades {_R(r['t3'])}" in t
    assert f"Halves {_R(r['h1'])} (2018–21) / {_R(r['h2'])} (2022–26)" in t and f"{r['yp']} of 9 years positive" in t and "60-session exit" in t
    assert f"with QQQ under its 200-day, sessions at +3 made {_R(S['tape']['down']['r3'])}" in t and f"{len(neg)} of 9 years ({', '.join(neg[:-1])} and {neg[-1]})" in t
    assert "Bought at that day's close instead" in t and f"{_R(C[str(it['sc'])][0])} ({C[str(it['sc'])][1]:,}), all sessions {_R(C['all'][0])}" in t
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
    assert "By health score" in h and "chips show score · green flags" in _text(h) and _R(_js("LEADER_HEALTH_SCORE")["pull"]["lv"]["3"]["r"]["m"]) in h
    assert "By health score" not in _js("leaderHealthTodayHtml", old["leader_health"], False)
    g = _js("leaderHealthGoneHtml", BLOCK["gone"]["ARCB"])
    assert "health score +3 at the break, −2 when last listed" in g


def test_live_line_says_when_the_count_is_small():
    none = _js("leaderHealthLiveHtml", None, BLOCK["rules"])
    assert "Live record" in none and "from Dec 21 (sessions after the backtest's last bar, Dec 18)" in none and "None yet" in none
    live = {"from": "2026-12-21", "breaks": 3,
            "by": {"4": {"n": 2, "hit": 1, "miss": 0, "open": 1, "final": 0, "not_final": 1, "n_full": 0, "hit_full": 0},
                   "1": {"n": 1, "hit": 0, "miss": 1, "open": 0, "final": 0, "not_final": 0, "n_full": 1, "hit_full": 0}},
            "trades": {"closed": {"n": 2, "mean": 0.4, "win": 0.5}, "open": 1, "open_r": [0.3]}}
    h = _js("leaderHealthLiveHtml", live, BLOCK["rules"])
    t = _text(h)
    assert "Live record from Dec 21" in t and "1 made a new high so far (1 still inside their 120 sessions)" in t
    # the rate beside the backtest counts only breaks with 120 sessions behind them (a hit comes early, a miss late)
    assert f"of the 1 with 120 sessions behind them, 0 made a new high in time (0%; backtest {round(_js('LEADER_HEALTH_HISTORY')['all']['nh'] * 100)}%)" in t and "Too few to read yet" in t
    assert "1 of 2" not in t and "decided" not in t
    assert "1 open" in h and "+0.40R" in h and "0 at 10R+" in h and f"{round(_js('LEADER_HEALTH_HISTORY')['all']['win'] * 100)}% won" in h
    young = {**live, "by": {"4": {**live["by"]["4"]}}}
    assert "none has 120 sessions behind it yet" in _text(_js("leaderHealthLiveHtml", young, BLOCK["rules"]))
    live["by_lh"] = {"2": {"n": 2, "hit": 1, "miss": 1, "open": 0, "final": 0, "not_final": 1, "n_full": 2, "hit_full": 1}}
    g = _text(_js("leaderHealthLiveHtml", live, BLOCK["rules"], 2))
    assert "Breaks that scored +2 at the break: 2; 1 made a new high so far; of the 2 with 120 sessions behind them, 1 in time (50%" in g
    assert "scored" not in _js("leaderHealthLiveHtml", live, BLOCK["rules"], 3)


def test_today_card_groups_and_counts():
    b = copy.deepcopy(BLOCK)
    b["items"]["CBRL"]["ur"] = {**b["items"]["CBRL"]["ur"], "d": b["date"], "st": "open"}   # one triggered at this close
    h = _js("leaderHealthTodayHtml", b, False)
    assert f"in a 15% pullback: {len(b['items'])}" in h and "By green flags" in h
    assert "Broke 15% in the last 5 sessions" in h and "Tested entry triggered at this close: 1" in h
    assert "Left the list in the last 5 sessions" in h and "ALKS" in h
    assert all(_R(_js("LEADER_HEALTH_HISTORY")["by"][k]["r"]) in h for k in (0, 4)) and "Live record" in h and "openLab('leader-greens')" in h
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


def test_median_is_printed_and_lost_1r_only_where_the_median_says_so():
    H = _js("LEADER_HEALTH_HISTORY")
    m0, m1 = H["by"][0]["md"], H["by"][1]["md"]
    assert m0 > -.9 and m1 > -.9 and H["by"][4]["md"] == -1.0
    h0 = _text(_js("leaderHealthHistoryHtml", 0))
    assert f"median {_R(m0)}" in h0 and "lost about 1R" not in h0
    h1 = _text(_js("leaderHealthHistoryHtml", 1))
    assert f"median {_R(m1)}" in h1 and "lost about 1R" not in h1
    h4 = _text(_js("leaderHealthHistoryHtml", 4))
    assert "median −1.00R, so the typical trade lost about 1R" in h4
    S = _js("LEADER_HEALTH_SCORE")
    low = _text(_js("leaderHealthScoreHtml", {**ITEMS["ACLS"], "sc": -2}))
    assert f"median −{abs(S['pull']['lv']['-2']['r']['md']):.2f}R" in low and "lost about 1R" not in low
    top = _text(_js("leaderHealthScoreHtml", ITEMS["SMMT"]))
    assert "median −1.00R, so the typical trade lost about 1R" in top
    today = _text(_js("leaderHealthTodayHtml", BLOCK, False))
    assert f"medians −1.00R and {_R(m0)}" in today and "typical trade" not in today


def test_flag_and_input_values_read_with_one_decimal_and_follow_the_mark():
    it = {**ITEMS["AIR"], "v": [-5.04, -12.0, 1.96, 74.5], "g": [0, 0, 1, 0]}
    f = re.sub(r"\s+", " ", _text(_js("leaderHealthFlagsHtml", it)))
    assert "5.0% below the 200-day" in f and "−5" not in f and "1.96× the 50-day average" in f and "median RS 74.5" in f
    it = {**ITEMS["AIR"], "sv": [9.6, 75.0, 0.0], "si": [0, 1, 1, 0, 0], "rs": 85}
    sc = re.sub(r"\s+", " ", _text(_js("leaderHealthScoreHtml", {**it, "sc": 2})))
    assert "9.6% above the 200-day" in sc and "10% above the 200-day (" not in sc
    assert "0.0% above the 50-day" in sc and "median RS 75 (+1 when 75 or more)" in sc and "not under the 200-day" in sc


def test_card_header_says_at_the_last_close_on_the_break_day():
    w = copy.deepcopy(WAVES)
    w["leader_health"]["items"]["SMMT"]["ses"] = 0
    h = _text(_js("leaderHealthCardHtml", "SMMT", waves=w))
    assert "(at the last close)" in h and "0 sessions ago" not in h


def test_tops_study_final_is_labelled_where_its_rates_show():
    h = _text(_js("leaderHealthCardHtml", "AMN", waves=WAVES))
    assert "no new high within 252 sessions and a fall to 65% of the peak or lower" in h


def test_a_value_on_its_threshold_says_which_side():
    it = {**ITEMS["AIR"], "v": [10.04, 29.96, 1.996, 74.96], "g": [1, 0, 1, 0]}
    f = re.sub(r"\s+", " ", _text(_js("leaderHealthFlagsHtml", it)))
    assert "10.0% above the 200-day (just over)" in f and "+30.0% over 126 sessions (just under)" in f
    assert "2.00× the 50-day average (just under)" in f and "median RS 75.0 (just under)" in f
    it = {**ITEMS["AIR"], "v": [12.0, 31.0, 1.5, 80.0], "g": [1, 1, 1, 1]}
    assert "just" not in _text(_js("leaderHealthFlagsHtml", it))
    sc = _text(_js("leaderHealthScoreHtml", {**ITEMS["AIR"], "sv": [9.96, 74.96, 1.0], "si": [0, 0, 1, 0, 0], "rs": 85, "sc": 1}))
    assert "10.0% above the 200-day (just under)" in sc and "median RS 75.0 (just under)" in sc


def test_stop_width_constant_equals_the_json_and_the_study():
    W = _js("LEADER_HEALTH_STOP_WIDTH")
    assert W == stop_width_numbers.compact()
    assert [(g["lo"], g["hi"]) for g in W["b"]] == [(0.1, 0.25), (0.25, 0.5), (0.5, 1), (1, None)]
    assert [g["r"] for g in W["b"]] == sorted((g["r"] for g in W["b"]), reverse=True)      # tighter did better at every step (daily bars)
    t, w, t3 = NUMBERS["all"]["e5_tight"], NUMBERS["all"]["e5_wide"], NUMBERS["three_plus"]["e5_tight"]
    assert (W["tight"]["r"], W["tight"]["n"], W["wide"]["r"], W["wide"]["n"]) == (t["r"], t["n"], w["r"], w["n"])
    assert (W["t3"]["r"], W["t3"]["n"]) == (t3["r"], t3["n"])
    assert sum(g["n"] for g in W["b"]) == W["all"]["n"] == NUMBERS["all"]["e5"]["n"]
    H = _js("LEADER_HEALTH_HISTORY")
    assert (W["hourly"]["r"], W["hourly"]["n"], W["hourly"]["daily"]) == (H["hourly"]["r"], H["hourly"]["n"], H["hourly"]["daily"])


def test_stop_width_block_leads_with_the_width_known_at_the_fill():
    # SMMT opened under the prior low (sf 0.13 → the ≤ 0.3 group); AIR 0.26 (≤ 0.3); CBRL 0.25 (≤ 0.3)
    h = _js("leaderHealthStopWidthHtml", ITEMS["SMMT"])
    t = re.sub(r"\s+", " ", _text(h))
    assert 'data-fill-group="0"' in h and "0.13 ATR" in t and "in the ≤ 0.3 ATR group: +0.27R a trade over 815 such fills" in t
    assert '<b class="text-slate-100">+0.27R (≤ 0.3 ATR, 815)</b>' in h and "+0.08R (over 0.7 ATR, 115)" in t
    # the lead reads come before the daily subhead, in this order
    order = [h.index(c) for c in ('class="lh-sw-fill', 'class="lh-sw-hourly', 'class="lh-sw-rc', 'class="lh-sw-acct',
                                   'class="lh-sw-daily-head', 'class="lh-sw-table')]
    assert order == sorted(order)
    assert "+1.36R a trade" in t and "462 trades" in t and "2024–26" in t and "+1.98R on daily bars on the same dates" in t
    assert "MAR gap +0.00 all years, +0.02 since 2022" in t and "+0.01R (6,221)" in t and "+0.21R wider (4,658)" in t
    assert "Daily bars (width read from the day's whole low, which flatters tight stops)" in t
    # the daily table: every width, plain (no bold lead, no highlighted row)
    for lab in ("0.1–0.25 ATR", "0.25–0.5 ATR", "0.5–1 ATR", "1+ ATR"):
        assert lab in t
    assert "lh-sw-on" not in h and "font-bold" not in h
    tbody = h[h.index("<tbody>"):h.index("</tbody>")]
    assert "<b" not in tbody and tbody.count('class="text-slate-400" data-sw=') == 4
    W = _js("LEADER_HEALTH_STOP_WIDTH")
    assert all(_R(g["r"]) in t and f"{g['n']:,}" in t for g in W["b"]) and all(_R(W[k]["r"]) in t for k in ("tight", "wide", "t3")) and "9 of 9 years" in t
    # each fill's daily group is still read (data-group, lo inclusive, hi exclusive) and said in one plain line
    assert 'data-group="2"' in h and "This fill reads 0.74 ATR on daily bars (0.5–1 ATR)" in t        # SMMT sa 0.74
    assert 'data-group="0"' in _js("leaderHealthStopWidthHtml", ITEMS["AMN"])                          # 0.19
    assert _js("leaderHealthStopWidthHtml", ITEMS["AAMI"]).count('data-group="1"') == 1                # 0.37
    edge = copy.deepcopy(ITEMS["AMN"])
    edge["ur"]["sa"] = 0.25                                                      # lo inclusive, hi exclusive
    assert 'data-group="1"' in _js("leaderHealthStopWidthHtml", edge)
    edge["ur"]["sa"] = 1.0
    assert 'data-group="3"' in _js("leaderHealthStopWidthHtml", edge)


def test_stop_width_fill_groups_by_the_width_seen_at_the_fill():
    W = _js("LEADER_HEALTH_STOP_WIDTH")
    assert W["rhi"] == [0.3, 0.5, 0.7, None]
    it = copy.deepcopy(ITEMS["SMMT"])
    for sf, k in ((0.3, 0), (0.31, 1), (0.5, 1), (0.7, 2), (0.71, 3), (2.5, 3)):          # upper edges inclusive (pd.cut)
        it["ur"]["sf"] = sf
        assert f'data-fill-group="{k}"' in _js("leaderHealthStopWidthHtml", it), sf
    # AMN opened at or above the prior low: no width at the fill, said plainly, no group marked
    a = _js("leaderHealthStopWidthHtml", ITEMS["AMN"])
    assert 'data-fill-group="-1"' in a and "opened at or above the prior low" in _text(a) and "text-slate-100" not in a
    old = copy.deepcopy(ITEMS["AMN"])
    del old["ur"]["ou"]
    assert "No width-at-the-fill read for this fill" in _text(_js("leaderHealthStopWidthHtml", old))


def test_stop_width_block_states_the_caveat_and_the_bar_without_advice():
    t = re.sub(r"\s+", " ", _text(_js("leaderHealthStopWidthHtml", ITEMS["AIR"])))
    assert "72% of fills" in t and "flatters tight stops" in t
    assert "+1.36R" in t and "+1.98R" in t
    assert "+0.27R (≤ 0.3 ATR, 815)" in t and "+0.08R (over 0.7 ATR, 115)" in t
    assert "+0.01R" in t and "+0.21R" in t and "Top 30" in t
    assert "Not past the app's bar for study results (rule 15)" in t and "noise floor" in t and "look-ahead" in t
    assert "MAR gap +0.00 all years, +0.02 since 2022" in t and "2024–26" in t
    advice = re.compile(r"\b(skip|wait|avoid|tighter stop|wider stop|size|sizing down|use a)\b", re.I)
    assert not advice.search(t.replace("sized on the width", "")), advice.search(t)
    h = _js("leaderHealthStopWidthHtml", ITEMS["AIR"])
    assert not re.search(r"emerald|rose|red-|green-|amber", h)                  # no good / bad colouring


def test_stop_width_block_states_on_watch_none_and_the_card():
    w = _text(_js("leaderHealthStopWidthHtml", ITEMS["NET"]))
    assert "known once it fills" in w and _R(_js("LEADER_HEALTH_STOP_WIDTH")["b"][0]["r"]) in w and "+0.27R (≤ 0.3 ATR, 815)" in w
    assert 'data-fill-group="-1"' in _js("leaderHealthStopWidthHtml", ITEMS["NET"])
    none = copy.deepcopy(ITEMS["AAMI"])
    none["ur"] = {"st": "none"}
    assert _js("leaderHealthStopWidthHtml", none) == ""
    nosa = copy.deepcopy(ITEMS["AAMI"])
    for k in ("sa", "ou", "sf"):
        nosa["ur"].pop(k, None)
    assert "No stop width was read" in _text(_js("leaderHealthStopWidthHtml", nosa))
    card = _js("leaderHealthCardHtml", "AMN", waves=WAVES)
    assert card.index('class="lh-entry') < card.index('class="lh-sw ') < card.index('class="lh-hist')
    assert _text(card).count("+1.36R") == 1                                    # the hourly cell once, in the stop-width block
    assert "(Stop width, above)" in _text(card)                                 # the pointer shows with the block …
    assert "(Stop width, above)" not in _text(_js("leaderHealthHistoryHtml", 3))   # … and not without it
    gone = copy.deepcopy(WAVES)
    gone["leader_health"]["items"]["AMN"]["ur"] = {"st": "none"}
    c2 = _text(_js("leaderHealthCardHtml", "AMN", waves=gone))
    assert "Stop width, tested" not in c2 and "(Stop width, above)" not in c2
