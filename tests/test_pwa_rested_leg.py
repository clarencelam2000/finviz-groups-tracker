"""RESTED-LEG (2026-12-20) PWA helpers in Node, no browser: the chip's states, the card (story, what to
look for with prices, the honest history block), Today's card, chart levels and the overlay boxes.
Fixture items come from scripts/theme_radar.rested_leg_item on real cached bars (AXTI Nov 2025, HYMC
Dec 2025, FIGS Nov 2026) plus one hand-made "running" item."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
EX = json.loads((ROOT / "tests" / "fixtures" / "rested_leg_examples.json").read_text())

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── RESTED-LEG (owner ask 2026-12-20)');
const b = s.indexOf('    // The "M40 #k" chip for one ticker');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const [fn, args, ctx] = JSON.parse(process.argv[2]);
const state = { radarWaves: ctx.waves || null, radarData: null, marketState: ctx.ms || null, tab: 'x' };
function guideInfoBtn(id) { return '<i data-guide="' + id + '"></i>'; }
function loadRadarWaves() { return Promise.resolve(); }
function loadMarketState() { return Promise.resolve(); }
const api = eval(grabFn('escapeHtml') + s.slice(a, b) + ';({restedChipHtml, restedCardHtml, restedTodayHtml, restedRadar, restedQqqOn, restedChartLevels, restedOverlay, restedState, restedLevels, restedItemFor, restedBreakoutLine, restedLookFor})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


RUNNING = {"st": "running", "leg": 2.02, "ld": 30, "lo": ["2026-10-30", 17.3], "hi": ["2026-12-18", 35.1], "rest": 0,
           "hd": "2026-12-18", "off": -1.2, "spk": 0.47, "vdu": 1.1, "quiet": False, "c": 34.7, "s50": 25.0, "atr": 1.9}
ITEMS = {"AXTI": EX["AXTI@2025-11-20"], "HYMC": EX["HYMC@2025-12-08"], "FIGS": EX["FIGS@2026-11-05"], "NTSK": RUNNING}
WAVES = {"schema": 8, "rested": {"date": "2026-12-18", "items": ITEMS, "rules": {}}}
ON = {"indices": {"QQQ": {"above_sma200": True}}}
OFF = {"indices": {"QQQ": {"above_sma200": False}}}


def test_fixture_states():
    assert [ITEMS[t]["st"] for t in ("AXTI", "HYMC", "FIGS")] == ["forming", "triggered", "forming"]
    assert ITEMS["AXTI"]["quiet"] and not ITEMS["FIGS"]["quiet"]


def test_chip_states():
    assert "Rested leg · quiet" in _js("restedChipHtml", "AXTI", waves=WAVES, ms=ON)
    assert "◆ Rested leg · triggered" in _js("restedChipHtml", "HYMC", waves=WAVES, ms=ON)
    assert "volume heavy" in _js("restedChipHtml", "FIGS", waves=WAVES, ms=ON)
    assert "Big leg, still running" in _js("restedChipHtml", "ntsk", waves=WAVES, ms=ON)   # case-insensitive
    assert "QQQ &lt; 200-day" in _js("restedChipHtml", "AXTI", waves=WAVES, ms=OFF)
    assert _js("restedChipHtml", "NOPE", waves=WAVES, ms=ON) == ""
    assert _js("restedChipHtml", "AXTI", waves={**WAVES, "schema": 7}, ms=ON) == ""      # older radar: nothing


def test_card_forming_quiet_says_what_to_look_for_and_the_honest_history():
    h = _js("restedCardHtml", "AXTI", waves=WAVES, ms=ON)
    assert "What to look for" in h and "Wait for the trigger" in h
    for k, p in ITEMS["AXTI"]["lines"].items():
        assert f"${p:.2f}" in h                       # every trigger line as a price
    assert "+6.5R</b> average" in h and "−1R</b> typical trade" in h and "4 in 5" in h   # never the average alone
    assert "2020 and 2025 made most of it" in h and "Longest losing run: 48" in h
    assert "not a forecast" in h and "openLab('stockbee-rested')" in h
    assert "size" in h and "shares" not in h       # says nothing about size; gives no sizing


def test_card_heavy_triggered_off_and_running():
    heavy = _js("restedCardHtml", "FIGS", waves=WAVES, ms=ON)
    assert "+0.78R a trade" in heavy and "+6.5R" not in heavy
    trig = _js("restedCardHtml", "HYMC", waves=WAVES, ms=ON)
    assert "Triggered at the Dec 18 close" in trig and f"${ITEMS['HYMC']['stop']:.2f}" in trig
    assert "next open" in trig and "today" not in trig.split("What to look for")[1].split("Tested exit")[0]
    off = _js("restedCardHtml", "AXTI", waves=WAVES, ms=OFF)
    assert "+0.04R a trade" in off and "+6.5R" not in off
    run = _js("restedCardHtml", "NTSK", waves=WAVES, ms=ON)
    assert "Not a setup yet" in run and "What to look for" not in run


def test_today_card():
    h = _js("restedTodayHtml", WAVES["rested"], True)
    assert "3 rested legs tonight · 2 on quiet volume" in h and "QQQ above its 200-day" in h
    assert h.index("HYMC") < h.index("AXTI") < h.index("FIGS") < h.index("NTSK")   # triggered, quiet, heavy, running
    assert "Big legs still running" in h
    none = _js("restedTodayHtml", {"date": "2026-12-18", "items": {}}, None)
    assert "No rested legs tonight" in none and "about 2 a month" in none
    assert "this setup made about nothing here" in _js("restedTodayHtml", WAVES["rested"], False)
    assert _js("restedTodayHtml", None, True) == ""


def test_chart_levels_and_overlay():
    lv = _js("restedChartLevels", ITEMS["AXTI"])
    assert [x["label"] for x in lv][-1] == "Exit: 50-day" and lv[0]["label"].startswith("Trigger: ")
    assert [x["label"] for x in _js("restedChartLevels", ITEMS["HYMC"])] == ["Tested stop", "Exit: 50-day"]
    assert _js("restedChartLevels", RUNNING) == []
    it = ITEMS["AXTI"]
    dates = list(dict.fromkeys([it["lo"][0], "2025-10-20", it["hi"][0], it["hd"], "2025-11-20"]))
    ov = _js("restedOverlay", it, dates)
    assert ov["legFrom"] == 0 and ov["legTo"] == dates.index(it["hi"][0]) and ov["restFrom"] == dates.index(it["hd"])
    assert ov["quiet"] is True and ov["pct"] == round((it["leg"] - 1) * 100)
    assert _js("restedOverlay", ITEMS["AXTI"], ["2020-01-01"]) is None


def test_review_fixes_unknown_market_unknown_volume_and_cut():
    # Market state not loaded: the quiet card must not show the QQQ-on figures (+6.47R) as if the switch were on.
    nomkt = _js("restedCardHtml", "AXTI", waves=WAVES)
    assert "Market state not loaded yet" in nomkt and "+5.93R a trade" in nomkt and "+6.5R" not in nomkt
    # Missing volume read: its own state, never called heavy.
    nov = {**ITEMS["FIGS"], "vdu": None, "quiet": False}
    w = {**WAVES, "rested": {**WAVES["rested"], "items": {**ITEMS, "FIGS": nov}}}
    chip = _js("restedChipHtml", "FIGS", waves=w, ms=ON)
    assert "volume unknown" in chip and "heavy" not in chip
    assert "volume read is missing" in _js("restedCardHtml", "FIGS", waves=w, ms=ON)
    # The quiet history shows what is left without the best tenth of trades.
    assert "without the best 10% of trades the rest averaged" in _js("restedCardHtml", "AXTI", waves=WAVES, ms=ON).lower()


def test_review_fixes_ticker_mapping_and_leg_order():
    w = {**WAVES, "rested": {**WAVES["rested"], "items": {**ITEMS, "BRK-B": RUNNING}}}
    assert "Big leg, still running" in _js("restedChipHtml", "brk.b", waves=w, ms=ON)
    it = {**ITEMS["AXTI"], "ld": -12}                 # 40-session high came before the low
    dates = list(dict.fromkeys([it["hi"][0], "2025-10-20", it["lo"][0], it["hd"], "2025-11-20"]))
    ov = _js("restedOverlay", {**it, "lo": [dates[2], it["lo"][1]], "hi": [dates[0], it["hi"][1]]}, dates)
    assert ov["legFrom"] <= ov["legTo"]
    card = _js("restedCardHtml", "AXTI", waves={**WAVES, "rested": {**WAVES["rested"], "items": {"AXTI": it}}}, ms=ON)
    assert "ran <b>" not in card and "40-session high" in card


def test_v2_entry_facts():
    # STOCKBEE-V2 (ledger rows 130-131): measured on quiet rests with QQQ above its 200-day only
    forming = _js("restedCardHtml", "AXTI", waves=WAVES, ms=ON)
    assert "buy-stop over the trigger day's high" in forming and "about 30% less R a trade (+4.6R vs +6.5R)" in forming
    trig = _js("restedCardHtml", "HYMC", waves=WAVES, ms=ON)
    assert "almost all of the gains" in trig and "Selling those early still tested worse" in trig
    # not on heavy volume (a buy-stop did better there), QQQ below its 200-day, or market unknown
    assert "buy-stop" not in _js("restedCardHtml", "FIGS", waves=WAVES, ms=ON)
    assert "buy-stop" not in _js("restedCardHtml", "AXTI", waves=WAVES, ms=OFF)
    assert "buy-stop" not in _js("restedCardHtml", "AXTI", waves=WAVES)
    assert "Next session" not in _js("restedCardHtml", "HYMC", waves=WAVES, ms=OFF)
    heavy_trig = {**ITEMS["HYMC"], "quiet": False, "vdu": 1.1}
    w = {**WAVES, "rested": {**WAVES["rested"], "items": {**ITEMS, "HYMC": heavy_trig}}}
    assert "Next session" not in _js("restedCardHtml", "HYMC", waves=w, ms=ON)


# Breakout line (owner picks 2026-12-21 and 2026-12-22): top 20 by RS, label on at the close (bo / bol from
# theme_radar); ranks 1-10 and 11-20 each carry their own history.
BO = dict(EX["AXTI@2025-11-20"], rsk=3, bo=12.5, bol=11.2, bsa=0.85)
BO_WAVES = {"schema": 8, "rested": {"date": "2026-12-18", "items": {"AXTI": BO, "FIGS": dict(EX["FIGS@2026-11-05"], rsk=14, bo=9.0, bol=8.5, bsa=0.6)},
                                    "rules": {"bo_rs_rank_max": 20}}}


def test_breakout_line_for_top20_with_levels_and_band_history():
    line = _js("restedBreakoutLine", BO, True, 20, "2026-12-18")
    assert "Or a breakout" in line and "$12.50" in line and "$11.20" in line and "0.85 ATR" in line and "Dec 18" in line
    assert "(top 10 by RS)" in line and "+2.0R a trade" in line and "436 trades" in line and "+4.4R" in line
    assert "2020 and 2025 made most of it" in line and "Since 2017" in line and "about +0.26R a trade" in line and "QQQ below" not in line and "The top 10 by RS made" not in line
    assert "QQQ below" not in _js("restedBreakoutLine", BO, None, 20, "2026-12-18")                  # market unknown
    assert _js("restedBreakoutLine", dict(BO, carried=1), True, 20, None) == ""                     # held over, not labelled tonight
    assert "QQQ below its 200-day it made −0.06R a trade (32 trades)" in _js("restedBreakoutLine", BO, False, 20, "2026-12-18")
    mid = _js("restedBreakoutLine", dict(BO, rsk=14), True, 20, None)                # ranks 11-20: their own, weaker history
    assert "(RS rank 11–20)" in mid and "+0.26R a trade" in mid and "239 trades" in mid and "+0.04R without RKLB" in mid
    assert "+1.2R for the pullback" in mid and "2020 and 2024 made all of it" in mid and "about −0.25R a trade" in mid and "Since 2020" in mid
    assert "Ranks 11–20 tested far weaker: the top 10 by RS made +2.0R a trade." in mid
    assert "−0.41R a trade (20 trades)" in _js("restedBreakoutLine", dict(BO, rsk=14), False, 20, None)
    assert _js("restedBreakoutLine", dict(BO, rsk=21), True, 20, None) == ""          # outside the top 20
    assert _js("restedBreakoutLine", dict(BO, rsk=11), True, 10, None) == ""          # an older file's top-10 rule still holds
    assert _js("restedBreakoutLine", {k: v for k, v in BO.items() if k != "bo"}, True, 10, None) == ""   # older file: no level
    assert _js("restedBreakoutLine", RUNNING | {"rsk": 1, "bo": 1.0, "bol": 0.9}, True, 10, None) == ""


def test_breakout_on_card_and_chart_levels():
    card = _js("restedCardHtml", "AXTI", waves=BO_WAVES, ms=ON)
    assert "Or a breakout" in card and "$12.50" in card
    assert "RS rank 11–20" in _js("restedCardHtml", "FIGS", waves=BO_WAVES, ms=ON)       # RS rank 14
    old = {**BO_WAVES, "rested": {**BO_WAVES["rested"], "rules": {"bo_rs_rank_max": 10}}}
    assert "Or a breakout" not in _js("restedCardHtml", "FIGS", waves=old, ms=ON)       # older file: top 10 only
    lv = _js("restedChartLevels", BO)
    assert any(x["label"] == "Breakout: buy stop" and x["p"] == 12.5 for x in lv)
    assert any(x["label"] == "Breakout: buy stop" for x in _js("restedChartLevels", dict(BO, rsk=15)))
    assert not any(x["label"] == "Breakout: buy stop" for x in _js("restedChartLevels", dict(BO, rsk=21)))
    assert "Or a breakout" in "".join(_js("restedLookFor", dict(EX["HYMC@2025-12-08"], rsk=2, bo=5.0, bol=4.6, bsa=0.7), "2026-12-18", True, 10))
